## Summary

<!-- What does this change and why? -->

Closes #

## Requirements / design references

<!-- e.g. FR-14, NFR-04, ADR-0006, Roadmap R-03. Write "n/a" if none. -->

## Type of change

- [ ] Bug fix (patch)
- [ ] New feature / audit / flag (minor)
- [ ] Scoring weight or cap change (minor, needs an ADR)
- [ ] Breaking change to CLI, exit codes, JSON keys or config (major)
- [ ] Docs / tests / refactor only

## Quality evidence

| | `main` | This branch |
|---|---|---|
| `pytest` | ✅ | |
| Self-audit score (`pyaudit scan . --skip-coverage`) | | |

## Definition of Done

- [ ] Tests added or updated; `pytest` passes locally
- [ ] Self-audit ≥ 75 and not lower than `main` (`pyaudit compare before.json after.json`)
- [ ] README / SRS / Test Plan traceability updated if behaviour changed
- [ ] ADR added for any lasting design decision
- [ ] Diagrams re-rendered if `docs/diagrams/*.mmd` changed
- [ ] `CHANGELOG.md` updated under **Unreleased**
