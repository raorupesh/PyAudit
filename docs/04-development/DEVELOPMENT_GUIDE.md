# Development Guide: PyAudit

How to set up, change, test and submit code for PyAudit. For the contribution etiquette,
see [CONTRIBUTING.md](../../CONTRIBUTING.md).

---

## 1. Local setup

```bash
git clone https://github.com/raorupesh/PyAudit.git
cd PyAudit
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -e .
pytest                          # 55 tests, ~5 s
pyaudit scan . --skip-coverage  # self-audit; should report ≥ 75
```

Python **3.10+** is required. All six analysers install as normal dependencies; there is
nothing else to install.

## 2. Project layout

See [Architecture §5.2](../03-design/ARCHITECTURE.md#52-source-layout). In short:
`cli.py` / `web/` (presentation) → `runner.py`, `scorer.py`, `config.py`, `fsutils.py`
(core) → `audit/*.py` (adapters) → third-party engines. `report/` renders the output.

## 3. Coding standards

| Area | Rule |
|---|---|
| Typing | Type-hint public functions; use `X \| None` (3.10+ syntax). |
| Data | Audit results are `@dataclass`es in `models.py`. Derived numbers are `@property`s, never stored fields. |
| Paths | `pathlib.Path` everywhere. Display paths relative to the scan root (`fsutils.relative_path`). |
| Subprocesses | `[sys.executable, "-m", tool, ...]`, `capture_output=True`, `text=True`, an explicit `timeout`, JSON output. Never `shell=True`. See [ADR-0003](../03-design/adr/0003-subprocess-isolation-for-analysers.md). |
| Errors | Audit modules handle expected failures and return an empty or `available=False` result. Don't let tool errors escape. Use broad `except` only with a `# noqa` and a reason. |
| Security suppressions | `# nosec <ID> - <justification>` only, as in `fsutils.py`. |
| Output | The CLI prints through the module-level Rich `console`, never `print()`. |
| Templates | Jinja2 with autoescape (set explicitly; Flask's default skips `*.html.j2`). Never apply the `safe` filter to finding data. Shared report markup belongs in `report_body.html.j2` ([ADR-0005](../03-design/adr/0005-shared-report-context-for-cli-and-web.md)). |
| Untrusted code | Never execute code from a GitHub URL, upload or snippet without explicit opt-in ([ADR-0008](../03-design/adr/0008-web-ui-request-trust-and-untrusted-code.md)). New web routes that change state are automatically covered by the Origin check. |
| Quality bar | Don't lower PyAudit's self-audit score. CI fails below 75. |

## 4. Branching and pull request workflow

The repository has a single long-lived branch, `main`. It is always releasable and protected by CI. Feature branches are short-lived and deleted as soon as they merge.

![Git workflow](../images/git-workflow.png)

*The diagram illustrates the workflow; the branch names are examples.*

1. **Branch** from `main`: `feature/<short-name>`, `fix/<short-name>`, `docs/<short-name>` or `chore/<short-name>`.
2. **Commit** small, focused changes. Use [Conventional Commits](https://www.conventionalcommits.org/) style for new work:
   `feat: scan /tree/<branch> URLs`, `fix(web): delete temp dirs after scan`, `docs: add ADR-0008`, `test: cover scorer caps`.
3. **Run locally:** `pytest` and `pyaudit scan . --skip-coverage --ci --min-score 75`.
4. **Open a PR** using the [PR template](../../.github/PULL_REQUEST_TEMPLATE.md). Link the issue and the requirement IDs it touches (FR-xx / NFR-xx).
5. **CI must be green:** the test matrix (3.10/3.11/3.12) and the self-audit gate.
6. **Review:** at least one approval when there is more than one maintainer. Squash-merge with a Conventional Commit title.
7. **Update docs in the same PR** when behaviour changes. The Definition of Done below lists which ones.

### 4.1 Definition of Done

- [ ] Code follows §3. No new pylint errors.
- [ ] Tests added or updated. `pytest` passes locally.
- [ ] Self-audit ≥ 75 and not lower than on `main` (`pyaudit compare` is a good check).
- [ ] Relevant docs updated: README usage, [SRS](../02-requirements/SRS.md) if a requirement changed, the [Test Plan](../05-testing/TEST_PLAN.md) traceability row, and an [ADR](../03-design/adr/README.md) for any lasting design decision.
- [ ] Diagrams re-rendered if a `.mmd` changed (§7).
- [ ] `CHANGELOG.md` entry under *Unreleased*.

## 5. Running checks

```bash
pytest                                   # all tests
pytest tests/test_dependencies.py -q     # one file
coverage run --source=pyaudit -m pytest && coverage report   # unit-test coverage
pyaudit scan . --skip-coverage --output report.html          # self-audit report
pyaudit scan . --skip-coverage --output after.json           # then compare to main's
pyaudit compare before.json after.json
```

## 6. How to add a new audit

This walkthrough uses a hypothetical `docstrings` audit as the example.

1. **Model**: in `models.py`, add `DocstringIssue` and `DocstringResult` (with count `@property`s), and add a `docstrings: DocstringResult` field to `AuditResults`.
2. **Adapter**: create `pyaudit/audit/docstrings.py` with `analyze_docstrings(root, timeout=120, ignore_dirs=None) -> DocstringResult`. Follow the subprocess and error rules in §3, and accept `ignore_dirs`.
3. **Runner**: in `runner.py`, add one `_safe("docstrings", lambda: analyze_docstrings(...), DocstringResult())` line, and pass the result into `AuditResults`.
4. **Score**: in `scorer.py`, add a **capped** penalty unless the finding is an exploitable risk. Record the weighting decision in a new ADR that amends [ADR-0007](../03-design/adr/0007-weighted-penalty-health-score.md).
5. **Serialise**: in `report/serialize.py`, add the computed properties to the payload.
6. **Present**: add a `_print_docstrings` function in `cli.py`, a stat card and section in `report_body.html.j2`, and a row in `compare` if it should gate regressions.
7. **Test**: add a fixture in `tests/fixtures/` and `tests/test_docstrings.py`, plus a scorer test for the new penalty.
8. **Document**: add an FR in the SRS, a traceability row in the Test Plan, a row in the README "What it checks" table, and a CHANGELOG entry.

## 7. Documentation and diagrams

- Docs are Markdown under `docs/`, organised by SDLC phase (see [docs/README.md](../README.md)).
- Diagrams are **docs-as-code**: edit the Mermaid source in `docs/diagrams/*.mmd`, then run:

  ```bash
  sh scripts/render-diagrams.sh   # needs Node.js; uses npx @mermaid-js/mermaid-cli
  ```

  Commit the `.mmd` and the regenerated `docs/images/*.png` together.
- Screenshots in `docs/images/screenshots/` come from a real self-audit. Refresh them when the UI changes noticeably.
