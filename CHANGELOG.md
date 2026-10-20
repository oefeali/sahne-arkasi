# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- **Push notifications** (GR-02/GR-03 milestone 3): *Bu cihazda bildirimleri aç* in the bell menu turns on phone notifications for
  new troupe messages (author and the first 120 characters) and for rehearsal reminders, even when the app is closed. Notifications
  from the same chat are grouped, tapping one opens the chat or the rehearsal, and logging out switches them off on that device. On
  an iPhone the app must first be added to the home screen. The server needs a key pair (`python manage.py bildirim_anahtari` →
  `SA_VAPID_ACIK`, `SA_VAPID_GIZLI`); without it nothing changes. New dependency: `pywebpush`.
- **Android app** (GR-03 milestone 2): a signed `.apk` (version 1.0.0, Android 7.0+) that installs without a store and opens the
  site full-screen with the app's icon, shortcuts and notifications; an App Bundle for Google Play is built alongside. The build
  recipe is in `android/`; the signing key stays outside the repository. Full-screen mode needs `SA_ANDROID_PAKET` and
  `SA_ANDROID_SHA256` on the server.
- **Bottom tab bar on phones** (GR-03 milestone 4): troupe members get app-style tabs at the bottom of the screen — *Panel*, *Takvim*,
  *Provalar*, *Sohbet* (with the unread badge) and *Daha fazla* (opens the full menu). The current tab is marked for screen readers
  (`aria-current`), each tab is at least 56 px tall, the bar respects the iPhone home-indicator area, and page content is never hidden
  under it. Wide screens keep the top menu only.
- **Full-screen safe areas** (GR-03 milestone 4): the page uses `viewport-fit=cover`, so the installed app fills the screen around the
  iPhone notch; the top bars pad for the status bar and messages (toasts) appear above the bottom tabs.
- **Phone keyboards and autofill** (GR-03 milestone 4): sign-up and profile fields tell the phone what they hold (name, e-mail,
  nickname) so it can fill them in; the login user name no longer starts with a capital letter, the invite code opens an upper-case
  keyboard, the weekly-repeat field opens a number pad, and the Enter key reads *Git* on the login and join forms.
- **No zoom on small fields, tap feedback** (GR-03 milestone 4): the script search, character-tree search and role picker use 16 px
  text on phones, so iPhone no longer zooms in when they are tapped; bottom tabs light up gold while pressed instead of the grey tap box.
- **Connection indicator** (GR-03 milestone 4): when the phone loses its connection a line at the top says *Bağlantı yok — sayfalar
  açılmayabilir*; when it comes back, *Bağlantı geri geldi* shows for a few seconds. Screen readers announce both (`role="status"`).
- **Install invite on the panel** (GR-03 milestone 4): when the browser can install the app — or on an iPhone, where it shows the
  *Paylaş → Ana Ekrana Ekle* steps — the panel shows a short card with a *Kur* button. Closing it hides it for good on that device; the
  footer button stays as a fallback, and nothing shows inside the installed app.
- **Thumb-sized targets** (GR-03 milestone 4): on phones every button, the links in the *Daha fazla* menu, the footer links, the guest
  banner's sign-up link, menu items and close (×) buttons are at least 44 px tall (checked in the browser at 375 px).
- **App shortcuts** (GR-03 milestone 4): long-pressing the installed app's icon offers *Takvim*, *Provalar* and *Sohbet*. Tapping the
  icon while the app is open reuses that window (`launch_handler`); the manifest also gains `display_override` and `categories`, and the install dialog shows a phone and a
  wide-screen screenshot of the panel (WebP, 27 KB and 65 KB).
- **Android app link, preparation** (GR-03 milestone 2): the site now serves `/.well-known/assetlinks.json`. Once an Android package
  name and signing fingerprint are set (`SA_ANDROID_PAKET`, `SA_ANDROID_SHA256`), a Trusted Web Activity app opens the site full-screen
  without an address bar; until then the file is an empty list. Building the APK itself still waits for the download approval.

### Changed
- **A calmer interface** (GR-05): every page now says one thing first, and no feature was removed. The panel shows the next
  rehearsal once, in a *Sıradaki prova* card with the only countdown and, for actors, their answer or *Yanıt ver*; the reminder
  dialog on the first visit, the red reminder box and the four stat tiles are gone (the bell still lists upcoming rehearsals on
  every page, and one line of links shows the counts). Engraved capitals now mark hierarchy only (the logo, page overlines, the one
  brass button per view, table and calendar heads); other buttons, badges, labels, the menu and the footer use plain text.
  Rehearsal rows lose their badges, letter avatars and countdowns; on the rehearsal page the actor's answer comes first and the cast
  shows answers as coloured words. Edit, delete, version history and file links are quiet text links, and rarely used parts open
  on demand: *Daha fazla seçenek* on the rehearsal form, *Not ekle*, *Topluluk bilgilerini düzenle*, *Topluluktan ayrıl* and a
  *⋯* menu on each task, which now shows one next step (*Başlat*, *Tamamla*, *Yeniden aç*). The guest banner fits one line on
  phones and the landing page has two hero buttons.
- **Phone header** (GR-03 milestone 4): on phones the top bar shows only the logo, the notification bell and your avatar — both at
  least 44 × 44 px — so they are one tap away; the full section list and the troupe switcher open from *Daha fazla* in the bottom tabs,
  which replaces the hamburger button. On very narrow phones the logo text shrinks so nothing overflows. Wide screens are unchanged.

### Fixed
- **Developer note on the rehearsal form** (GR-05): a template comment split over two lines was printed on the rehearsal form;
  it is a real comment again, and a test fails if any template splits a comment.
- **Actor panel wider than the phone** (GR-05): two badges on a rehearsal row pushed the panel 9 px past a 375 px screen and
  squeezed titles to one word per line; every page is now checked at 375 px.
- **Small tap targets** (GR-05): text buttons and back links, calendar agenda entries, character-tree headings, the announcement
  edit/delete icons, the chat delete icon, past-rehearsal links and *Parolamı unuttum* were 14–41 px; they are at least 44 px on
  phones. *İptal* on the rehearsal form no longer breaks into two lines.
- **No jump while the heading font loads** (GR-03 milestone 4): on a slow phone connection the home page heading used to redraw on
  fewer lines when its font arrived, pushing the page up (Lighthouse mobile layout shift 0.13). The stand-in font now takes the same
  width and the heading font is fetched first; the shift is now 0.0002.
- **Screen-reader names match what you see** (GR-03 milestone 4): the notification bell and the user menu are now read with their
  visible count and initials (for example *Bildirimler 2 yaklaşan prova*), as WCAG 2.5.3 asks.
- **Reduced motion** (GR-03 milestone 4): with *reduce motion* switched on, the button shine, menu underlines and the blinking marquee
  lights on the home page now stay still too, and smooth scrolling is off. Browser controls and scrollbars are drawn dark
  (`color-scheme`).
- **Readable red text and placeholders** (WCAG 2.2 AA, 1.4.3): red text (`text-crimson`) and the red *delete* buttons were 3:1 on the
  dark background; they now use a lighter red (`--sa-crimson-text`, at least 5:1). Placeholder hints in form fields lose their
  transparency (3.5:1 → above 5:1). A test checks the text colours in `style.css` against every dark surface.
- **Visible keyboard focus on the character tree** (WCAG 2.2 AA, 2.4.7): the script link at the top of the character tree has
  cut corners that also cut off its focus ring, so keyboard users could not see it was selected; the corners now drop while it has
  focus, as the gold buttons already did.

## [1.3.0] — 2026-10-19

### Added
- **Unread chat badge** (GR-02 milestone 2): the *Sohbet* menu item shows how many messages others wrote since you last read the chat,
  the mobile menu button gets a red dot, and the installed app's icon shows the number where the browser supports the App Badging API.
  Reading the chat (or having it open while new messages arrive) clears it. The read marker is kept per troupe membership
  (`Uyelik.son_okunan_mesaj`), only ever moves forward, and is never written for the guest account.
- **Rehearsals remember their scene** (GR-01 milestone 2): the scene picked on the rehearsal form is saved (`Prova.sahne`, migration
  `0008`), shown on the rehearsal page and in the list, copied to weekly repeats, and kept when the rehearsal is edited (with or without
  JavaScript). Demo rehearsals have scenes.

## [1.2.0] — 2026-10-19

### Added
- **Troupe chat** ([GR-02](docs/REQUIREMENTS.md#gr-02--troupe-group-chat)): one chat room per troupe (*Sohbet* in the menu). New messages
  appear within ~5 s while the page is open (polling pauses in background tabs); sending works with and without JavaScript; the author
  or a director can delete a message; per-member rate limit (`SA_SOHBET_MAKS_DAKIKADA`, 20/min); guests can read but not post; deleting
  an account deletes its messages. New model `Mesaj` (migration `0007`), admin listing, demo messages.
- **Installable app (PWA)** ([GR-03](docs/REQUIREMENTS.md#gr-03--installable-mobile-app)): web app manifest, icons rendered from the logo
  (`scripts/uygulama_ikonlari.py`), and a service worker that caches only static files and shows an offline page when there is no
  connection — pages are never stored on the device. "Install the app" button where the browser offers it; iPhone hint.

### Fixed
- Drop-down lists (e.g. *Senaryo* on the rehearsal form) opened as a white list with almost invisible light text in Chrome/Edge on Windows.

## [1.1.0] — 2026-10-19

### Added
- **Scene-based rehearsal call** ([GR-01](docs/REQUIREMENTS.md#gr-01--scene-based-rehearsal-call)): on the rehearsal form the director picks a
  scene of the chosen script (from its act/scene headings) and the actors of every character who speaks in it are ticked; existing ticks are
  kept and characters without an actor are named. Works on create and edit; without JavaScript the form behaves as before.
- [Requirements](docs/REQUIREMENTS.md) document (problem, users, hypothesis, metrics, scope, milestones, risks) and per-milestone sprint plans
  in `docs/plans/`.

## [1.0.2] — 2026-10-17

### Changed
- **The Render blueprint no longer provisions a database.** Render deletes free PostgreSQL instances, which would take the demo down. On Render
  (`RENDER` set, no `DATABASE_URL`) the app now uses a throw-away SQLite file on the instance's temporary disk and rebuilds the demo data on
  every start; nothing can expire and no card is needed. Set `DATABASE_URL` (e.g. a free external PostgreSQL) for persistent data.
- The blueprint turns the public demo on by default with a random, never-published `DEMO_PAROLA` (visitors use the guest login).
- The sign-up page warns on such demo deployments that accounts and data are wiped when the server restarts (`SA_GECICI_VERI`).
- SQLite connections wait up to 20 s on a locked database.

## [1.0.1] — 2026-10-03

Security audit and mobile polish. Details, evidence and residual risks: [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md).

### Security
- **Login/password-reset lockouts could be bypassed** by sending a different `X-Forwarded-For` on every request (the client controls the
  left side of that header). The client IP is now taken from the right (`SA_VEKIL_SAYISI` trusted proxies), and login is additionally
  limited per account regardless of IP (`SA_GIRIS_KULLANICI_MAKS`). Confirmed exploitable on the live demo before the fix.
- **Denial of service in the script diff:** an 83 KB single-line text took 22 s of CPU and 12,000 repeated lines took 12 s (quadratic),
  so any registered user could pin the workers. Word-level highlighting now has a work budget, repeated lines no longer anchor the
  match on large inputs, and diffs over 20,000 lines are refused; hostile inputs now finish in under a second.
- Brute-force counters are **shared by all workers** (database cache) and survive restarts; before, each of the 2 workers counted separately.
- The **Django admin login** (`/yonetim/`) now has the same brute-force lockout as the site login.
- Added a strict **Content-Security-Policy** (`script-src 'self'`, no inline script), `Permissions-Policy`, `Cross-Origin-Resource-Policy`, and
  `no-store` for signed-in HTML pages (the "Back" button no longer reveals private pages after sign-out on a shared computer).
- Rate limits for **sign-ups** (spam accounts) and **guest logins** (each creates a session row); expired sessions are cleared on start.
- Length caps on free-text fields and on script text (500,000 characters by default) against storage abuse.
- The guest account's user name (`ziyaretci`, any case) can no longer be registered by someone else.
- A newline in a rehearsal title no longer silently drops its reminder e-mail (and can't inject e-mail headers).
- ~110 attacker-style regression tests (`tests/test_guvenlik.py`): XSS sweep over every input on 27 screens, CSRF sweep, upload attacks,
  open redirects, guest-mode bypass attempts, session/reset-token handling, mass assignment, DoS timing.

### Fixed (mobile)
- Phones ≤ 375 px: the signed-out header was wider than the screen; the open mobile menu was wider than the screen (user name + role badge).
- Script **version history**, **community members** and **past rehearsals** tables hid their action columns off-screen; they now turn into
  cards on small screens.
- Back button and section label overlapped on three pages; the rehearsal date stub was empty and stretched; the invite code wrapped onto two lines.
- Tiny text (down to 9.6 px) and tap targets (17 px footer links, 28 px buttons, 18 px checkbox rows) enlarged on phones.

## [1.0.0] — 2026-09-29

First public release. It is a ground-up rework of the original single-troupe course prototype into a multi-troupe, tested, deployable product.

### Security
- **Fixed privilege escalation:** the sign-up form let anyone choose the *Director* role. Roles are now assigned by directors inside a troupe.
- **Tenant isolation** for all data, uploads, downloads, forms and the iCal feed (404 on foreign objects), with parametrised regression tests.
- **Private, validated file handling:** extension allow-list, size cap, magic-byte check, unguessable names, attachment-only delivery through
  authenticated views; the public `/media/` route was removed.
- **Fail-closed configuration:** secrets and hosts come from the environment; production refuses to start without `DJANGO_SECRET_KEY`;
  HTTPS redirect, HSTS and secure cookies on; `check --deploy` gates CI.
- Login lockout, invite-code guess limit, password-reset throttling; logout is POST-only; safe `next` redirects.
- `demo_veri` no longer creates a known-password superuser by default, refuses to run with `DEBUG` off, and no longer writes plaintext
  credentials to disk.
- Reminder e-mails are sent one recipient at a time (the old command exposed every participant's address to all others).

### Added
- Troupes (`Topluluk`) with invite codes and **per-troupe roles** (director / actor / crew); member and role management.
- **RSVP** (yes / maybe / no + note) with a director summary; rehearsal **end time**, **conflict detection** and **weekly repeat**.
- **File-aware script versioning**, version **restore**, fast **word-level diff** with collapsed unchanged sections.
- **"My lines"** line-learning view with cues; character CRUD, editable/deletable notes, announcements list/edit/delete.
- **Crew task board**; password reset, profile page, account deletion; **iCal** subscription; idempotent reminder tracking (`Hatirlatma`).
- **Guest mode:** one-click read-only login for public demos (passwordless account, enforced server-side by middleware).
- Search and pagination; health endpoint `/saglik/`; custom 404/500; KVKK privacy page; SVG logo and favicon.
- Docker, Docker Compose, Render blueprint, GitHub Actions CI, Dependabot, issue/PR templates, English & Turkish documentation.

### Changed
- Settings split into `base` / `dev` / `prod` / `test`, driven by environment variables; optional PostgreSQL via `DATABASE_URL`.
- Views split into a package by area; Bootstrap, icons and fonts are now **self-hosted** (no CDN requests).
- Demo content replaced with original, fictional plays and users.
- Product copy no longer refers to the original course context.
- Reminder modal, calendar, forms and navigation refined; equal-width calendar columns; mobile agenda; visible focus on chamfered buttons.

### Fixed
- On narrow phones (≤ 375 px) the logged-out header (logo + *Giriş* + *Kayıt Ol*) was wider than the screen, making the page
  scroll sideways; it now fits down to 320 px.
- Calendar returned **500** for out-of-range `?yil=` values (e.g. `99999` or `0`).
- The notification processor loaded *all* future rehearsals on every page view; it now queries only the 3-day window.
- Private note counts leaked through the character tree.
- Unsafe `javascript:history.back()` links; `|safe` on form help text; hand-built JSON in a script tag (now `json_script`).
- Calendar columns had unequal widths (`1fr` instead of `minmax(0, 1fr)`); the primary button's keyboard focus ring was clipped by
  `clip-path`; the script diff was O(n²)-slow on long plays and could not collapse unchanged sections.

### Migration
`0004`–`0006` migrate existing data into one troupe and convert `Profil.rol` into memberships (tested, including rollback).
