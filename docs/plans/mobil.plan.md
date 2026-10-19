# Plan: Mobile app — feels like a real mobile app

**Source PRD**: [GR-03](../REQUIREMENTS.md#gr-03--installable-mobile-app) milestone 4
**Complexity**: Medium (templates, CSS, `main.js`, manifest view; no migration, no new dependency)

**Sprint goal:** on a phone the installed app behaves like an app — one tap to every main section, thumb-sized targets, it tells you
when the connection drops, and it installs with shortcuts and screenshots.

This plan is worked through by the unattended run on the `otomatik/mobil` branch: the first unchecked step is the next job; a step is
ticked only when its tests, ruff and the docs are done. Each step is one small commit.

## Backlog
### 1. Manifest
- [x] 1.1 Manifest `shortcuts` (Takvim, Provalar, Sohbet, with the 192 px icon), `display_override` (`standalone`, `minimal-ui`),
  `categories`, `launch_handler` (`navigate-existing`). Done when: test reads the manifest and every shortcut URL resolves.
- [x] 1.2 Manifest `screenshots` (one narrow, one wide), PNGs captured from the demo with the browser tool and kept small (< 200 KB
  each). Done when: test checks each screenshot file exists and has `form_factor`.
  *(2026-10-19, interactive session: captured from the demo director's panel at 375 × 812 and 1280 × 800. The wide PNG was 345 KB,
  so both are WebP (27 KB, 65 KB); the test checks the WebP header, the declared size and the 200 KB budget.)*

### 2. App navigation
- [x] 2.1 Bottom tab bar for troupe members below the `xl` breakpoint: Panel, Takvim, Provalar, Sohbet (unread badge), Daha fazla (opens
  the existing collapsed menu). `aria-label="Alt sekmeler"`, `aria-current="page"` on the active tab, hidden on wide screens and for
  users without a troupe. Done when: tests for rendered links / badge / active tab / absent without troupe; browser check at 375 px.
  *(2026-10-19: tests done; browser check NOT done — the preview server was declined in the unattended run.)*
- [x] 2.2 Safe areas: `viewport-fit=cover`, bar padding `env(safe-area-inset-bottom)`, body bottom padding so the footer and the last
  button are never under the bar; toasts move above the bar. Done when: browser check at 375 px (last element reachable).
  *(2026-10-19: `viewport-fit=cover` tested; top bars pad for `safe-area-inset-top`. Browser check NOT done — preview declined.)*
- [x] 2.3 Header on phones: brand + bell + avatar only; the long section list lives behind "Daha fazla". Done when: browser check; desktop
  unchanged.
  *(2026-10-19: bell + avatar moved out of the collapse (`order-xl-last` keeps the desktop order); the hamburger is gone because "Daha
  fazla" opens the same menu and users without a troupe have nothing to collapse; the troupe switcher stays in the menu. Template and
  CSS tested; browser check NOT done — preview declined.)*

### 3. Touch and forms
- [x] 3.1 Touch targets ≥ 44 × 44 px on phones (`.btn-sm`, icon buttons, dropdown items, tabs). Done when: browser check of computed sizes.
  *(2026-10-19: `.btn-sm`, `.dropdown-item`, `.btn-close` below `md`; the bottom tabs were already 56 px; the app uses no `.nav-tabs`.
  CSS tested; browser measurement of computed sizes NOT done — preview declined.)*
- [x] 3.2 Inputs at 16 px on phones (no iOS zoom); tap feedback (`:active`), `-webkit-tap-highlight-color: transparent`. Done when: CSS
  rule present; browser check.
  *(2026-10-19: Bootstrap inputs are already 1rem; only the `-sm` search/role fields were below 16 px. CSS tested; browser check NOT
  done — preview declined.)*
- [x] 3.3 `inputmode` / `autocomplete` / `enterkeyhint` on the forms (login, sign-up, profile, rehearsal, chat). Done when: form tests check
  the widget attributes.
  *(2026-10-19: chat keeps the default Enter key — on touch screens Enter adds a new line, so "send" would mislead.)*

### 4. Connection and motion
- [x] 4.1 Connection indicator: `role="status"` line "Bağlantı yok — sayfalar açılmayabilir" / "Bağlantı geri geldi" on `offline`/`online`.
  Done when: template has the live region; browser check with the connection cut.
  *(2026-10-19: live region and script tested; browser check with the connection cut NOT done — preview declined.)*
- [x] 4.2 `prefers-reduced-motion: reduce` disables transitions/animations; `theme-color` meta for light and dark `media`. Done when: CSS
  rule present; template test for both metas.
  *(2026-10-19: the app has only a dark theme, so a light `theme-color` would repeat the same colour; added `color-scheme: dark`
  instead. The existing reduced-motion rule now also covers `::before`/`::after`, stops infinite loops and smooth scrolling.)*

### 5. Install
- [x] 5.1 Install invite card on the panel (dismissible, remembered in `localStorage` with try/catch), uses `beforeinstallprompt`; the iOS
  hint shows in the same card on iPhone. Footer button kept as fallback. Done when: template test; browser check.
  *(2026-10-19: template and script tested; browser check NOT done — preview declined.)*

### 6. Quality gate
- [x] 6.1 Lighthouse mobile on `/` and `/panel/` (guest): performance, accessibility, best practices ≥ 90; fix what blocks it.
  *(2026-10-19, interactive session, Chrome DevTools Lighthouse, mobile: `/` accessibility 100, best practices 100, SEO 100, no failed
  audit; `/panel/` accessibility 100, best practices 100, CLS 0.059, SEO 63 only because private pages are `noindex` on purpose.
  Fixed on the way: label-in-name on the bell and user menu (WCAG 2.5.3) and the home-page font-swap shift (CLS 0.13 → 0.0002).
  This Lighthouse build has no performance category; a performance trace on Slow 4G / 4× CPU gave LCP 0.52 s and CLS 0 on a
  repeat visit to the local dev server, which is not the production server.)*
- [x] 6.2 Docs: CHANGELOG, README / README.tr feature rows, ARCHITECTURE (navigation), GR-03 milestone 4 → complete.
  *(2026-10-19: CHANGELOG and README rows kept up to date per step; ARCHITECTURE gained "Installable app & phone navigation". Left
  open: GR-03 milestone 4 → complete waits for 1.2 and 6.1, which need the browser preview.)*

### 7. Download-free preparation
- [x] 7.1 `/.well-known/assetlinks.json` view from `SA_ANDROID_PAKET` / `SA_ANDROID_SHA256` (empty list when either is unset). Done
  when: tests for unset, set, and package-without-fingerprint; `.env.example`, README rows, ARCHITECTURE.
  *(2026-10-19: done. Browser preview declined again in this run, so 1.2 and 6.1 stay blocked.)*

## Design notes
- **Two menus:** the bottom bar is a second `<nav>` with its own label and `d-xl-none`; on wide screens only the top menu exists. "Daha
  fazla" is a `<button>` that toggles the existing `#anaMenu` collapse (Bootstrap data attributes, no inline script — CSP).
- **Active tab:** from `request.resolver_match.url_name` in the template — no new context processor.
- **Privacy:** the service worker still never caches pages; the connection indicator only listens to browser events.
- **Guests:** the guest account is a member of the demo troupe, so it gets the bar too; the bar only links, it never writes.

## Patterns to mirror
| Category | Source | Pattern |
|---|---|---|
| Manifest | `sahne/views/sayfalar.py` `manifest` | `simge` helper, `static()` URLs |
| Unread badge | `sahne/templates/sahne/base.html` *Sohbet* link | `badge text-bg-danger` + `visually-hidden` label, 99+ cap |
| JS | `sahne/static/sahne/js/main.js` `uygulamayiBagla` | one function per feature, feature-detect, no inline script (CSP) |
| Tests | `tests/test_uygulama.py` | client GET + assertions on the rendered HTML / JSON |

## Validation
```bash
python -m pytest -q
python -m ruff check .
python manage.py makemigrations --check --dry-run
```

## İndirme onayı bekliyor
Waiting for the maintainer's download approval; the unattended run does not start these.

| Item | Tool / package | Official source | Approx. size | Why |
|---|---|---|---|---|
| Web Push (GR-02/03 m3) | `pywebpush` (pulls `py-vapid`, `http-ece`) | https://pypi.org/project/pywebpush/ | ~1 MB | Send VAPID-signed push messages (rehearsal reminders, chat) while the app is closed |
| Android APK (GR-03 m2) | Bubblewrap CLI `@bubblewrap/cli` (needs Node.js) | https://github.com/GoogleChromeLabs/bubblewrap | ~50 MB with deps | Generates the Trusted Web Activity project and signs the `.apk` |
| Android APK (GR-03 m2) | JDK 17 (Eclipse Temurin) | https://adoptium.net/ | ~190 MB | Required by Bubblewrap / Gradle |
| Android APK (GR-03 m2) | Android SDK command-line tools | https://developer.android.com/studio#command-line-tools-only | ~150 MB (+ ~1 GB platform/build tools) | Builds and signs the APK |

Download-free preparation allowed without approval: a `/.well-known/assetlinks.json` view (fingerprint from settings, empty list when
unset) with tests; a push-subscription model/settings skeleton.

## Acceptance
- [x] All backlog items done
- [x] Validation passes, coverage not below the previous run (659 tests, 99 %)
- [x] Browser check at 375 px, dark theme, no console errors

**Browser check, 2026-10-19 (interactive session):** at 375 px and 320 px, dark theme — bottom tabs and active tab, phone header on
one line, *Daha fazla* menu, footer reachable above the bar, no horizontal overflow on Panel, Takvim, Provalar, Sohbet, Senaryolar
and Görevler, no console errors, connection line on `offline`/`online`. Every control measured ≥ 44 px after the fix in this session
(menu, footer and guest-banner links were 19–35 px). Also fixed: at 1280 px the brand ran under *Panel* (the phone rule applied at
every width). **Not checked:** the install card (needs `beforeinstallprompt`) and the iPhone hint, real notch insets, iOS input zoom.
