# Release, CI/CD and Deployment: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-REL-001 |
| Version | 1.0 |
| Current release | 0.1.0 (`pyproject.toml`); security fixes pending release as 0.1.1 |

---

## 1. CI/CD pipeline

Defined in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). It runs on every
push to `main`/`main` and on every pull request.

![CI pipeline](../images/ci-pipeline.png)

| Job | Runs on | Steps | Fails when |
|---|---|---|---|
| `test` | ubuntu-latest × Python 3.10, 3.11, 3.12 | checkout → setup-python → `pip install -e .` → `pytest` | Any test fails on any version |
| `self-audit` (needs `test`) | ubuntu-latest, Python 3.12 | checkout → setup-python → `pip install -e .` → `pyaudit scan . --skip-coverage --ci --min-score 75 --output pyaudit-report.html` → upload artifact (always) | Health score < 75 |

The self-audit HTML report is attached to every run as the `pyaudit-report` artifact, so
reviewers can open it from the Actions run page.

**Recommended repository settings** (configure on GitHub; they aren't stored in the repo):
- Branch protection on `main`: require the `test` and `self-audit` checks; require a PR before merging; disallow force-push.
- Enable Dependabot security alerts, and the Python dependency audit itself (`pyaudit scan .` checks `pyproject.toml` with pip-audit).

## 2. Versioning policy

PyAudit follows [Semantic Versioning 2.0](https://semver.org). Its **public contract** is:

| Contract surface | Examples |
|---|---|
| CLI | Command names, flag names, default values |
| Exit codes | 0 = OK, 1 = gate failed / regression / invalid input |
| JSON report | Key names read by `compare` and by users' tooling ([Detailed Design §5](../03-design/DETAILED_DESIGN.md#5-json-report-schema)) |
| Config | `.pyaudit.toml` keys |
| Score semantics | Penalty weights, caps, grade bands |

| Change | Bump |
|---|---|
| Removing or renaming any of the above; changing exit-code meaning | **MAJOR** |
| New audit, flag, config key or JSON key; **any change to scoring weights or caps** (it shifts users' gates) | **MINOR** |
| Bug fixes, docs, refactors with identical output | **PATCH** |

While the version is `0.y.z`, breaking changes bump MINOR and are called out in the CHANGELOG.

## 3. Release checklist

1. All work for the release is merged to `main`; CI is green.
2. Run the [manual test checklist](../05-testing/TEST_PLAN.md#8-manual-test-checklist-run-before-each-release) (MT-01 to MT-13).
3. Update the test report figures in the [Test Plan §6](../05-testing/TEST_PLAN.md#6-latest-results-2026-12-20) if they changed.
4. Bump `version` in `pyproject.toml`.
5. In `CHANGELOG.md`, rename *Unreleased* to `[x.y.z] - YYYY-MM-DD` and add a fresh *Unreleased* section.
6. Commit: `chore(release): x.y.z`.
7. Tag and push: `git tag -a vx.y.z -m "PyAudit x.y.z" && git push origin vx.y.z`.
8. Create a GitHub Release from the tag, pasting the CHANGELOG section.
9. *(Once PyPI publishing is enabled, Roadmap R-13)* build and upload:
   ```bash
   python -m pip install build twine
   python -m build                # dist/pyaudit-x.y.z.tar.gz + .whl
   twine check dist/*
   twine upload dist/*
   ```
   The planned automation is a `release.yml` workflow triggered by `v*` tags that uses PyPI Trusted Publishing (OIDC, no stored tokens).

## 4. Deployment topologies

PyAudit is a developer tool, not a hosted service. "Deployment" means installing it where scans run.

![Deployment](../images/deployment.png)

### 4.1 Developer workstation

```bash
pip install -e .            # from source (today)
pip install pyaudit         # from PyPI (after R-13)
pyaudit scan ./project
pyaudit web                 # http://127.0.0.1:8765, local use only
```

### 4.2 As a quality gate in another project's CI (GitHub Actions example)

```yaml
name: Code health
on: [pull_request]
jobs:
  pyaudit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -r requirements.txt   # lets the coverage audit import your code
      - run: pip install git+https://github.com/raorupesh/PyAudit.git
      - run: pyaudit scan . --ci --min-score 70 --output pyaudit-report.html
      - uses: actions/upload-artifact@v4
        if: always()
        with: { name: pyaudit-report, path: pyaudit-report.html }
```

To block **regressions** rather than an absolute score, scan the base branch and the PR
head into two JSON files, then run `pyaudit compare base.json head.json`. It exits 1 if
any metric worsened.

### 4.3 Web UI exposure

`pyaudit web` uses Flask's built-in server and has **no authentication**. It rejects
cross-site and DNS-rebinding requests ([ADR-0008](../03-design/adr/0008-web-ui-request-trust-and-untrusted-code.md)),
but it must stay on `127.0.0.1`. Hosting it for a team needs the work listed in
[Architecture §7](../03-design/ARCHITECTURE.md#7-deployment-view) and the
[Threat Model](../08-security/THREAT_MODEL.md).

## 5. Rollback

| Scenario | Action |
|---|---|
| A bad release is installed by users | Users pin the previous version: `pip install pyaudit==<previous>` or `pip install git+…@v<previous>`. |
| A bad release is published | Publish a PATCH that reverts the change. Never re-use a version number. On PyPI, *yank* the bad version. |
| A scoring change breaks downstream gates | Revert in a PATCH, then re-introduce in the next MINOR with a CHANGELOG note. |
| A bad merge on `main` | `git revert <sha>` via PR. No force-push to `main`. |
