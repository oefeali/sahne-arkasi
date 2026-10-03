# Contributing / Katkıda bulunma

Thanks for helping the show go on! Contributions of all sizes are welcome — bug reports, tests, docs, translations and features.

## Getting set up

```bash
git clone https://github.com/oefeali/sahne-arkasi.git && cd sahne-arkasi
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py demo_veri --parola sahne-demo-2026 --yonetici
python manage.py runserver
```

Run the checks CI runs:

```bash
pytest                               # tests + coverage
ruff check .                         # lint
python manage.py makemigrations --check --dry-run
```

## Ground rules

1. **Tenant isolation is non-negotiable.** Every view derives its data from `request.topluluk`; forms limit choice fields to the troupe.
   A new endpoint that takes an id must be added to the isolation test in `tests/test_yetki.py`.
2. **Authorize on the server.** Hiding a button is not access control — use `@topluluk_gerekli` / `@yonetmen_gerekli` and test the negative case.
3. **State-changing actions are POST** (with CSRF), never GET.
4. **Test what you change.** New behaviour needs tests; a bug fix needs a regression test that fails without the fix.
5. **Keep migrations honest.** Include the migration; data-changing migrations need a test (see `tests/test_migrasyon.py`).
6. **Accessibility:** keyboard reachable, visible focus, labelled controls, works at 375 px width.
7. **No new third-party CDN calls.** Assets are self-hosted (see `THIRD_PARTY_NOTICES.md` when adding one).

## Conventions

- Domain vocabulary is Turkish (`Prova`, `Senaryo`, `Uyelik`…); see the glossary in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
  User-visible text is Turkish. New identifiers should follow the surrounding style.
- Style is enforced by `ruff` (config in `pyproject.toml`). Match the existing quoting and docstring style.
- Commit messages: imperative, present tense, focused (`Add rehearsal conflict warning`). One logical change per commit.

## Pull requests

1. Fork and branch from `main` (`feature/short-name` or `fix/short-name`).
2. Make sure the checklist in the PR template is satisfied and CI is green.
3. Describe the *why*; screenshots help for UI changes (`python scripts/ekran_goruntuleri.py`).

## Reporting security issues

Please **do not** open a public issue — follow [SECURITY.md](SECURITY.md).

## Code of Conduct

Be kind and constructive. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
