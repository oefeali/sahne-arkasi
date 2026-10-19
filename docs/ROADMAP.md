# Roadmap / Yol haritası

## v1.0 — shipped

The original prototype (single global troupe, self-selectable director role, no tests) was rebuilt into a multi-troupe product.

- **Security:** roles no longer chosen at sign-up; tenant isolation everywhere; validated, private, attachment-only file delivery; fail-closed
  production settings; login/invite/reset throttling; POST-only logout; no plaintext credentials; `demo_veri` guarded.
- **Product:** troupes + invite codes + per-troupe roles; RSVP; rehearsal conflicts, end times, weekly series; file-aware versioning with
  restore and a word-level diff; "my lines"; character/announcement/note CRUD; crew task board; password reset, profile, account deletion;
  iCal subscription; idempotent per-recipient reminders.
- **Engineering:** 377 tests (~98 % coverage), ruff, CI (lint, migration check, tests, deploy check, Docker smoke test), Dockerfile + Compose,
  Render blueprint, env-driven settings, self-hosted assets, Turkish/English documentation.
- **UX & accessibility:** equal-width calendar and mobile agenda, visible keyboard focus on all buttons, skip link, semantic landmarks,
  custom 404/500, KVKK privacy page, no CDN calls.

## v1.0.1 – v1.1 — shipped

- **1.0.1:** security audit — shared rate-limit store (database cache), strict Content-Security-Policy, lockout hardening, mobile fixes.
- **1.1:** scene-based rehearsal call — requirement [GR-01](REQUIREMENTS.md#gr-01--scene-based-rehearsal-call), milestone 1.
- **1.2:** troupe chat ([GR-02](REQUIREMENTS.md#gr-02--troupe-group-chat)) and installable app / PWA
  ([GR-03](REQUIREMENTS.md#gr-03--installable-mobile-app)), milestone 1 each.
- **1.3:** unread chat badge (GR-02 m2) and rehearsals that remember their scene (GR-01 m2).

## Next

Ideas become requirements in [REQUIREMENTS.md](REQUIREMENTS.md) (problem, metrics, scope, milestones) before they are planned and built.

| Idea | Why |
|------|-----|
| **In progress:** feels like a real mobile app — milestone 4 of [GR-03](REQUIREMENTS.md#gr-03--installable-mobile-app) ([plan](plans/mobil.plan.md)) | Bottom tab bar, thumb-sized targets, connection indicator, richer manifest, Lighthouse mobile ≥ 90 |
| Scene breakdown — milestone 3 of [GR-01](REQUIREMENTS.md#gr-01--scene-based-rehearsal-call) | A script page shows which characters/actors appear in which scene |
| Web Push — milestone 3 of GR-02 / GR-03 | Rehearsal reminders and chat messages when the app is closed (the service worker is already in place) |
| Android APK (Trusted Web Activity) — milestone 2 of GR-03 | An installable `.apk` built on the PWA, without the store |
| S3-compatible media backend | Persistent script files on hosts without a disk |
| REST/JSON API (+ token auth) | Mobile clients, integrations |
| Understudies / double-casting | Multiple actors per character |
| Prop & costume inventory, budget | Grow the crew board into full production management |
| English UI (i18n) | Translate the interface; domain code stays Turkish, documented in the glossary |
| Playwright end-to-end tests | Cover the JavaScript interactions (tree filter, copy buttons) in CI |
