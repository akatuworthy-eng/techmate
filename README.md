# TechMate

AI-powered tech services and IT-support app. Describe your tech issue and get instant troubleshooting steps or be matched to the right service tier.

## Service Categories

- **Software Setup & Installation** — OS installs, apps, drivers, migration
- **Performance Tuning** — slow machines, startup optimization, RAM/SSD upgrades
- **Network & Connectivity** — Wi-Fi, router setup, VPN, DNS
- **Security & Malware Removal** — virus scans, malware cleanup, security audits
- **Hardware Troubleshooting** — printer setup, peripheral diagnostics
- **Account Recovery** — password resets, lockout assistance, MFA setup

## Features

- Clean, dark-themed responsive web UI
- Real-time issue analysis via `POST /help`
- Deterministic keyword classifier (works out of the box, no API key needed)
- Optional OpenAI integration for richer, LLM-powered responses

## Quick Start

```bash
# Clone the repo
git clone https://github.com/akatuworthy-eng/techmate.git
cd techmate

# Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## Enable AI Mode

Set your OpenAI API key as an environment variable before starting the server:

```bash
export OPENAI_API_KEY="sk-..."
uvicorn main:app --reload
```

When `OPENAI_API_KEY` is set, `/help` routes your issue to GPT-4o-mini for a richer response. If the key is missing or the API call fails, TechMate falls back to its built-in keyword classifier automatically.

## Run Tests

```bash
pip install pytest httpx
python -m pytest tests/ -v
```

## License

MIT
