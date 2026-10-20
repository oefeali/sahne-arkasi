# Plan: A calmer interface

**Source PRD**: [GR-05](../REQUIREMENTS.md#gr-05--a-calmer-interface) milestone 1
**Complexity**: Medium (templates, `style.css`, a few lines of `main.js`; no model, query or migration change, no new dependency)

**Sprint goal:** every page says one thing first. Repeated information, badge clutter and engraved capitals in running text go;
the Playbill look and every feature stay, each hidden element with a named new place.

## Principles (every page)
1. **Say it once.** A fact appears once per screen; the full picture lives on the detail page.
2. **One brass button per view** (DESIGN.md's Footlight Rule, now enforced). Every other action is a quiet text/ghost button, or sits
   in the avatar menu or a native `<details>` (works without JavaScript, CSP-safe).
3. **Cinzel marks hierarchy only:** the wordmark, page overlines, the primary brass button, table and calendar heads, the ticket date
   badge. Secondary buttons, badges, chips, form labels, nav links, the footer and the RSVP tiles use Inter in sentence case. Content
   (titles, venues, dates) is never set in capitals. Overline tracking 0.34em → 0.22em.
4. **One signal per state:** "soon" = the crimson left rule only (no *YAKINDA* badge); a countdown only for the next rehearsal and on the
   rehearsal page; an RSVP marker only where the actor still has to answer.
5. **Disclose, don't delete:** a `<details>` the server opens when a field inside has a value or an error.
6. **Calmer scale, more air:** page titles `display-6` everywhere, section headings without decorative icons, section gaps of 3rem,
   no cards inside cards, ◆ dividers only between page-level sections, no hover lift on things that are not links.

## Inventory and changes, page by page
Measured in the browser on the demo (2026-10-20, 375 px and 1280 px, dark, director/guest and actor).

| Page | Competes for attention today | Change | Where it lives now |
|---|---|---|---|
| **All pages** (base) | Login modal *Prova Hatırlatması* covers the phone screen once per session; guest banner 3 lines (~110 px) on phones; 7 nav links in tracked Cinzel caps with icons stacked over labels at 1280 px; footer tagline in caps | Modal and `otomatikHatirlatma()` removed; guest banner one line on phones (*Ziyaretçi modu · salt okunur* + *Hesap aç*), full sentence from 768 px; nav links Inter, icons only in the phone menu; footer Inter | Upcoming rehearsals → bell (badge, list, countdown) on every page + the panel card; browser/push notifications unchanged (`yaklasan-prova-veri` stays) |
| **Panel** | Next rehearsals 4× (modal, red box with caps chips, bell, list) + a 5th time as a stat; 4 header buttons; 4 stat tiles that lift on hover but are not links; *YAKINDA* badge + countdown + repeated script name on every row; 3 announcement cards. Actor: extra "2 provaya yanıt vermedin" box; two badges squeeze titles to one word per line and push the page 9 px past 375 px | Overline (troupe) + greeting + one brass *Prova planla* (director only). One quiet summary line of links replaces the tiles (*7 prova · 3 senaryo · 14 karakter · 15 üye*). A **Sıradaki prova** card (countdown; actor: own answer or *Yanıt ver*), then up to 3 compact rows (date badge, title, time · venue; actor: *Yanıt bekliyor* only when unanswered). Pending count in the section heading. Announcements: latest 2 as rows in one panel; *Görevlerim* / *Karakterlerim* as compact rows | Create script/announcement/task → avatar menu (already there); chat → nav and bottom tab with the unread badge; counts → summary line and each section page; everything else → *Provalar*, *Duyurular* |
| **Takvim** | *Liste*, *Önceki*, *Bugüne dön*, *Sonraki* and the legend in caps | Secondary buttons Inter; legend as plain small text with swatches; overline kept (it labels the month title) | — |
| **Provalar** | *YAKINDA* badge, letter avatars (A B C D) for the cast, countdown on every row, *Tamamlandı* badge on every past row | The panel's compact row (shared partial `_prova_satiri.html`), cast as *4 kişi*, no countdown or badge; past rows without badge; *Takvim* as a quiet button | Names and answers → rehearsal page; countdown → rehearsal page; "soon" → crimson rule (+ visually hidden "yakında") |
| **Prova detay** | Overline + *YAKINDA* + crimson countdown box + 3 caps chips (date, time, venue) + 3 ◆ dividers; the actor's RSVP sits below description and script; current answer shown twice; cast: 4 summary badges plus a badge and `@username` per person; *Düzenle*/*Sil* as boxed buttons | Title, one meta line (date · time · venue) with the countdown as quiet text; **actor's RSVP right under it** (the selected tile is the current answer); description and script separated by space; director's *Düzenle* / *Sil* as text actions by the title; cast summary one line (*2 katılıyor · 1 belki · 1 katılamıyor · 0 bekleniyor*), per person name, note and status as coloured text | `@username` → members page |
| **Prova formu** | A multi-line `{# … #}` comment is **printed as text** (live bug); overline; long helpers; *İptal* wraps to "İPTA L" at 375 px | `{% comment %}`; no overline; shorter helpers; *Açıklama* and *Haftalık tekrar* under *Daha fazla seçenek* (open when filled or invalid); *İptal* as a text button | — |
| **Senaryolar** | Gold icon tile, caps version chip and an *Oku* button on every card | The title link covers the card (stretched link), version as muted text, summary clamped to 2 lines | — |
| **Senaryo detay** | Five equal buttons (*Repliklerim*, *Sürüm geçmişi*, *Düzenle*, *Sil*, file); *Oyun metni* heading over the drop cap | *Repliklerim* (outline) + text links *Sürüm geçmişi · Dosya · Düzenle · Sil*; the drop cap opens the text | — |
| **Repliklerim** | Two caps chips with counts; the empty state says *Sağdan* although the picker is below on phones | Counts as one muted line; copy *Listeden bir karakter seç*; shorter tip | — |
| **Sürümler / Karşılaştırma** | Three-line helper; *güncel* badge; caps chips | One-line helper; *güncel* as muted text; chips Inter | — |
| **Karakter ağacı** | Lead paragraph; *Dalları daralt* + *Hepsini aç*; a "0" note chip and an arrow on every card | No lead (the search placeholder says it); one toggle button (small `main.js` change); note count as text only when > 0 | Notes → character page |
| **Karakter detay** | 80 px avatar; four stacked buttons; note form always open; *0 NOT* chip | 56 px avatar; *Repliklerini gör* + text links; form inside *Not ekle* (open when there are no notes or on error); count in the heading | — |
| **Görevler** | 8 caps filter chips wrap to 3 rows on phones + a separate *Yalnızca benimkiler* button; every card: caps category badge, 2 move buttons, edit, delete | Chips Inter in one row that scrolls sideways on phones, *Benimkiler* as a chip; card: category as muted meta text, one **next step** button (*Yapılacak → Devam ediyor → Tamamlandı*, *Yeniden aç*), the other move + *Düzenle* + *Sil* in a *⋯* `<details>` (≥ 44 px) | Other moves, edit, delete → *⋯* on the card |
| **Duyurular** | Overline repeats the troupe name | No overline; rest unchanged | — |
| **Sohbet** | Overline + title take ~80 px above the log on phones | Title only (smaller); the log gets the height | — |
| **Profil** | Four cards, long helper, separate *Güvenlik* and *Hesabı sil* cards | Calendar card with one-line helper; *Güvenlik* + *Hesabı sil* merged into *Hesap* (*Parolamı değiştir* · *Hesabımı sil* in crimson text) | — |
| **Topluluk ayarları** | 15 rows × (select + caps *KAYDET* + icon); edit form and leave card always open | *Kaydet* as a small quiet Inter button; *Topluluk bilgileri* and *Topluluktan ayrıl* inside `<details>` (danger zone); invite code stays open | Edit/leave → the two disclosures |
| **Ana sayfa** (public) | Three hero buttons incl. *Giriş yap* already in the header; feature cards with 52 px gold tiles stack tall on phones | Two hero buttons (*Topluluğunu kur*, *Ziyaretçi olarak gez*); feature icons inline and small; badges in the example card Inter | Login → header button |
| **Giriş / Kayıt** | Overline + subtitle + ◆ divider | Title only + hairline | — |

## Backlog
One small commit each; markup and CSS contracts test-first (string checks as in `tests/test_uygulama.py`, new `tests/test_sadelik.py`).

- [x] 1. Rehearsal form prints a template comment. Done when: test asserts the rendered form has no `{#`.
- [x] 2. Type voices in `style.css` (principle 3) and overline tracking. Done when: CSS tests (no `text-transform: uppercase` on `.btn`,
  `.badge`, `.sa-chip`, `.form-label`, nav links, footer; Cinzel kept on `.btn-gold`/`.btn-primary`, `.sa-overline`, `.sa-thead th`,
  `.sa-cal-head`); contrast test covers any new text colour.
- [x] 3. Reminders once: remove the modal and `otomatikHatirlatma()`. Done when: tests — no `hatirlatmaModal`, bell still lists the
  rehearsal, `yaklasan-prova-veri` still embedded.
- [x] 4. Guest banner one line on phones, nav icons only in the phone menu. Done when: `test_ziyaretci` stays green; touch targets ≥ 44 px.
- [x] 5. Panel + shared `_prova_satiri.html`. Done when: tests — one `btn-gold` in `<main>`, no `sa-stat`/`sa-alert-reminder`, summary
  links rendered, exactly one countdown in `<main>`, create links still in the avatar menu; actor: *Yanıt bekliyor* only on unanswered rows.
- [x] 6. Provalar list and rehearsal page (RSVP first for actors, cast as text). Done when: tests for order and the removed badges.
- [x] 7. Rehearsal form disclosure and calendar legend. Done when: test — the disclosure is open when `aciklama` has a value or an error.
- [x] 8. Script pages (list, detail, my lines, versions, diff).
- [x] 9. Character tree and character page (+ single toggle in `main.js`).
- [x] 10. Task board (next step + *⋯*). Done when: tests — edit/delete links still rendered for the director, one move button outside `<details>`.
- [x] 11. Announcements, chat, profile, troupe settings.
- [x] 12. Public pages (home, login, sign-up).
- [x] 13. Docs: DESIGN.md (type voices, Footlight Rule), CHANGELOG (Unreleased), README rows and screenshots (02, 10, 12), ARCHITECTURE
  UI notes; GR-05 status.

## Verification
- `python -m pytest -q` green with coverage not below the starting value; `python -m ruff check .` clean.
- Browser, own preview (port 8030, scratch SQLite, guest mode): every page at 375 px and 1280 px as director, actor and guest; no console
  errors; `scrollWidth` = viewport width; new controls (*⋯*, chips, text buttons) ≥ 44 px on phones; the service worker cache cleared
  after CSS edits.
- Lighthouse mobile on `/` and `/panel/`: accessibility 100, best practices 100.
- Metrics from GR-05 re-measured; before/after screenshots in the PR.

## Result (2026-10-20)
- Plan approved with the defaults (no reminder dialog, one summary line instead of the stat tiles, Cinzel for hierarchy only).
- Deviations: the summary line leaves out the upcoming-rehearsal count, which already sits in *Tüm provalar (N)* under the list (say
  it once). A browser sweep at 375 px found older tap targets under 44 px (text buttons, agenda entries, tree headings, announcement
  and chat icons); they were fixed in an extra commit. The unused `durum_rozet` filter was removed.
- Measured on the demo at 375 px: director panel Cinzel-capitals elements 23 → 7, actor panel 19 → 5; countdowns 5 → 1; badges
  4–6 → 0; panel height 2706 → 1686 px (actor 2531 → 1676 px); no page overflows at 375 px or 1280 px; at most one brass button per
  page; no console errors on the panel, rehearsal form, character tree and chat. Lighthouse mobile: `/` 100/100/100 (accessibility,
  best practices, SEO), `/panel/` accessibility 100, best practices 100 (SEO 63 by design: app pages are `noindex`).
- Tests: 760 passed, coverage unchanged at 99 %; `ruff check .` clean. Before/after screenshots: `docs/img/gr05/`.
- Not done here: the README screenshots in `docs/img/01-…13-` date from 2026-10-03 and predate both the mobile milestone and this
  change; regenerating them with `scripts/ekran_goruntuleri.py` is a separate step.
