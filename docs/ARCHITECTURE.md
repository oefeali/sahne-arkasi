# Architecture / Mimari

Sahne Arkası is a conventional, server-rendered Django application. The interesting parts are how it keeps tenants
apart, how it treats uploaded files, and a few small domain engines (diff, line parser, iCal, conflicts).

## Domain glossary (Turkish → English)

The code base uses the domain's own (Turkish) vocabulary. This table is the key.

| Code name | Meaning | Code name | Meaning |
|-----------|---------|-----------|---------|
| `Topluluk` | Troupe / company (the **tenant**) | `Yoklama` | RSVP / attendance answer |
| `Uyelik` | Membership (user ↔ troupe + role) | `Hatirlatma` | Sent-reminder record |
| `Yonetmen` / `Oyuncu` / `Teknik` | Director / Actor / Crew | `Karakter` | Character |
| `Senaryo` | Script | `KarakterNotu` | Character note (shared or private) |
| `SenaryoSurum` | Script version (snapshot) | `Duyuru` | Announcement |
| `Prova` | Rehearsal | `Gorev` | Crew task |
| `Profil` | Display profile (+ calendar token) | `Sahne Arkası` | "Backstage" — the product name |

## Data model

```mermaid
erDiagram
    USER ||--|| PROFIL : has
    USER ||--o{ UYELIK : "member of"
    TOPLULUK ||--o{ UYELIK : has
    TOPLULUK ||--o{ SENARYO : owns
    TOPLULUK ||--o{ PROVA : owns
    TOPLULUK ||--o{ DUYURU : owns
    TOPLULUK ||--o{ GOREV : owns
    SENARYO ||--o{ SENARYO_SURUM : "snapshots (text + file)"
    SENARYO ||--o{ KARAKTER : has
    KARAKTER }o--o| USER : "played by"
    KARAKTER ||--o{ KARAKTER_NOTU : has
    PROVA }o--o{ USER : "cast (M2M)"
    PROVA }o--o| SENARYO : rehearses
    PROVA ||--o{ YOKLAMA : "RSVP per member"
    PROVA ||--o{ HATIRLATMA : "reminder sent to"
    GOREV }o--o| USER : "assigned to"
```

Constraints worth knowing: `Uyelik(kullanici, topluluk)`, `Yoklama(prova, kullanici)`, `Hatirlatma(prova, kullanici)` and
`Karakter(senaryo, ad)` are unique.

## Multi-tenancy & authorization

```
request → SessionMiddleware → AuthenticationMiddleware → AktifToplulukMiddleware
        → view decorator (@topluluk_gerekli / @yonetmen_gerekli) → queryset derived from request.topluluk
```

1. **`AktifToplulukMiddleware`** loads the user's memberships (one query) and resolves the *active* troupe from the session,
   falling back to the first membership. A session value pointing at a troupe the user does not belong to is ignored.
   It sets `request.topluluk`, `request.uyelik` (carries the **role**) and `request.uyelikler`.
2. **Decorators** in `views/_yetki.py` enforce *logged in + has a troupe* and *is director*.
3. **Every queryset is scoped** (`request.topluluk.senaryolar…`, `gorunen_provalar(request)`, `topluluk_karakterleri(request)`).
   Objects of another troupe simply do not exist for the request → **404**, never 403, so their existence isn't disclosed.
   Actors additionally only see rehearsals they are cast in.
4. **Forms are scoped too**: choice fields (script, cast, assignee, character owner) are limited to the troupe's data, so a forged
   POST cannot reference another tenant's rows.
5. `tests/test_yetki.py` parametrises this across all detail/edit/delete/download endpoints.

Roles live on `Uyelik`, not on the user: one person can direct one troupe and act in another. Directors change roles and remove
members. The **last director can never be demoted**, and cannot leave (or delete their account) while other members remain, so a troupe
is never left without a director.

## Files: private by construction

`MEDIA_URL` is deliberately **not routed**. A script file is validated (`validators.py`: extension allow-list, size cap,
magic-byte check), stored as `senaryolar/<uuid>.<ext>` and streamed by an authenticated view with
`Content-Disposition: attachment` (+ `nosniff`), so uploaded HTML/SVG can never execute in the site's origin.
Each `SenaryoSurum` keeps a reference to *its* file, so replacing a PDF never orphans history; a `post_delete` signal removes a file from
disk only when no other row still references it.

## Versioning & diff

Saving a script snapshots `(text, file, note, author)`. The version label is free text but is **auto-bumped** (`2.1 → 2.2`) when
content changes and the label wasn't edited. **Restore** copies an old snapshot back and records a *new* version, so history is
append-only. `diff.py` uses `difflib.SequenceMatcher` on lines (fast on multi-thousand-line plays), collapses long unchanged
stretches, and adds word-level `<mark>` highlighting on replaced lines — all HTML built with escaping (covered by an XSS test).

## "My lines"

`replikler.py` splits the text into blocks and recognises a speaker as a line consisting only of an upper-case name
(optionally `(direction)` or a trailing colon). A leading cover page is detected when scene/act headings follow it. Speakers are
matched to characters by normalised tokens (`LYUBOV` ↔ `Lyubov Ranevskaya`, `BOTTOM` ↔ `Bottom (Dokumacı)`); Turkish
upper-casing (`i → İ`, `ı → I`) is handled explicitly.

## Rehearsals

- **Conflicts** (`cakisma.py`): overlapping `[start, end)` on the same date inside the same troupe, sharing a venue (case-insensitive)
  or cast members. Missing end times default to two hours. Blocking by default; directors may override.
- **Weekly repeat** creates independent rehearsals (each editable) inside one transaction; the whole series is conflict-checked first.
- **RSVP** is one row per (rehearsal, member); only cast members can answer, and only before the rehearsal starts.
- **Calendar** guards against absurd `?yil=` values (a former 500 error) and collapses to an agenda on phones.

## Reminders & calendar feed

`manage.py prova_hatirlat` sends **one e-mail per recipient** and records it in `Hatirlatma`, so re-runs and overlapping windows never
duplicate; a failing recipient doesn't stop the others and is retried next run. The iCal feed (`ical.py`, no dependencies, RFC 5545
line folding and escaping) is authenticated by an unguessable per-user token that can be rotated from the profile page.

**Web Push** (`bildirim.py`, GR-02/03 m3): a device's `PushSubscription` is stored as `BildirimAboneligi` (at most 10 per user;
the same device moves to whoever switches it on last). The server POSTs to the address the browser gave it, so the form accepts
only `https` endpoints on the known push services (FCM, Mozilla, Apple, WNS) — an SSRF guard. A chat message is pushed from a
thread started after the transaction commits (the request never waits for push services); `prova_hatirlat` pushes synchronously
and a push alone counts as delivered for the `Hatirlatma` record. 404/410 from a push service deletes the subscription; logging
out unsubscribes the device in the browser so a shared phone stops receiving the previous user's notifications.

## Installable app & phone navigation

- **PWA** (GR-03): the manifest is a view (`sayfalar.manifest`, URLs from `static()` so hashed names stay right) and `/sw.js` is served
  from the root for a site-wide scope. The service worker caches **static files and the offline page only** — never HTML pages, which
  hold private troupe data and may be on a shared phone.
- **Two menus, one source:** below the `xl` breakpoint troupe members get a fixed bottom tab bar (`base.html`, `aria-label="Alt
  sekmeler"`); its *Daha fazla* button toggles the same `#anaMenu` collapse the desktop shows inline, so there is no second menu to keep
  in sync and no hamburger. The bell and avatar sit outside the collapse (`order-xl-last` keeps them at the right on desktop). The active
  tab comes from `request.resolver_match.url_name` in the template.
- **Phone behaviour in `main.js`**, one function per feature and no inline script (CSP): `baglantiyiIzle` (offline/online status line),
  `uygulamayiBagla` (install invite via `beforeinstallprompt`, iOS hint; dismissal kept in `localStorage` inside `try`/`catch`).
- **No font-swap shift:** `--sa-display` falls back to *Cormorant Yedek*, two `@font-face` rules over local Georgia (regular and bold)
  with `size-adjust` measured against Cormorant, and `base.html` preloads the 600 weight; a late heading font no longer re-wraps
  lines (CLS). Android has no Georgia, so there the preload does the work.
- **Android app** (GR-03 m2): a Trusted Web Activity built with Bubblewrap from the live web manifest — no second code base;
  recipe, signing and pitfalls in [android/README.md](../android/README.md). Package `com.oefeali.sahnearkasi`, min API 24.
- **Android app link** (GR-03 m2 preparation): `sayfalar.android_baglantilari` serves `/.well-known/assetlinks.json` from
  `SA_ANDROID_PAKET` and `SA_ANDROID_SHA256`; with either unset it returns `[]`, so no app can claim the site by accident.

## Calm interface (GR-05)

- **Say it once:** upcoming rehearsals appear in the bell on every page (`bildirimler` context processor) and, on the panel, in one
  *Sıradaki prova* card that carries the only countdown. The login reminder dialog is gone; `yaklasan-prova-veri` is still embedded
  for browser notifications.
- **One rehearsal row:** `_prova_satiri.html` renders the compact row on the panel and the list (`kisi_goster` adds the cast size,
  `yanit_goster` marks an actor's unanswered rehearsals). "Soon" is the crimson rule only, plus visually hidden text.
- **One brass button per view:** other actions are `btn-text`/`btn-ghost` or small text links (`sa-dokun`, 44 px on phones); the
  director's create actions live in the avatar menu. Tests count `btn-gold` inside `<main>`.
- **Disclosure without JavaScript:** optional or rarely used parts sit in native `<details>` (`sa-daha`; the task card's `sa-eylemler`
  reuses Bootstrap's dropdown styles without its script). The template renders it open when a field inside has a value or an
  error, so a failed save is never hidden.
- **Type voices:** Cinzel capitals only for the wordmark, overlines, the primary button, table and calendar heads and the date badge;
  `.btn`, `.badge`, `.sa-chip`, `.form-label`, nav links and the footer are Inter. `tests/test_sadelik.py` checks these CSS and
  markup contracts as strings, like the other UI tests.

## Settings

`settings/base.py` is env-driven; `dev`, `prod`, `test` specialise it. `prod` **fails closed** (missing `DJANGO_SECRET_KEY` or hosts
→ `ImproperlyConfigured`), enables HTTPS redirect/HSTS/secure cookies, WhiteNoise with hashed static files, and exempts only `/saglik/`
from the redirect. HSTS subdomains/preload are opt-in because they are hard to undo.

## Brute-force protection

`throttle.py` is a small cache-based fixed-window counter. Login is limited **twice**: per `(client IP, username)` and per username alone
(an IP-independent ceiling that stops distributed or header-spoofing attacks); the Django admin login uses the same form logic. Invite
codes are limited per user; password-reset, sign-up and guest-login requests per IP.

- **Client IP** is read from the *right* side of `X-Forwarded-For` (`SA_VEKIL_SAYISI` trusted proxies), never the left: the left side is
  client-controlled, and trusting it let anyone rotate "IPs" to bypass every per-IP limit (found in the 2026-10 audit).
- **Shared counters:** production uses a database cache table (`createcachetable`, run by `docker/entrypoint.sh`) so all workers share
  the counters and restarts don't reset them; the in-process default would multiply every limit by the number of workers.

## Hardening layers

`GuvenlikBasliklariMiddleware` adds a strict **Content-Security-Policy** (no inline script, same-origin only), `Permissions-Policy` and
`no-store` for authenticated HTML. User-supplied text fields have length caps, and the script diff is bounded in work (see
`diff.py`) so a crafted text can't pin a worker. The full audit, with evidence and residual risks, is in [SECURITY_AUDIT.md](SECURITY_AUDIT.md).

## Testing strategy

- **Authorization matrix & isolation** (`test_yetki`, `test_topluluk`): who may do what, and that tenants never see each other.
- **Feature behaviour** (`test_prova`, `test_senaryo`, `test_karakter_gorev`, `test_hatirlat`).
- **Pure units** (`test_birim`): diff, parser, iCal, validators, throttle.
- **Migrations** (`test_migrasyon`): an old single-troupe schema is migrated with data intact (also verified against a real legacy DB).
- **Smoke** (`test_sayfalar`): every screen renders for each role; error pages; security headers.

## Trade-offs

| Decision | Why | Cost |
|----------|-----|------|
| Active troupe in the **session**, not in the URL | Keeps URLs short; one switcher in the navbar | A link opened in a different active troupe is a 404 until switched |
| Server-rendered, no SPA | Small surface, no build chain, accessible by default | Less "app-like" interactivity (kept to focused vanilla JS) |
| Cache-based throttling | No extra dependency | Per-process counters unless a shared cache is configured |
| Local (filesystem) file storage | Simple, private by design | Needs a persistent volume or an S3-compatible backend in production |
