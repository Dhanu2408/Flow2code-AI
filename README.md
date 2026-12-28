# Flow2Code AI

## Run on Windows (PowerShell, in this folder; needs Python 3.10+ from python.org)
    py -m venv venv
    .\venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env
Put your key from Google AI Studio in `.env`, then:

    .\venv\Scripts\python.exe app.py
Open http://127.0.0.1:5000. Press Ctrl+C to stop. Tests: `.\venv\Scripts\python.exe -m pytest`

## Render
Push to GitHub, create a PostgreSQL database and a Web Service.
Build: `pip install -r requirements.txt`. Start: `gunicorn app:app`.
Set SECRET_KEY, DATABASE_URL and GEMINI_API_KEY.

## Not built yet
Password change from profile, step execution, running code, test case generator,
logic validator, flowchart/code sync, saved history, rate limits.
