# TradeSage-AI — Claude Code Reference

Hosted, multi-user web front end for the options analytics engine in `NYSE_DATA`.
**This repo is the WEB APP. It is not the engine.**

## 🚨 ISOLATION — this project must never disturb the live system

A Telegram bot, a Streamlit dashboard and a nightly EOD capture are **running in production**
on the same machine, sharing one 4.7 GB SQLite database. Three ways this project could break
them, and the rule for each:

| Risk | Rule |
|---|---|
| **Packages** — the bot runs on the SYSTEM python (pandas 2.3.3, numpy 2.2.6, PTB 22.6). One `pip install` could bump those under the running bot. | **Always use `.venv\Scripts\python.exe`.** It was created with `--system-site-packages`, so it READS the engine's libraries but every install lands inside `.venv`. Never `pip install` with the system interpreter. |
| **Database** — a write, or even a long transaction, can lock the nightly capture out. | **Open the live DB READ-ONLY, always**: `sqlite3.connect("file:...?mode=ro", uri=True)`. Verified: a write attempt is refused by the driver. If this project ever needs its OWN tables (users, sessions), they go in a **separate** `tradeops_web.db` — never in `US_data_OpenBB.db`. |
| **Ports** — 8502 belongs to the live dashboard. | Bind **8000+**. Never 8501/8502. |

Also: **never write into `NYSE_DATA/`.** The filesystem allows it; that is not permission.
Import from it, read from it, do not modify it.

**Run `.venv\Scripts\python.exe verify_isolation.py` at the start of every session.** It
proves all of the above rather than assuming it, and takes a second.

One import caveat: `import telegram_bot_optimized` runs the engine's module-level setup,
which loads the encrypted key vault. That is read-only and safe, but it means the engine's
secrets are in the process — treat the web process as trusted, and never log `os.environ`.

## ⚡ Read this before writing any code

- **The engine already exists and is not to be rebuilt.**
  `C:\Users\srini\Options_chain_data\NYSE_DATA\telegram_bot_optimized.py` (~40k lines) holds
  every scanner, GEX/vanna calc, spread and wheel scan, the hi-prob ensemble, the signal
  template, the tax engine and the paper book. `dashboard.py` (~26k lines) is a Streamlit UI
  over the same engine. **Reuse it — never copy logic out of it.** A fork guarantees the two
  drift and the signal logic silently diverges.
- **One question decides this project's architecture. Ask it before planning anything:**
  > Do other users see **their own** positions, or are they **read-only viewers** of the
  > owner's book?
  - *Read-only viewers* → no data-model change. Auth + a reverse proxy is most of the work.
  - *Their own book* → `trades`, `paper_trades`, `watchlist`, `app_settings` all need a
    `user_id`, and every query in a 40k-line engine assumes a single owner. Roughly 20× the
    work. **Do not guess this.**
- **Never expose the book publicly.** It holds real positions, cost basis and tax data, and
  the same host carries `api_keys.enc` and the Telegram token.
- **Smallest vertical slice first**: login → one real page → logout, deployed over HTTPS.
  Not five pages locally. The slice flushes out auth, sessions, deploy and the engine import
  at once, which is where the surprises are.

## 📐 Measured facts — do NOT re-derive these

Established on real data in `NYSE_DATA` (2026-08). Anything not listed here is unverified.

| Fact | Value |
|---|---|
| DB | SQLite `US_data_OpenBB.db`, **4.70 GB**, 6.37M chain rows, **+2–3 GB/yr** |
| Engine memory | **392 MB** resident |
| Free tier target | Oracle Always Free — 2 OCPU / **12 GB ARM** / **200 GB**, no expiry |
| ARM | every dependency is pure-Python or ships an `aarch64` wheel; **OpenBB is pure Python** |
| Price data | `NYSE_PRICE_SOURCE=finnhub` matched real closes at **0.000% mean AND max** |
| yfinance | **unusable from a datacenter IP** — Yahoo flags within ~50 requests, the nightly lane makes ~730 |
| Chain capture | both paths work locally: OpenBB primary (SPY 3,105 rows / 6.7s) and CBOE CDN fallback |
| Secrets | vault key derives from `user\|hostname`; **`KEYVAULT_PASSPHRASE` overrides it** — that is the migration path |

**Still UNKNOWN:** whether a *datacenter* IP is blocked for the chain capture. Run
`NYSE_DATA/cloud_smoke.py` on the VM — gate C prints "DATACENTER IP — authoritative" only
when it detects a cloud host. **If that fails, the whole plan fails; test it first.**

## 🗄️ Database

**Keep SQLite until there is a concrete reason not to.** One writer (the nightly EOD lane)
and many readers is well inside its range — enable **WAL**. Multi-user *reading* creates no
write contention.

Postgres earns its place only if users get their **own books**, because then the web app
writes while the EOD lane writes. Keep queries plain SQL so that migration stays cheap;
don't pre-migrate.

## 🔐 Security (non-negotiable)

- Auth via a vetted library (`fastapi-users`, Authlib). **Never hand-roll password hashing.**
- Cookies `HttpOnly`, `Secure`, `SameSite=Lax`.
- **CSRF tokens on every non-GET** — HTMX does not give this for free.
- Jinja2 autoescape on; never `|safe` on user input.
- Parameterised SQL only.
- HTTPS via Caddy (automatic Let's Encrypt).

> Streamlit has **no auth model at all** — a proxy password in front of an app that cannot
> tell users apart. That, not looks or speed, is the reason this project exists.

## 🧭 Working method

- Think first: restate the task, ≤2 approaches, smallest change that works, verify, then stop.
- **Verify numbers, not that they render.** In the parent project the trend columns rendered
  perfectly and were wrong for every US ticker.
- **A silent `except` around a fallback hides a dead fallback.** A CBOE throttle-buster
  returned `None` for every ticker for weeks behind a bare handler.
- **Testing a fallback says nothing about the primary.** Test the path the product uses.
- Keep a tracker. Copy `NYSE_DATA/tools/tracker_io.py`; log the question *before* answering it.

## ▶️ Run

Nothing to run yet — the first task is a plan, not code. See `docs/START_HERE.md`.
