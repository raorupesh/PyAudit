# Detailed Design: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-DDD-001 |
| Version | 1.1 (0.1.0 + security fixes) |
| Parent | [Architecture](ARCHITECTURE.md) |

This document specifies module contracts, algorithms, file formats and interfaces at the
level needed to implement or change them safely.

---

## 1. Module contracts

Every audit module exposes one function with the same shape:

```python
def analyze_<name>(root: Path, ..., ignore_dirs: set[str] | None = None) -> <Name>Result
```

| Module | Function | Engine and invocation | Timeout | Failure → result |
|---|---|---|---|---|
| `audit/complexity.py` | `analyze_complexity(root, high_threshold=10, medium_threshold=5, ignore_dirs)` | `radon.complexity.cc_visit`, `radon.metrics.mi_visit` (in-process, per file) | none (pure parsing) | File skipped on `UnicodeDecodeError`/`OSError`/`SyntaxError` |
| `audit/static.py` | `analyze_static(root, timeout=120, ignore_dirs)` | `python -m pylint --output-format=json --recursive=y --ignore=<names> <root>` | 120 s | `StaticResult()` on timeout, `OSError` or bad JSON |
| `audit/deadcode.py` | `analyze_deadcode(root, min_confidence=60, ignore_dirs)` | `vulture.Vulture().scavenge(files)` (in-process, explicit file list) | none | `DeadCodeResult(total_lines=n)` on any exception |
| `audit/security.py` | `analyze_security(root, timeout=120, ignore_dirs)` | `python -m bandit -r <root> -f json -q -x <names>` | 120 s | `SecurityResult()` |
| `audit/dependencies.py` | `analyze_dependencies(root, timeout=120)` | `python -m pip_audit -r <req> -f json --progress-spinner=off` | 120 s | `DependencyResult(scanned=False, reason=…)` on timeout, start failure, empty output or JSON without a `dependencies` list. The exit code is ignored (pip-audit exits 1 when it *finds* vulnerabilities) |
| `audit/coverage.py` | `analyze_coverage(root, timeout=120, ignore_dirs)` | `python -m coverage run --data-file=<tmp> --source=. --omit=<globs> -m pytest -q` (cwd=root), then `coverage json -o -` | 120 s each | `CoverageResult(available=False, reason=…)` |

**Why `sys.executable -m tool`:** it uses the same interpreter and virtualenv as PyAudit,
so there's no `PATH` lookup and no "wrong pylint" problem. See [ADR-0003](adr/0003-subprocess-isolation-for-analysers.md).

### 1.1 Runner

```python
run_audit(root, complexity_threshold=10, skip_coverage=False,
          ignore_dirs=None, on_stage=None) -> tuple[AuditResults, list[ModuleWarning]]
```

- Order: complexity, static, deadcode, security, dependencies, coverage.
- `medium_threshold = complexity_threshold // 2`.
- `on_stage(name)` is called before each module, and for `coverage` even when skipped, so the web progress always completes.
- `_safe(name, fn, empty)` catches `Exception` and appends `ModuleWarning(module, str(e))`.

### 1.2 Path re-anchoring

pylint and bandit report paths relative to the *process CWD*. Both adapters compute
`(Path.cwd() / reported).resolve().relative_to(root.resolve())` and fall back to the raw
path if it lies outside the root. vulture and radon receive absolute paths and use
`fsutils.relative_path()`.

## 2. Risk classification (complexity)

| Condition (threshold `T`, default 10) | Risk |
|---|---|
| complexity > T | HIGH |
| T // 2 < complexity ≤ T | MEDIUM |
| complexity ≤ T // 2 | LOW |

## 3. Health score algorithm

![Health score](../images/health-score.png)

```text
score = 100
score -= min(20, int(high_risk_functions / total_functions * 100))     # if any functions
score -= min(20, 5 * static_errors + 1 * static_warnings)
score -= min(10, int(dead_lines / total_lines * 50))                    # if any lines
score -= 10 * security_high + 3 * security_medium                       # uncapped
score -= 5 * vulnerable_dependencies                                    # uncapped
score -= min(15, int(max(0, coverage_target - coverage_pct) / 5))       # only if coverage measured
score  = max(0, score)
```

**Design rationale** ([ADR-0007](adr/0007-weighted-penalty-health-score.md)):
- *Caps* on maintainability-type penalties stop one noisy category (for example 500 pylint warnings) from zeroing the score on its own.
- Security and vulnerable dependencies are *uncapped* on purpose: each one is a concrete, exploitable risk, and three HIGH bandit findings should be able to fail a gate by themselves.
- Audits that could not run (`scanned=False`, `available=False`) incur **no** penalty. A missing signal is reported as a warning rather than treated as a bad result.
- Convention/refactor messages and LOW security findings are reported but not scored.

### 3.1 Worked example: PyAudit scanning itself (CI configuration)

| Audit | Input (measured 2026-12-20) | Penalty |
|---|---|---|
| Complexity | 4 HIGH of 152 functions → 2.63 % | −2 |
| Static | 0 errors, 9 warnings | −9 |
| Dead code | 221 of 2,471 lines → 8.94 % × 50 = 4.47 | −4 |
| Security | 0 high, 0 medium (118 low, unscored) | 0 |
| Dependencies | 0 vulnerable (from `pyproject.toml`) | 0 |
| Coverage | skipped (`--skip-coverage`) | 0 |
| **Score** | | **85 → grade B** (CI gate 75: **pass**) |

### 3.2 Grade bands and colours

| Score | Grade | Terminal colour | Summary sentence |
|---|---|---|---|
| 90–100 | A | green | "in good shape" |
| 81–89 | B | green | "in good shape" |
| 80 | B | yellow | "some issues worth addressing" |
| 70–79 | C | yellow | "some issues worth addressing" |
| 60–69 | D | yellow | "some issues worth addressing" |
| 0–59 | F | red | "needs attention before this ships" |

Grades use `≥` bands, but colour and summary text switch at `> 80`, so a score of exactly
80 is a B shown in yellow. This inconsistency is logged as Roadmap R-12.

## 4. Configuration file specification (`.pyaudit.toml`)

```toml
[pyaudit]
complexity_threshold = 10    # int, HIGH-risk threshold
coverage_target      = 80    # int, % used for the coverage penalty
skip_coverage        = false # bool, OR-ed with --skip-coverage
min_score            = 70    # int, gate for --ci

[pyaudit.ignore]
paths = ["migrations", "vendor"]  # directory/file *names*, matched at any depth
```

| Rule | Behaviour |
|---|---|
| Location | `<target root>/.pyaudit.toml` only (no parent-directory search). |
| Missing / unreadable / invalid TOML | Defaults are used silently. |
| `[pyaudit]` not a table | Defaults are used. |
| Precedence | CLI flag ▸ file ▸ default. `skip_coverage` is true if *either* source says so. |
| Web UI | Applies `ignore.paths` only. Thresholds come from the web form (known limitation). |

## 5. JSON report schema

Produced by `report/serialize.results_to_dict()`: `dataclasses.asdict(AuditResults)`
plus computed properties and `health_score`.

```text
{
  "complexity":   { "functions": [{file, name, lineno, complexity, risk}],
                    "files":     [{file, maintainability_index}],
                    "total_functions", "high_count", "medium_count", "low_count", "average_complexity" },
  "static":       { "issues": [{file, line, column, symbol, message, category}],
                    "error_count", "warning_count", "convention_count", "refactor_count" },
  "deadcode":     { "items": [{file, lineno, name, type, confidence, size}],
                    "total_lines", "dead_lines", "dead_ratio" },
  "security":     { "issues": [{file, line, severity, confidence, test_id, issue}],
                    "high_count", "medium_count", "low_count" },
  "dependencies": { "scanned", "source_file", "reason",
                    "vulnerable": [{name, installed_version, vulnerability_id, fix_versions, description}],
                    "vulnerable_count" },
  "coverage":     { "available", "reason", "overall_pct",
                    "files": [{file, percent_covered, missing_lines}] },
  "health_score": int
}
```

`pyaudit compare` reads: `health_score`, `complexity.high_count`, `static.error_count`,
`static.warning_count`, `len(deadcode.items)`, `security.high_count`,
`security.medium_count` and `dependencies.vulnerable_count`. **These keys are a public
contract.** Renaming them is a breaking change (major version bump; see the
[Release Process](../06-release/RELEASE_PROCESS.md#2-versioning-policy)).

## 6. Web UI HTTP interface

| Method & path | Request | Success response | Errors |
|---|---|---|---|
| *any* | Host header name must be in the allowed set (loopback names by default) | none | `403 {"error": "Host not allowed."}` |
| *POST/PUT/PATCH/DELETE* | `Origin` (or `Referer`) must equal the server's own origin; `null` is rejected; absent headers are allowed (non-browser clients) | none | `403 {"error": "Cross-site request blocked."}` |
| `GET /` | none | HTML: scan form and the last 50 scans | none |
| `POST /scan` | `multipart/form-data`: one of `path`, `github_url`, `source_file` (file), `paste_code`; plus `complexity_threshold`, `coverage_target`, `skip_coverage=on` | `200 {"job_id": "<12 hex>"}` | `400 {"error": "..."}` for invalid input, unsafe archive or GitHub fetch failure; `413 {"error": "Upload too large …"}` over 100 MB |
| `GET /scan/<job_id>/status` | none | `{"status": "running", "stage": "<module>"}`, `{"status": "done", "stage": "done", "scan_id": "..."}` or `{"status": "error", "error": "..."}` | `404` for an unknown job |
| `GET /report/<scan_id>` | none | HTML report and module warnings | `404` |
| `GET /report/<scan_id>/download/html` | none | `text/html` attachment `pyaudit-<id>.html` | `404` |
| `GET /report/<scan_id>/download/json` | none | `application/json` attachment `pyaudit-<id>.json` | `404` |

**Input precedence in `POST /scan`:** path, then GitHub URL, then uploaded file, then
pasted code (the first non-empty one wins). The result is a `ScanTarget(path, label,
cleanup_dir, trusted)`. Only a local path is `trusted`; for every other source coverage is
forced off with the reason *"skipped for untrusted source"*, and `cleanup_dir` is deleted
when the job ends (success or failure). Uploaded `.py` files are copied into a fresh
`project/` directory; archives go through `fsutils.extract_archive`, which applies the
path-traversal guard. Uploaded filenames are sanitised by `_safe_name` (alphanumerics plus
`- _ .`).

Non-numeric threshold fields fall back to defaults (10 / 80) instead of failing.

## 7. GitHub URL resolution

1. Accept only `http(s)://github.com/...` or `www.github.com` (`is_github_url`).
2. Parse `owner/repo` from the first two path segments and strip `.git`.
3. `GET https://api.github.com/repos/{owner}/{repo}`, then read `default_branch` (fallback `main`). Timeout 30 s.
4. Download `https://github.com/{owner}/{repo}/archive/refs/heads/{branch}.zip` into `tempfile.mkdtemp(prefix="pyaudit-github-")`. Timeout 60 s.
5. Extract with the traversal guard. If the archive has a single top-level folder (GitHub always adds one), return that folder as the project root.
6. Downloads are capped at 500 MB, and the temp dir is removed if download or extraction fails.
7. The CLI deletes the temp root in `finally`; the web UI deletes it when the scan job ends.
8. The CLI skips the coverage audit for GitHub URLs unless `--allow-untrusted-tests` is passed.

**Archive extraction rules** (`fsutils.extract_archive`, used for uploads and GitHub archives):
every member path must resolve inside the destination; tar symlink, hard-link and device
members are rejected; at most 20,000 entries and 500 MB uncompressed; tar extraction also
uses the stdlib `filter="data"` where available.

## 8. Error-handling matrix

| Situation | Where handled | User-visible result |
|---|---|---|
| Path not a directory and not a GitHub URL | `cli._resolve_scan_target` / `web._prepare_scan_target` | CLI: red error, exit 1. Web: 400 with message |
| GitHub API 404 / network error | CLI: caught in `_resolve_scan_target`. Web: job → error | "could not fetch '…': …" |
| Unsafe archive member, link member, or size/entry limit exceeded | `fsutils.extract_archive` raises `ValueError` | Web: 400; temp dir removed |
| Cross-site request / unknown Host | `web.app._cross_site_rejection` | 403 JSON |
| Upload over 100 MB | Flask `MAX_CONTENT_LENGTH` + 413 handler | 413 JSON |
| pip-audit produced no report (e.g. offline) | `analyze_dependencies` | "Dependency audit skipped (pip-audit failed: …)" |
| Unsupported upload type | `extract_archive` raises `ValueError` | Web: 400 "Unsupported archive type…" |
| Analyser timeout / missing / bad JSON | Inside each audit module | Empty section |
| Unexpected exception inside an audit | `runner._safe` | Yellow "⚠ <module> audit failed and was skipped: …" |
| No tests / tests can't run | `analyze_coverage` | "Test coverage unavailable (reason)" |
| No dependency manifest | `analyze_dependencies` | "Dependency audit skipped" |
| Score below gate with `--ci` | `cli.scan` | "CI check failed: …", exit 1 |
