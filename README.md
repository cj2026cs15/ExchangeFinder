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
    2. Create a project in the Google Cloud console and obtain authorization credentials so your application can submit API requests.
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
Enter an official exchange-program webpage URL. Add destination latitude/longitude for climate data, then rate academic fit, living-cost suitability and city appeal from 0–10. Click **Add and analyze**. Add more universities, adjust ranking weights, and compare results.

## Build
Flask serves the interface. Requests and BeautifulSoup scrape page text and links. Google's `google-genai` SDK uses Gemini to summarize the exchange details and suggest YouTube searches. YouTube Data API finds videos; Open-Meteo returns historical weather. Python calculates a weighted ranking from the user's ratings.

## Notes
Ratings are user-entered; the application does not infer personal fit or living costs. Results are stored in the Flask session. Some sites block scraping. API free-tier quotas and model availability are controlled by Google.
