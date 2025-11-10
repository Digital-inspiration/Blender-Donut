# Ollama Local AI Agent (Concierge)

A small Python-based AI concierge agent that uses a local Ollama model, the Serper web search API, and web scraping to gather information, synthesize results, and optionally draft/send emails with findings.

This repository contains a simple terminal interface (`concierge.py`) that demonstrates: web search via Serper, browsing webpages with BeautifulSoup, calling a locally-hosted Ollama model for reasoning and summarization, and sending email summaries via SMTP.

## Features

- Search the web using the Serper API
- Browse target webpages and extract text using BeautifulSoup
- Use a local Ollama model to generate search queries, pick URLs, summarize content, and draft email bodies
- Optionally send the drafted summary via SMTP

## Prerequisites

- macOS / Linux / Windows with Python 3.8+
- Ollama running locally and reachable at the API endpoint (default: `http://localhost:11434`)
- A Serper API key (https://serper.dev/) for web search
- Optional: SMTP credentials if you want the agent to send emails

## Quick start (macOS / zsh)

1. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create a `.env` file at the repository root (you can copy `.env.example`) and populate the keys:

```bash
cp .env.example .env
# Then edit .env and add your SERPER_API_KEY and any SMTP vars you need
```

3. Ensure Ollama is running locally and the model referenced in `concierge.py` is available. By default `concierge.py` expects:

- Ollama API URL: `http://localhost:11434/api/generate`
- Model name: `llama3.2:1b` (you can change `OLLAMA_MODEL_NAME` in the script)

4. Run the concierge agent

```bash
python3 concierge.py
```

Type your goal at the prompt. Type `quit` or `exit` to stop.

## Files

- `concierge.py` — Main terminal-based concierge agent. Uses Serper, Ollama, and BeautifulSoup.
- `ollama_llama32_1b_test.py` — (example/test file) likely contains quick experiments for calling the Ollama model (inspect the file to see specifics).
- `test.py` — Misc tests or examples (inspect file for details).

## Environment variables (.env)

The project uses `python-dotenv` to load environment variables. The key variables used in `concierge.py` are:

- `SERPER_API_KEY` — required for web search (Serper)
- `SMTP_SERVER` — SMTP server hostname (optional)
- `SMTP_PORT` — SMTP SSL port (optional)
- `SMTP_USERNAME` — SMTP username (optional)
- `SMTP_PASSWORD` — SMTP password (optional)
- `OLLAMA_API_URL` — (optional) If your Ollama host differs from the default
- `OLLAMA_MODEL_NAME` — (optional) Model name used by the script

See `.env.example` in the repo for a template.

## Troubleshooting

- "SERPER_API_KEY is not set" — add a valid `SERPER_API_KEY` in `.env`.
- "Is Ollama running locally?" or connection timeouts — make sure Ollama is running and reachable at `OLLAMA_API_URL` or update the constant in `concierge.py`.
- Email not sent / configuration incomplete — ensure all SMTP variables are set in `.env`.

## Notes and suggestions

- The code includes debug print statements. For production use remove or replace with a proper logger.
- The agent trusts the model for prompts and decisions; double-check any actionable output before sending emails.
- Consider adding basic unit tests for functions like `browse_website`, `search_web`, and `call_ollama_model`.

## Contributing

Contributions are welcome. Open an issue or a pull request explaining the change.

## Contact

If you need help running this locally or want to extend the project, open an issue or contact @digital-inspiration.
