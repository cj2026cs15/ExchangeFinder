## Run

**Environment:** Install 64-bit Python 3.11 or 3.12 from https://www.python.org/downloads/. The project supports Windows, macOS and Linux.

**Install (Windows PowerShell):**
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Install (macOS/Linux):**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Keys:**
Copy `.env.example` to `.env`; add your Gemini and YouTube API keys and a random Flask secret. Keep `.env` private. `python-dotenv` loads it automatically.

**Execute (all systems, with the environment activated):**
```bash
python app.py
```
Open http://127.0.0.1:5000. Stop with Ctrl+C.
