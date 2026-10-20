# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

Installable as a PWA and as an Android APK (Trusted Web Activity wrapping the same site); both are the web product, not a native design language.

## Users

Independent theatre troupes and university drama clubs, amateur and volunteer-run, who today coordinate through WhatsApp, Drive and Excel.

Two primary seats with **equal priority**:

- **Director (yönetmen):** plans rehearsals (date, time range, venue, cast, scene), manages the troupe, its members and roles, maintains the versioned script, assigns characters, and follows who is coming.
- **Actor (oyuncu):** answers rehearsal RSVPs, knows which scene to prepare, studies their own lines with cue lines, follows the troupe chat and reminders. Much of this happens on a phone between classes, work and rehearsals.

Secondary seat: **crew (teknik ekip)**, who track costume, set, light, sound and prop tasks on the crew board.

Current audience while the product has no users: **demo visitors** (a troupe considering it, a reviewer, a recruiter) exploring the read-only "Ziyaretçi olarak gez" mode on the public demo.

## Product Purpose

Sahne Arkası replaces the scattered WhatsApp/Drive/Excel setup with one place that models a troupe the way a director thinks about it: cast, rehearsals, a script that keeps changing, characters, and a crew.

Status: no real users yet. It is an open-source product with a public demo (sahne-arkasi.onrender.com). Success right now means the demo convinces a visitor in a few minutes and the product wins its first real troupe.

## Positioning

Generic tools (Slack, Trello, Notion) do not speak the language of theatre. Sahne Arkası works in the troupe's own units, and its mechanisms come from the script itself:

- The script text is parsed into speeches, so an actor sees only **their own lines, each with its cue line**, plus a memorisation mode.
- Picking "1. Perde — 2. Sahne" when planning a rehearsal **calls the actors of the characters who speak in that scene**, and names characters who have no actor yet.
- Every save of the script (text and file) is a version, with a **word-level diff** and restore that never loses history.
- One person can be director in one troupe and actor in another; roles are per troupe.

## Operating Context

- Rehearsal rituals: scene-by-scene rehearsals called from act/scene headings (`1. PERDE — 1. SAHNE`), RSVP as *katılıyorum / belki / katılamıyorum* with an optional note, weekly series, venue and cast conflict checks.
- Script work: scripts arrive as text or as uploaded PDF/Word files; only text scripts can be parsed into lines and scenes.
- Crew work: a kanban-style board by department with owner, due date and overdue highlighting.
- Communication: a per-troupe chat with unread badge, in-app alerts, browser notifications, per-recipient email reminders that never repeat, and a private iCal feed for Google/Apple/Outlook calendars.
- Joining: members join a troupe with an invite code; the director assigns roles (roles are never self-selected at sign-up).
- Hosting: the public demo runs on free hosting, so the first open after idle can take about a minute, and demo data is rebuilt on each start.

## Capabilities and Constraints

- Multi-troupe tenancy: every query derives from the active troupe; cross-troupe access is prevented by design and covered by tests.
- Features: troupes and invite codes, rehearsal calendar (monthly view, mobile agenda) with RSVP, scene-based call, versioned script with diff and restore, "Repliklerim", character tree (play → group → character, shared or private notes), crew board, reminders and iCal, troupe chat, read-only visitor mode, account management including self-service deletion.
- Server-rendered Django templates, no SPA and no build step; vanilla JavaScript on top of Bootstrap 5.
- All assets are self-hosted: no CDN calls. A strict Content-Security-Policy is enforced.
- Core forms must keep working with JavaScript off (progressive enhancement).
- On phones, members get a bottom tab bar (Panel, Takvim, Provalar, Sohbet, Daha fazla); personal pages are never cached on the device.
- Domain terms stay Turkish in code and are documented in the glossary in `docs/ARCHITECTURE.md`.
- Open / undecided: the English UI is not built yet; scene breakdown (who appears in which scene), Web Push, understudies/double-casting, prop and costume inventory, and a REST API are roadmap items, not shipped capabilities.

## Brand Commitments

- Name: **Sahne Arkası** ("backstage"). In URLs and package names it is written with a dotless i: `sahne-arkasi`.
- Logo: `docs/img/logo.svg` and `sahne/static/sahne/img/logo.svg`; app icons in `sahne/static/sahne/img/`.
- **Bilingual from the start:** Turkish and English are both first-class interface languages. Today the UI is Turkish only; new work must not hard-code a single language or assume Turkish text lengths.

## Evidence on Hand

- Public read-only demo: sahne-arkasi.onrender.com ("Ziyaretçi olarak gez").
- Screenshots: `docs/img/01-ana-sayfa.png` through `docs/img/12-mobil-panel.png`, plus PWA install screenshots in `sahne/static/sahne/img/`.
- Demo plays are original, fictional texts written for this project (`sahne/demo_icerik.py`).
- Engineering proof: 377 tests (~98 % coverage), CI, MIT license, security audit (`docs/SECURITY_AUDIT.md`).
- Product docs: `docs/REQUIREMENTS.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`.
- **Absent, never fabricate:** real troupes or users, testimonials, usage numbers or analytics, director interviews (still listed as pending validation), press, pricing.
- The visual system lives in `sahne/static/sahne/css/style.css` and is recorded in `DESIGN.md`, not here.

## Product Principles

1. **Speak theatre, not project management.** Use the troupe's own units and words (perde, sahne, kadro, prova, replik, çağrı) and build features from the script and the cast, not from generic tasks.
2. **Two first-class seats.** The director planning and the actor preparing get equal care; neither is a reduced view of the other.
3. **Both languages are first-class.** Design every screen for Turkish and English from the start, even before the English UI ships.
4. **The demo is the pitch.** With no users yet, the product earns trust by being explorable in minutes, never through invented social proof.
5. **Protect the troupe's data and devices.** Tenant isolation, KVKK privacy, self-hosted assets and progressive enhancement are part of the product, not implementation details.

## Accessibility & Inclusion

- Target: WCAG 2.2 AA on every page touched (labels, visible focus, contrast ≥ 4.5:1, `aria-current` on the active tab).
- Already in place and to be kept: skip link, semantic landmarks, visible keyboard focus on all buttons, `prefers-reduced-motion: reduce` disables transitions and animations, safe-area insets on phones, label-in-name on icon controls.
