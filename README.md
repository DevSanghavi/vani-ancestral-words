# 🪣 VANI — Voices of the Ancestors

> "An Instagram for words. Instead of photos and reels, every post is a word our ancestors and village people used — recorded by the people who still say it."

**100% free and open source.** No paid services, no cloud accounts, no API keys. Runs entirely on your own machine or your own server.

## ✨ Features

| VANI | Meaning |
|---|---|
| 👤 Username-only identity | You are never known by your real name |
| 🖼️ Optional avatar | Stored locally, never uploaded anywhere |
| 📝 Word post | Native language + native script + English pronunciation + meaning in both languages |
| 👋 Never heard of it | Card turns lighter — the word is unraveling |
| ✊ I am still using it | Card goes darker — the cloth gets denser |
| ♡ Like | Mark a word you love |
| ➕ Follow | New words from people you follow appear first in your feed |
| 🕯️ Memories | "I heard my Ajji say this while…" |
| 🗀 Collections | Group words the way your family grouped them |
| 🌟 Word of the Day | Deterministic, moderator-pinnable |
| 📊 Impact counter | The numbers grant officers actually ask for |
| 💡 Lamp mode | Dark theme, meaningful and warm |
| 📴 Offline PWA | Works on slow rural connections |

## 🏃 Run it locally

### On Windows (easiest):
```bash
cd vani
start.bat
```
That's it — a single `.bat` file creates the virtualenv, installs deps, and starts the server. Open `http://127.0.0.1:8000`.

### Manual (any OS):
```bash
python -m venv venv
venv\Scripts activate        # Windows
source venv/bin/activate     # Mac / Linux
pip install -r requirements.txt
python console_script.py
```

Then open **http://127.0.0.1:8000** in your browser.

## 📦 Build the .exe

From the `vani/` folder, run:
```bash
build_exe.bat
```
This uses PyInstaller to produce a single-file **`dist\VANI.exe`** (~90–120 MB). Double-click it on any Windows PC with no Python installed — it just works.

## 🏗️ Project structure

```
vani/
├── .gitignore
├── build_exe.bat           # PyInstaller one-file build script
├── console_script.py       # Entry point for running from source
├── LICENSE                 # MIT — free forever
├── README.md
├── requirements.txt
├── start.bat               # Windows: create venv + install + run
│
├── app/
│   ├── config.py           # All env vars, scripts, languages, regions
│   ├── database.py         # SQLite schema + init
│   ├── main.py             # FastAPI app + router registration + static mount
│   ├── schemas.py          # Pydantic request models
│   ├── security.py         # PBKDF2 password hashing + session tokens
│   ├── serializers.py      # DB row → JSON dict conversions
│   ├── __init__.py
│   └── routers/
│       ├── admin.py        # Moderator stats, word export, pinning
│       ├── auth.py         # Register, login, avatar, me, public stats
│       ├── collections.py  # CRUD for word collections
│       ├── feed.py         # Follow-sorted feed, explore, trending, word-of-day
│       ├── social.py       # Follow/unfollow, like, memories, user profile
│       └── words.py        # Word CRUD + voting (vitality)
│
├── assets/
│   ├── icon-512.svg
│   └── logo.svg
│
├── docs/
│   └── MONETIZATION.md     # How this project earns money
│
├── seed/
│   └── words.json          # Seed data
│
└── static/
    ├── index.html          # SPA shell
    ├── manifest.webmanifest
    ├── sw.js               # Service worker for offline mode
    ├── assets/
    │   └── avatar-placeholder.svg
    ├── css/
    │   ├── fonts.css       # Google Fonts imports + custom properties
    │   └── style.css       # Khadi / handloom theme
    └── js/
        ├── api.js          # Fetch wrapper + shared state
        ├── ui.js           # Word cards, vitality bar, avatar, toast, bindCards
        ├── views.js        # All page renderer functions
        └── app.js          # Hash router + boot
```

## 💰 How VANI earns money

See [`docs/MONETIZATION.md`](docs/MONETIZATION.md) for the complete breakdown.

Key channels:
- **Institutional licenses** (₹1.5L – ₹8L per district)
- **Research API access** (₹25K – ₹1L per academic seat)
- **Word-of-the-day newsletter sponsorship** (₹8K–₹25K/month)
- **Community supporter tiers** (₹499/year, never a paywall)
- **Grants** — UNESCO, IGNCA, Ministry of Culture, AI4Bharat

## 📜 License

MIT — see [LICENSE](LICENSE).