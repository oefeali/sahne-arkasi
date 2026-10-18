# Plan: Scene picker suggests the cast (Sprint 1)

**Source PRD**: [docs/REQUIREMENTS.md — GR-01](../REQUIREMENTS.md#gr-01--scene-based-rehearsal-call)
**Selected milestone**: 1 — Scene picker suggests the cast
**Complexity**: Small (no model change, no migration, no new dependency)

**Sprint goal:** a director picks "1. PERDE — 2. SAHNE" on the rehearsal form and exactly the actors of that scene are ticked.

## Summary
The script parser already splits a text into speeches and recognises act/scene headings. A new pure function groups the speakers by scene;
the rehearsal form maps them to the active troupe's characters and their actors and embeds the result as JSON (`json_script`, allowed by the
strict CSP). A small function in `main.js` fills a scene drop-down for the chosen script and ticks the cast. The drop-down has no `name`, so
it is never submitted: the server-side form, its validation and every existing test stay unchanged.

## Patterns to mirror
| Category | Source | Pattern |
|---|---|---|
| Parsing | `sahne/replikler.py:51` `bloklara_ayir`, `:81` `konusmaci_eslesiyor_mu` | Pure functions over the text; Turkish names, `tr_buyuk`/`ad_normallestir` for matching |
| Form data | `sahne/forms.py:335` `ProvaFormu.__init__` | Everything scoped by `topluluk`; cast choices = actors + crew of the troupe |
| JSON to JS | `sahne/templates/sahne/base.html:242`, `sahne/static/sahne/js/main.js:33` | `json_script` + `JSON.parse(el.textContent)` in a `try`, early `return` when the element is missing |
| JS style | `sahne/static/sahne/js/main.js:192` `karakterAgaciniBagla` | One `…Bagla()` function per feature, registered on `DOMContentLoaded`, `textContent` only (no HTML injection) |
| Unit tests | `tests/test_birim.py:77` `TestReplikler` | Plain asserts on literal texts |
| View tests | `tests/test_prova.py:42`, fixtures in `tests/conftest.py` (`senaryo`, `karakter`, `diger`) | Test client as director; isolation via the `diger` troupe |

## Files to change
| File | Action | Why |
|---|---|---|
| `sahne/replikler.py` | UPDATE | `sahnelere_ayir(icerik)`: scenes with their speakers |
| `sahne/forms.py` | UPDATE | `ProvaFormu.sahne_verisi()`: scenes → actor ids + uncast characters, active troupe only |
| `sahne/templates/sahne/prova_form.html` | UPDATE | Hidden scene picker + status line + JSON data |
| `sahne/static/sahne/js/main.js` | UPDATE | `sahneKadrosunuBagla()` |
| `tests/test_birim.py`, `tests/test_prova.py` | UPDATE | Parser and form tests |
| `README.md`, `README.tr.md`, `CHANGELOG.md`, `docs/ROADMAP.md`, `docs/REQUIREMENTS.md` | UPDATE | Feature, release notes, roadmap and requirement status |

## Tasks
### Task 1 — Split a script into scenes
- **Action:** a heading block (first line matches the existing heading pattern) starts a scene; speakers are collected in order, unique.
  A scene heading under an act heading is labelled "act — scene" (so "2. SAHNE" of two acts stays distinguishable). Scenes without speakers
  (an act heading directly followed by a scene heading) and speeches before the first heading are dropped. No headings → no scenes.
- **Validate:** unit tests on the fixture text, act + scene headings, a text without headings, empty text.

### Task 2 — Map scenes to the cast
- **Action:** for each scene of each script of the active troupe, actor ids of matching characters (only members selectable on the form)
  and names of speaking characters without an actor (or speakers with no character at all).
- **Validate:** form test: correct ids, uncast names, another troupe's script never included, scripts without text skipped.

### Task 3 — Scene picker on the form
- **Action:** hidden `<select>` (no `name`) under the script field; `main.js` shows it when the chosen script has scenes, ticks the actors on
  change (keeps existing ticks), and reports the result and uncast characters in an `aria-live` line.
- **Validate:** real-browser check (create + edit, phone width), CSP has no violations in the console; existing rehearsal tests green.

### Task 4 — Docs and status
- **Action:** README feature row (EN/TR), CHANGELOG 1.1.0, roadmap row, GR-01 milestone 1 → complete.

## Validation
```bash
python -m pytest -q
python -m ruff check .
```

## Risks
| Risk | Likelihood | Mitigation |
|---|---|---|
| A speaker matches two characters ("ANNE" ⊂ "Anne Ranevskaya", "Anne Lopahina") | Low | Both actors are suggested; the director can untick — same rule as "my lines" |
| JS disabled | Low | Picker stays hidden, form works as today |
| Large troupes with many long scripts | Low | Text already capped at 500,000 characters; linear parse on form render only |

## Acceptance
- [x] All tasks complete
- [x] Validation passes — 510 tests (13 new), ruff clean
- [x] Patterns mirrored, not reinvented

## Sprint review (2026-10-19)
- **Done:** scene splitter, cast mapping, scene picker; verified in a browser on the demo plays (create form, script switch, 375 px phone
  width, no console/CSP errors).
- **Learned:** the demo leaves some characters uncast on purpose (Doğan, Rüzgâr, Sevgül) — the picker names them, which is the intended
  signal; the success metric was reworded from "no fixes needed" to "matches the casting, uncast characters named".
- **Next sprint candidates:** milestone 2 (store the scene on the rehearsal), real-director feedback on heading variants.
