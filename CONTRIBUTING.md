# Contributing to PyAudit

Thanks for helping improve PyAudit. This page covers the essentials. The full workflow,
coding standards and "how to add an audit" walkthrough are in the
[Development Guide](docs/04-development/DEVELOPMENT_GUIDE.md).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -e .
pytest
pyaudit scan . --skip-coverage --ci --min-score 75
```

## Workflow

1. **Open or find an issue** first for anything non-trivial, so the approach can be agreed.
   Use the bug or feature templates.
2. **Branch** from `main`: `feature/…`, `fix/…`, `docs/…`, `chore/…`.
3. **Commit** in [Conventional Commits](https://www.conventionalcommits.org/) style
   (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
4. **Open a pull request.** The template walks you through the Definition of Done:
   tests, self-audit score, docs and CHANGELOG.
5. **CI must pass:** the test matrix on Python 3.10–3.12 and the self-audit gate (score ≥ 75).

## What makes a good PR

- One logical change, with tests.
- No drop in PyAudit's own health score. Run `pyaudit compare` against `main`.
- Behaviour changes update the README and the relevant SDLC docs (requirements,
  traceability, ADRs). See the [docs index](docs/README.md).
- Changes to scoring weights need an ADR and a CHANGELOG note, because they shift users' CI gates.

## Reporting security issues

Please **don't** open public issues for vulnerabilities. See [SECURITY.md](SECURITY.md).

## Licence

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
