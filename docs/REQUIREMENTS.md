# Requirements / Gereksinimler

Product requirements (PRDs) for upcoming features: *what* must be true and *why*. The *how* lives in the implementation plan of each
milestone. Status values: `pending` · `in-progress` · `complete`.

| ID | Requirement | Status |
|----|-------------|--------|
| [GR-01](#gr-01--scene-based-rehearsal-call) | Scene-based rehearsal call | in-progress |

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
| 2 | Rehearsal remembers its scene | The scene shows on the rehearsal page, list and calendar; actors know what to prepare | pending | — |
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
