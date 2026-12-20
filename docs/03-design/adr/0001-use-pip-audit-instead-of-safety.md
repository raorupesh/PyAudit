# 0001. Use pip-audit instead of safety for dependency CVEs

- Status: Accepted
- Date: 2026-08-22

## Context
The original specification named `safety` for the dependency vulnerability audit. Its
current CLI increasingly steers users towards an account/login flow and a commercial
vulnerability database. That conflicts with business requirement BR-07 (no paid
services, accounts or API keys).

## Decision
Use **pip-audit** (maintained by PyPA, Apache-2.0). It needs no account and queries the
PyPI advisory database and OSV. Call it as `python -m pip_audit -r <file> -f json`.
pip-audit only reads requirements-format files, so PyAudit converts `pyproject.toml`
(PEP 621 / Poetry) and `Pipfile` dependencies into a temporary requirements file.

## Consequences
- Zero-cost, credential-free dependency scanning in local and CI runs.
- A deviation from the original specification, documented in the README.
- Poetry caret/tilde ranges (`^1.2`, `~1.2`) have no exact pip equivalent. They are scanned *unpinned* rather than mistranslated, so CVEs that affect only part of a range may be missed or over-reported (Roadmap R-05).
- Swapping back to safety is isolated to `audit/dependencies.py`.
