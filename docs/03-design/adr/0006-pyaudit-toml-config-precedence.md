# 0006. `.pyaudit.toml` per-project config; CLI flag wins

- Status: Accepted
- Date: 2026-09-03

## Context
Teams want consistent thresholds and exclusions (for example vendored code, migrations,
deliberately bad test fixtures) without repeating flags in every script and CI job.
Options considered: `[tool.pyaudit]` in `pyproject.toml`, a dedicated file, or
environment variables.

## Decision
- A dedicated **`.pyaudit.toml`** at the scanned project's root, with `[pyaudit]` and `[pyaudit.ignore]` tables, parsed with `tomllib` (or `tomli` on 3.10).
- Precedence: **CLI flag ▸ file ▸ built-in default**. `skip_coverage` is OR-ed.
- Ignore paths are *names* matched at any depth (the same semantics as the built-in ignore list), not globs.
- A missing or malformed file **degrades to defaults** and never fails a scan.

## Consequences
- Works for projects that have no `pyproject.toml` (for example `requirements.txt`-only projects).
- Simple mental model; this repo dogfoods it to exclude `tests/fixtures`.
- A typo in the file is silently ignored. Future work: warn on unknown keys or parse errors.
- Name-based ignores can't distinguish `a/vendor` from `b/vendor`.
