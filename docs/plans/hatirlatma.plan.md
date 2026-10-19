# Plan: Rehearsal reminders run on the live site

**Source PRD**: [GR-04](../REQUIREMENTS.md#gr-04--rehearsal-reminders-run-on-the-live-site)
**Complexity**: Small (one view, one setting, one workflow; no model, no migration, no new dependency)

**Sprint goal:** the live site sends rehearsal reminders every hour without a paid scheduler.

## Backlog
| # | Item | Done when |
|---|---|---|
| 1 | Setting `SA_ZAMANLAYICI_ANAHTARI` (empty by default) | Endpoint answers 404 while it is empty |
| 2 | `POST /zamanlayici/hatirlat/`: `Authorization: Bearer <token>` compared with `hmac.compare_digest`; GET → 405; no CSRF (no cookies involved); 10 calls per IP per hour; runs `call_command('prova_hatirlat')` and returns its summary as text | Tests: missing / wrong / non-ASCII token → 403 and nothing sent; GET → 405; 11th call → 429; right token sends once; a second call sends nothing new |
| 3 | `.github/workflows/hatirlat.yml`: hourly `schedule` + `workflow_dispatch`, no repository permissions, one run at a time, skips with a warning while the secret is missing | File reviewed; first manual run after merge |
| 4 | README / README.tr, `.env.example`, ARCHITECTURE, DEPLOYMENT, CHANGELOG | Docs say exactly what the maintainer sets |

## Design notes
- **Why an endpoint, not a GitHub job with database access:** the job would need `DATABASE_URL`, SMTP and VAPID secrets copied to
  GitHub. The endpoint needs one random token and keeps every other secret on Render.
- **Reuse:** the view calls the management command itself, so e-mail, push and the `Hatirlatma` de-duplication stay in one place.
- **URL:** `/gorevler/` is the task board, so the endpoint lives under `/zamanlayici/` ("scheduler").
- **Retries:** the free instance may be asleep; `curl` waits up to 120 s and retries on timeouts and 5xx. A retry after a slow
  success sends nothing new because of `Hatirlatma`.

## Maintainer steps after merge
1. Generate a token: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
2. Render → *sahne-arkasi* → Environment: add `SA_ZAMANLAYICI_ANAHTARI` with that value (the service redeploys).
3. GitHub → Settings → Secrets and variables → Actions → *New repository secret*: `SA_ZAMANLAYICI_ANAHTARI`, same value.
4. Actions → *Prova hatırlatmaları* → *Run workflow* once and check the log ends with "… prova tarandı: …".

## Verification (2026-10-20)
Items 1–4 are done: 11 new tests (unset setting → 404 for POST and GET; missing, empty, wrong, truncated and non-ASCII token → 403
with nothing sent; GET → 405; the 11th call in an hour → 429; the right token reminds two members once and a second call sends
nothing; the workflow keeps the schedule, the secret and the route in step), 708 in total, ruff clean. **Not checked:** a real
scheduled run on GitHub and the live endpoint — both need the maintainer's secret on Render and GitHub after merge.
