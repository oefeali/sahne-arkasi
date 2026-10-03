# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/).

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
