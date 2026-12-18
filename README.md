# White Label Trading Platform — Telegram Bot & Lead Generation Engine

Automated Telegram Bot and Web Management Dashboard built with **Python 3**, **Flask**, **SQLAlchemy (MySQL / SQLite fallback)**, and the official **Telegram Bot API**.

Designed specifically to showcase **White Label Trading Platforms (Platform 01 & Platform 02)**, capture leads silently on `/start`, deliver scheduled pricing reminders (after 2 minutes), provide persistent dynamic menu buttons, and enable full administrative management.

---

## 🌟 Key Features

1. **Immediate Onboarding (Message 1 on `/start`):**
   - Presents Platform 01 (Trading UI) and Platform 02 (Advanced Trading UI) live demos, user panel, admin panel, and demo login credentials (`ADM001` / `11223355`).
   - Highlights key platform benefits (Own Brand/Domain, Unlimited IDs, Zero per-ID charges).
   - Silent lead capture: captures Telegram ID, username, first & last name immediately without asking for phone numbers.

2. **Automated Follow-Up (Message 2 after 2 Minutes):**
   - Delivers Affordable Pricing Plans (Monthly ₹35,000 / One-Time ₹1,00,000 for 9 Months, hosted on client's server).
   - Connects leads directly to the support team handle (`@{support_username}`).

3. **Persistent Dynamic Menu & Inline Buttons:**
   - Always-visible menu buttons:
     - `[🚀 Platforms & Demos]` — Resends platform demo links and credentials.
     - `[💰 Pricing Plans]` — Resends pricing breakdown.
     - `[📞 Connect With Team]` — Direct link to support with pre-filled inquiry message.
   - **Dynamic Admin Editor:** Create, re-label, re-order, or change automated responses for buttons directly from the Web Dashboard.

4. **Web Administration Dashboard (`http://localhost:9001` or `:5000`):**
   - **Captured Leads CRM:** View leads, live search, add notes, and 1-click **Export to CSV / JSON**.
   - **Message Sequence & Timing Editor:** Edit welcome and follow-up copy, adjust delay minutes/seconds, add new follow-up steps.
   - **Dynamic Menu Editor:** Manage keyboard menu buttons live.
   - **Direct Message & Broadcast:** Send targeted direct messages or mass broadcast to all active leads.
   - **Multi-Bot Management:** Register multiple Telegram bots and switch the active bot live without restarting the server.
   - **Global Settings:** Modify support contact handle, bot display name, and admin credentials.

---

## 🚀 Quick Start

Run the full system in one command (Long Polling + Web Dashboard + Follow-Up Scheduler):

```bash
python run.py
```

### CLI Commands:
```bash
python run.py                         # Start Turnkey full server
python run.py poll                    # Start Telegram Polling bot only
python run.py web                     # Start Web Dashboard only
python run.py scheduler               # Start Follow-Up Scheduler loop only
python run.py process-due             # Process due follow-ups once
python run.py init-db                 # Initialize schema and seed default messages
python run.py show-leads              # Display all captured leads in terminal
python run.py create-superadmin <U> <P> # Create or reset a Superadmin user
python run.py list-bots               # List configured bots
python run.py activate-bot <ID>       # Switch active bot
```

---

## 🧪 Automated Tests

Run the test suite:

```bash
.\venv\Scripts\python.exe -m pytest -v
```
