# Requirements / Gereksinimler

Product requirements (PRDs) for upcoming features: *what* must be true and *why*. The *how* lives in the implementation plan of each
milestone. Status values: `pending` · `in-progress` · `complete`.

| ID | Requirement | Status |
|----|-------------|--------|
| [GR-01](#gr-01--scene-based-rehearsal-call) | Scene-based rehearsal call | in-progress |
| [GR-02](#gr-02--troupe-group-chat) | Troupe group chat | in-progress |
| [GR-03](#gr-03--installable-mobile-app) | Installable mobile app | in-progress |
| [GR-04](#gr-04--rehearsal-reminders-run-on-the-live-site) | Rehearsal reminders run on the live site | in-progress |

---

## GR-01 — Scene-based rehearsal call

**Özet (TR):** Yönetmen prova planlarken senaryonun bir sahnesini seçer; o sahnede konuşan karakterleri canlandıran oyuncular katılımcı
olarak otomatik işaretlenir. Yönetmen listeyi yine elle değiştirebilir. Oyuncusu atanmamış karakterler uyarı olarak gösterilir.

### Problem
Directors rehearse a play scene by scene, but the rehearsal form only offers a flat checklist of every member. To call "Act 1, Scene 2" the
director has to remember who is in that scene and tick each actor by hand — with ten or more actors it is slow and easy to forget someone,
and a forgotten actor never sees the rehearsal (only the selected cast can see it and RSVP).

### Evidence
- Assumption — needs validation via interviews with 2–3 drama-club directors (do they plan by scene? how do they pick the cast today?).
- Observation: the bundled demo plays and the "my lines" parser already structure scripts as `1. PERDE — 1. SAHNE` headings followed by
  speeches, and characters are already linked to the actors who play them — the data needed to answer "who is in this scene?" exists.

### Users
- **Primary:** the director of a troupe, planning a rehearsal for a specific scene of a script whose text is in the app.
- **Not for:** actors and crew (they don't plan rehearsals); scripts that exist only as an uploaded PDF/Word file without text.

### Hypothesis
We believe **suggesting the cast from the scene the director picks** will **make calling a scene rehearsal faster and stop actors from
being left out** for **directors**. We'll know we're right when **most new rehearsals linked to a script are created with a scene chosen
and directors rarely change the suggested ticks**.

### Success metrics
| Metric | Target | How measured |
|---|---|---|
| Rehearsals created with a scene chosen (of those linked to a script with scenes) | TBD | TBD — needs validation via usage analytics (none today) or director interviews |
| Suggested cast matches the casting, uncast characters named, for the demo plays | 100 % of scenes | Automated test against the demo scripts |
| Rehearsal form still works with JavaScript off | Yes | Automated test (form saves as before) |

### Scope
**MVP**
- On the rehearsal form, after choosing a script that has text, the director can pick one of its scenes (from the act/scene headings).
- Picking a scene ticks the actors of every character who speaks in it. Existing ticks are kept; the director can still change everything.
- The form names speaking characters of that scene who have no actor yet, so the director can fix the casting.
- Scripts without headings or without assigned actors behave exactly as today. Only the director's own troupe data is ever exposed.

**Out of scope**
- Saving the chosen scene on the rehearsal — the title/description already carries it; milestone 2.
- Scene breakdown chart (who appears in which scene) — milestone 3.
- Understudies / several actors per character — separate roadmap item.
- Reading scenes from uploaded PDF/Word files — needs document parsing; text scripts only.
- Unticking members who are not in the scene — the director may want extras (crew, assistants).

### Delivery milestones (roadmap)
| # | Milestone | Outcome | Status | Plan |
|---|---|---|---|---|
| 1 | Scene picker suggests the cast | Directors call a scene rehearsal in two clicks | complete (1.1.0) | [Sprint 1](plans/GR-01-sprint-1.plan.md) |
| 2 | Rehearsal remembers its scene | The scene shows on the rehearsal page and list; actors know what to prepare | complete (1.3.0) | [Sprint 3](plans/sprint-3.plan.md) |
| 3 | Scene breakdown | A script page shows which characters/actors appear in which scene | pending | — |

### Open questions
- [ ] Do real troupes write headings consistently (`1. PERDE — 2. SAHNE`, `İKİNCİ SAHNE`, `TABLO 3`)? Which variants must be recognised?
- [ ] Should crew members ever be suggested (e.g. a sound operator for a scene with music cues)?
- [ ] Is a scene the right unit, or do directors also call "pages 12–20" / single beats?

### Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Speaker names don't match character names (abbreviations, typos) | Medium | Wrong or missing suggestions | Same matching rule as "my lines" (already tuned); unmatched speakers are named on the form |
| Script without headings | Medium | Feature looks broken | Picker hidden for such scripts; behaviour as today |
| Very long scripts slow down the form | Low | Slower page | Text is already capped; parsing is linear and runs only for the troupe's scripts |
| Leaking another troupe's cast | Low | Privacy | Built only from the active troupe's scripts; covered by an isolation test |

---
*GR-01 status: requirements set by the maintainer (product owner) on 2026-10-19. Milestone 1 shipped in 1.1.0 (sprint review: all
acceptance checks met; open questions above still need real-director input). Milestones 2–3 pending.*

---

## GR-02 — Troupe group chat

**Özet (TR):** Her topluluğun uygulama içinde tek bir sohbet odası olur. Üyeler kısa mesaj yazar; sayfa açıkken yeni mesajlar birkaç saniye
içinde kendiliğinden gelir. Yazan kendi mesajını, yönetmen her mesajı silebilir. Ziyaretçi okur ama yazamaz.

### Problem
Troupes talk on WhatsApp groups: rehearsal questions ("I'll be 10 minutes late", "who brings the props?") live far away from the schedule,
every new member must be added by phone number (sharing private numbers with people they just met), and members who leave stay in the
group. The app has announcements, but they are one-way (director → troupe).

### Evidence
- The README's problem statement ("amateur theatre groups run on WhatsApp, Drive and spreadsheets") — the founding observation of the project.
- Request from the maintainer (2026-10-19). Assumption beyond that — needs validation via usage of the demo troupe and 2–3 real troupes.

### Users
- **Primary:** every member of a troupe (director, actors, crew) coordinating between rehearsals, mostly on a phone.
- **Not for:** private one-to-one messages; talking across troupes; guests (they may read the demo chat, never post).

### Hypothesis
We believe **a chat room inside each troupe** will **keep day-to-day coordination next to the schedule without sharing phone numbers** for
**troupe members**. We'll know we're right when **active troupes send messages every week and fewer questions arrive outside the app**.

### Success metrics
| Metric | Target | How measured |
|---|---|---|
| Weekly messages per active troupe | TBD | TBD — needs validation via usage data (none today) |
| New message visible to others while their page is open | ≤ 10 s | Browser check (polling interval) |
| Messages of another troupe readable or deletable | Never | Automated isolation tests |

### Scope
**MVP**
- One chat per troupe; members read the latest messages and send text (up to 1,000 characters).
- New messages appear without reloading while the chat is open; sending works without JavaScript too.
- The author can delete their own message; a director can delete any message in the troupe (moderation).
- Sending is rate-limited per member; guests can read but not post; deleting an account deletes its messages.

**Out of scope**
- Notifications / unread badges when the chat is closed — needs Web Push; milestones 2–3.
- Images, files, reactions, editing, threads, search — not needed to test the hypothesis.
- WebSockets — polling every few seconds is enough at troupe scale and runs on the current free host unchanged.

### Delivery milestones
| # | Milestone | Outcome | Status | Plan |
|---|---|---|---|---|
| 1 | Chat room | Members talk inside the app | complete (1.2.0) | [Sprint 2](plans/sprint-2.plan.md) |
| 2 | Unread badge | The menu (and the installed app's icon) shows that something new was said | complete (1.3.0) | [Sprint 3](plans/sprint-3.plan.md) |
| 3 | Push notifications | A message reaches members even when the app is closed | complete (unreleased; server needs `SA_VAPID_*`) | [Push](plans/push.plan.md) |

### Open questions
- [ ] Should announcements be posted into the chat automatically?
- [ ] How long should messages be kept (forever / last N months)?

### Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Polling load on the free host | Medium | Slower site | Poll every 5 s only while the page is visible; small queries (messages after the last seen id) |
| Spam or abusive messages | Low | Bad experience | Per-member rate limit; director moderation; length cap |
| Personal data in messages | Medium | Privacy (KVKK) | Visible to the troupe only; privacy page and account deletion cover messages |

---

## GR-03 — Installable mobile app

**Özet (TR):** Site telefona uygulama olarak kurulabilir (PWA): ana ekranda simge, tarayıcı çubuğu olmadan tam ekran açılış, koyu tema,
bağlantı yokken düzgün bir "çevrimdışı" sayfası. Mağaza ve ücret gerekmez; Android'de "Uygulamayı yükle" düğmesi, iPhone'da
"Paylaş → Ana Ekrana Ekle".

### Problem
Members use the app almost only on phones, but they have to open a browser and type the address — and a mistyped address (`sahne-arkası`
instead of `sahne-arkasi`) already sent users to a bare "Not Found" page. Without a home-screen icon it doesn't feel like a tool you open
every day, the browser bars waste screen space, and a lost connection shows the browser's error page.

### Evidence
- Observed 2026-10: phone visitors reported "Not Found" — caused by typing the address by hand.
- Request from the maintainer (2026-10-19): "it should be an app instead of a site".
- Request from the maintainer (2026-10-19, milestone 4): "focus on the mobile app until it reaches the level of a real mobile app, skip no
  software standard". Observation: on a phone the installed app still behaves like a website — every section is behind the hamburger menu
  (two taps, then a long list), small icon buttons are under 44 px, and a lost connection is only noticed when a page fails to load.

### Users
- **Primary:** troupe members on Android phones and iPhones who open the app several times a week.
- **Not for:** app-store distribution (Google Play needs a paid developer account, Apple a yearly fee) and native device features.

### Hypothesis
We believe **making the site installable** will **remove the "find the address" step and make it feel like an app** for **members on
phones**. We'll know we're right when **the browser's installability check passes and members open it from the home screen**.

### Success metrics
| Metric | Target | How measured |
|---|---|---|
| Installable on Android Chrome and desktop Edge/Chrome | Yes | Browser check (manifest + service worker recognised, install offered) |
| Offline navigation shows the app's offline page | Yes | Browser check with the server stopped |
| Private pages stored on the device | None | Service-worker rules + automated test of the offline page |
| Members opening from the home screen | TBD | TBD — needs validation via a launch marker or interviews |
| Main sections reachable in one tap on a phone (Panel, Takvim, Provalar, Sohbet, Daha fazla) | 5 of 5 | Automated test (bottom tab bar rendered for members) + browser check at 375 px |
| Interactive targets in the bottom bar, header and forms on a phone | ≥ 44 × 44 px | Browser check (computed size) at 375 px |
| Form fields that make iOS zoom in (font-size < 16 px) on a phone | 0 | CSS rule + browser check |
| Lighthouse mobile — Performance / Accessibility / Best practices | ≥ 90 each | Lighthouse (mobile preset) on the public home page and the panel |
| Accessibility on the pages touched | WCAG 2.2 AA | Labels, focus visible, contrast ≥ 4.5:1, `aria-current` on the active tab; browser check |
| Connection lost / restored while a page is open | Announced within 1 s | Browser check (`offline` / `online` events, `role="status"`) |
| Animations with `prefers-reduced-motion: reduce` | None | CSS rule + browser check |

### Scope
**MVP**
- Web app manifest (name, icons, dark theme colours, standalone display) and app icons generated from the logo.
- A service worker: static files cached for speed, pages always fetched live, an offline page when there is no connection.
- An "install the app" button where the browser supports it; a short hint for iPhone (Share → Add to Home Screen).

**Milestone 4 — feels like a real mobile app** (no new dependency)
- Bottom tab bar on phones for members of a troupe: Panel, Takvim, Provalar, Sohbet (with the unread badge), Daha fazla (opens the full
  menu). Active tab marked (`aria-current="page"`), safe-area insets respected (`env(safe-area-inset-*)`, `viewport-fit=cover`), content
  never hidden behind the bar. Desktop layout unchanged.
- Touch targets ≥ 44 px; inputs at 16 px on phones; correct `inputmode` / `autocomplete` / `enterkeyhint` on form fields.
- Connection indicator: a status line when the connection drops and when it returns.
- Manifest: `shortcuts` (Takvim, Provalar, Sohbet), `display_override`, `categories`, `screenshots` (narrow + wide), `launch_handler`.
- In-app install invite (dismissible, remembered per device) instead of the footer-only button; iOS "Add to Home Screen" hint near it.
- Tap feedback (`:active`), no grey tap flash, `prefers-reduced-motion` honoured, `theme-color` for light and dark.
- Mobile performance: Lighthouse mobile ≥ 90 for performance, accessibility and best practices.

**Out of scope**
- Store listings and a native wrapper — an Android APK (Trusted Web Activity) can be built on top of this later; milestone 2.
- Offline access to data / sync — pages contain private data and are never stored on the device. Keeping "the last pages you saw"
  offline is an open question (see below), not part of milestone 4.
- Push notifications — milestone 3 (shared with GR-02).
- Milestones 2–3 need new downloads (Bubblewrap/JDK/Android SDK; `pywebpush`) — they wait for the maintainer's approval
  ([plan](plans/mobil.plan.md), section "İndirme onayı bekliyor").

### Delivery milestones
| # | Milestone | Outcome | Status | Plan |
|---|---|---|---|---|
| 1 | Installable web app | Home-screen icon, full-screen launch, offline page | complete (1.2.0) | [Sprint 2](plans/sprint-2.plan.md) |
| 2 | Android APK (TWA) | An installable `.apk` file without the store | complete (unreleased; APK 1.0.0 built and verified, not yet run on a phone) | [Android](plans/android.plan.md) |
| 3 | Push notifications | Rehearsal reminders and chat messages while the app is closed | complete (unreleased; reminders scheduled by [GR-04](#gr-04--rehearsal-reminders-run-on-the-live-site)) | [Push](plans/push.plan.md) |
| 4 | Feels like a real mobile app | One-tap sections, thumb-sized targets, connection indicator, richer manifest, Lighthouse ≥ 90 | complete (unreleased) | [Mobil](plans/mobil.plan.md) |

### Open questions
- [ ] Is an APK needed at all once members can install from the browser?
- [ ] Should the last few pages a member saw be readable offline? It conflicts with "private pages are never stored on the device"
  (shared phones) — needs the maintainer's decision; until then only the app shell is cached.
- [ ] Which four sections belong in the bottom bar for crew members (who rarely use the calendar)? Assumption: the same for everyone.

### Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Members see an old version after a deploy | Medium | Confusing UI | Cache name changes with every static-file change; static file names are content-hashed |
| Private data left on a shared phone | Low | Privacy | Only static files and the offline page are cached, never pages |
| iPhone has no install prompt | High | Fewer installs on iOS | Visible "Share → Add to Home Screen" hint on iPhone |
| Bottom bar covers page content or the iPhone home indicator | Medium | Buttons unreachable | Body padding = bar height + `env(safe-area-inset-bottom)`; browser check at 375 px |
| Two menus (top + bottom) confuse screen-reader users | Low | Accessibility | Distinct `aria-label`s; bottom bar hidden on wide screens, so only one is present at a time |

---

## GR-04 — Rehearsal reminders run on the live site

**Özet (TR):** Prova hatırlatmaları (e-posta + bildirim) canlı sitede gerçekten gitsin. Render'ın ücretsiz planında zamanlanmış görev
(Cron Job) yok; bu yüzden GitHub Actions saatte bir, gizli bir anahtarla korunan `/zamanlayici/hatirlat/` adresine POST eder ve site
`prova_hatirlat` komutunu çalıştırır.

### Problem
`python manage.py prova_hatirlat` sends e-mail and push reminders, but nothing runs it on the live site: Render Cron Jobs are a paid
feature and the free web service has no scheduler. Members therefore never get a reminder, and the push milestone of GR-03 is only
half useful.

### Success metrics
| Metric | Target | How measured |
|---|---|---|
| Reminder runs on the live site | Hourly (GitHub may delay a run by some minutes) | Workflow run log shows the command's summary line |
| Same person reminded twice for one rehearsal | 0 | Test: two calls to the endpoint send one e-mail |
| Calls without the right secret that run the command | 0 | Tests: missing / wrong token → 403, GET → 405, setting empty → 404 |

### Scope
**MVP**
- `POST /zamanlayici/hatirlat/` with `Authorization: Bearer <SA_ZAMANLAYICI_ANAHTARI>`; compared in constant time; 404 while the
  setting is empty; POST only; at most 10 calls per IP per hour. It runs the same `prova_hatirlat` command and returns its summary.
- `.github/workflows/hatirlat.yml`: hourly `schedule` plus a manual run; the token is a GitHub Actions secret, never in the repo.

**Out of scope**
- A paid Render Cron Job or an external cron service — both work with the same endpoint if the project moves later.
- Exact-minute delivery: the 24-hour window makes a late hourly run harmless.

### Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The token leaks | Low | Someone triggers the (idempotent) reminder run | No data returned except counts; rate limit; rotate the secret in both places |
| GitHub pauses scheduled workflows after 60 days without repository activity | Medium | Reminders stop silently | Documented; re-enable from the Actions tab or push any commit |
| The free instance is asleep when the call arrives | High | First call waits ~1 min | `curl --max-time 120` with retries |
