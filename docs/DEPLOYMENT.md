# Deployment / Yayına alma

The app is a standard WSGI service. Three supported paths: **Render** (one-click blueprint), **Docker**, or **any Python host**.

## 1. Render (free demo in minutes)

1. Push the repository to GitHub.
2. In Render: **New → Blueprint**, choose the repo. [`render.yaml`](../render.yaml) provisions a web service + a free PostgreSQL database and
   generates `DJANGO_SECRET_KEY` for you. `RENDER_EXTERNAL_HOSTNAME` is picked up automatically, so no host configuration is needed.
3. After the first deploy open `/saglik/` — it should answer `{"durum": "ok"}`.
4. Optional **public demo data**: add the env vars `SA_DEMO_YUKLE=1` and `DEMO_PAROLA=<a demo password>` and redeploy. The entrypoint runs
   `demo_veri --zorla`, creating the fictional troupe (idempotent). Publish the password wherever you advertise the demo, and never reuse it.
   With demo data on, a one-click **guest login** is enabled automatically (read-only, no password; override with `SA_ZIYARETCI_MODU=0`).
5. Set `SITE_URL`, `SITE_SORUMLU`, `SITE_ILETISIM_EPOSTA` (shown on the privacy/KVKK page and in e-mails) and `SITE_GITHUB_URL`.

> **Free-tier caveats:** the filesystem is ephemeral (uploaded script files disappear on redeploy) and the free PostgreSQL instance expires.
> That is fine for a demo; for real use pick a paid plan with a **persistent disk** (`SA_MEDIA_YOLU` → disk mount) or add an S3-compatible
> storage backend.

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

- Render: create a **Cron Job** service with that command and the same environment as the web service.
- Docker/VPS: a `cron` entry calling `docker compose run --rm web python manage.py prova_hatirlat`.
- GitHub Actions: possible, but it needs database access — prefer a job that runs next to the app.

The command is idempotent (see `Hatirlatma`), so overlapping runs are harmless. Use `--dry-run` to preview.

## Upgrading from the original single-troupe version

Run `python manage.py migrate`. Migration `0005` moves all existing data into one troupe ("Sahne Arkası Topluluğu"), converts each
old `Profil.rol` into a `Uyelik`, and de-duplicates character names. Take a database backup first.

## Backups & operations

- **Database:** `pg_dump` on a schedule (Render paid Postgres has automatic backups).
- **Files:** back up the media volume together with the database; version files are referenced by rows.
- **Logs:** written to stdout (`SA_LOG_SEVIYESI` controls the level).
- **Security:** rotate `DJANGO_SECRET_KEY` only with a planned session invalidation; keep dependencies current (Dependabot is configured).
