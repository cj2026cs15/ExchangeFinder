#--- setup ---

import os, json, time, logging, secrets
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
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

logging.basicConfig(level=logging.INFO, format="\n%(asctime)s | %(message)s", datefmt="%H:%M:%S")
log = logging.info

# Universities are stored server-side (STORE), keyed by a random session id;
# the browser cookie only carries that id, so results never exceed the 4KB
# cookie limit. A visit is forgotten after LIFE seconds of inactivity, or right
# away when the browser reports a fresh tab (POST /bye).
STORE = {}
LIFE = 3600

def unis():
    """The university list for this visit (expires after LIFE seconds idle)."""
    if "sid" not in session:
        session["sid"] = secrets.token_hex(8)
    if len(STORE) > 100:   # prune abandoned visits
        now = time.time()
        for k in [k for k, e in STORE.items() if now - e["t"] > LIFE]:
            STORE.pop(k)
    e = STORE.get(session["sid"])
    if not e or time.time() - e["t"] > LIFE:
        e = STORE[session["sid"]] = {"t": time.time(), "u": []}
    e["t"] = time.time()
    return e["u"]

FIELDS = ("city", "exchange_period", "eligibility", "language", "credits",
          "duration", "courses", "required_documents", "application_deadline")

def missing(key):
    v = os.getenv(key, "")
    return not v or v.startswith("YOUR_")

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
    domain = (p.hostname or "").replace("www.", "")
    links, seen = [], set()
    for a in soup.find_all("a", href=True):
        h = urlparse(urljoin(r.url, a["href"]))
        host = (h.hostname or "").replace("www.", "")
        if h.scheme not in ("http", "https") or (host != domain and not host.endswith("." + domain)):
            continue
        href = h._replace(fragment="").geturl()
        if href not in seen:
            seen.add(href)
            links.append({"text": a.get_text(" ", strip=True), "url": href})
    log(f"scraped {url} | {title} | {len(content)} chars, {len(links)} links")
    return {"title": title, "content": content[:14000], "links": links}

def videos(queries, uni):
    if missing("YOUTUBE_API_KEY"):
        return {}
    out = {}
    for label, cat in {"Campus Tours": "campus_tours",
                       "Exchange Student Interviews": "exchange_student_interviews",
                       "University Introductions": "university_introduction"}.items():
        found, seen = [], set()
        for q in queries.get(cat, [])[:2]:
            query = f'"{uni}" {q}'
            d = requests.get("https://www.googleapis.com/youtube/v3/search", params={
                "part": "snippet", "type": "video", "maxResults": 5,
                "relevanceLanguage": "en", "q": query, "key": os.getenv("YOUTUBE_API_KEY")
            }, timeout=TIMEOUT).json()
            for i in d.get("items", []):
                v = i.get("id", {}).get("videoId")
                if v and v not in seen:
                    seen.add(v)
                    found.append({"title": i["snippet"]["title"], "url": f"https://www.youtube.com/watch?v={v}"})
            log(f"youtube [{label}] {query} -> {len(d.get('items', []))} results")
        out[label] = found
    return out

def avg(xs, div=1):
    return round(sum(xs) / len(xs) / div, 1) if xs else None

def weather(lat, lon, start, end):
    fields = ("temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
              "precipitation_sum,rain_sum,precipitation_hours,"
              "relative_humidity_2m_mean,sunshine_duration")
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
        "daily": fields, "timezone": "auto"
    }, timeout=TIMEOUT)
    r.raise_for_status()
    d = r.json().get("daily", {})
    cols = (("high", "temperature_2m_max"), ("low", "temperature_2m_min"),
            ("mean", "temperature_2m_mean"), ("rain", "precipitation_sum"),
            ("hours", "precipitation_hours"), ("humidity", "relative_humidity_2m_mean"),
            ("sun", "sunshine_duration"))
    months = {}
    for i, day in enumerate(d.get("time", [])):
        x = months.setdefault(day[:7], {k: [] for k, _ in cols})
        for k, f in cols:
            v = d.get(f, [None] * len(d["time"]))[i]
            if v is not None:
                x[k].append(v)
    return [{"month": m, "high": avg(x["high"]), "low": avg(x["low"]), "mean": avg(x["mean"]),
             "rain": round(sum(x["rain"]), 1) if x["rain"] else None,
             "rain_hours": round(sum(x["hours"]), 1) if x["hours"] else None,
             "humidity": avg(x["humidity"]), "sun": avg(x["sun"], 3600)}
            for m, x in months.items()]

def geocode(city):
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": city, "count": 5, "language": "en"}, timeout=TIMEOUT)
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        raise ValueError(f"City not found: {city}.")
    log(f"geocoded {city} -> {results[0]['latitude']}, {results[0]['longitude']}")
    return results[0]["latitude"], results[0]["longitude"]

#--- AI processing ---
def ask_gemini(prompt, attempts=4):
    """Shared Gemini call with retries, so a transient 503 doesn't kill the search."""
    with genai.Client(api_key=os.getenv("GEMINI_API_KEY")) as client:
        for i in range(attempts):
            try:
                text = client.models.generate_content(
                    model=MODEL, contents=prompt,
                    config={"response_mime_type": "application/json"}).text
                return json.loads(text)
            except Exception as e:
                log(f"Gemini attempt {i + 1}/{attempts} failed: {e}")
                if i + 1 == attempts:
                    raise
                time.sleep(3 * (i + 1))   # 3s, 6s, 9s backoff

def process_with_gemini(site):
    if missing("GEMINI_API_KEY"):
        return {"summary": site["content"][:1800],
                "application": "Gemini API key not configured.", "queries": {}}
    prompt = f"""Analyze this university exchange-program webpage.

Return valid JSON with these keys:
- university: the OFFICIAL NAME of the university running the program
  (e.g. "Chalmers University of Technology"), not the page title "{site['title']}"
- summary
- application
- city: the university's city and country
- exchange_period, eligibility, language, credits, duration, courses,
  required_documents, application_deadline
- queries: YouTube search queries with keys campus_tours,
  exchange_student_interviews and university_introduction, 2 queries each.
  Every query must contain the university's official name, not the page title.

Do not invent information. Mark missing information as "Not found".

WEBPAGE TITLE: {site['title']}
WEBPAGE:
{site['content']}"""
    log(f"Gemini: analyzing {site['title']}")
    return ask_gemini(prompt)

def interpret_climate(city, months, period):
    """Second Gemini query: turns the raw climate data into advice."""
    if not months or missing("GEMINI_API_KEY"):
        return {}
    prompt = f"""A student will go on exchange to {city}.
Exchange period: {period or "Not found"}.
Monthly climate statistics (JSON): {json.dumps(months)}

For each of humidity, temperature, sunlight and rainfall, answer briefly:
is it a concern; is it like that all year or only in certain months (name them);
does it affect the exchange period or what to pack?
Return valid JSON with keys: humidity, temperature, sunlight, rainfall, clothing.
"clothing" = a concrete packing recommendation."""
    log(f"Gemini: interpreting climate for {city}")
    return ask_gemini(prompt)

def safe(fn, *args, default=None, **kwargs):
    """Optional steps must not kill the whole search."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        log(f"{fn.__name__} failed (continuing without it): {e}")
        return default

#--- web application ---
@app.route("/", methods=["GET", "POST"])
def index():
    universities = unis()
    if request.method == "POST":
        try:
            site = scrape(request.form["url"].strip())
            ai = process_with_gemini(site)
            uni = ai.get("university", "")
            uni = uni if uni and uni != "Not found" else ""
            name = request.form.get("name", "").strip() or uni or site["title"]
            city = ai.get("city", "")
            city = city if city and city != "Not found" else request.form.get("city", "").strip()
            if not city:
                raise ValueError("Could not identify the city. Enter it in the optional City field and retry.")
            lat, lon = geocode(city)
            climate = safe(weather, lat, lon, request.form["start"], request.form["end"], default=[])
            universities.append({
                **{k: ai.get(k, "Not found") for k in FIELDS},
                "name": name, "city": city,
                "summary": ai.get("summary", "Not found"),
                "application": ai.get("application", "Not found"),
                "links": site["links"],
                "videos": safe(videos, ai.get("queries", {}), name, default={}),
                "climate": climate,
                "climate_notes": safe(interpret_climate, city, climate,
                                      ai.get("exchange_period"), default={}),
            })
            del universities[:-10]   # keep the last 10
            flash("University added.")
        except (ValueError, requests.RequestException, KeyError, json.JSONDecodeError) as e:
            flash("Could not process this university: " + str(e))
        except Exception as e:
            flash("Processing error: " + str(e))
        return redirect(url_for("index"))
    return render_template("index.html", universities=universities)

@app.post("/clear")
def clear():
    STORE.pop(session.get("sid", ""), None)
    session.clear()
    return redirect(url_for("index"))

@app.post("/bye")
def bye():
    """Browser reports a fresh tab: forget the previous visit."""
    STORE.pop(session.get("sid", ""), None)
    session.clear()
    return "", 204

#--- run ---
if __name__ == "__main__":
    app.run(debug=True)
