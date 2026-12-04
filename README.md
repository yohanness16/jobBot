# Telegram Job Aggregator & Department Classifier Bot

A complete Python Telegram bot that monitors multiple **public Telegram job channels** (without needing admin permissions or a userbot), extracts job requirements and experience levels, classifies each vacancy by **department**, deduplicates reposts across channels, and sends real-time filtered alerts to registered users.

---

## Features

- **No Admin / No Userbot Required:** Scrapes public channels via Telegram's official web preview (`https://t.me/s/<username>`).
- **Dynamic Channel List:** Add or disable channels anytime in `config/channels.json`—reloaded automatically on every cycle.
- **Requirement & Department Engine:**
  - Extracts **Job Title**, **Department**, **Experience Level & Years**, **Requirements / What's Needed**, **Skills**, **Location**, and **Deadline**.
  - **Free Rule-Based Mode (default):** Fast, offline, zero API cost, customizable in `config/departments.json`.
  - **Optional Gemini AI Mode:** Set `CLASSIFIER_MODE=hybrid` and add a `GEMINI_API_KEY` in `.env` for LLM-powered extraction with automatic fallback to rules.
- **Cross-Channel Deduplication:** Normalizes and hashes job text so the same vacancy reposted in 3 channels is only sent once.
- **Personalized Bot Registration:**
  - Register one or more preferred departments via inline buttons (`/departments`).
  - Filter by experience level (`/experience`).
  - Add personal reference keywords like `python, remote, django` (`/keywords`).
  - Search all indexed jobs anytime (`/search <term>`) or pull latest matches (`/latest`).

---

## Project Structure

```text
telegram_job_bot/
├── .env                     # Your environment settings (put your Bot Token here)
├── .env.example             # Safe template for version control
├── requirements.txt         # Python dependencies
├── config/
│   ├── channels.json        # List of public Telegram job channels to monitor
│   └── departments.json     # Departments and weighted classification keywords
├── src/
│   ├── config.py            # Loads .env, channels.json, and departments.json
│   ├── models.py            # Typed data models
│   ├── scraper.py           # Async t.me/s/ web scraper & HTML parser
│   ├── classifier.py        # Dual-mode (Rules + optional Gemini AI) classifier
│   ├── database.py          # Async SQLite storage, deduplication & matching
│   ├── formatter.py         # Safe HTML Telegram job card formatter
│   ├── bot.py               # aiogram v3 bot commands & interactive buttons
│   └── main.py              # Runs bot polling + background scrape loop
└── tests/
    └── test_engine.py       # Offline unit tests
```

---

## Quick Start (5 Minutes)

### 1. Create a Telegram Bot Token
1. Open Telegram and message **[@BotFather](https://t.me/BotFather)**.
2. Send `/newbot`, choose a name and username.
3. Copy the HTTP API token BotFather gives you.

### 2. Install Python Dependencies
Requires **Python 3.10+**.

```bash
cd telegram_job_bot
python -m venv .venv

# Activate virtual environment:
# On Linux / macOS:
source .venv/bin/activate
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 3. Configure `.env`
Open `.env` and replace `your_telegram_bot_token_here` with your real token from BotFather:

```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
CLASSIFIER_MODE=rules
SCRAPE_INTERVAL_SECONDS=180
```

> **Optional AI Upgrade:** To use Gemini for even smarter classification and requirement extraction on messy/multilingual posts, get an API key from Google AI Studio and set:
> ```env
> CLASSIFIER_MODE=hybrid
> GEMINI_API_KEY=your_gemini_api_key
> ```

### 4. Add Your Job Channels in `config/channels.json`
Open `config/channels.json` and replace the placeholder entries with the real **public** Telegram channel usernames you want to monitor (with or without `@`, or full `https://t.me/...` links):

```json
{
  "channels": [
    {
      "username": "hahujobs",
      "label": "HahuJobs",
      "enabled": true,
      "default_department": null
    },
    {
      "username": "@freelance_ethio",
      "label": "Freelance Ethio",
      "enabled": true,
      "default_department": null
    }
  ]
}
```
- `default_department`: Leave as `null` for general job channels so the classifier auto-detects the department. If a channel only posts IT jobs, you can set `"IT & Software"` as a fallback.

### 5. Run the Bot

```bash
python -m src.main
```

Open your bot in Telegram and send `/start` to register your preferred department(s)!

---

## Bot Commands

| Command | What It Does |
| :--- | :--- |
| `/start` | Welcome screen + quick department selection |
| `/departments` | Toggle one or more preferred departments |
| `/experience` | Set experience filter (`Any`, `Entry / Junior`, `Mid-Level`, `Senior`) |
| `/keywords python, remote` | Only alert when matching jobs mention your reference keywords (`clear` to reset) |
| `/latest` | Show the 5 most recent jobs matching your profile |
| `/search <query>` | Search all stored jobs by keyword, skill, or title |
| `/profile` | View your current settings |
| `/channels` | List all active monitored channels |
| `/pause` / `/resume` | Pause or resume automatic live notifications |

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## Hosting 24/7

Because the scraper loop runs continuously, deploy the folder to a lightweight always-on host such as:
- A small Linux VPS (Hetzner, DigitalOcean, Linode) using `systemd` or `tmux`
- PaaS platforms like **Railway** or **Render** (attach a persistent volume for `data/jobs.db`)
