# Camera AI

A browser camera application that sends the current phone or computer camera image
to an OpenAI vision model.

## Setup

```powershell
cd C:\Users\Public\vscode\AI\Camera
python -m pip install -r requirements.txt
```

Set your OpenAI API key:

```powershell
$env:OPENAI_API_KEY = "your-api-key"
```

Run locally:

```powershell
python app.py
```

Open <http://localhost:5000>, allow camera permission, and click **Analyze Camera**.

## Render deployment

Use these settings:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Environment variable: `OPENAI_API_KEY`
- Optional environment variable: `OPENAI_MODEL` (default: `gpt-4o-mini`)

The browser camera requires HTTPS. Render provides HTTPS automatically.
