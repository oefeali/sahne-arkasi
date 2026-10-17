# Security audit — 2026-10-03

**Özet (TR):** Uygulama baştan sona incelendi ve saldırgan gözüyle yazılmış testlerle denetlendi. İki yüksek önem dereceli sorun
(sahte `X-Forwarded-For` ile giriş kilidinin aşılması ve senaryo karşılaştırmasında hizmet reddi), dört orta önem dereceli sorun ve
birkaç küçük sorun bulundu; hepsi düzeltildi ve gerileme testleriyle korundu. Kalan riskler aşağıda dürüstçe listelenmiştir.

Scope: the whole repository (application code, templates, JavaScript, settings, Docker/Render/CI files, git history) and the public demo
deployment. This was a self-audit by the maintainers' tooling — useful, but not a substitute for an independent penetration test if the
site ever holds real personal data.

## Method

1. **Manual review** of every view, form, middleware, validator, template, the settings split and the deployment files.
2. **Automated checks:** `ruff` with the flake8-bandit rules (`S`), Django `check --deploy`, a query of the GitHub Advisory Database for
   every installed dependency (no known advisories; the query was verified against a known-vulnerable Django 4.2.0), and a secret scan
   over the **entire git history** (no keys, tokens or databases were ever committed).
3. **Attacker-style tests** (`tests/test_guvenlik.py`, ~110 tests) were written first and run against the *unfixed* code: **17 failed**,
   which are the confirmed findings below. They pass after the fixes and guard against regressions.
4. **Live checks** on the demo site, non-destructive, with throw-away user names (lockout behaviour only).

## Findings (all fixed)

| # | Severity | Finding | Evidence | Fix |
|---|----------|---------|----------|-----|
| 1 | **High** | Login and password-reset limits were keyed by the **left-most** `X-Forwarded-For` value, which the client writes. A different header per request meant every attempt came from a "new IP". | Live: 25 of 25 wrong-password attempts against one account were not blocked while rotating the header. | IP is read from the **right** (`SA_VEKIL_SAYISI` trusted proxies); login also limited **per account** regardless of IP (`SA_GIRIS_KULLANICI_MAKS`). |
| 2 | **High** | **DoS in the script diff.** `difflib` is quadratic; whitespace tokens and repeated lines made it far worse. Any visitor could register, become director of their own troupe, upload a hostile text and request the diff. | 83 KB single line: **22 s** CPU; 12,000 identical lines: **12 s**; both grow quadratically, so a few hundred KB means minutes. With 2 workers, two requests stall the site. | Work budget for word-level highlighting, cost-aware line matching (`autojunk` only when expensive), 20,000-line ceiling, 500,000-character cap on script text. Hostile inputs: **< 1 s**. Realistic diffs unchanged (verified: exact results on typical scripts). |
| 3 | Medium | Brute-force counters lived in **per-process memory**: with 2 workers every limit was doubled, and a restart (free tier sleeps often) reset them. | Live: the lockout engaged only at the 9th attempt (not the 5th) and flickered on and off between the two workers before settling. | Database cache table shared by all workers (`createcachetable`), generous `MAX_ENTRIES` so it can't be flushed by key flooding. |
| 4 | Medium | The Django **admin login** (`/yonetim/`) had **no** lockout. | Test: unlimited password guesses. | Same lockout form (`YonetimGirisFormu`). |
| 5 | Medium | No **Content-Security-Policy**; signed-in pages were cacheable (shared-computer "Back" button). | Header absent. | Strict CSP (`script-src 'self'`, no `unsafe-eval`, no inline script — verified in a real browser that eval and injected inline scripts are blocked and the UI still works), `Permissions-Policy`, CORP, `no-store` for signed-in HTML. |
| 6 | Medium | Unlimited **sign-ups** and **guest logins** (spam accounts; each guest login writes a session row) and unbounded text fields (storage abuse on a small free database). | Tests. | Per-IP hourly limits, length caps, `clearsessions` on start. |
| 7 | Low | The guest user name `ziyaretci` could be registered by anyone (if the guest account were ever missing, an attacker could squat it). | Test. | Reserved (case-insensitive). |
| 8 | Low | A newline in a rehearsal title made the reminder e-mail fail silently (header validation) — and is the classic header-injection vector. | Test. | Subject whitespace is normalised. |

## Tested and found safe (no change needed)

- **XSS:** an attack string was planted in *every* free-text field (names, troupe, scripts, notes, announcements, tasks, rehearsals, RSVP
  notes, file names, version notes) and 27 screens were rendered for two roles, plus search/query parameters and flash messages. Nothing
  rendered unescaped. The one `mark_safe` (script diff) only wraps text that was escaped first.
- **CSRF:** 31 state-changing endpoints reject requests without a token; login, sign-up and password-reset forms too. No state change over GET.
- **Open redirect:** 9 payloads (`//host`, `/\host`, `javascript:`, `data:`, …) × login, sign-up and troupe switch — all stay on-site.
- **Uploads:** 11 dangerous extensions, a fake `.pdf` carrying HTML, `../../` names, an oversize file, an encoded CR/LF file name: all rejected
  or neutralised; files get random names, are served as attachments with `nosniff`, only to members of the owning troupe; no public `/media/`.
- **Tenant isolation / roles:** unchanged and covered by the existing authorization matrix; the iCal feed only contains the owner's rehearsals.
- **Guest mode bypass:** `PUT/PATCH/DELETE/OPTIONS/TRACE`, method-override headers, path tricks (`//profil/`, `/profil/../`), admin and
  account pages, GET-with-side-effects: nothing changes data. The guest password cannot be reset (unusable password).
- **Sessions & accounts:** session id rotates on login, logout deletes it server-side, a password change invalidates other sessions,
  reset links are single-use and not transferable, no mass assignment (`is_staff`, `rol`, calendar token), invite codes have 31⁸ ≈ 8.5·10¹¹
  possibilities with 8 tries per 15 minutes, login errors don't reveal whether an account exists.
- **Secrets & supply chain:** no secrets in history; `DJANGO_SECRET_KEY` is required in production; CI runs with read-only token permissions;
  the container runs as a non-root user; no known vulnerable dependency.

## Residual risks and recommendations

- **No e-mail verification at sign-up.** Accounts can be created with any address (now rate-limited). Impact is low today because nothing is
  public, but add verification before adding public content or notifications to third parties.
- **E-mail is not delivered on the free demo** (console backend), so password reset and reminders only work after configuring SMTP.
- **Per-account lockout** means someone who knows a user name can lock that account for 15 minutes (20 failures). This is the usual
  trade-off versus unlimited guessing; tune `SA_GIRIS_KULLANICI_MAKS` / `SA_GIRIS_KILIT_SANIYE`.
- **The client address depends on your proxy chain.** `SA_VEKIL_SAYISI` defaults to 1: the right-most `X-Forwarded-For` address, which only
  the nearest proxy can write. On the Render demo this was measured to be exactly right (see the experiment below). Behind a different
  chain, check it with the experiment; too small a number only makes users share limits, too large a number would trust forgeable
  values. The per-account login ceiling (`SA_GIRIS_KULLANICI_MAKS`) protects logins whatever the chain looks like.
- **Dependencies are version ranges**, kept current by Dependabot and CI. For stricter supply-chain control use a hashed lock file and
  pin GitHub Actions by commit SHA.
- **Office documents** (`.docx`, `.odt`, …) are only ever downloaded, never rendered, but may carry macros; add antivirus scanning if the
  site will accept uploads from untrusted users.
- **Demo accounts must not have a guessable password.** `demo_veri` creates real director/actor accounts whose user names are in the README;
  with the guest login nobody needs their password, so use a long random `DEMO_PAROLA` (the Render blueprint generates one). A simple value
  such as `1234567890` would let anyone sign in as a director of the demo troupe and vandalise it.
- **`/yonetim/` is internet-reachable** (now throttled; no superuser exists on the demo). In production consider an IP allow-list at the proxy.
- `docker-compose.yml` ships a placeholder `DJANGO_SECRET_KEY` for **local** use only — never deploy it unchanged.

## Live lockout experiment

Safe to run against your own deployment (it only fails logins for made-up user names). Use a **fresh user name** for each run.

- **A — fixed header:** POST wrong passwords for a made-up user with the same `X-Forwarded-For` every time; note the attempt number at
  which the "too many attempts" message first appears. Expected: the 6th (`SA_GIRIS_MAKS_DENEME` + 1).
- **B — rotating header:** same, but a different `X-Forwarded-For` on every request; count how many attempts get through before the lock.
  Expected: at most `SA_GIRIS_MAKS_DENEME` per distinct trusted-proxy address, and never more than `SA_GIRIS_KULLANICI_MAKS` per account.

Results on the demo (Render): before the fix B was **unlimited** (25 of 25 passed). After the fix, once the deployment had settled,
A engaged at exactly the **6th** attempt for three different user names and B let only **5** through (then 25 were blocked).

Measurement tip: run the experiment only after the new version is fully live. Two early runs, made while Render was still rolling out
(old and new instances answering side by side with separate counters), looked erratic (lock at the 8th–14th attempt, 10–15 passes) and
were discarded — including a wrongly drawn conclusion that the proxy chain needed a different `SA_VEKIL_SAYISI`.

## Re-running the checks

```bash
python -m pytest tests/test_guvenlik.py     # attacker-style regression tests
python -m ruff check . --select S           # bandit rules
python manage.py check --deploy             # with the production settings and env vars
```
