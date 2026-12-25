#--- setup ---

import os, re, json, logging
from datetime import date
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, redirect, url_for, flash, session
from dotenv import load_dotenv
from google import genai

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-local-secret")
TIMEOUT = 15

# logging for debugging
logging.basicConfig(
    level=logging.INFO,
    format="\n%(asctime)s | %(message)s",
    datefmt="%H:%M:%S"
)

log = logging.info


#--- data retrieval ---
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
    links = []
    seen = set()

    domain = urlparse(url).hostname.replace("www.", "")

    for a in soup.find_all("a", href=True):
        href = urljoin(r.url, a["href"])
        parsed = urlparse(href)

        if parsed.scheme not in ("http", "https"):
            continue

        host = (parsed.hostname or "").replace("www.", "")

        if host != domain and not host.endswith("." + domain):
            continue

        href = parsed._replace(fragment="").geturl()

        if href not in seen:
            seen.add(href)
            links.append({
                "text": a.get_text(" ", strip=True),
                "url": href
            })
    #--- log ---
    log("=" * 60)
    log("1. WEBSITE SCRAPING")
    log(f"URL: {url}")
    log(f"TITLE: {title}")
    log(f"EXTRACTED TEXT:\n{content}")
    log(f"EXTRACTED LINKS:\n{json.dumps(links, indent=2)}")
    log("=" * 60)
    
    return {"title": title, "content": content[:14000], "links": links}

def videos(queries, university):
    key = os.getenv("YOUTUBE_API_KEY")
    if not key or key == "YOUR_YOUTUBE_API_KEY_HERE":
        return {}

    categories = {
        "Campus Tours": "campus_tours",
        "Exchange Student Interviews": "exchange_student_interviews",
        "University Introductions": "university_introduction"
    }

    results = {}

    brand = next(
        (w for w in university.split()
         if w.lower() not in {"university", "of", "the", "technology"}),
        university
    )

    for label, category in categories.items():
        results[label] = []
        seen = set()

        for q in queries.get(category, [])[:2]:
            query = f'"{university}" {q}'

            log(f"YOUTUBE QUERY ({label}): {query}")

            data = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "type": "video",
                    "maxResults": 10,
                    "order": "relevance",
                    "relevanceLanguage": "en",
                    "q": query,
                    "key": key
                },
                timeout=TIMEOUT
            ).json()

            log(f"YOUTUBE RESPONSE ({label}):\n"
                f"{json.dumps(data, indent=2)}")

            for item in data.get("items", []):
                video = item["id"]["videoId"]
                snippet = item["snippet"]

                text = (
                    snippet["title"] + " " +
                    snippet["description"] + " " +
                    snippet["channelTitle"]
                ).lower()

                if brand.lower() not in text or video in seen:
                    continue

                seen.add(video)

                results[label].append({
                    "title": snippet["title"],
                    "url": f"https://www.youtube.com/watch?v={video}"
                })

    return results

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

def geocode(city): #retrieves coordinates using the city and country returned by Gemini.
    r = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 5, "language": "en"},
        timeout=TIMEOUT
    )
    r.raise_for_status()

    results = r.json().get("results", [])

    if not results:
        raise ValueError(f"City not found: {city}.")

    place = results[0]

    #--- log ---
    log(f"GEOCODING RESULT: {place}")

    return place["latitude"], place["longitude"]

#--- AI processing ---
def process_with_gemini(site):
    key = os.getenv("GEMINI_API_KEY")

    if not key or key == "YOUR_GEMINI_API_KEY_HERE":
        return {
            "summary": site["content"][:1800],
            "application": "Gemini API key not configured.",
            "queries": []
        }

    prompt = f"""
    Analyze this university exchange-program webpage.

    Return valid JSON with these keys:
    - summary
    - application
    - city
    - exchange_period
    - eligibility
    - language
    - credits
    - duration
    - courses
    - required_documents
    - application_deadline
    - queries

    The city field should return the university's city and country.
    The queries field must contain:
    - campus_tours: 2 YouTube search queries
    - exchange_student_interviews: 2 YouTube search queries
    - university_introduction: 2 YouTube search queries

    Every query must specifically target this university:
    {site['title']}

    Do not generate generic study-abroad searches.
    Do not invent information.
    Mark missing information as Not found.

    WEBPAGE:
    {site['content']}
    """

    #--- log ---
    log("2. GEMINI API REQUEST")
    log(f"MODEL: {os.getenv('GEMINI_MODEL')}")
    log(f"PROMPT:\n{prompt}")

    #--- send the request ---
    with genai.Client(api_key=key) as client:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

    #--- log response ---
    log(f"GEMINI OUTPUT:\n{response.text}")
    
    return json.loads(response.text)

#--- web application ---
@app.route("/", methods=["GET", "POST"])
def index():
    universities = session.get("universities", [])
    if request.method == "POST":
        try:
            site = scrape(request.form["url"].strip())
            ai = process_with_gemini(site)
            lat, lon = request.form.get("lat","").strip(), request.form.get("lon","").strip()
            climate = weather(lat, lon, request.form["start"], request.form["end"]) if lat and lon else []
            city = ai.get("city", "Not found")
            if not city or city == "Not found":
                city = request.form.get("city_name", "").strip()
            if not city:
                raise ValueError("Gemini could not identify the city. Please enter it.")
            lat, lon = geocode(city)
            fields = [
                "city", "exchange_period", "eligibility",
                "language", "credits", "duration",
                "courses", "required_documents",
                "application_deadline"
            ]
            record = {
                "name": request.form.get("name", "").strip() or site["title"],
                "summary": ai.get("summary", "Not found"),
                "application": ai.get("application", "Not found"),
                "links": site["links"],
                "videos": videos(ai.get("queries", {}), site["title"]),
                "climate": weather(
                    lat, lon,
                    request.form["start"],
                    request.form["end"]
                ),
                **{k: ai.get(k, "Not found") for k in fields} # back up for fall-back "not found" values for missing fields
            }
            universities.append(record)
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

#--- run ---
if __name__ == "__main__":
    app.run(debug=True)
