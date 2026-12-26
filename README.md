# ExchangeFinder

## Environment
Use **Python 3.11 or 3.12 (64-bit)**. The project works on Windows, macOS and Linux.

## Install
Download Python from https://www.python.org/downloads/ and ensure Python is on PATH.

```bash
# Windows (PowerShell)
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1

# macOS / Linux
python3.12 -m venv .venv
source .venv/bin/activate

# All systems, after activating the environment
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## API keys
1. Create a Gemini key in [Google AI Studio](https://aistudio.google.com/apikey) (Free Tier is available subject to Google's quotas).
2. Create a YouTube Data API key in [Google Cloud Console](https://console.cloud.google.com/), enable YouTube Data API v3.
    important reminder:
    don't click on anything related to "free trials" --> might eventually cost money
    we only use "free tiers" of APIs --> don't cost a dime
    steps:
    1. You need a Google Account to access the Google Cloud console, request an API key, and register your application.
    2. Create a project in the Google Cloud console and obtain authorization credentials so that your application can submit API requests.
    3. After creating your project, make sure the YouTube Data API is one of the services that your application is registered to use:
        a. Go to the Cloud console and select the project that you just registered.
        b. Visit the Enabled APIs page. Make sure that the YouTube Data API is on the list of enabled APIs. If it isn't, then open the API Library and enable the API.
        1) search for "YouTube Data API v3" in the search box and select the first search result
        2) click "enable" button
        3) click on "create credential" button
3. Copy `.env.example` to `.env` in the project root.
4. Replace `YOUR_GEMINI_API_KEY_HERE`, `YOUR_YOUTUBE_API_KEY_HERE`, and `YOUR_RANDOM_SECRET_HERE` with your own values. Keep the values private. Do not commit or share `.env`.
5. `python-dotenv` and `load_dotenv()` load these values automatically. Gemini and YouTube features are skipped/fallback if their key is still a placeholder. Weather needs no key.
6. **Weather API:** ExchangeFinder uses Open-Meteo Geocoding and Historical Weather APIs. Neither requires an API key, so no additional credentials or installations are needed.

## Run
With the virtual environment activated:

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser. Stop with Ctrl+C.

## Use
Enter an official exchange-program webpage URL and click **Add and analyze**.
ExchangeFinder detects the university's official name automatically (the
optional fields let you override the name, or supply a city if auto-detection
fails). With one university you see its details; add a second one and a
comparison table appears. The climate section summarizes the local weather
(humidity, temperature, sunlight, rainfall) with clothing advice, and the raw
monthly table is behind the *Show monthly raw data* toggle. Closing the page or
clicking **Clear comparison** starts fresh on the next visit.

## Build
Flask serves the interface. Requests and BeautifulSoup scrape page text and
links. Google's `google-genai` SDK uses Gemini to summarize the exchange
details, extract the official university name, and interpret the local climate;
transient API errors are retried automatically. YouTube Data API finds videos;
Open-Meteo returns historical weather. Results are kept in a server-side store
during one visit, so nothing lingers after the page is closed.

## Update (2026-12-26)
- Removed leftover rating/ranking UI and dead latitude/longitude inputs.
- Each visit starts with a clean page; closing the tab and reopening the site no
  longer shows the previous search (server-side storage + fresh-tab reset,
  results expire after 1 hour of inactivity).
- The comparison table only appears with two or more universities; with one,
  only that result is shown, with a hint to add another.
- Gemini calls now retry with backoff, so transient 503 errors no longer break
  a search; weather, videos and climate interpretation fail gracefully.
- University names are extracted by Gemini (official name, not the page title),
  which also fixes the YouTube search queries.
- Climate: raw monthly data is collapsed behind a toggle, a sunshine column was
  added, and a second Gemini query interprets humidity, temperature, sunlight,
  rainfall and gives clothing recommendations.
- Code condensed: shorter logging, removed dead code and duplicate template
  branches.
