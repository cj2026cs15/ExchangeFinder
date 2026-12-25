import os, re, json
from datetime import date
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, redirect, url_for, flash, session
from dotenv import load_dotenv
from google import genai

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-local-secret")
TIMEOUT = 15

def scrape(url):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise ValueError("Enter a valid http(s) URL.")
    r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "ExchangeFinder/1.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else p.netloc
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    content = "\n".join(x.get_text(" ", strip=True) for x in soup.find_all(["h1","h2","h3","p","li"]))
    links = [{"text": a.get_text(" ", strip=True), "url": a.get("href")}
             for a in soup.find_all("a", href=True) if a.get_text(strip=True)][:12]
    return {"title": title, "content": content[:14000], "links": links}

def process_with_gemini(site):
    key = os.getenv("GEMINI_API_KEY") or "YOUR_GEMINI_API_KEY_HERE"
    if key == "YOUR_GEMINI_API_KEY_HERE":
        return {"summary": site["content"][:1800] or "No readable page text found.",
                "application": "Add GEMINI_API_KEY to .env to enable AI extraction.",
                "queries": [site["title"] + " exchange student experience"]}
    prompt = ("Extract exchange-program information from this webpage text. Return valid JSON with "
              'keys "summary", "application", and "queries" (array of 3 YouTube search phrases). '
              "Mark missing facts as Not found; do not invent details.\n\n" + site["content"])
    response = genai.Client(api_key=key).models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    return json.loads(response.text)

def videos(queries):
    key = os.getenv("YOUTUBE_API_KEY") or "YOUR_YOUTUBE_API_KEY_HERE"
    if key == "YOUR_YOUTUBE_API_KEY_HERE":
        return []
    found, seen = [], set()
    for q in queries[:3]:
        data = requests.get("https://www.googleapis.com/youtube/v3/search", params={
            "part":"snippet", "type":"video", "maxResults":3, "q":q, "key":key
        }, timeout=TIMEOUT).json()
        for item in data.get("items", []):
            vid = item["id"]["videoId"]
            if vid not in seen:
                seen.add(vid)
                found.append({"title":item["snippet"]["title"], "url":"https://www.youtube.com/watch?v="+vid})
    return found

def weather(lat, lon, start, end):
    fields = "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum,rain_sum,precipitation_hours,weather_code,relative_humidity_2m_mean"
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude":lat, "longitude":lon, "start_date":start, "end_date":end,
        "daily":fields, "timezone":"auto"
    }, timeout=TIMEOUT)
    r.raise_for_status()
    d = r.json().get("daily", {})
    months = {}
    for i, day in enumerate(d.get("time", [])):
        x = months.setdefault(day[:7], {k:[] for k in ("high","low","mean","rain","hours","humidity")})
        for k, field in [("high","temperature_2m_max"),("low","temperature_2m_min"),
                         ("mean","temperature_2m_mean"),("rain","precipitation_sum"),
                         ("hours","precipitation_hours"),("humidity","relative_humidity_2m_mean")]:
            v = d.get(field, [None]*len(d["time"]))[i]
            if v is not None: x[k].append(v)
    return [{"month":m, "high":round(sum(x["high"])/len(x["high"]),1) if x["high"] else None,
             "low":round(sum(x["low"])/len(x["low"]),1) if x["low"] else None,
             "mean":round(sum(x["mean"])/len(x["mean"]),1) if x["mean"] else None,
             "rain":round(sum(x["rain"]),1) if x["rain"] else None,
             "rain_hours":round(sum(x["hours"]),1) if x["hours"] else None,
             "humidity":round(sum(x["humidity"])/len(x["humidity"]),1) if x["humidity"] else None}
            for m,x in months.items()]

@app.route("/", methods=["GET", "POST"])
def index():
    universities = session.get("universities", [])
    if request.method == "POST":
        try:
            site = scrape(request.form["url"].strip())
            ai = process_with_gemini(site)
            lat, lon = request.form.get("lat","").strip(), request.form.get("lon","").strip()
            climate = weather(lat, lon, request.form["start"], request.form["end"]) if lat and lon else []
            universities.append({
                "name": request.form.get("name","").strip() or site["title"],
                "summary": ai.get("summary","Not found"), "application": ai.get("application","Not found"),
                "links": site["links"], "videos": videos(ai.get("queries", [])),
                "climate": climate, "queries": ai.get("queries", []),
                "academic": float(request.form.get("academic",0)),
                "cost": float(request.form.get("cost",0)), "city": float(request.form.get("city",0))
            })
            session["universities"] = universities[-10:]
            flash("University added.")
        except (ValueError, requests.RequestException, KeyError, json.JSONDecodeError) as e:
            flash("Could not process this university: " + str(e))
        except Exception as e:
            flash("Processing error: " + str(e))
        return redirect(url_for("index"))
    weights = [float(request.args.get(k, 1)) for k in ("w_academic","w_cost","w_city")]
    total = sum(weights) or 1
    ranked = sorted([dict(u, score=round(100*sum(u[k]*w for k,w in zip(("academic","cost","city"),weights))/total,1))
                     for u in universities], key=lambda x:x["score"], reverse=True)
    return render_template("index.html", universities=ranked)

@app.post("/clear")
def clear():
    session.pop("universities", None)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
