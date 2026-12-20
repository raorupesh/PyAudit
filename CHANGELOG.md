# Changelog

All notable changes to PyAudit are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the
project uses [Semantic Versioning](https://semver.org/) as defined in
[docs/06-release/RELEASE_PROCESS.md](docs/06-release/RELEASE_PROCESS.md#2-versioning-policy).

## [Unreleased]

### Added
- Full SDLC documentation set under [`docs/`](docs/README.md): project charter, BRD, SRS,
  architecture, detailed design, seven ADRs, development guide, test plan with
  requirements traceability, release/CI/CD process, operations guide, threat model and roadmap.
- Architecture and workflow diagrams as Mermaid sources (`docs/diagrams/`) with rendered
  images (`docs/images/`) and a render script (`scripts/render-diagrams.sh`).
- Screenshots of the CLI, HTML report and web UI from a real self-audit.
- `CONTRIBUTING.md`, `SECURITY.md`, pull request template and issue templates.

- `pyaudit scan --allow-untrusted-tests` to explicitly run a GitHub repo's test suite.
- `reason` field on the dependency result (JSON `dependencies.reason`) explaining why it wasn't scanned.
- ADR-0008 and 30 new tests (55 in total; unit-test line coverage 50 % → 70 %).

### Changed
- GitHub URL scans skip the coverage audit by default (see Security).
- Web UI scan history shows the GitHub URL, upload filename or "pasted code" instead of a temp path, and keeps the last 50 scans.

### Fixed
- Dependency audit reported "0 vulnerable" when pip-audit produced no report (for
  example offline). It now reports "skipped" with pip-audit's error (R-04).
- Web UI leaked a temp directory for every upload, snippet and GitHub scan (R-03).
- Web UI returned an HTML 500 page instead of a JSON error when a GitHub fetch failed.
- README: pip-audit is Apache-2.0 licensed, not MIT.

### Security
- **XSS in the web UI (T-09):** finding text (file names, messages) from a scanned
  project was rendered unescaped, because Flask doesn't autoescape `*.html.j2`
  templates. Autoescaping is now explicit.
- **Cross-site request forgery and DNS rebinding (T-02):** other websites could start
  scans through the user's browser. Requests with a foreign `Origin`/`Referer` or an
  unexpected `Host` are now rejected with 403.
- **Untrusted code execution (T-01):** the coverage audit ran the test suites of GitHub
  repos, uploads and snippets. Combined with T-02 this allowed drive-by code execution.
  The web UI now never runs them; the CLI requires `--allow-untrusted-tests`.
- **Tar link escape (T-04):** symlink, hard-link and device members in uploaded or
  downloaded tar archives are rejected, and `filter="data"` is used where available.
- **Resource exhaustion (T-06):** 100 MB upload limit; archives limited to 20,000 entries
  and 500 MB uncompressed; GitHub downloads limited to 500 MB; bounded scan history.

## [0.1.0] - 2026-11-15

First version. Not yet tagged; see the release checklist.

### Added
- 2026-08-22: `pyaudit scan` CLI orchestrating six audits: complexity (radon), static
  analysis (pylint), dead code (vulture), security (bandit), dependency CVEs
  (pip-audit) and test coverage (coverage.py + pytest).
- 2026-08-22: Weighted 0–100 health score with A–F grade; Rich terminal output;
  HTML and JSON reports; `--ci --min-score` quality gate; `pyaudit compare` regression check.
- 2026-09-03: `pyaudit web`, a local Flask UI with path / GitHub URL / archive upload /
  snippet inputs, live stage progress, report view, HTML/JSON downloads and session history.
- 2026-09-03: `pyaudit scan <github-url>` for public repositories (default branch).
- 2026-09-03: `.pyaudit.toml` per-project configuration (thresholds and ignore paths).
- 2026-09-03: Dependency audit falls back to `pyproject.toml` (PEP 621 / Poetry) and `Pipfile`.
- 2026-09-03: Redesigned dashboard-style HTML report (gauge, grade, stat cards, section
  nav, filterable and sortable tables, light/dark theme).
- 2026-09-03: GitHub Actions CI with a Python 3.10–3.12 test matrix and a self-audit gate (≥ 75).
- 2026-11-15: MIT licence.

### Security
- 2026-09-03: Path-traversal (zip-slip) guard for archive extraction.

[Unreleased]: https://github.com/raorupesh/PyAudit/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/raorupesh/PyAudit/releases/tag/v0.1.0
