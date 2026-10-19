<div align="center">

<img src="docs/img/logo.svg" alt="Sahne Arkası logo" width="88">

# SAHNE ARKASI

**A rehearsal & production manager built for theatre troupes and student drama clubs.**
Plan rehearsals, collect RSVPs, share versioned scripts, drill your own lines, and keep the crew on task — all in one stage.

[![CI](https://github.com/oefeali/sahne-arkasi/actions/workflows/ci.yml/badge.svg)](https://github.com/oefeali/sahne-arkasi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-c9a24b.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.12%2B-3776ab.svg)
![Django](https://img.shields.io/badge/django-5.2%20LTS-0c4b33.svg)

🇹🇷 [Türkçe README](README.tr.md)

### 🎭 [**Live demo → sahne-arkasi.onrender.com**](https://sahne-arkasi.onrender.com)

Press **“Ziyaretçi olarak gez”** (browse as guest) — no sign-up, no password, read-only.
📱 **Android app:** a signed `.apk` (no store needed) — see [android/README.md](android/README.md).

📱 **Install it as an app:** Android/desktop Chrome or Edge — *“Uygulamayı yükle”* at the bottom of the page (or the browser menu →
*Install app*); iPhone — Safari *Share → Add to Home Screen*.
<sub>Free hosting: after a quiet period the first load can take about a minute while the server wakes up, and the demo data is rebuilt on
every start (accounts created there are wiped when it restarts).
Typing the address on a phone? Use a plain `i`: `sahne-arkasi`, not `sahne-arkası` — a wrong address shows a bare “Not Found”.</sub>

<img src="docs/img/02-panel-yonetmen.png" alt="Director dashboard" width="860">

</div>

---

## The problem

Amateur theatre groups run on WhatsApp, Drive and spreadsheets. Rehearsal times get lost in chat, nobody knows who is
actually coming, three versions of the script circulate, and the sound & costume crew has no place to track its work.
Generic tools (Slack, Trello, Notion) don't speak *theatre*.

**Sahne Arkası** ("backstage") models a troupe the way a director thinks about it: a **cast**, **rehearsals**, a **script that
changes**, **characters**, and a **crew**.

## Features

| | |
|---|---|
| 🏛️ **Multi-troupe by design** | Every troupe is an isolated tenant with its own data. A person can be a director in one troupe and an actor in another; roles (director / actor / crew) are **per troupe**. Members join with an invite code. |
| 📅 **Rehearsal calendar + RSVP** | Date, time *range*, venue and cast. Actors answer *yes / maybe / no* (with a note); directors see a live summary. **Conflict detection** (same venue or same actors at overlapping times) and **weekly repeat** for series. **Scene-based call:** pick "Act 1 — Scene 2" and the actors of everyone who speaks in it are ticked (uncast characters are named); the scene is saved with the rehearsal so actors know what to prepare. Month grid with a mobile agenda view. |
| 📜 **Versioned scripts** | Text **and file** are snapshotted on every save. Compare any two versions with a fast, **word-level diff** (unchanged stretches collapsed), download old files, and **restore** a previous version (recorded as a new one — history is never lost). |
| 🎭 **"My lines"** | The script text is parsed into speeches. Actors see **only their own lines**, each with the **cue** (previous speaker's last line) — a built-in line-learning mode. |
| 🌳 **Character tree** | Script → cluster → character, with actor assignment and shared or **private** notes. Live search, "only mine" filter, collapsible branches. |
| 🛠️ **Crew board** | Kanban-style task board (costume, set, lights, sound, props…) with owners, due dates and overdue highlighting. |
| 🔔 **Reminders** | In-app alerts, browser notifications, **per-recipient e-mail reminders that never duplicate**, and a private **iCal subscription** URL for Google/Apple/Outlook calendars. |
| 💬 **Troupe chat** | One chat room per troupe: new messages appear within seconds without reloading, an **unread badge** in the menu (and on the installed app's icon), the author or a director can delete a message, sending is rate-limited, and guests can read but not post. Members who switch notifications on get a **push notification** on their phone for new messages, even when the app is closed. |
| 📱 **Installable app** | A **PWA**: install it on the phone's home screen, it opens full-screen with its own icon, keeps static files cached for speed and shows an offline page — no app store. On a phone, a **bottom tab bar** (Panel, Takvim, Provalar, Sohbet, Daha fazla) reaches every main section in one tap, long-pressing the icon offers shortcuts, and the install dialog shows phone and wide-screen screenshots. Private pages are never stored on the device. |
| 👀 **Guest mode** | Public demo sites can offer a one-click **read-only guest login** (no password to share). The guest can browse every screen, while all writes, account pages and the invite code are blocked **server-side**. |
| 🔐 **Accounts** | Registration, login with **brute-force lockout**, password reset by e-mail, profile, and self-service **account deletion** (KVKK/GDPR-style). |

## Screens

| | | |
|---|---|---|
| ![Rehearsal RSVP](docs/img/04-prova-yoklama.png) | ![Version diff](docs/img/05-senaryo-diff.png) | ![My lines](docs/img/06-repliklerim.png) |
| **RSVP & roster** | **Word-level version diff** | **"My lines" with cues** |
| ![Calendar](docs/img/03-takvim.png) | ![Crew board](docs/img/07-gorev-panosu.png) | ![Members](docs/img/08-topluluk-uyeler.png) |
| **Month calendar** | **Crew task board** | **Members, roles & invite code** |
| ![Landing](docs/img/01-ana-sayfa.png) | ![Character tree](docs/img/11-karakter-agaci.png) | <img src="docs/img/12-mobil-panel.png" width="200" alt="Mobile dashboard"> |
| **Landing page** | **Character tree** | **Mobile** |

## Tech stack

- **Backend:** Python 3.12+, Django 5.2 LTS, server-rendered templates (no SPA, no build step)
- **Database:** SQLite for local use, PostgreSQL via `DATABASE_URL` in production
- **Frontend:** Bootstrap 5 + a custom "theatre playbill" design system, vanilla JavaScript — all assets **self-hosted** (no CDN calls)
- **Ops:** Gunicorn, WhiteNoise, Docker + Compose, Render blueprint, GitHub Actions CI
- **Quality:** pytest (377 tests, ~98 % coverage), ruff, migration-consistency and `check --deploy` gates in CI

## Quick start

**Windows** — double-click `baslat.bat`. It creates a virtual environment, installs dependencies, migrates the database,
loads demo data on first run and opens the browser.

**macOS / Linux**

```bash
sh baslat.sh
```

**Manual**

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py demo_veri --parola sahne-demo-2026 --yonetici   # optional demo data (dev only)
python manage.py runserver
```

**Docker (PostgreSQL, production-like)**

```bash
docker compose up --build        # http://localhost:8000
```

> **Troubleshooting:** an error such as `no such column: …` or `no such table: …` means the database schema is behind the code
> (for example after pulling new changes, or when the server was started without `baslat.bat`). Run `python manage.py migrate`.
> Existing data from the original single-troupe version is migrated automatically into one troupe; back up `db.sqlite3` first if it matters.

### Demo accounts (local development only)

After `demo_veri`, all accounts share the password you passed (`sahne-demo-2026` in the scripts above).

| Role | Username |
|------|----------|
| Director (also Django superuser with `--yonetici`) | `deniz` |
| Director | `selim` |
| Crew | `tuna`, `ilayda` |
| Actor | `aylin`, `bora`, `cansu`, `doruk`, `ece`, `firat`, `gamze`, `hakan`, `isil`, `kerem` |

> `demo_veri` **refuses to run when `DEBUG` is off** unless `--zorla` is given, so a public deployment can never ship a
> default-password superuser by accident. The bundled plays are original, fictional texts written for this project.

## Configuration

Everything is configured through environment variables (a `.env` file is read locally). See [`.env.example`](.env.example).

| Variable | Purpose |
|----------|---------|
| `DJANGO_SETTINGS_MODULE` | `sahne_arkasi.settings.dev` (default for `manage.py`) · `.prod` (default for WSGI/ASGI) · `.test` |
| `DJANGO_SECRET_KEY` | **Required in production** — the app refuses to start without it |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Hosts/origins (`RENDER_EXTERNAL_HOSTNAME` is picked up automatically) |
| `DATABASE_URL` | PostgreSQL etc. Falls back to local SQLite |
| `SA_MEDIA_YOLU`, `SA_MAKS_DOSYA_MB` | Where uploaded script files live; max size |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | SMTP for password resets and reminders (console backend by default) |
| `SA_ZIYARETCI_MODU` | Enables the passwordless read-only guest login (defaults to on when `SA_DEMO_YUKLE=1`) |
| `SA_ZAMANLAYICI_ANAHTARI` | Secret for `POST /zamanlayici/hatirlat/`, which the hourly GitHub Actions workflow calls to send rehearsal reminders; the endpoint is off (404) while it is empty. Set the same value as the GitHub secret `SA_ZAMANLAYICI_ANAHTARI` |
| `SA_ANDROID_PAKET`, `SA_ANDROID_SHA256` | Android app (TWA) package name and signing-certificate fingerprints served at `/.well-known/assetlinks.json` (empty list when unset) |
| `SITE_*` | Site name/URL and the controller details shown on the privacy (KVKK) page |

## Architecture at a glance

```mermaid
erDiagram
    USER ||--o{ UYELIK : "member of"
    TOPLULUK ||--o{ UYELIK : has
    TOPLULUK ||--o{ SENARYO : owns
    TOPLULUK ||--o{ PROVA : owns
    TOPLULUK ||--o{ DUYURU : owns
    TOPLULUK ||--o{ GOREV : owns
    TOPLULUK ||--o{ MESAJ : "chat"
    SENARYO ||--o{ SENARYO_SURUM : "snapshots"
    SENARYO ||--o{ KARAKTER : has
    KARAKTER ||--o{ KARAKTER_NOTU : "notes"
    PROVA }o--o{ USER : "cast"
    PROVA ||--o{ YOKLAMA : "RSVPs"
```

Every request passes through `AktifToplulukMiddleware`, which resolves the **active troupe and the user's role in it**.
All views derive their querysets from that troupe, so cross-tenant access (IDOR) is impossible by construction — and covered by
parametrised tests. Details, decisions and a Turkish→English domain glossary are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Security highlights

- Roles are assigned by directors inside a troupe — **never self-selected at sign-up**.
- Tenant isolation on every object, upload, download, iCal feed and form choice; guarded by regression tests.
- Uploads are validated (extension, size, **magic-bytes**), stored under unguessable names and served **only through
  authenticated views** as attachments — there is no public `/media/` route.
- Login lockout that **can't be bypassed with a spoofed `X-Forwarded-For`** (plus a per-account ceiling), the same lockout on the admin
  login, shared counters across workers, sign-up and guest-login rate limits; POST-only logout; CSRF everywhere; safe `next` redirects.
- Strict **Content-Security-Policy** (no inline script), `no-store` for signed-in pages, input length caps and a **bounded-cost script diff**.
- Security-audited with attacker-style tests (XSS sweep over every input, CSRF sweep, upload attacks, open redirects, DoS) —
  findings, evidence and fixes in [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md).
- Production settings fail closed (no `SECRET_KEY` → no boot), HTTPS/HSTS/secure cookies on, `check --deploy` is a CI gate.
- Reminder e-mails are sent **one recipient at a time** (no address leakage) and tracked to prevent duplicates.

Please report vulnerabilities privately — see [SECURITY.md](SECURITY.md).

## Development

```bash
make setup     # venv + dev dependencies         (Windows: pip install -r requirements-dev.txt)
make test      # pytest with coverage
make lint      # ruff
make check     # django check + migration consistency
```

Regenerate the README screenshots (uses your installed Edge/Chrome, downloads no browser):

```bash
pip install -r requirements-docs.txt && python scripts/ekran_goruntuleri.py
```

Rehearsal reminders run hourly. On the live site the [`hatirlat.yml`](.github/workflows/hatirlat.yml) workflow calls the site, because
Render's free plan has no cron; set the same random value as the Render variable and the GitHub Actions secret
`SA_ZAMANLAYICI_ANAHTARI` (steps in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#scheduled-reminders)). Anywhere else, cron the command:

```bash
python manage.py prova_hatirlat --saat 24        # add --dry-run to preview
```

## Project layout

```
sahne_arkasi/settings/   base · dev · prod · test (12-factor, env-driven)
sahne/
  models.py              Topluluk, Uyelik, Senaryo(+Surum), Prova, Yoklama, Karakter(+Notu), Duyuru, Gorev
  middleware.py          active troupe / role resolution
  views/                 hesap · topluluk · panel · prova · senaryo · karakter · duyuru · gorev · sohbet · sayfalar (+ PWA)
  diff.py replikler.py   word-level diff engine · script speech parser
  ical.py cakisma.py     RFC 5545 feed · rehearsal conflict detection
  management/commands/   demo_veri · prova_hatirlat
tests/                   377 tests: authorization matrix, isolation, migrations, features
docs/                    architecture, deployment, roadmap, screenshots
```

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [Deployment](docs/DEPLOYMENT.md) · [Security audit](docs/SECURITY_AUDIT.md) · [Requirements](docs/REQUIREMENTS.md) · [Roadmap](docs/ROADMAP.md) ·
[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## License

[MIT](LICENSE) © 2026 Efe Ali Ocaklı
