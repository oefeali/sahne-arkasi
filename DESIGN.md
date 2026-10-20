---
name: Sahne Arkası
description: Prova ve prodüksiyon yönetimi, oyularak basılmış bir tiyatro afişi gibi giydirilmiş.
colors:
  brass-footlight: "#c9a24b"
  brass-glow: "#e6cf95"
  brass-dim: "rgba(201, 162, 75, 0.30)"
  curtain-crimson: "#8c1d2c"
  crimson-bright: "#b8313f"
  crimson-text: "#e0646f"
  cue-green: "#6fbf73"
  wings-ink: "#0c0a0d"
  wings-ink-deep: "#110e13"
  house-surface: "#16121a"
  house-surface-raised: "#1c1722"
  blackout-ink: "#08070a"
  playbill-paper: "#efe7d6"
  script-paper: "#e3d8c4"
  programme-muted: "#9c9285"
  gilt-hairline: "rgba(201, 162, 75, 0.22)"
  paper-hairline: "rgba(239, 231, 214, 0.08)"
typography:
  display:
    fontFamily: "'Cormorant Garamond', 'Cormorant Yedek', Georgia, serif"
    fontSize: "calc(1.525rem + 3.3vw)"
    fontWeight: 600
    lineHeight: 1.04
    letterSpacing: "0.01em"
  headline:
    fontFamily: "'Cormorant Garamond', 'Cormorant Yedek', Georgia, serif"
    fontSize: "calc(1.375rem + 1.5vw)"
    fontWeight: 700
    lineHeight: 1.04
    letterSpacing: "0.01em"
  title:
    fontFamily: "'Cormorant Garamond', 'Cormorant Yedek', Georgia, serif"
    fontSize: "calc(1.275rem + 0.3vw)"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.01em"
  body:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  reading:
    fontFamily: "'Crimson Pro', Georgia, serif"
    fontSize: "1.12rem"
    fontWeight: 400
    lineHeight: 1.85
  button:
    fontFamily: "Cinzel, Georgia, serif"
    fontSize: "0.78rem"
    fontWeight: 600
    letterSpacing: "0.16em"
  action:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "0.9rem"
    fontWeight: 600
    letterSpacing: "0.01em"
  label:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "0.9rem"
    fontWeight: 600
  overline:
    fontFamily: "Cinzel, Georgia, serif"
    fontSize: "0.7rem"
    fontWeight: 600
    letterSpacing: "0.22em"
rounded:
  none: "0px"
  hairline: "2px"
  sm: "3px"
spacing:
  "1": "0.25rem"
  "2": "0.5rem"
  "3": "1rem"
  "4": "1.5rem"
  "5": "3rem"
  hero: "clamp(2.4rem, 6vw, 4.6rem)"
components:
  button-primary:
    backgroundColor: "{colors.brass-footlight}"
    textColor: "{colors.blackout-ink}"
    typography: "{typography.button}"
    rounded: "{rounded.none}"
    padding: "0.7rem 1.5rem"
  button-primary-hover:
    backgroundColor: "{colors.brass-glow}"
    textColor: "{colors.blackout-ink}"
  button-outline:
    backgroundColor: "transparent"
    textColor: "{colors.brass-footlight}"
    typography: "{typography.action}"
    rounded: "{rounded.none}"
    padding: "0.7rem 1.5rem"
  button-outline-hover:
    backgroundColor: "{colors.brass-footlight}"
    textColor: "{colors.blackout-ink}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.playbill-paper}"
    typography: "{typography.action}"
    rounded: "{rounded.none}"
    padding: "0.7rem 1.5rem"
  button-danger:
    backgroundColor: "transparent"
    textColor: "{colors.crimson-text}"
    typography: "{typography.action}"
    rounded: "{rounded.none}"
    padding: "0.7rem 1.5rem"
  button-danger-hover:
    backgroundColor: "{colors.curtain-crimson}"
    textColor: "#ffffff"
  button-text:
    backgroundColor: "transparent"
    textColor: "{colors.brass-footlight}"
    typography: "{typography.action}"
    padding: "0.3rem 0"
  input:
    backgroundColor: "rgba(255, 255, 255, 0.025)"
    textColor: "{colors.playbill-paper}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "0.65rem 0.9rem"
  card:
    backgroundColor: "{colors.house-surface}"
    textColor: "{colors.playbill-paper}"
    rounded: "{rounded.sm}"
  chip:
    backgroundColor: "rgba(201, 162, 75, 0.07)"
    textColor: "{colors.brass-glow}"
    typography: "{typography.label}"
    rounded: "{rounded.hairline}"
    padding: "0.3rem 0.65rem"
  chip-active:
    backgroundColor: "{colors.brass-footlight}"
    textColor: "{colors.blackout-ink}"
  avatar:
    backgroundColor: "{colors.brass-footlight}"
    textColor: "{colors.blackout-ink}"
    rounded: "{rounded.hairline}"
    size: "40px"
  date-badge:
    backgroundColor: "{colors.blackout-ink}"
    textColor: "{colors.brass-footlight}"
    rounded: "{rounded.hairline}"
    width: "66px"
  tab-bar:
    backgroundColor: "{colors.house-surface}"
    textColor: "{colors.programme-muted}"
    height: "56px"
---

# Design System: Sahne Arkası

## Overview

**Creative North Star: "The Engraved Playbill" (Oyma Afiş)**

Every screen is a playbill pulled from an engraver's press and hung in the wings: near-black warm ink, brass lettering cut in capitals, thin gilt frames, and ticket stubs with chamfered corners. The interface is elegant, dramatic and handmade. Ornament is real but small (registration marks, a ◆ divider, a row of marquee bulbs), so the theatre lives in the details while rehearsal planning stays fast to scan.

The system is dark only (`color-scheme: dark`). The page is a dim house with a warm spotlight falling from above and a faint red glow from the curtain below, laid over a barely visible 26px print grid. Surfaces sit on that ground as framed panels, separated by gilt hairlines and tone rather than by heavy shadows. Brass is the light on this stage: it picks out what to read first and what to act on.

The look is built on Bootstrap 5 and re-dressed through `--sa-*` custom properties in `sahne/static/sahne/css/style.css`; every font and icon is self-hosted.

**Key Characteristics:**
- Warm near-black ground with spotlight and curtain-glow gradients.
- Brass (#c9a24b) as the single light source; crimson only for urgency, destruction and privacy.
- Four type voices: Cinzel engraves, Cormorant announces, Crimson Pro is read, Inter runs the interface.
- Square cuts everywhere: 0–3px corners, 10px ticket chamfers on the primary action.
- Depth from gilt hairlines over tonal gradients, with one soft ambient shadow.

## Colors

A warm ink-and-brass palette: one metallic light, one curtain red, and paper-toned text on a near-black house.

### Primary
- **Brass Footlight** (`brass-footlight`): the light source. Filled on the one primary action per view, the active chip, avatars and the character-tree root; as text on overlines, form labels, table heads, links, active nav and tab items, stat numbers and date-badge days; as the 2px focus outline.
- **Brass Glow** (`brass-glow`): the lit state of brass. Primary button hover, chip text, branch headings, the focus ring on chamfered buttons.
- **Brass Dim** (`brass-dim`): unlit brass. Registration corners, tree connectors, outline-button border, the resting left accent on character and task cards.

### Secondary
- **Curtain Crimson** (`curtain-crimson`): the house curtain. Fill on destructive-button hover, left border on private notes, the curtain glow at the bottom of the page.
- **Crimson Bright** (`crimson-bright`): urgency borders. Overdue tasks, conflict boxes (dashed), imminent calendar events, the danger avatar.
- **Crimson Text** (`crimson-text`): crimson that can carry text on dark (≥ 4.5:1). Destructive-button labels and `.text-crimson`.

### Tertiary
- **Cue Green** (`cue-green`): the only green. The selected "Katılıyorum" RSVP border and added text in script diffs (with pale #cfe9c4 text on a 16% green wash).

### Neutral
- **Wings Ink** (`wings-ink`): the page ground, navbar glass (90% opacity) and theme colour.
- **Wings Ink Deep** (`wings-ink-deep`): the lower stop of every surface gradient and calendar cells.
- **House Surface** (`house-surface`): the top stop of card and panel gradients; the bottom tab bar.
- **House Surface Raised** (`house-surface-raised`): modals, dropdowns, branch headings, character and task cards.
- **Blackout Ink** (`blackout-ink`): text on brass fills, ticket date badges, calendar heads, out-of-month days.
- **Playbill Paper** (`playbill-paper`): primary text and headings.
- **Script Paper** (`script-paper`): long reading text (script body, legal pages), a touch dimmer than UI text.
- **Programme Muted** (`programme-muted`): metadata, placeholders, inactive nav and tabs, stage directions.
- **Gilt Hairline** (`gilt-hairline`): every 1px border and divider; Bootstrap's border colour.
- **Paper Hairline** (`paper-hairline`): the resting left rule on other characters' lines.

### Named Rules
**The Footlight Rule.** Brass is light, not paint. It appears as text, hairlines and focus, and as a solid fill only on the primary action, the active chip, avatars and the tree root. One filled brass button per view.

**The Curtain Rule.** Crimson means time pressure, destruction or privacy: soon, overdue, conflicts, delete, private notes. It is never decorative.

**The Contrast Floor Rule.** Crimson text on dark is always Crimson Text (#e0646f); Curtain Crimson and Crimson Bright carry fills and borders, never body text.

## Typography

**Display Font:** Cormorant Garamond (with the metric-matched Georgia fallback "Cormorant Yedek", then Georgia)
**Body Font:** Inter (with system-ui)
**Label Font:** Cinzel (with Georgia)
**Reading Font:** Crimson Pro (with Georgia)

**Character:** An engraver's capitals over a high-contrast Garamond, with a bookish serif for the script and a neutral sans doing the everyday work. Theatre on the surface, a working tool underneath.

### Hierarchy
- **Display** (600, 4rem at ≥ 1200px, fluid below, line-height 1.04): the landing-page hero headline only.
- **Headline** (700, 2.5rem at ≥ 1200px, fluid below, line-height 1.04): page titles under an overline (Provalar, Senaryolar, the dashboard greeting at 3rem).
- **Title** (700, 1.5rem at ≥ 1200px, line-height 1.2): section headings inside a page, usually led by a brass Bootstrap icon; character names on cards at 1.2rem.
- **Body** (400, 1rem, line-height 1.5): interface text, form values, metadata, chat.
- **Reading** (400, 1.12rem, line-height 1.85, max 64ch): script text and legal pages; actor lines at 1.14rem/1.7. Script bodies open with a 3.2rem brass Cormorant drop cap.
- **Button** (Cinzel 600, 0.78rem, tracking 0.16em, uppercase): the one primary (brass) button per view; 0.68rem small, 0.84rem large.
- **Action** (Inter 600, 0.9rem, sentence case): every other button and text action; 0.85rem small, 1rem large.
- **Label** (Inter 600, 0.9rem, sentence case): form labels in brass; chips and badges use Inter at 0.75–0.82rem, nav links Inter 500 at 0.92rem. Column and branch headings stay in Cinzel capitals because they mark hierarchy.
- **Overline** (Cinzel 600, 0.7rem, tracking 0.22em, uppercase): a brass kicker only where it adds context (the troupe on the panel, the month on the calendar, *Sıradaki prova*, *Ezber modu*); never a repeat of the page title.

Numbers that matter (stats, date days, step numbers, error codes) are set in Cormorant in brass.

### Named Rules
**The Four Voices Rule.** Cinzel engraves hierarchy (the wordmark, overlines, the primary button, table and calendar heads, column and branch headings, the date badge), Cormorant announces (headings and key numbers), Crimson Pro is read (scripts, lines, legal text), Inter runs the interface (every other button, label, badge, chip, nav link and the footer). A voice never takes another's job.

**The Engraver's Tracking Rule.** Cinzel is always uppercase and tracked between 0.06em and 0.22em. Never set Cinzel in sentence case, in running text or on content such as titles, venues and dates.

**The Dotted İ Rule.** Uppercase Cinzel depends on the page language: Turkish "i" must become "İ" and English "i" must become "I". Every language version sets its own `lang` attribute, and labels are designed with room for both Turkish and English lengths.

## Layout

Bootstrap's container and 12-column grid set the frame (960px at `lg`, 1320px at `xxl`), with Bootstrap's spacing scale (0.25 / 0.5 / 1 / 1.5 / 3rem) for rhythm. Pages open with a headline and actions aligned right (an overline only where it adds context); content follows in framed panels with roughly 1rem of internal padding. The landing hero uses fluid padding (`clamp(2.4rem, 6vw, 4.6rem)`). Reading text is held to 60–64ch.

Below `xl` (1200px) the top menu collapses and members get a fixed bottom tab bar (Panel, Takvim, Provalar, Sohbet, Daha fazla) that respects safe-area insets. Below `md` (768px) tables become stacked card lists with engraved labels taken from `data-etiket`, the monthly calendar becomes an agenda that shows only days with events and today, every tap target is at least 44px, and small inputs use 16px text so iOS does not zoom. At 400px and 350px the wordmark tightens and then drops its mark so headers never scroll sideways.

**The Say-It-Once Rule.** A fact appears once per screen and the full picture lives on the detail page: upcoming rehearsals are in the bell and, on the panel, in one *Sıradaki prova* card; list rows carry no status badges or countdowns. Optional or rarely used parts sit behind a native `<details>` that the server renders open when it holds a value or an error, so it works without JavaScript and never hides a failed save.

## Elevation & Depth

Depth comes from a frame plus tonal layering. Every surface is a vertical gradient from House Surface to Wings Ink Deep, edged with a 1px Gilt Hairline, and carries one soft ambient shadow that pools far below it. The page behind has its own depth: a fixed brass spotlight from above, a crimson glow from below and a faint print grid. The navbar is Wings Ink glass at 90% with a 10px backdrop blur.

### Shadow Vocabulary
- **Ambient drop** (`box-shadow: 0 24px 60px -32px rgba(0, 0, 0, 0.9)`): cards and panels at rest.
- **Lifted frame** (`box-shadow: 0 28px 60px -30px rgba(0, 0, 0, 0.9), 0 0 0 1px rgba(201, 162, 75, 0.30)`): hover on interactive cards, together with a 3px rise and a brass border.
- **Floating notice** (`box-shadow: 0 6px 20px rgba(0, 0, 0, 0.5)`): the connection indicator pill.
- **Mark glow** (`filter: drop-shadow(0 0 8px rgba(201, 162, 75, 0.45))`): the logo mark in the header only.

### Named Rules
**The Hairline Before Shadow Rule.** Surfaces are separated by the gilt hairline and their tone first; shadows stay ambient and never stand in for a frame.

## Shapes

The form language is square-cut print. Buttons have no radius, cards, inputs, modals and alerts use 3px, and chips, badges, avatars, notes and checkboxes use 2px. Nothing is pill-shaped or round.

The signature silhouette is the **ticket chamfer**: a 10px diagonal cut on the top-left and bottom-right corners (`clip-path` polygon driven by `--sa-chamfer`), used on the primary button, the character-tree root and the landing-page step numbers. Because `clip-path` would cut the focus ring, the chamfer is removed while the element has keyboard focus.

Recurring print details: 14px registration corners on framed panels, a ◆ centred on a fading double hairline as section divider, a perforated right edge on the ticket date badge, a 3px left accent rule on notes, character cards, task cards and actor lines, a dashed border for invite codes and rehearsal conflicts, and a row of marquee bulbs blinking in two steps along the top of the landing hero.

## Components

### Buttons
Ticket-cut: tactile, never soft. Only the primary is engraved; every other button speaks Inter in sentence case.
- **Shape:** square (0px); the primary adds the 10px ticket chamfer.
- **Primary ("Perde"):** solid Brass Footlight with Blackout Ink Cinzel capitals, a faint inset hairline, padding 0.7rem 1.5rem. Hover brightens to Brass Glow while a white light sweep crosses left to right (0.6s).
- **Outline:** transparent with brass text and a Brass Dim border; on hover brass rises from the bottom (scaleY, 0.28s) and the text turns to ink.
- **Ghost:** like outline but with Playbill Paper text and a Gilt Hairline border.
- **Danger:** Crimson Text on transparent with a crimson border; Curtain Crimson rises from the bottom on hover and the text turns white.
- **Text:** brass text with no box; a 1px brass underline grows from the left on hover. Used for back links, *Tümü* and quiet secondary actions; 44px tall and wide on phones.
- **Press and focus:** pressed buttons drop 1px; focus shows a 2px Brass Glow outline offset 3px. Sizes: small 0.45rem 1rem, large 0.9rem 2rem; at least 44px tall on phones.

### Chips & Badges
- **Chip:** Inter 500 at 0.82rem on a 7% brass wash with a Gilt Hairline and Brass Glow text, 2px corners; used for filters, which stay on one sideways-scrolling row on phones. Active chips fill with brass; "soon" chips take a crimson wash; private chips a muted plum wash; version chips mark old and new with a 3px crimson or brass left rule.
- **Badge:** Inter 600 at 0.75rem, 2px corners, kept for counts that need attention (unread messages, the bell) and roles. Status is written, not badged: "soon" is the crimson rule on a row, RSVP answers are coloured words (cue green *Katılıyorum*, brass glow *Belki*, crimson text *Katılamıyorum*) and overdue tasks say *gecikti* in crimson text.
- **Avatar:** brass square (40px; 32, 56 and 80px variants) with ink Cinzel initials.

### Cards / Containers
- **Corner Style:** 3px.
- **Background:** House Surface to Wings Ink Deep gradient; raised cards (characters, tasks, modals) start from House Surface Raised.
- **Shadow Strategy:** ambient drop at rest; lifted frame on hover for interactive cards (see Elevation & Depth).
- **Border:** 1px Gilt Hairline; list rows and character cards slide 3px right and turn their border brass on hover instead of rising.
- **Internal Padding:** about 1rem (0.85–1.05rem); stat tiles 1.3rem 1.4rem.

### Inputs / Fields
- **Style:** a 2.5% white wash on the dark ground, 1px Gilt Hairline, 3px corners, padding 0.65rem 0.9rem, Inter text; labels sit above in brass Inter 600, sentence case.
- **Focus:** the border turns brass and a 2px brass underline appears beneath the field (`box-shadow: 0 2px 0 0`); the wash brightens to 4%.
- **Details:** checkboxes are 2px-cornered and fill brass when checked; native date and time pickers are tinted toward brass; dropdown options use House Surface so they stay legible on Windows.

### Navigation
- **Top bar:** Wings Ink glass with a hairline bottom edge. The wordmark is Cinzel 700 at 1.15rem with 0.22em tracking and a glowing brass mark. Links are muted Inter 500 (0.92rem), without icons on wide screens (icons appear only in the phone menu); hover brightens to Playbill Paper and draws a brass underline from the left; the active link is brass with the underline held.
- **Bottom tab bar (below 1200px):** House Surface with a hairline top edge, five equal 56px tabs with a 1.3rem icon over a 0.72rem label. The current tab is brass (`aria-current="page"`); pressing tints the tab brass with an 8% wash instead of the grey tap flash; unread badges sit beside the icon.
- **Skip link:** a brass ticket that drops in from the top on focus.

### Ticket Date Badge & Rehearsal Row
The rehearsal list is a stack of ticket stubs. Each row is a framed panel with a 66px Blackout Ink badge on the left: the day in 1.75rem brass Cormorant, the month below in tracked Cinzel, and a perforated right edge. Rows slide right on hover; rehearsals that are close get a crimson border. A row carries only the date, the title and one meta line (time · venue · scene, plus the cast size in the list); the countdown belongs to the panel's *Sıradaki prova* card and the rehearsal page, where the actor's RSVP comes right after the title.

### RSVP Selector
Three equal tiles (Katılıyorum / Belki / Katılamıyorum) in Inter 600 with the native radio hidden underneath; the selected tile is the current answer. Hover draws a brass border; the chosen tile takes a green, brass or crimson wash with a matching border and pale text.

### Script, Lines & Diff
The script reads in Crimson Pro under a brass drop cap. In "Repliklerim" the actor's own lines carry a 10% brass wash and a brass left rule, others' lines fade to 55%, the cue line sits above in muted italic, and speaker names are tracked brass Cinzel. The version diff shows added words in green and removed words in crimson, folds unchanged blocks into a brass Inter gap row, and numbers lines in a small muted monospace.

### Character Tree
A brass, ticket-chamfered root (the play) drops a thin Brass Dim line to a rail that branches into group headings and then into stacks of character cards with a 3px left accent; the actor's own characters glow with a brass wash. Branches collapse with a rotating ▾.

### Panel summary & next rehearsal
The panel opens with the troupe overline, the greeting and one brass action for directors. One quiet line of links replaces stat tiles: counts in brass Cormorant (1.35rem) followed by a muted word (*3 senaryo · 14 karakter · 15 üye*). The *Sıradaki prova* card is a framed panel with a Brass Dim border, the ticket date badge, the title at 1.25rem, the meta line, the only countdown and, for actors, their answer or *Yanıt ver*. Announcements, tasks and characters are flat lists inside one card, separated by gilt hairlines.

### Disclosures & row menu
A disclosure is a native `<details>` whose summary is a brass Inter label with a chevron that turns when open (*Daha fazla seçenek*, *Not ekle*, *Topluluk bilgilerini düzenle*; *Topluluktan ayrıl* in crimson text). A row menu is a ghost *⋯* summary (44px) that opens a House Surface Raised list styled like the dropdowns; each task card shows one next-step button beside it.

### Calendar
A seven-column grid of 1px hairline gaps. Heads are brass Cinzel on Blackout Ink, today has a 2px brass inset ring, events are brass-ruled slips (crimson when imminent), and days outside the month dim to 55%. On phones it becomes an agenda (see Layout).

## Do's and Don'ts

### Do:
- **Do** give each view one solid, ticket-chamfered Brass Footlight button and make every other action outline, ghost or text.
- **Do** keep Cinzel capitals for hierarchy only (wordmark, overlines, the primary button, table and calendar heads, the date badge) with 0.06–0.22em tracking, and set every other button, label, chip, badge and nav item in Inter, sentence case.
- **Do** show each fact once per screen and keep details on the detail page; open optional parts on demand with a native `<details>`.
- **Do** separate surfaces with the 1px Gilt Hairline over the House Surface to Wings Ink Deep gradient before reaching for shadow.
- **Do** use Crimson Text (#e0646f) whenever crimson carries words, and keep crimson to soon, overdue, conflict, destructive and private states.
- **Do** remove the chamfer `clip-path` on focus so the 2px brass outline is never cut.
- **Do** keep tap targets at least 44px and small inputs at 16px text below 768px, and respect safe-area insets.
- **Do** keep motion optional: under `prefers-reduced-motion: reduce` the marquee stops and transitions collapse to near zero.
- **Do** set `lang` for each interface language so uppercase Cinzel renders İ and I correctly, and leave room for both Turkish and English label lengths.

### Don't:
- **Don't** stack badges and countdowns on list rows, repeat the page title in an overline, or show two brass buttons in one view.
- **Don't** round corners beyond 3px or use pill-shaped buttons, chips or badges.
- **Don't** introduce a light theme, white surfaces or flat grey cards; the system is dark only.
- **Don't** let Bootstrap's info cyan through: Django message toasts currently render `text-bg-info` in cyan, outside this palette.
- **Don't** set paragraphs, form values or chat text in Cinzel or Cormorant.
- **Don't** fill large areas with brass or use crimson as decoration.
- **Don't** add a typeface, icon set or stylesheet that is not self-hosted under `sahne/static/sahne/vendor/`.
