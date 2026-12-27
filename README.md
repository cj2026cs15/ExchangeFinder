## Part 6: Run

This document tells you how to successfully run the code, from start to finish.

**Environment:** 

    Install 64-bit Python 3.11 or 3.12 from the python official page.

1. For Windows users, 
go to https://www.python.org/downloads/windows/.
You should install it with the "Windows installer (64-bit)".
The version recommended is 3.11 or 3.12.

2. For MacOS users, 
go to https://www.python.org/downloads/macos/.
You should install it with the "macOS installer".
The version recommended is 3.11 or 3.12.

3. For Linux users,

    Linux usually comes with Python 3 pre-installed, so you only need to make sure you have the latest version and the tools needed to install packages.
    3.1 Open your Terminal.
    3.2 Update or install python
        Ubuntu, Debian, or Linux Mint:
            run the command:
            sudo apt update && sudo apt install -y python3 python3-pip python3-venv
        Fedora:
            run the command:
            sudo dnf install -y python3 python3-pip
        Arch Linux:
            run the command:
            sudo pacman -S python python-pip
    3.3 check the version
        run the command:
        python3 --version
        you should see a version number (like Python 3.12.x)
    The project supports Windows, macOS and Linux.
    If you've already installed it, great!

**Install Environemnts**

    Install the python packages needed to run the project. You can do this from
    your terminal.

1. Open your Terminal
    Windows:
        1. Go to your system search box (the search icon at your taskbar)
        2. Search for "Windows PowerShell" and open the first search result.
    MacOS:
        A couple of ways:
            Spotlight Search (Recommended): Press "Command (⌘)" + "Space", type "Terminal", and press "Return".
            Finder: Open Finder, go to Applications > Utilities, and double-click Terminal.
            Launchpad: Click the Launchpad icon in your Dock, type Terminal in the search bar at the top, and click the icon.
    Linux:
        "Ctrl + Alt + T" works for most systems.
2. Create a virtual environment
    Windows:
        Run the command:

            py -3.12 -m venv .venv
            .venv\Scripts\Activate.ps1
    
    MacOS/Linux:
        Run the command:
        
            python3.12 -m venv .venv
            source .venv/bin/activate

    *note
    a possible error you may run into is "No suitable Python runtime found"
    after entering the first command. this is probably because your python
    version isn't 3.12. instead, replace "3.12" with your own python's 
    version (which you can check by entering the command "python --version" or 
    "python3 --version")

3. Install packages

    Windows:
        Run the command:

        python -m pip install --upgrade pip
        pip install -r requirements.txt
    
    MacOS/Linux:
        Run the command:

        python -m pip install --upgrade pip
        pip install -r requirements.txt

**How to acquire keys: Part 1**

    Next, acquire the API keys (basically, you need passwords to use the API services because it is in such high demand) and copy them onto the .env file.

    Let's make the .env file first.

        There is already an example of the .env file in your downloaded folder. It should be titled '.env.example'. 

1. Make a copy of that file in the same folder depth as the .env.example file.
    1.1 
        In your File Explorer, open this project folder. You should see all the files, such as "app.py", "README.md", and ".env.example".
    1.2 
        Right click the ".env.example" file and select "Make a copy" (or select "copy" and then paste it into the folder by typing "Ctrl" + "v")
2. Rename the file as ".env".
    This file will be where you configure your API keys. It is the "environment" you will run the project in, that is unique to you.

**How to acquire keys: Part 2** 
    Next, let's acquire those keys!
        
        The project uses four APIs (Gemini AI, Youtube Data API, and Open-Meteo Geocoding and Historical Weather APIs ) and Flask to build the website. 
        Only Gemini and Youtube require API keys, and you can generate a Flask Secret Key by yourself, so we only need 2 API keys in total.

        Important Reminder:
            when acquiring API keys:
            don't click on anything related to "free trials" --> might eventually cost money
            we only use "free tiers" of APIs --> don't cost a dime

1. Gemini key
    Create a Gemini key in [Google AI Studio](https://aistudio.google.com/apikey) (Free Tier is available subject to Google's quotas).
    1.1 
        Go to Google Gemini's API website https://aistudio.google.com/apikey 
    1.2 
        Skip through the welcome if it shows you a welcoming page.
    1.3 
        It shows you a "Before you start building" page. Select the mandatory "I acknowledge that I am at least 18 years old..." option and proceed.
    1.4 
        You should see a page titled "API Keys", and a table displaying what API keys you have created. There should be a default one it has already created for you. 
    1.5 
        You can either use the default one or create a new one. To create a new one, click on the "Create API Key" button on the top right corner. After you've created one, you should come back to this page.
    1.6 
        Copy the API key by clicking the "copy" symbol in the table entry of your Key. (If you hover above the buttons they will tell you what they are)
    1.7 
        Open the ".env" file using a code editor, such as VSCode. You should see 5 lines of code, like:
        
        # Copy this file to .env and replace placeholders with your own keys.
        GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
        YOUTUBE_API_KEY=YOUR_YOUTUBE_API_KEY_HERE
        GEMINI_MODEL=gemini-3.5-flash-lite
        FLASK_SECRET_KEY=YOUR_RANDOM_SECRET_HERE

    8. replace YOUR_GEMINI_API_KEY_HERE with your API key.
2. Youtube Data API key
    Create a YouTube Data API key in [Google Cloud Console](https://console.cloud.google.com/), enable YouTube Data API v3.
    1.1
        Go to https://console.cloud.google.com/.
    1.2
        If it shows you a welcoming page, agree to its terms and services.
    1.3 
        You should see a page titled "Google Cloud" on the top left corner, and a search box in the top middle.
    1.4
        Search for "YouTube Data API v3" in the search box and select the first result. You should see a page titled "YouTube Data API v3" and a dark blue button below it called "Enable".
    1.5
        Click on the "Enable" button and it should bring you to the "APIs & Services" page for "YouTube Data API v3". There should be a button on the top right called "Create Credentials".
    1.6
        Click on "Create credentials". It should go on to the "create credential" page. Select "Public data" for what kind of data you will be accessing, then proceed.
    1.7 
        It should show you your API key. Copy and paste this onto the ".env" file the same way shown in the Gemini API key tutorial.
3. Flask Secret Key
    
    Updated: nothing needed to do in this section!

    Explanation: The Flask SECRET_KEY locks and protects user data, like keeping someone logged in securely. It only needs to be high-entropy and unpredictable to sign session cookies securely.Because nobody ever has to type or memorize this key, it’s much safer to let the computer generate a completely random, unguessable string of numbers and letters rather than asking you to make one up. So, I added a part in the app.py file so the secret key is generated on its own, and you have nothing to do in this section!

If you've followed instructions 1-3, you should have replaced `YOUR_GEMINI_API_KEY_HERE`, `YOUR_YOUTUBE_API_KEY_HERE`, and `YOUR_RANDOM_SECRET_HERE` with your own values.

**Execution:**

Run the command:
    
    python app.py

You should see messages like this in your terminal:

    * Serving Flask app 'app'
    * Debug mode: on

    12:47:04 | WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
    * Running on http://127.0.0.1:5000

    12:47:04 | Press CTRL+C to quit

    12:47:04 |  * Restarting with stat

    12:47:05 |  * Debugger is active!

This means the project ran successfully!

Finally, open http://127.0.0.1:5000 to go to the webpage.

**Use:**

Enter an official exchange-program webpage URL and click **Add and analyze**.

  Example: 
  1. https://www.chalmers.se/en/education/study-at-chalmers/exchange-studies/ 
  2. https://www.global.tum.de/en/global/exchange-programs-at-tum/ 

ExchangeFinder then detects the university's official name automatically (the
optional fields let you override the name, or supply a city if auto-detection
fails). 
With one university you see its details; add a second one and a
comparison table appears. The climate section summarizes the local weather
(humidity, temperature, sunlight, rainfall) with clothing advice, and the raw
monthly table is behind the *Show monthly raw data* toggle. 
Closing the page or clicking **Clear comparison** starts fresh on the next visit.

Once you've finished, stop the project with "Ctrl" + "C" at the Terminal.
