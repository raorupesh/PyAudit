# Operations and Support Guide: PyAudit

How to run PyAudit day to day, read its results, diagnose problems, and keep it healthy.

---

## 1. Reading a report

![CLI output](../images/screenshots/cli-output.png)

| Section | What to look at first | Scored? |
|---|---|---|
| Complexity | HIGH-risk functions (complexity > threshold). These are risky to change. | Yes, the ratio of HIGH functions (cap 20) |
| Static analysis | Errors, then warnings. Convention and refactor counts are shown but not listed. | Errors ×5, warnings ×1 (cap 20) |
| Dead code | Items at ≥ 90 % confidence are almost always real. Items at 60 % include framework entry points (Flask routes, Typer commands), which are often false positives. | Dead-line ratio (cap 10) |
| Security | HIGH, then MEDIUM. LOW is informational (for example `assert` in tests). | HIGH ×10, MEDIUM ×3 (uncapped) |
| Dependencies | Each CVE with its fix version. Upgrade to the listed fix. | ×5 per package (uncapped) |
| Coverage | Files at 0 %. "unavailable (reason)" means the audit couldn't run; it isn't a penalty. | 1 per 5 pts below target (cap 15) |

The full formula and a worked example are in the [Detailed Design §3](../03-design/DETAILED_DESIGN.md#3-health-score-algorithm).

![Web report](../images/screenshots/web-report.png)

## 2. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `⚠ <module> audit failed and was skipped: …` | An unexpected exception in that adapter (see [ADR-0002](../03-design/adr/0002-fault-isolated-audit-runner.md)) | Re-run with the same target; check the tool works directly, for example `python -m pylint --version`; file a bug with the message. |
| Static or security section is empty but the code clearly has issues | Tool timed out (> 120 s) or its JSON couldn't be parsed | Exclude large generated or vendored folders via `[pyaudit.ignore] paths`; check the tool version (`pip show pylint bandit`). |
| `Test coverage unavailable (no tests found)` | pytest discovered no tests from the target root | Check that tests follow pytest naming (`test_*.py`). |
| `Test coverage unavailable (could not run tests under coverage)` | The target's dependencies aren't importable in PyAudit's environment | Install the target's requirements into the same venv, or use `--skip-coverage`. |
| `Test coverage unavailable (test suite timed out)` | The suite takes > 120 s | Use `--skip-coverage` and measure coverage in the project's own CI. |
| `Dependency audit skipped` | No `requirements.txt`, `requirements/base.txt`, PEP 621/Poetry `pyproject.toml` or `Pipfile` at the root | Add a manifest at the scan root. |
| `Dependency audit skipped (pip-audit failed: …)` | pip-audit produced no report, typically because it couldn't reach PyPI/OSV (offline, proxy) | Run with network access. The last line of pip-audit's error is shown in the reason. |
| `could not fetch 'https://github.com/…'` | Repo is private or misspelled, GitHub API rate limit (60/h unauthenticated), or no network | Check the URL, wait for the rate limit to reset, or clone locally and scan the path. |
| Score differs between your machine and CI | Different config (flags vs `.pyaudit.toml`), coverage on vs off, or different analyser versions | Use the same flags; compare the JSON reports with `pyaudit compare`. |
| Findings from `venv/` or `migrations/` | The folder name isn't in the ignore list | Add it to `[pyaudit.ignore] paths`. |
| Web UI: "is not a directory that exists on this machine" | Relative paths resolve against the directory where `pyaudit web` was started | Use an absolute path. |
| Web UI history is empty after a restart | By design: history is in memory ([ADR-0004](../03-design/adr/0004-in-memory-background-jobs-for-web-ui.md)) | Download HTML/JSON reports you want to keep. |
| `Test coverage unavailable (skipped for untrusted source …)` (web) / `(skipped for remote repository …)` (CLI) | By design: PyAudit never runs tests from a GitHub URL, upload or snippet without opt-in ([ADR-0008](../03-design/adr/0008-web-ui-request-trust-and-untrusted-code.md)) | CLI: add `--allow-untrusted-tests` only if you trust the repo. Web: clone it and scan the local folder. |
| Web UI returns `403 Host not allowed.` | The browser used a host name that isn't an allowed name (DNS-rebinding protection) | Open `http://127.0.0.1:8765` or `http://localhost:8765`, or bind with `--host <that address>`. |
| Web UI returns `403 Cross-site request blocked.` | The scan request came from a page on another origin (CSRF protection) | Submit scans from the PyAudit page itself. Scripts should omit the `Origin` header. |
| Web UI upload fails with "Upload too large" | Uploads are limited to 100 MB; archives to 500 MB uncompressed and 20,000 entries | Exclude build artefacts, virtualenvs and data from the archive, or scan the local folder. |

## 3. Routine maintenance

| Task | Frequency | How |
|---|---|---|
| Check CI health | Every push (automatic) | GitHub Actions; download the `pyaudit-report` artifact if the gate fails |
| Upgrade analyser versions | Monthly, or when an upstream release lands | Bump the floors in `pyproject.toml`; run `pytest` and the self-audit; note any score change in the CHANGELOG |
| Audit PyAudit's own dependencies | Every CI run (automatic) | The self-audit runs pip-audit on `pyproject.toml` |
| Review dead-code false positives | Each release | Consider a vulture whitelist (Roadmap R-09) |
| Refresh docs screenshots | When the UI changes | See [Development Guide §7](../04-development/DEVELOPMENT_GUIDE.md#7-documentation-and-diagrams) |
| Re-baseline test figures | Each release | [Test Plan §6](../05-testing/TEST_PLAN.md#6-latest-results-2026-12-20) |

## 4. Support channels

- **Bugs and feature requests:** GitHub Issues, using the templates in `.github/ISSUE_TEMPLATE/`.
- **Security vulnerabilities:** privately, as described in [SECURITY.md](../../SECURITY.md). Not in public issues.
