# Test Plan and Test Report: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-TST-001 |
| Version | 1.1 (0.1.0 + security fixes) |
| Parent | [SRS](../02-requirements/SRS.md) |
| Last execution | 2026-12-20: **55 passed, 0 failed** (pytest, ~4 s) |

---

## 1. Objectives

1. Verify each functional requirement (FR-xx) and the testable non-functional requirements (NFR-xx).
2. Guard against regressions on every push and pull request (CI).
3. Keep PyAudit's own code healthy by running PyAudit on itself as a quality gate (dogfooding).
4. Make gaps visible and plan how to close them, rather than claiming coverage that doesn't exist.

## 2. Test strategy

| Level | What | How | Where |
|---|---|---|---|
| **Unit** | Pure logic: config parsing, manifest extraction, URL detection, ignore merging, target resolution, web input normalisation | pytest with `tmp_path` and `monkeypatch`; **no network** | `tests/test_config.py`, `test_dependencies.py`, `test_fsutils.py`, `test_cli.py`, `test_web_inputs.py` |
| **Integration** | Each audit adapter against the *real* analyser engine | Run radon / pylint / vulture / bandit on deliberately bad fixtures in `tests/fixtures/` and assert specific findings | `test_complexity.py`, `test_static.py`, `test_deadcode.py`, `test_security.py` |
| **Security** | Zip-slip, tar link escape, archive/download limits; web XSS escaping, cross-site (CSRF) and DNS-rebinding rejection, untrusted-code execution guard, temp cleanup, upload limit | Malicious archives built in `tmp_path`; Flask `test_client` with forged `Origin`/`Referer`/`Host` headers; `run_audit` replaced by a recorder so route tests run in milliseconds | `test_fsutils.py`, `test_web_security.py`, `test_cli.py` (GitHub trust) |
| **System / acceptance** | End-to-end CLI on a real project, with a quality gate | `pyaudit scan . --skip-coverage --ci --min-score 75` | CI `self-audit` job |
| **Compatibility** | Python 3.10 / 3.11 / 3.12 | GitHub Actions matrix | CI `test` job |
| **Manual / UAT** | Web UI flows, HTML report interactions, GitHub URL scans | Checklist in §8 | Before each release |

### 2.1 Test fixtures
`tests/fixtures/` holds intentionally poor code: `high_complexity.py`, `dead_code.py` and
`security_issues.py`. They are **excluded from PyAudit's self-audit** through this repo's
`.pyaudit.toml` (`[pyaudit.ignore] paths = ["fixtures"]`) so they don't distort the score.

## 3. Test environment

| Environment | OS | Python | Trigger |
|---|---|---|---|
| CI (`test` job) | ubuntu-latest | 3.10, 3.11, 3.12 | push to `main`, every pull request |
| CI (`self-audit` job) | ubuntu-latest | 3.12 | after `test` passes |
| Local (reference run for this report) | Windows 11 | 3.14 | manual |

## 4. Requirements traceability matrix

Legend: ✅ automated test · 🟡 partially automated · 🔵 verified in CI pipeline · 🧪 manual only

| Req | Description (short) | Verification | Test(s) |
|---|---|---|---|
| FR-01 | Validate local path / GitHub URL | ✅ | `test_cli::test_resolve_scan_target_*` (3) |
| FR-02 | Complexity + risk + MI | ✅ | `test_complexity` (2) |
| FR-03 | pylint categorisation | ✅ | `test_static::test_analyze_static_finds_missing_docstrings` |
| FR-04 | Dead code detection | ✅ | `test_deadcode::test_analyze_deadcode_finds_unused_items` |
| FR-05 | bandit findings by severity | ✅ | `test_security::test_analyze_security_finds_shell_injection_and_eval` |
| FR-06 | Manifest resolution + pip-audit | ✅ | `test_dependencies` (10: manifests, fallback, failed run → not scanned, exit-1-with-vulns, unexpected JSON) |
| FR-07 | Coverage via target's pytest; never for untrusted sources | 🟡 | Untrusted skip: `test_untrusted_source_never_runs_coverage`, `test_github_scan_*` (2), `test_local_*` (2). Running coverage itself: manual. **Gap G-3** |
| FR-08 | Health score + grade | 🔵 | Indirectly by the CI gate and CLI tests (74 % line coverage). **Gap G-1** (no dedicated tests) |
| FR-09 | `.pyaudit.toml` + precedence | 🟡 | `test_config` (3). Precedence in `cli.scan` untested (**G-2**) |
| FR-10 | Terminal output | 🔵 🧪 | CI self-audit log |
| FR-11 | HTML / JSON reports | 🟡 | Web report template rendered in `test_web_report_escapes_finding_text`; JSON contract untested (**G-4**) |
| FR-12 | `--ci --min-score` exit code | 🔵 | CI self-audit job. **Gap G-2** |
| FR-13 | `compare` regressions | 🧪 | **Gap G-5** |
| FR-14 | GitHub URL fetch + safe extraction | 🟡 | `test_fsutils` URL detection (2), extraction and limits (8), download cap (1). Live network fetch not tested (by design) |
| FR-15 | Web input modes | 🟡 | `test_web_inputs` (4: snippet, `.py` upload, local path trust, failed-upload cleanup). GitHub branch untested |
| FR-16 | Background jobs + status | ✅ | `test_web_security` route tests start jobs and poll `/scan/<id>/status` to completion |
| FR-17 | Report view + downloads | 🧪 | Report template covered by the XSS test; routes and downloads: **Gap G-6** |
| FR-18 | Session history | ✅ | `test_scan_history_is_bounded` |
| FR-19 | Ignore rules below root only | 🟡 | `test_fsutils::test_merge_ignore_dirs_*` (2) |
| NFR-03 | Fault isolation | 🧪 | Code review. **Gap G-7** |
| NFR-04 | Security controls | ✅ | 25 tests: zip-slip, tar symlink/hard link, size/entry/download caps, autoescape (2), cross-site and rebinding (7), untrusted-code guard (5), temp cleanup (3), upload limit, history bound |
| NFR-05 | Self health score ≥ 75 | 🔵 | CI `self-audit` |
| NFR-06 | Python 3.10–3.12 | 🔵 | CI matrix |
| NFR-07 | Network-free unit tests | ✅ | Whole suite runs offline (GitHub resolution, pip-audit and the audit runner are monkeypatched where needed) |

## 5. Test inventory

| File | Tests | Type |
|---|---|---|
| `test_cli.py` | 6 | Unit (target resolution; GitHub trust via `CliRunner`) |
| `test_complexity.py` | 2 | Integration (radon) |
| `test_config.py` | 3 | Unit |
| `test_deadcode.py` | 1 | Integration (vulture) |
| `test_dependencies.py` | 10 | Unit (manifests; pip-audit failure handling) |
| `test_fsutils.py` | 12 | Unit + security |
| `test_security.py` | 1 | Integration (bandit) |
| `test_static.py` | 1 | Integration (pylint) |
| `test_web_inputs.py` | 4 | Unit |
| `test_web_security.py` | 15 | Security (Flask `test_client`) |
| **Total** | **55** | |

## 6. Latest results (2026-12-20)

**pytest:** 55 passed in ~4 s. The suite leaves no temp directories behind.

**Self-audit** (`pyaudit scan . --skip-coverage`): health score **85 / 100 (B)**, gate 75 → **PASS**.

![Self-audit report](../images/screenshots/html-report.png)

**Security fix verification (beyond unit tests)**, against a running `pyaudit web`:

| Check | Method | Result |
|---|---|---|
| Cross-site POST with a foreign `Origin` | curl | 403 |
| DNS-rebinding `Host: attacker.example` | curl | 403 |
| Same-origin POST; non-browser POST without `Origin` | curl | 200 / 200 |
| Auto-submitting attack form served from `127.0.0.1:8800` | Real browser (Edge via puppeteer) | 403 `Cross-site request blocked` |
| Normal scan through the UI (paste code → report) | Real browser | Report rendered; coverage shows the untrusted-source skip reason |
| Temp-dir cleanup | Count of `pyaudit-*` dirs before and after scans | Cleaned up |

**Unit-test line coverage of `pyaudit/`** (`coverage run --source=pyaudit -m pytest`): **70 %**, up from 50 % before the security work.

| Module | Stmts | Cover | | Module | Stmts | Cover |
|---|---|---|---|---|---|---|
| `models.py` | 103 | 98 % | | `scorer.py` | 34 | 74 % |
| `config.py` | 28 | 89 % | | `fsutils.py` | 105 | 72 % |
| `web/app.py` | 175 | 83 % | | `report/generator.py` | 36 | 72 % |
| `audit/deadcode.py` | 18 | 83 % | | `cli.py` | 189 | 51 % |
| `audit/complexity.py` | 34 | 79 % | | `runner.py` | 34 | 38 % |
| `audit/static.py` | 28 | 79 % | | `audit/coverage.py` | 31 | 23 % |
| `audit/security.py` | 26 | 77 % | | `report/serialize.py` | 21 | 14 % |
| `audit/dependencies.py` | 108 | 74 % | | **Total** | **971** | **70 %** |

## 7. Known gaps and improvement plan

| ID | Gap | Risk | Planned test | Status |
|---|---|---|---|---|
| G-1 | `scorer.py` has no dedicated unit tests (74 % reached indirectly) | Silent scoring changes affect every user's gate | Table-driven tests for each penalty, each cap, the floor, grade boundaries (59/60/69/70/79/80/89/90), and skipped audits incurring no penalty | Open (0.2.0) |
| G-2 | CLI `scan` precedence, `--ci` exit code and output format by extension untested | Gate behaviour could regress | `CliRunner` with `run_audit` monkeypatched (the pattern now exists in `test_cli.py`) | Partly closed: GitHub trust handling covered |
| G-3 | Running the coverage audit itself untested | Most fragile module | Fixture project with one passing test; assert `available` and a non-zero percentage | Open (0.2.0) |
| G-4 | JSON serialisation untested | Broken JSON contract breaks `compare` | Snapshot of JSON keys | Open (0.2.0) |
| G-5 | `compare` untested | Regression detection could invert | Two synthetic JSON files: improved → exit 0, worsened → exit 1 | Open (0.2.0) |
| G-6 | Flask routes | Web regressions | `test_client` for every route | Mostly closed: scan start, 403/413, status polling, history. Still open: 400 on bad input, 404s, downloads |
| G-7 | Runner fault isolation untested | NFR-03 could silently break | Monkeypatch one `analyze_*` to raise; assert a warning and the other results present | Open (0.2.0) |
| G-8 | Python 3.13 / 3.14 not in the CI matrix | Compatibility drift | Extend the matrix | Open (0.2.0) |

**Target for 0.2.0:** ≥ 80 % line coverage of `pyaudit/`, and a `--cov-fail-under` gate in CI.

## 8. Manual test checklist (run before each release)

| ID | Steps | Expected |
|---|---|---|
| MT-01 | `pyaudit scan tests/fixtures --skip-coverage` | 1 HIGH complexity function, 8 dead-code items, 1 HIGH + 1 MEDIUM security finding; score 65 (D) as of 2026-12-20 |
| MT-02 | `pyaudit scan . --output r.html`; open it | Gauge, grade, six stat cards; filter and sort work; theme toggle persists across reload |
| MT-03 | `pyaudit scan . --output r.json`; then `pyaudit compare r.json r.json` | "No regressions", exit 0 |
| MT-04 | `pyaudit scan https://github.com/psf/requests` | Downloads and scans; coverage shows "skipped for remote repository"; temp dir removed afterwards |
| MT-05 | `pyaudit scan ./does-not-exist` | Red error, exit 1 |
| MT-06 | `pyaudit scan . --ci --min-score 99` | "CI check failed", exit 1 |
| MT-07 | `pyaudit web` → local path scan | Stage progress shown; report opens; HTML/JSON downloads work; history row added |
| MT-08 | `pyaudit web` → upload a `.zip` | Scan completes |
| MT-09 | `pyaudit web` → upload a zip containing `../x.py` | Error message, no file written outside temp |
| MT-10 | `pyaudit web` → paste code snippet | Scan of a single `app.py` completes |
| MT-11 | `pyaudit web --host 0.0.0.0` | Exposure warning printed |
| MT-12 | With `pyaudit web` running, open an HTML page from another origin that auto-submits a form to `/scan` | 403 "Cross-site request blocked"; no scan in history |
| MT-13 | `pyaudit web` → GitHub URL or upload with "Skip coverage" unchecked | Report shows coverage "skipped for untrusted source" |

## 9. Entry and exit criteria

**Entry (start of a test cycle):** the code builds with `pip install -e .`; the fixtures are present.

**Exit (release):**
- 100 % of automated tests pass on every Python version in the CI matrix.
- CI self-audit score ≥ 75.
- Manual checklist MT-01 to MT-13 executed, with no open Critical/High defects.
- CHANGELOG updated.

## 10. Defect management

Defects are tracked as GitHub Issues using the [bug report template](../../.github/ISSUE_TEMPLATE/bug_report.yml).

| Severity | Definition | Example | Release blocker? |
|---|---|---|---|
| Critical | Wrong score/gate result, or a security flaw | `--ci` exits 0 below `--min-score`; zip-slip bypass | Yes |
| High | An audit silently returns nothing for valid input | bandit output format change empties the security section | Yes |
| Medium | Incorrect or misleading output; workaround exists | Wrong path re-anchoring | No |
| Low | Cosmetic | Unstyled select element in the web form | No |
