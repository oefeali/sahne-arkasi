# Plan: Sprint 3 — unread chat badge, rehearsal remembers its scene

**Source PRD**: [GR-02](../REQUIREMENTS.md#gr-02--troupe-group-chat) milestone 2 and [GR-01](../REQUIREMENTS.md#gr-01--scene-based-rehearsal-call)
milestone 2
**Complexity**: Small (two new fields + one migration, no new dependency)

**Sprint goal:** members see that something new was said in the chat; actors see which scene a rehearsal is for.

## Backlog
| # | Item | Done when |
|---|---|---|
| 1 | Last-read marker per membership; opening the chat (and polling while it is open) moves it forward | Tests: count, own messages excluded, other troupe excluded, marker never moves backwards |
| 2 | Badge on the *Sohbet* menu item, dot on the mobile menu button, number on the installed app's icon (App Badging API) | Browser check; guests get no badge and cause no write |
| 3 | `Prova.sahne` saved from the scene picker; shown on the rehearsal page and list; copied to weekly repeats | Tests: save, display, repeat, edit without JavaScript keeps the scene, length limit |
| 4 | Docs and statuses | CHANGELOG 1.3.0, README rows, requirement milestones |

## Design notes
- **Marker:** `Uyelik.son_okunan_mesaj` (message id; 0 = nothing read). Membership is per user *and* troupe, so switching troupes
  needs nothing extra. It is advanced with a conditional `UPDATE … WHERE son_okunan_mesaj < x`, so parallel tabs can't move it back.
  Unread = the troupe's messages after the marker, not written by the user — one `COUNT` per page view in the existing context processor.
- **Guests:** read-only by design — no marker writes, no badge.
- **Scene:** the picker becomes a real form field (`name="sahne"`, free text ≤ 200, it is only a label). The stored scene is rendered as a
  server-side option, so editing without JavaScript does not erase it; `main.js` rebuilds the options and re-selects it.

## Patterns to mirror
| Category | Source | Pattern |
|---|---|---|
| Per-request data | `sahne/context_processors.py` `bildirimler` | Early return for anonymous / no troupe; small queries |
| Badges | `sahne/templates/sahne/base.html` bell | `badge text-bg-danger` + `visually-hidden` label |
| Scene picker | `sahne/static/sahne/js/main.js` `sahneKadrosunuBagla` | Extend, don't duplicate |
| Repeat copies | `sahne/views/prova.py` `prova_olustur` | Every copied field listed explicitly |

## Validation
```bash
python -m pytest -q
python -m ruff check .
python manage.py makemigrations --check --dry-run
```

## Acceptance
- [x] All backlog items done
- [x] Validation passes — 555 tests (12 new), ruff clean, migrations consistent
- [x] Patterns mirrored, not reinvented

## Sprint review (2026-10-19)
- **Verified in a browser** (throw-away demo database): badge "5" for five messages by others; red dot on the mobile menu button and an
  updated accessible label; opening the chat cleared both; a new message from another member brought the badge back to "1". A rehearsal
  created with "1. PERDE — 2. SAHNE" ticked its three actors, shows the scene on its page, and its edit form re-selects the scene without
  duplicating options or changing ticks. No console errors.
- **Not verified:** the number on an installed app's icon (needs an installed PWA on a device that supports the Badging API).
- **Learned:** the badge only refreshes on page load; live updates on other pages would need polling or push — left for GR-02 m3.
- **Next sprint candidates:** scene breakdown (GR-01 m3); Web Push (GR-02/03 m3) and the Android APK (GR-03 m2) need new downloads —
  maintainer approval first.
