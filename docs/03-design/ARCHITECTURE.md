# Software Architecture: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-ARC-001 |
| Version | 1.1 (release 0.1.0 + security fixes) |
| Template | Based on [arc42](https://arc42.org); C4-style context and component views |
| Related | [SRS](../02-requirements/SRS.md) · [Detailed Design](DETAILED_DESIGN.md) · [ADRs](adr/README.md) · [Threat Model](../08-security/THREAT_MODEL.md) |

Diagram sources live in [`docs/diagrams/`](../diagrams) as Mermaid (`.mmd`) and are
rendered to [`docs/images/`](../images) by [`scripts/render-diagrams.sh`](../../scripts/render-diagrams.sh).

---

## 1. Goals and quality attributes

| Priority | Quality attribute | What it means here | How the architecture delivers it |
|---|---|---|---|
| 1 | **Reliability** | One broken analyser never sinks a scan. | Fault-isolated runner; subprocess tools; defensive JSON parsing ([ADR-0002](adr/0002-fault-isolated-audit-runner.md)) |
| 2 | **Extensibility** | Adding a seventh audit is a small, local change. | Uniform `analyze_*(root) -> XResult` contract; typed models |
| 3 | **Consistency** | CLI and web show identical results. | One runner, one scorer, one report context shared by both front ends ([ADR-0005](adr/0005-shared-report-context-for-cli-and-web.md)) |
| 4 | **Portability** | Works on Windows/Linux/macOS, Python 3.10+. | `sys.executable -m tool`; `pathlib` everywhere |
| 5 | **Zero cost** | No accounts or keys. | Only OSS analysers ([ADR-0001](adr/0001-use-pip-audit-instead-of-safety.md)) |

## 2. Constraints

- Python ≥ 3.10; packaged with setuptools (`pyproject.toml`), console script `pyaudit`.
- Must wrap existing analysers rather than reimplement them.
- Runs on the user's machine. There is no server-side deployment target.

## 3. System context

![System context](../images/system-context.png)

PyAudit is used by developers (CLI or browser) and by CI systems. It reads the target
project, executes the target's test suite for coverage, and makes two kinds of outbound
calls: GitHub (only for URL scans) and vulnerability databases via pip-audit (only for the
dependency audit).

## 4. Solution strategy

| Problem | Strategy |
|---|---|
| Six tools with six output formats | An **adapter per tool** (`pyaudit/audit/*.py`) normalises output into typed dataclasses (`models.py`). |
| Tools crash, hang or change output | **Run tools out of process** where possible, add **timeouts**, and wrap every module call in the runner's `_safe()` guard. |
| Two front ends | **Layered architecture**: presentation (CLI, web) → core (runner, scorer, config, fsutils) → audits → engines, with reporting as a separate layer. |
| One comparable number | A **pure scoring function** over `AuditResults` (no I/O), so it's easy to reason about and test. |
| Long scans in a browser | **Background thread + polling** with per-stage progress callbacks ([ADR-0004](adr/0004-in-memory-background-jobs-for-web-ui.md)). |

## 5. Building block view

![Component architecture](../images/component-architecture.png)

### 5.1 Layer responsibilities

| Layer | Modules | Responsibility | Depends on |
|---|---|---|---|
| Presentation | `cli.py`, `web/app.py`, `web/templates/` | Parse input, resolve the target, show results, set exit codes / HTTP status | Core, Reporting |
| Core | `runner.py`, `scorer.py`, `config.py`, `fsutils.py`, `models.py` | Orchestrate audits, compute the score, load config, walk files, fetch and extract archives | Audit |
| Audit | `audit/complexity.py`, `static.py`, `deadcode.py`, `security.py`, `dependencies.py`, `coverage.py` | Run one analyser and normalise its output | Engines, `models`, `fsutils` |
| Engines | radon, vulture (in-process); pylint, bandit, pip-audit, coverage+pytest (subprocess) | The actual analysis | none |
| Reporting | `report/generator.py`, `report/serialize.py`, `report/templates/` | Build the shared report context; render HTML; serialise JSON | `models`, `scorer` |

**Dependency rule:** arrows only point downwards. The audit modules never import from
presentation or reporting, and `models.py` imports nothing from the project.

### 5.2 Source layout

```text
pyaudit/
├── cli.py                 # Typer app: scan, compare, web
├── runner.py              # run_audit(): fault-isolated orchestration
├── scorer.py              # calculate_health_score(), grade_for_score()
├── config.py              # .pyaudit.toml → PyAuditConfig
├── fsutils.py             # file walking, ignore rules, GitHub fetch, safe extraction
├── models.py              # dataclasses for every audit result
├── audit/                 # one adapter per analyser
│   ├── complexity.py      #   radon (cc_visit, mi_visit)
│   ├── static.py          #   pylint  --output-format=json
│   ├── deadcode.py        #   vulture API
│   ├── security.py        #   bandit  -f json
│   ├── dependencies.py    #   pip-audit -f json (+ manifest conversion)
│   └── coverage.py        #   coverage run -m pytest; coverage json
├── report/
│   ├── generator.py       # build_report_context(), generate_html()
│   ├── serialize.py       # results_to_dict() → JSON
│   └── templates/         # Jinja2: report, body, styles, theme toggle
└── web/
    ├── app.py             # Flask factory, routes, job threads
    └── templates/         # index, report wrapper, web styles
tests/                     # pytest suite + deliberately bad fixtures
```

### 5.3 Data model

All audit output flows through one aggregate, `AuditResults`. Counts and ratios are
computed `@property`s, so they can never drift from the underlying findings.

![Data model](../images/data-model.png)

## 6. Runtime view

### 6.1 CLI scan (UC-01, UC-02, UC-05)

![CLI scan sequence](../images/scan-sequence-cli.png)

Key points:
1. **Target resolution** happens first. GitHub URLs become a temp directory that is always removed in a `finally` block.
2. **Config resolution** follows the precedence *CLI flag, then `.pyaudit.toml`, then default*.
3. **The runner** calls the six modules in a fixed order. Any exception becomes a `ModuleWarning` and an empty result.
4. **Scoring** is a pure function of the results and the coverage target.
5. **The exit code** is 1 only for a failed `--ci` gate or invalid input.

![Config precedence](../images/config-precedence.png)

### 6.2 Web scan (UC-03)

![Web scan sequence](../images/scan-sequence-web.png)

The Flask request thread only prepares the target and starts a daemon thread. The browser
polls `/scan/<job_id>/status`, which exposes the stage name reported through the runner's
`on_stage` callback.

![Web job lifecycle](../images/web-job-state.png)

### 6.3 Dependency manifest resolution

![Dependency resolution](../images/dependency-resolution.png)

## 7. Deployment view

![Deployment](../images/deployment.png)

| Node | What runs | Notes |
|---|---|---|
| Developer workstation | `pyaudit` CLI; `pyaudit web` (Flask dev server, threaded) on `127.0.0.1:8765` | Single user. State lives in process memory (last 50 scans) and is lost on restart. Requests must carry an allowed Host and same-origin Origin. |
| CI runner | `pip install -e .`, `pytest`, `pyaudit scan --ci` | Report uploaded as a build artifact. See [Release & CI/CD](../06-release/RELEASE_PROCESS.md). |
| GitHub / PyPI / OSV | External services | Contacted only for URL scans and the dependency audit. |

The web UI is **not** designed for multi-user hosting. Doing that would need
authentication, a production WSGI server, persistent storage and per-user isolation (see the [Roadmap](../09-maintenance/ROADMAP.md)).

## 8. Cross-cutting concepts

| Concept | Implementation |
|---|---|
| **Error handling** | Three tiers. (1) Each audit module catches tool-specific failures (timeout, bad JSON, `SyntaxError`) and returns an empty or `available=False` result. (2) `runner._safe()` catches anything else and records a `ModuleWarning`. (3) The CLI and web report warnings to the user; only input errors are fatal. |
| **Path handling** | `fsutils.iter_python_files` checks ignore names only *below* the root, so a project living inside a folder named `venv` is still scanned. Findings are re-anchored to root-relative paths for display. |
| **Ignore rules** | One merged set (`DEFAULT_IGNORE_DIRS ∪ config paths`) is passed to every module and translated into each tool's own syntax (pylint `--ignore`, bandit `-x`, coverage `--omit`). |
| **Templating** | Jinja2 with `select_autoescape(["html", "j2"])` in both the standalone and Flask environments. The Flask default would not escape `*.html.j2` templates ([Threat Model T-09](../08-security/THREAT_MODEL.md#4-threats-stride)). The standalone HTML report and the web report share `report_body.html.j2` and `build_report_context()`. |
| **Configuration** | Dataclass `PyAuditConfig`. Malformed TOML degrades to defaults instead of failing ([ADR-0006](adr/0006-pyaudit-toml-config-precedence.md)). |
| **Security** | *Untrusted code is never executed* without explicit opt-in (`ScanTarget.trusted`, `--allow-untrusted-tests`). Archive extraction rejects traversal, links and devices, and enforces size and entry caps. The web UI checks the Host header (DNS rebinding) and Origin/Referer (CSRF), limits uploads and history, and deletes temp copies. Loopback default bind; hard-coded HTTPS hosts; `# nosec` only with a written justification. See [ADR-0008](adr/0008-web-ui-request-trust-and-untrusted-code.md) and the [Threat Model](../08-security/THREAT_MODEL.md). |
| **Observability** | Rich terminal output, per-module warnings, web job stage. No telemetry, by design (NFR-09). |

## 9. Architecture decisions

| ADR | Decision |
|---|---|
| [0001](adr/0001-use-pip-audit-instead-of-safety.md) | Use pip-audit rather than safety for the dependency audit |
| [0002](adr/0002-fault-isolated-audit-runner.md) | Fault-isolated runner: a failed module yields an empty result plus a warning |
| [0003](adr/0003-subprocess-isolation-for-analysers.md) | Run pylint, bandit, pip-audit and coverage as subprocesses |
| [0004](adr/0004-in-memory-background-jobs-for-web-ui.md) | Web UI uses in-memory background jobs with polling |
| [0005](adr/0005-shared-report-context-for-cli-and-web.md) | One report context and template shared by the CLI and web |
| [0006](adr/0006-pyaudit-toml-config-precedence.md) | `.pyaudit.toml` with CLI-flag-wins precedence |
| [0007](adr/0007-weighted-penalty-health-score.md) | Weighted-penalty health score with caps |
| [0008](adr/0008-web-ui-request-trust-and-untrusted-code.md) | Web UI request trust (Host + Origin checks) and never executing untrusted code |

## 10. Quality scenarios

| ID | Scenario | Expected response | Status |
|---|---|---|---|
| QS-1 | pylint is uninstalled or crashes mid-scan. | The static section is empty, a warning is printed, and the other five audits plus the score are still produced. | Met by design |
| QS-2 | A target file contains Python 2 syntax. | radon skips that file and the rest of the complexity audit completes. | Met |
| QS-3 | A malicious `.zip` contains `../../evil.py`. | Extraction raises `ValueError` before writing anything. | Met (tested) |
| QS-4 | A developer adds a seventh audit. | One new module, one model, one runner line, one scorer rule and one template section. See the [Development Guide](../04-development/DEVELOPMENT_GUIDE.md#6-how-to-add-a-new-audit). | Met |
| QS-5 | The target's test suite hangs. | The coverage audit times out after 120 s and is marked unavailable. | Met |
| QS-6 | While `pyaudit web` runs, the user visits a malicious site that auto-submits a scan of an attacker's repo. | Request rejected with 403; nothing is downloaded or executed. | Met (tested; verified in a real browser) |
| QS-7 | pip-audit can't reach the network. | Dependency audit is reported as skipped with the reason, never as "0 vulnerable". | Met (tested) |

## 11. Risks and technical debt

| ID | Item | Impact | Plan |
|---|---|---|---|
| TD-1 | ~~Web UI never deletes temp directories.~~ | | **Resolved** (R-03) |
| TD-2 | Web history is in-memory (now bounded to 50 scans / 200 finished jobs). | History lost on restart. | Optional persistence (R-07) |
| TD-3 | The coverage audit executes a *local* project's tests with the user's privileges. Remote/uploaded sources are no longer executed without opt-in. | Running an untrusted local folder without `--skip-coverage` is still code execution. | Roadmap R-21 (sandbox) |
| TD-4 | vulture reports Typer commands and Flask routes as unused (60 % confidence false positives). | Inflates dead-code count in PyAudit's own score. | Roadmap R-09 (vulture whitelist) |
| TD-5 | Four functions exceed complexity 10 (`cli.scan` 15, `web._prepare_scan_target` 12, `analyze_coverage` 11, `analyze_dependencies` 11). | Harder to change safely. | Roadmap R-10 |
| TD-6 | Unit-test line coverage is 70 %; `scorer.py` has no dedicated tests. | Scoring regressions could go unnoticed. | [Test Plan §7](../05-testing/TEST_PLAN.md#7-known-gaps-and-improvement-plan) |
