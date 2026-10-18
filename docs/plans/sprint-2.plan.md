# Plan: Sprint 2 — group chat, installable app, dropdown fix

**Source PRD**: [GR-02](../REQUIREMENTS.md#gr-02--troupe-group-chat) and [GR-03](../REQUIREMENTS.md#gr-03--installable-mobile-app), milestone 1 each
**Complexity**: Medium (one new model + migration, no new dependency)

**Sprint goal:** members chat inside their troupe and install the app on their phone; the white drop-down list is fixed.

## Backlog
| # | Item | Type | Done when |
|---|---|---|---|
| 0 | Native drop-down list is white with unreadable light text (Windows Chrome/Edge) | Defect | Options have the dark surface colour; checked in a browser |
| 1 | Chat model, page, send, delete, new-message polling | GR-02 | Tests: send/read, isolation, moderation, length, rate limit, guest, XSS, CSRF; browser check |
| 2 | Manifest, icons, service worker, offline page, install button / iPhone hint | GR-03 | Tests: manifest, worker, offline page holds no user data; browser check (installable, offline page with server stopped) |
| 3 | Docs, demo chat messages, privacy page | Both | README/CHANGELOG/roadmap/KVKK updated |

## Patterns to mirror
| Category | Source | Pattern |
|---|---|---|
| Model | `sahne/models.py` `Duyuru` | Belongs to `Topluluk`, Turkish verbose names, `ordering` |
| Views | `sahne/views/duyuru.py` | `topluluk_gerekli`, `request.topluluk.<related>` querysets, `get_object_or_404` scoped to the troupe, PRG with `messages` |
| Rate limit | `sahne/throttle.py`, `sahne/views/hesap.py:78` | `kilitli_mi` / `hata_kaydet` with a named key and window |
| JSON to JS | `sahne/static/sahne/js/main.js` | One `…Bagla()` per feature; server-rendered, escaped HTML; `textContent` for strings |
| Public pages | `sahne/views/sayfalar.py` | Small function views, `JsonResponse` |
| Demo data | `sahne/management/commands/demo_veri.py` | Idempotent `get_or_create` from `demo_icerik.py` |
| Tests | `tests/test_karakter_gorev.py`, `tests/conftest.py` (`diger`) | Client per role, isolation against the `diger` troupe; endpoint lists in `test_guvenlik.py` / `test_ziyaretci.py` |

## Design notes
- **Chat:** `Mesaj(topluluk, yazar, metin ≤ 1000, olusturma_tarihi)`; author deleted → messages deleted (personal content, like notes).
  Polling endpoint returns messages after the last id the page has, as server-rendered HTML (escaped by the template engine) — no client-side
  templating. JS sends with `fetch` and falls back to a normal form post. Polling pauses while the tab is hidden.
- **App:** `/manifest.webmanifest` and `/sw.js` are served by views (the worker must live at the site root to control every page; both need
  the content-hashed static URLs). The worker never caches pages (they are private and `no-store`): navigations go to the network and fall back
  to `/cevrimdisi/`, a standalone page without any user data. Content-hashed static files are cache-first; the cache name is derived from the
  precached URLs, so a deploy that changes them replaces the old cache. Icons are rendered from `logo.svg` by a script using the installed
  Edge/Chrome (same approach as the screenshot script — nothing downloaded).

## Validation
```bash
python -m pytest -q
python -m ruff check .
python manage.py makemigrations --check --dry-run
```

## Risks
| Risk | Likelihood | Mitigation |
|---|---|---|
| Worker serves stale CSS in development (unhashed names) | Medium | Cache-first only for hashed names; unhashed static files are network-first |
| Deleted messages stay visible in other open tabs until reload | Low | Accepted for the MVP (noted in code) |
| Guest posts silently dropped | Low | Guests get a read-only notice instead of the form |

## Acceptance
- [x] All backlog items done
- [x] Validation passes — 543 tests (33 new), ruff clean, migrations consistent
- [x] Patterns mirrored, not reinvented

## Sprint review (2026-10-19)
- **Done:** dropdown fix (options now `--sa-surface` on light text); chat with polling, fetch sending, moderation, rate limit, guest
  read-only; PWA with manifest, icons, service worker and offline page.
- **Verified in a browser** (throw-away demo database): message sent with Enter without reload and shown escaped; a message written by
  another member arrived by polling within 6 s; worker active with scope `/`, cache holds only the offline page and static files; with the
  server stopped `/panel/` shows the offline page; nav fits at 1200 px; no console errors.
- **Learned:** in development the browser's HTTP cache can serve an old `style.css` (unhashed name) — production uses content-hashed
  names, so deploys are not affected.
- **Not verified:** the install prompt itself (needs a real Android Chrome / desktop Chrome session) and iPhone behaviour.
- **Next sprint candidates:** chat unread badge (GR-02 m2), Web Push (GR-02/03 m3), Android APK via TWA (GR-03 m2).
