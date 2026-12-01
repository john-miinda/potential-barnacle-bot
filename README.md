# potential-barnacle-bot
AI-powered desktop coding automation application built with Python, Google Gemini, and OpenAI.

## Development

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Choose a provider with `AI_PROVIDER` (`gemini` or `openai`) and set that provider's
API key as an environment variable or store it in the Windows credential store.
The default provider is Gemini. For OpenAI, for example:

```powershell
$env:AI_PROVIDER = "openai"
$env:OPENAI_API_KEY = "your-key"
```

You can optionally set `OPENAI_MODEL` to select an OpenAI model; the default is
`gpt-4.1-mini`. For Gemini, set `AI_PROVIDER` to `gemini` (or leave it unset)
and provide `GEMINI_API_KEY`.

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
