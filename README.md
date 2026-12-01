# potential-barnacle-bot
AI-powered desktop coding automation application built with Python and Google Gemini.

## Development

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set the Gemini API key as an environment variable or store it in the Windows credential store:

```powershell
$env:GEMINI_API_KEY = "your-key"
```

Run tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

Run the desktop application:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Packaging

Build the Windows application:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller PotentialBarnacleBot.spec
```

The build output is placed in `dist/PotentialBarnacleBot/`.
