# Roadmap / Yol haritası

## v1.0 — shipped

The original prototype (single global troupe, self-selectable director role, no tests) was rebuilt into a multi-troupe product.

- **Security:** roles no longer chosen at sign-up; tenant isolation everywhere; validated, private, attachment-only file delivery; fail-closed
  production settings; login/invite/reset throttling; POST-only logout; no plaintext credentials; `demo_veri` guarded.
- **Product:** troupes + invite codes + per-troupe roles; RSVP; rehearsal conflicts, end times, weekly series; file-aware versioning with
  restore and a word-level diff; "my lines"; character/announcement/note CRUD; crew task board; password reset, profile, account deletion;
  iCal subscription; idempotent per-recipient reminders.
- **Engineering:** 348 tests (~98 % coverage), ruff, CI (lint, migration check, tests, deploy check, Docker smoke test), Dockerfile + Compose,
  Render blueprint, env-driven settings, self-hosted assets, Turkish/English documentation.
- **UX & accessibility:** equal-width calendar and mobile agenda, visible keyboard focus on all buttons, skip link, semantic landmarks,
  custom 404/500, KVKK privacy page, no CDN calls.

## Next

| Idea | Why |
|------|-----|
| Web Push (service worker) | Reminders when the tab is closed — the current browser notifications only fire while the app is open |
| Shared rate-limit store (Redis/DB) | Make login/invite throttling global across workers |
| S3-compatible media backend | Persistent script files on hosts without a disk |
| Content-Security-Policy | Remove the few inline styles and add a strict CSP |
| REST/JSON API (+ token auth) | Mobile clients, integrations |
| Scene-aware scripts | Link rehearsals to acts/scenes and auto-suggest the cast from the characters in that scene |
| Understudies / double-casting | Multiple actors per character |
| Prop & costume inventory, budget | Grow the crew board into full production management |
| English UI (i18n) | Translate the interface; domain code stays Turkish, documented in the glossary |
| Playwright end-to-end tests | Cover the JavaScript interactions (tree filter, copy buttons) in CI |
