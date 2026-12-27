![PyAudit project preview](docs/branding/github-social-preview.png)

# PyAudit: Automated Python Code Quality Reporter

[![CI](https://github.com/raorupesh/PyAudit/actions/workflows/ci.yml/badge.svg)](https://github.com/raorupesh/PyAudit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

One command. Six audits. One prioritized report (terminal, HTML, JSON, or a browser).

![PyAudit HTML report](docs/images/screenshots/html-report.png)

```bash
pip install -e .
pyaudit scan ./your-project
```

Prefer a browser? `pyaudit web` launches a local web UI so you can run scans and
browse reports without touching the CLI:

```bash
pyaudit web
# → http://127.0.0.1:8765
```

## Status

- [x] Package skeleton (`pyproject.toml`, installable via `pip install -e .`)
- [x] Typer CLI: `pyaudit scan <path>`, `pyaudit compare <before.json> <after.json>`
- [x] Complexity auditor (`radon`) - per-function cyclomatic complexity + risk rank,
      per-file maintainability index
- [x] Static analysis (`pylint`) - errors/warnings/conventions/refactors
- [x] Dead code detection (`vulture`) - unused functions, methods, variables
- [x] Security scanner (`bandit`) - OWASP-mapped findings by severity
- [x] Dependency audit (`pip-audit`) - CVEs against `requirements.txt`,
      `pyproject.toml` (PEP 621 or Poetry), or `Pipfile`
- [x] Coverage reporter (`coverage.py` + `pytest`) - runs the target's own test suite
- [x] Health score (weighted across all six audits)
- [x] Rich terminal output
- [x] HTML report (self-contained, dark-mode, dashboard-style with a health-score
      gauge, letter grade, section nav, and per-audit stat cards — `--output report.html`)
- [x] JSON report (`--output report.json`, for CI / `compare`)
- [x] `--ci --min-score` quality gate
- [x] `pyaudit compare` for regression detection between two JSON reports
- [x] `pyaudit web` — local Flask web UI: submit a project path from a form, view
      the same report in the browser, download it as HTML/JSON, browse a
      per-session scan history
- [x] `pyaudit scan <github-url>` — clone-and-scan a public GitHub repo directly
      from its URL, no local checkout needed
- [x] `.pyaudit.toml` — per-project config for thresholds and ignored paths,
      picked up automatically from the scanned project's root
- [x] CI integration example (`.github/workflows/ci.yml`) — runs the test suite,
      then a self-audit quality gate

## A deviation from the original spec worth knowing about

The spec named `safety` for the dependency audit. I used **`pip-audit`** instead —
`safety`'s current CLI increasingly pushes users toward a paid/login-gated flow,
which conflicts with the "no API keys, zero cost" goal. `pip-audit` is Apache-2.0-licensed,
maintained by PyPA, needs no account, and queries the same class of vulnerability
databases (OSV + PyPI advisories). Swap it back to `safety` in
`pyaudit/audit/dependencies.py` if you'd rather match the spec verbatim.

## Install (dev)

```bash
py -3 -m venv .venv
.venv\Scripts\Activate.ps1      # Windows PowerShell
pip install -e .
```

Requires Python 3.10+ (the codebase uses `X | Y` union type hints throughout).
Installs all six audit tools (`radon`, `pylint`, `vulture`, `bandit`, `pip-audit`,
`coverage`) plus `pytest`, `typer`, `rich`, `jinja2`, `flask` as real dependencies —
nothing extra to install by hand.

## Usage

```bash
# Terminal output only
pyaudit scan ./your-project

# Scan a public GitHub repo directly — no local clone needed.
# Its test suite is NOT run (that would execute downloaded code) unless you opt in:
pyaudit scan https://github.com/psf/requests
pyaudit scan https://github.com/psf/requests --allow-untrusted-tests

# Tune thresholds
pyaudit scan ./your-project --complexity-threshold 8 --coverage-target 90

# Reports
pyaudit scan ./your-project --output report.html
pyaudit scan ./your-project --output report.json

# Skip the test-suite-driven coverage audit (fastest, and the one audit that
# depends on the target project's own dependencies being importable here)
pyaudit scan ./your-project --skip-coverage

# CI quality gate — exits 1 if health score < 70
pyaudit scan . --ci --min-score 70

# Compare two JSON reports and fail if anything regressed
pyaudit scan . --output before.json     # run on main
pyaudit scan . --output after.json      # run on your branch
pyaudit compare before.json after.json

# Web UI — run scans and browse reports from a browser instead of the CLI
pyaudit web                             # http://127.0.0.1:8765
pyaudit web --port 9000
```

### Per-project config: `.pyaudit.toml`

Drop a `.pyaudit.toml` in the root of the project being scanned to set defaults
without repeating flags every time — a CLI flag always overrides the file:

```toml
[pyaudit]
complexity_threshold = 10
coverage_target = 80
skip_coverage = false
min_score = 70

[pyaudit.ignore]
# Directory/file names to skip anywhere in the tree, in addition to the
# built-ins (venv, __pycache__, node_modules, build, dist, ...).
paths = ["migrations", "vendor"]
```

See this repo's own [`.pyaudit.toml`](.pyaudit.toml) for a real example — it
excludes `tests/fixtures/`, which is deliberately bad code used by the test
suite, from PyAudit's own self-audit.

The web UI is meant for local/dev use. It binds to `127.0.0.1` by default,
rejects cross-site and DNS-rebinding requests, never runs the tests of GitHub
URLs, uploads or pasted code, deletes those temporary copies after each scan, and
limits uploads to 100 MB. Scans of a local folder still have full filesystem access
and run that project's own test suite for the coverage audit, so don't expose the
UI to a network without adding authentication in front of it. See
[SECURITY.md](SECURITY.md). Each scan can be viewed in-browser or downloaded as
HTML/JSON, and the last 50 scans of the session are listed on the home page.

## Run tests

```bash
pytest
```

## What it checks

| Audit | Tool | What it finds |
|---|---|---|
| Complexity | radon | Functions too complex to safely change |
| Static analysis | pylint | Bugs, style issues, anti-patterns |
| Dead code | vulture | Unused functions/classes/variables draining maintainability |
| Security | bandit | SQL injection, `eval()`, shell injection, hardcoded secrets |
| Dependencies | pip-audit | Packages with known CVEs (`requirements.txt`, `pyproject.toml`, or `Pipfile`) |
| Coverage | coverage.py + pytest | Untested code paths |

## Not built yet

- Poetry's caret/tilde version ranges (`^1.2`, `~1.2`) have no exact pip
  equivalent, so they're scanned unpinned (see `dependencies.py`) rather than
  guessed — a real gap for CVEs that only affect part of the allowed range
- The web UI applies `.pyaudit.toml`'s `[pyaudit.ignore]` paths, but not its
  threshold/min-score fields — the web form's own fields take precedence there
- `pyaudit scan <github-url>` only supports the default branch, not
  `/tree/<branch>` URLs or private repos (no auth token support yet)

## Documentation

PyAudit is documented across the full SDLC. Start at the **[documentation index](docs/README.md)**.

| | |
|---|---|
| **Requirements** | [Business Requirements (BRD)](docs/02-requirements/BRD.md) · [Software Requirements (SRS)](docs/02-requirements/SRS.md) |
| **Design** | [Architecture](docs/03-design/ARCHITECTURE.md) · [Detailed Design](docs/03-design/DETAILED_DESIGN.md) · [ADRs](docs/03-design/adr/README.md) |
| **Build & test** | [Development Guide](docs/04-development/DEVELOPMENT_GUIDE.md) · [Test Plan & traceability](docs/05-testing/TEST_PLAN.md) |
| **Ship & run** | [Release & CI/CD](docs/06-release/RELEASE_PROCESS.md) · [Operations Guide](docs/07-operations/OPERATIONS_GUIDE.md) · [CHANGELOG](CHANGELOG.md) |
| **Security** | [Threat Model](docs/08-security/THREAT_MODEL.md) · [Security Policy](SECURITY.md) |
| **Planning** | [Project Charter](docs/01-planning/PROJECT_CHARTER.md) · [Roadmap & known issues](docs/09-maintenance/ROADMAP.md) |

![Architecture](docs/images/component-architecture.png)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

## Project guide

[Business requirements](ENGINEERING.md#business-requirements) · [Architecture](ENGINEERING.md#architecture) · [SDLC](ENGINEERING.md#software-development-lifecycle) · [Future enhancements](ENGINEERING.md#future-enhancements)

The [MIT license](LICENSE) covers original contributions by Rupeshwar Rao. Other contributors retain their rights. Third-party code, course materials, datasets, media and dependencies remain subject to their respective terms.
