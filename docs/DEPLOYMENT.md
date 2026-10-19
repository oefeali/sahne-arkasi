# Deployment / Yayına alma

The app is a standard WSGI service. Three supported paths: **Render** (one-click blueprint), **Docker**, or **any Python host**.

## 1. Render (free demo in minutes, no database service)

1. Push the repository to GitHub.
2. In Render: **New → Blueprint**, choose the repo. [`render.yaml`](../render.yaml) provisions **one free web service** — no database, no
   credit card — and generates `DJANGO_SECRET_KEY` for you. `RENDER_EXTERNAL_HOSTNAME` is picked up automatically.
3. After the first deploy open `/saglik/` — it should answer `{"durum": "ok"}`.
4. The blueprint already turns on the **public demo**: on every start the entrypoint creates a fresh SQLite file on the instance's temporary
   disk, migrates it and loads the fictional troupe (`demo_veri --zorla`). `DEMO_PAROLA` is generated randomly and nobody needs to know it:
   visitors use the one-click **guest login** (read-only, no password). Don't set a simple demo password — the demo accounts are real
   director accounts on a public site.
5. Set `SITE_URL`, `SITE_SORUMLU`, `SITE_ILETISIM_EPOSTA` (shown on the privacy/KVKK page and in e-mails) and `SITE_GITHUB_URL`.

> **Why SQLite and not Render's free PostgreSQL?** Render deletes free PostgreSQL instances after a period, so a demo that depends on one
> eventually breaks. A throw-away SQLite file has nothing to expire and the demo data is rebuilt on every start anyway.
>
> **What it means:** everything resets whenever the instance restarts (new deploy, or after ~15 minutes idle): accounts people sign up for and
> uploaded script files disappear (the sign-up page says so). That is fine for a demo.
>
> **Need data to persist?** Create a free external PostgreSQL (for example on Neon), set `DATABASE_URL` to its connection string (with
> `?sslmode=require`) and redeploy: the app detects it, stops treating data as temporary, and nothing else changes. For uploaded files use a
> paid plan with a **persistent disk** (`SA_MEDIA_YOLU` → disk mount) or an S3-compatible storage backend.

### Moving an existing Render deployment off the free PostgreSQL

Do this **before** Render deletes the database, otherwise the service can't start (its `DATABASE_URL` points at a dead database):

1. Render → your web service → **Environment** → delete `DATABASE_URL` → save (this redeploys).
2. Confirm the site opens (it now starts from the demo data).
3. Delete the old database in the Render dashboard (or let it expire).

## 2. Docker

```bash
docker compose up --build          # web (Gunicorn) + PostgreSQL, http://localhost:8000
docker compose run --rm web python manage.py demo_veri --zorla --parola <demo-password>   # optional
```

For a real server, build the image (`docker build -t sahne-arkasi .`) and run it behind a TLS-terminating proxy with:

```
DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS, DATABASE_URL, SITE_URL
```

Mount a persistent volume at `/data/media`. The container runs as a non-root user, applies migrations on start and exposes
`/saglik/` for health checks.

## 3. Any Python host

```bash
pip install -r requirements.txt
export DJANGO_SETTINGS_MODULE=sahne_arkasi.settings.prod DJANGO_SECRET_KEY=... DJANGO_ALLOWED_HOSTS=... DATABASE_URL=...
python manage.py migrate && python manage.py createcachetable && python manage.py collectstatic --noinput
gunicorn sahne_arkasi.wsgi:application --bind 0.0.0.0:8000 --workers 2
```

`createcachetable` creates the table that holds the brute-force counters shared by all workers (the production settings use a database
cache; idempotent). Run `python manage.py clearsessions` now and then (the Docker/Render entrypoint does it on every start).

Terminate TLS at your proxy and forward `X-Forwarded-Proto`. Keep `DJANGO_SSL_REDIRECT` on (default) unless the proxy already redirects.

### Client IP behind a proxy

Rate limits need the real client IP. Set `SA_PROXY_ARKASINDA=1` (the default in production) and `SA_VEKIL_SAYISI` to the number of
trusted proxies that **append** to `X-Forwarded-For` (default `1`). The client is the Nth address **from the right** — the left side can
be forged by anyone. Too small a number only makes users behind one proxy address share limits; too large a number lets attackers
choose their own "IP". If unsure, keep `1`: the per-account login ceiling (`SA_GIRIS_KULLANICI_MAKS`) holds either way.

## E-mail

Password resets and reminders use Django's e-mail backend. Set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` plus
`EMAIL_HOST/PORT/HOST_USER/HOST_PASSWORD/USE_TLS` and `DEFAULT_FROM_EMAIL` (any SMTP: Brevo, Mailgun, SES, your school's relay).

## Scheduled reminders

Run **hourly**:

```bash
python manage.py prova_hatirlat --saat 24
```

- **Render free plan (the live site):** Cron Jobs are paid, so the GitHub Actions workflow
  [`hatirlat.yml`](../.github/workflows/hatirlat.yml) calls `POST /zamanlayici/hatirlat/` every hour at :17 and the site runs the
  command. Set it up once:
  1. Generate a token: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
  2. Render → the web service → **Environment**: add `SA_ZAMANLAYICI_ANAHTARI` = that token (the service redeploys).
  3. GitHub → **Settings → Secrets and variables → Actions → New repository secret**: `SA_ZAMANLAYICI_ANAHTARI` = the same token.
  4. **Actions → Prova hatırlatmaları → Run workflow** once; the log should end with `… prova tarandı: …`.

  Without the secret the workflow only prints a warning; without the Render variable the endpoint answers 404 and the run fails.
  To rotate the token, change both values. GitHub pauses scheduled workflows after 60 days without repository activity —
  re-enable it from the Actions tab. A fork deploying elsewhere changes `SITE` in the workflow.
- Render paid plan: a **Cron Job** service with that command and the same environment as the web service.
- Docker/VPS: a `cron` entry calling `docker compose run --rm web python manage.py prova_hatirlat`.

The command is idempotent (see `Hatirlatma`), so overlapping runs are harmless. Use `--dry-run` to preview.

## Upgrading from the original single-troupe version

Run `python manage.py migrate`. Migration `0005` moves all existing data into one troupe ("Sahne Arkası Topluluğu"), converts each
old `Profil.rol` into a `Uyelik`, and de-duplicates character names. Take a database backup first.

## Backups & operations

- **Database:** `pg_dump` on a schedule (Render paid Postgres has automatic backups).
- **Files:** back up the media volume together with the database; version files are referenced by rows.
- **Logs:** written to stdout (`SA_LOG_SEVIYESI` controls the level).
- **Security:** rotate `DJANGO_SECRET_KEY` only with a planned session invalidation; keep dependencies current (Dependabot is configured).
