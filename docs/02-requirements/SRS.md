# Software Requirements Specification (SRS): PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-SRS-001 |
| Version | 1.1 |
| Status | Baselined against release 0.1.0, plus security fixes (FR-06, FR-07, FR-15, FR-18, NFR-04) |
| Parent | [BRD](BRD.md) (each FR/NFR traces back to a BR-xx) |
| Verified by | [Test Plan](../05-testing/TEST_PLAN.md) (traceability matrix) |

This document turns the business requirements into testable software requirements.
Its structure follows IEEE 830: purpose, overall description, specific requirements.

---

## 1. Introduction

### 1.1 Purpose
Define the functional and non-functional behaviour of PyAudit 0.1.x precisely enough to
design, implement and verify against.

### 1.2 Definitions
See the [BRD glossary](BRD.md#11-glossary). "Target" means the Python project being scanned.

## 2. Overall description

### 2.1 Product perspective
PyAudit is a standalone Python package with two front ends (a Typer CLI and a Flask web
UI) over a shared audit core. It orchestrates six third-party analysers and owns the
scoring, prioritisation and reporting. See the [Architecture](../03-design/ARCHITECTURE.md).

![System context](../images/system-context.png)

### 2.2 User classes
Developer, tech lead/reviewer, CI system (see [BRD §4](BRD.md#4-stakeholders-and-personas)).

### 2.3 Operating environment
- Python 3.10, 3.11 or 3.12 (verified in CI); 3.14 verified manually.
- Windows, Linux (CI: `ubuntu-latest`), macOS.
- Network access needed only for GitHub URL scans and the dependency audit.

### 2.4 Use cases

![Use cases](../images/use-cases.png)

| ID | Use case | Primary actor | Main success scenario |
|---|---|---|---|
| UC-01 | Scan a local project | Developer | Runs `pyaudit scan ./proj`. Sees six audit summaries, the top findings and a score. |
| UC-02 | Scan a public GitHub repo | Developer | Runs `pyaudit scan https://github.com/o/r`. The repo is downloaded to a temp dir, scanned, then the temp dir is deleted. |
| UC-03 | Scan via web UI | Developer | Runs `pyaudit web`, submits a path / URL / archive / snippet, watches stage progress and reads the report in the browser. |
| UC-04 | Export a report | Developer, lead | Adds `--output report.html` or `.json` (CLI), or clicks Download (web). |
| UC-05 | Enforce a quality gate | CI | Runs `pyaudit scan . --ci --min-score 75`. The build fails with exit 1 if the score is below 75. |
| UC-06 | Compare two reports | Lead, CI | Runs `pyaudit compare before.json after.json`. Exits 1 if any metric regressed. |
| UC-07 | Configure per project | Developer, lead | Commits `.pyaudit.toml`. Later scans pick up its thresholds and ignore paths. |

**Alternate and exception flows (all use cases)**
- E1: Target path doesn't exist or isn't a GitHub URL. The CLI prints an error and exits 1; the web UI returns HTTP 400 with a message.
- E2: One analyser crashes. Its section is empty, a warning names the module, and the other five still report (NFR-03).
- E3: No dependency manifest. The dependency audit is marked *skipped*, with no score penalty.
- E4: The target has no tests, or its tests can't import. Coverage is marked *unavailable* with a reason, with no score penalty.

## 3. Functional requirements

### 3.1 Input and configuration

| ID | Requirement | BR |
|---|---|---|
| FR-01 | The CLI `scan` command shall accept one positional argument that is either an existing local directory or a `https://github.com/<owner>/<repo>` URL, and shall exit with code 1 and an error message otherwise. | BR-01 |
| FR-09 | The system shall read `[pyaudit]` (`complexity_threshold`, `coverage_target`, `skip_coverage`, `min_score`) and `[pyaudit.ignore].paths` from `.pyaudit.toml` at the target root. Precedence: CLI flag, then file, then built-in default (10 / 80 / false / 70). A missing or malformed file shall fall back to defaults without failing. | BR-11 |
| FR-19 | Every file-walking audit shall skip the built-in ignore names (`venv`, `.venv`, `__pycache__`, `.git`, `node_modules`, `build`, `dist`, `.tox`, `.mypy_cache`, `.pytest_cache`, `site-packages`) plus configured names, matched only on path components *below* the target root. | BR-01 |

### 3.2 Audits

| ID | Requirement | BR |
|---|---|---|
| FR-02 | **Complexity.** For every function/method/class, report cyclomatic complexity and risk: HIGH if complexity > threshold, MEDIUM if > threshold ÷ 2 (integer division), otherwise LOW. Report the maintainability index per file. Files that fail to parse are skipped. | BR-01 |
| FR-03 | **Static analysis.** Run pylint and classify each message as error (incl. fatal), warning, convention or refactor, with file, line, symbol and message. | BR-01 |
| FR-04 | **Dead code.** Report unused functions, classes, variables, imports, properties and attributes at confidence ≥ 60 %, and the ratio of dead lines to total lines. | BR-01 |
| FR-05 | **Security.** Run bandit and report each finding with severity (high/medium/low), confidence, test ID, file and line. | BR-01 |
| FR-06 | **Dependencies.** Find a manifest in this order: `requirements.txt`, `requirements/base.txt`, `pyproject.toml` (PEP 621, then Poetry), `Pipfile`. Run pip-audit and report the package, version, vulnerability ID, fix versions and description (≤ 300 chars). Report *skipped* with a reason if no manifest exists or pip-audit produced no valid report (for example offline). A failed run must never read as "0 vulnerable". | BR-01 |
| FR-07 | **Coverage.** Unless skipped, run the target's pytest suite under coverage.py from the target root and report the overall and per-file percentage and missing lines. Report *unavailable* with a reason on timeout, no tests found, or unreadable data. **Untrusted sources are never executed:** the web UI always skips coverage for GitHub URLs, uploads and snippets, and the CLI skips it for GitHub URLs unless `--allow-untrusted-tests` is given. The skip reason is shown. | BR-01 |

### 3.3 Scoring

| ID | Requirement | BR |
|---|---|---|
| FR-08 | Compute a health score starting at 100 and subtract: complexity (high-risk ratio × 100, cap 20); static (5 per error + 1 per warning, cap 20); dead code (dead ratio × 50, cap 10); security (10 per high + 3 per medium, uncapped); dependencies (5 per vulnerable package, uncapped); coverage (1 per 5 points below target, cap 15, only when measured). Floor at 0. Grade: A ≥ 90, B ≥ 80, C ≥ 70, D ≥ 60, else F. | BR-02 |

### 3.4 Output

| ID | Requirement | BR |
|---|---|---|
| FR-10 | The terminal output shall show a summary line per audit, tables of the top 20 HIGH/MEDIUM complexity findings, dead code and HIGH/MEDIUM security findings (most severe first), and the colour-coded overall score. | BR-03 |
| FR-11 | `--output <file>` shall write JSON when the extension is `.json`, otherwise a self-contained HTML report (no external network resources) with: score gauge, grade, plain-English summary, per-audit stat cards, section navigation, filterable and sortable tables, and a light/dark theme toggle. The JSON shall include all raw findings, computed counts/ratios and `health_score`. | BR-04 |
| FR-12 | With `--ci`, the process shall exit with code 1 when score < effective `--min-score`, and 0 otherwise. | BR-05 |
| FR-13 | `pyaudit compare A.json B.json` shall tabulate health score, high-risk complexity, static errors and warnings, dead-code items, high/medium security and vulnerable dependencies. It shall mark each change as improved or worsened and exit 1 if any metric worsened. | BR-06 |

### 3.5 Remote and web

| ID | Requirement | BR |
|---|---|---|
| FR-14 | For a GitHub URL, the system shall resolve the default branch via the GitHub REST API, download the branch `.zip`, extract it safely to a temporary directory, scan it, and delete the temporary directory afterwards (CLI). | BR-10 |
| FR-15 | `pyaudit web` shall serve a UI (default `127.0.0.1:8765`) that accepts exactly one of: local path, GitHub URL, uploaded `.zip`/`.tar.gz`/`.tgz`/`.py` (≤ 100 MB), or pasted code, plus complexity threshold, coverage target and skip-coverage. Temporary copies of uploaded, pasted or downloaded code are deleted when the scan ends. | BR-09 |
| FR-16 | A web scan shall run in a background thread. `POST /scan` returns a job ID immediately, and `GET /scan/<job>/status` reports `running` with the current audit stage, `done` with a scan ID, or `error` with a message. | BR-09 |
| FR-17 | `GET /report/<scan>` shall render the same report content as the HTML file. `GET /report/<scan>/download/{html,json}` shall return it as an attachment. | BR-04, BR-09 |
| FR-18 | The home page shall list the scans from the current server session (score, path or source label, timestamp), newest first, keeping the most recent 50. | BR-09 |

## 4. Non-functional requirements

| ID | Category | Requirement | Verification |
|---|---|---|---|
| NFR-01 | Performance | Each subprocess analyser is bounded by a 120 s timeout; GitHub API/archive calls by 30 s / 60 s. A full scan of a ~2k-line project with coverage skipped completes in about a minute on a developer laptop (baseline: 56 s). | Timing run, code review |
| NFR-02 | Usability | Defaults require no flags. Every CLI option has `--help` text. Error messages name the bad input. | Manual / UAT |
| NFR-03 | Reliability | Failure of any one audit module shall not abort the scan. The module yields an empty result and a named warning. | Code review ([ADR-0002](../03-design/adr/0002-fault-isolated-audit-runner.md)); test gap noted in the test plan |
| NFR-04 | Security | Archive extraction rejects members that resolve outside the destination, link/device members, and archives over 20,000 entries or 500 MB; downloads are capped at 500 MB. The web UI binds to loopback by default and warns otherwise; it rejects requests whose Host isn't an allowed name (DNS rebinding) and state-changing requests from another origin (CSRF). All HTML output autoescapes untrusted text. Untrusted code is never executed without explicit opt-in. Remote fetches use hard-coded `https://` hosts. | 25 security tests, [Threat Model](../08-security/THREAT_MODEL.md) |
| NFR-05 | Maintainability | Each audit is a single module behind a uniform `analyze_*(root, …) -> Result` signature. PyAudit's own health score stays ≥ 75 (enforced in CI). | CI self-audit job |
| NFR-06 | Portability | Runs on Python 3.10–3.12 on Linux and Windows. Subprocesses use `sys.executable -m <tool>` so no `PATH` assumptions are made. | CI matrix |
| NFR-07 | Testability | Pure functions (config parsing, manifest extraction, URL detection, archive extraction) are unit-testable without network access. | Test suite |
| NFR-08 | Cost / licensing | No component requires an account, API key or paid licence. | Dependency review ([BRD §9](BRD.md#9-cost-benefit-summary)) |
| NFR-09 | Privacy | No telemetry. Outbound network calls are limited to GitHub (URL scans) and vulnerability databases (dependency audit). | Code review |

## 5. External interface requirements

| Interface | Detail |
|---|---|
| CLI | `pyaudit scan`, `pyaudit compare`, `pyaudit web`. Exit codes: 0 success, 1 gate failure, regression or invalid input. |
| HTTP (web UI) | `GET /`, `POST /scan`, `GET /scan/<job_id>/status`, `GET /report/<scan_id>`, `GET /report/<scan_id>/download/<html\|json>`. Cross-site and wrong-Host requests get 403; oversized uploads get 413. Specified in [Detailed Design §6](../03-design/DETAILED_DESIGN.md#6-web-ui-http-interface). |
| File: config | `.pyaudit.toml` (TOML). |
| File: report | JSON schema described in [Detailed Design §5](../03-design/DETAILED_DESIGN.md#5-json-report-schema). |
| Analysers | radon and vulture via Python API; pylint, bandit, pip-audit and coverage via `python -m` subprocess with JSON output. |

## 6. User stories (with acceptance criteria)

**US-1 (UC-01, FR-02/08/10).** *As a developer, I want one command that tells me what to fix first, so I don't have to learn six tools.*
- Given a project directory, when I run `pyaudit scan <dir>`, then I see six audit summary lines and an overall score.
- High-severity findings appear above medium ones.

**US-2 (UC-05, FR-12).** *As a tech lead, I want CI to fail when quality drops below an agreed bar.*
- Given `--ci --min-score 75` and a score of 74, the process exits 1 and prints the reason.
- Given a score of 75, it exits 0.

**US-3 (UC-06, FR-13).** *As a reviewer, I want to see whether a branch made things worse.*
- Given two JSON reports where security-high went from 0 to 1, `compare` shows `+1` in red and exits 1.

**US-4 (UC-03, FR-15/16).** *As someone who doesn't use a terminal, I want to drop a zip into a web page and get a report.*
- Uploading a `.zip` starts a scan. The page shows the current stage, then opens the report.
- Uploading an archive containing `../evil.py` is rejected with an error (NFR-04).

**US-5 (UC-07, FR-09).** *As a maintainer, I want to exclude vendored code from every scan without repeating flags.*
- With `paths = ["vendor"]` in `.pyaudit.toml`, no finding references `vendor/`.

## 7. Requirements status summary

| Group | Count | Implemented | Automated tests | Notes |
|---|---|---|---|---|
| Functional (FR-01 – FR-19) | 19 | 19 | 14 have automated tests (fully or partly) | 5 are verified manually or in CI only; see the [traceability matrix](../05-testing/TEST_PLAN.md#4-requirements-traceability-matrix) |
| Non-functional (NFR-01 – NFR-09) | 9 | 9 | 4 automated (NFR-04, 05, 06, 07) | The others are verified by review or measurement |

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-20 | First baselined version, derived from release 0.1.0 as built. |
| 1.1 | 2026-12-20 | Security fixes: FR-06 failure handling, FR-07 untrusted-code rule, FR-15 limits and cleanup, FR-18 bounded history, NFR-04 web protections. |
