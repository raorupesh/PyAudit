# Business Requirements Document (BRD): PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-BRD-001 |
| Version | 1.0 |
| Status | Baselined against release 0.1.0 |
| Owner | Rupeshwar Rao (project maintainer) |
| Last updated | 2026-12-20 |
| Related | [SRS](SRS.md) · [Project Charter](../01-planning/PROJECT_CHARTER.md) · [Architecture](../03-design/ARCHITECTURE.md) |

---

## 1. Executive summary

Python teams that want a full picture of code quality usually run six separate tools.
Each tool has its own install, its own flags, its own output format and its own idea of
severity. The result is either *no* quality checks, or a pile of raw tool output that
nobody triages.

**PyAudit** puts those six audits (complexity, static analysis, dead code, security,
vulnerable dependencies and test coverage) behind **one command**. It produces **one
prioritised report** with a **0–100 health score**, and it can **fail a CI build** when
quality drops below an agreed bar. It is free, open source, runs locally, and needs no
accounts or API keys.

![As-is vs to-be](../images/as-is-to-be.png)

---

## 2. Business problem

| # | Problem | Impact |
|---|---|---|
| P1 | Quality tooling is fragmented across radon, pylint, vulture, bandit, pip-audit and coverage.py. | Setup cost per project; inconsistent adoption between teams. |
| P2 | Each tool reports in a different format with a different severity scale. | No shared priority. Reviewers can't tell whether a pylint warning matters more than a bandit LOW. |
| P3 | There is no single quality signal. | Managers and reviewers can't answer "is this codebase getting better or worse?" |
| P4 | Hosted quality platforms need accounts, tokens, paid tiers or uploading source code. | Not an option for private code, personal projects or cost-sensitive teams. |
| P5 | Quality checks rarely *block* anything. | Regressions (new CVEs, new high-complexity functions) merge silently. |

## 3. Business objectives and success measures

| ID | Objective | Success measure | Status at 0.1.0 |
|---|---|---|---|
| OBJ-1 | One command gives a full quality picture. | `pyaudit scan <path>` runs all six audits with no extra installs beyond `pip install`. | Met |
| OBJ-2 | One comparable number. | Every scan yields a 0–100 score and an A–F grade; JSON output is diff-able between runs. | Met |
| OBJ-3 | Quality is enforceable. | `--ci --min-score N` exits non-zero below the bar. PyAudit's own CI enforces `--min-score 75`. | Met (self-audit currently **85 / B**) |
| OBJ-4 | Zero cost, zero accounts. | No API keys, logins or paid services anywhere in the toolchain. | Met (all dependencies are OSS; see §9) |
| OBJ-5 | Accessible to non-CLI users. | A local web UI accepts a path, GitHub URL, archive upload or pasted snippet. | Met |
| OBJ-6 | Regressions are visible. | `pyaudit compare before.json after.json` flags any metric that got worse. | Met |

## 4. Stakeholders and personas

| Stakeholder | Interest | Primary needs |
|---|---|---|
| **Individual developer** | Ship cleaner code and learn which smells matter. | Fast local scan; clear "fix this first" ordering. |
| **Tech lead / code reviewer** | Keep the codebase healthy over time. | Trend (compare), quality gate, shareable HTML report. |
| **CI / platform engineer** | Automate quality enforcement. | Deterministic exit codes, JSON output, no network credentials. |
| **Security champion** | Catch vulnerable code and dependencies early. | Bandit severity, CVE IDs with fix versions. |
| **Evaluator / student** | Assess an unfamiliar public repository quickly. | Scan a GitHub URL without cloning; browser-based UI. |
| **Maintainer** (project owner) | Sustainable, low-maintenance tool. | Fault-isolated modules, wrapped OSS engines, self-dogfooding. |

### Persona: "Priya, backend developer"
Priya maintains a 20k-line Flask service. She knows pylint, but has never run bandit or
pip-audit. She wants one command before opening a PR, and a short list of what to fix
first, not 400 lines of lint.

### Persona: "Marcus, tech lead"
Marcus reviews PRs from six engineers. He wants CI to block merges that add critical
security issues or vulnerable dependencies, and a number he can track release to release.

## 5. Scope

### 5.1 In scope (release 0.1)
- Static audits of Python 3 source trees: complexity, lint, dead code and security.
- Dependency CVE audit from `requirements.txt`, PEP 621 `pyproject.toml`, Poetry or `Pipfile`.
- Running the target's own pytest suite under coverage.py.
- Weighted health score and letter grade.
- Terminal, self-contained HTML and JSON reports.
- CI quality gate and two-report regression comparison.
- Local web UI with four input modes and per-session history.
- Per-project configuration via `.pyaudit.toml`.
- Scanning a public GitHub repository by URL (default branch).

### 5.2 Out of scope (release 0.1)
- Languages other than Python.
- Private GitHub repositories, non-default branches, GitLab or Bitbucket.
- Multi-user hosting, authentication, persistent scan storage.
- Auto-fixing findings.
- IDE plugins.

These are tracked in the [Roadmap](../09-maintenance/ROADMAP.md).

## 6. Business requirements

Priority uses MoSCoW: **M**ust, **S**hould, **C**ould, **W**on't (this release).

| ID | Requirement | Priority | Rationale | Traces to |
|---|---|---|---|---|
| BR-01 | The product shall audit a Python project for complexity, static-analysis issues, dead code, security weaknesses, vulnerable dependencies and test coverage in a single run. | M | P1 | FR-01 – FR-07 |
| BR-02 | The product shall reduce all audit results to one 0–100 health score with a letter grade. | M | P2, P3 | FR-08 |
| BR-03 | The product shall present findings in priority order (most severe first). | M | P2 | FR-10, FR-11 |
| BR-04 | The product shall produce a shareable, self-contained report and a machine-readable report. | M | P3 | FR-10, FR-11 |
| BR-05 | The product shall be able to fail an automated build when quality is below a configurable threshold. | M | P5 | FR-12 |
| BR-06 | The product shall detect regressions between two points in time. | S | P3, P5 | FR-13 |
| BR-07 | The product shall require no paid services, accounts or API keys. | M | P4 | NFR-08 |
| BR-08 | One failing analysis tool shall not prevent the others from reporting. | M | Reliability | NFR-03 |
| BR-09 | Non-CLI users shall be able to run scans from a browser on their own machine. | S | Accessibility | FR-15 – FR-18 |
| BR-10 | Users shall be able to audit a public GitHub repository without cloning it manually. | S | Evaluator persona | FR-14 |
| BR-11 | Teams shall be able to store per-project thresholds and exclusions in the repository. | S | Consistency across runs | FR-09 |
| BR-12 | The product shall run on Windows, macOS and Linux with Python 3.10+. | M | Developer reach | NFR-06 |
| BR-13 | Support for private repositories and non-default branches. | W | Needs credential handling | Roadmap |

## 7. Business process: current vs future state

| Step | As-is | To-be with PyAudit |
|---|---|---|
| Install | Six packages, version-pinned separately. | `pip install pyaudit`, one dependency set. |
| Run | Six commands, six flag conventions. | `pyaudit scan .` |
| Interpret | Read six formats; guess relative severity. | One report, sorted by severity, with a score. |
| Share | Paste terminal output into chat. | Send `report.html` (single self-contained file). |
| Enforce | Usually nothing. | `pyaudit scan . --ci --min-score 75` in CI. |
| Track | Not done. | `pyaudit compare before.json after.json`. |

## 8. Assumptions, constraints and dependencies

**Assumptions**
- A-1: Target projects are Python 3 source trees with UTF-8 source files.
- A-2: Coverage measurement is possible only when the target's own test dependencies are installed in the same interpreter.
- A-3: Users run the web UI on their own machine (loopback), not as a shared service.

**Constraints**
- C-1: Zero licence cost and no registration (rules out `safety`'s login flow; see [ADR-0001](../03-design/adr/0001-use-pip-audit-instead-of-safety.md)).
- C-2: Python 3.10 minimum (`X | Y` type unions throughout the codebase).
- C-3: Wrap established OSS analysers rather than reimplementing analysis.

**Dependencies**
- D-1: GitHub REST API and archive downloads (only for URL scans).
- D-2: PyPI advisory database and OSV, queried by pip-audit (only for dependency audit).

## 9. Cost-benefit summary

| Item | Cost |
|---|---|
| Licences | None. All runtime dependencies are OSI-licensed: MIT (typer, rich, radon, vulture, pytest), BSD (jinja2, flask), Apache-2.0 (bandit, pip-audit, coverage), GPL-2.0-or-later (pylint, invoked as a separate process). |
| Hosting | None. It runs on the developer's machine or an existing CI runner. |
| Accounts / API keys | None. |
| Runtime | Measured baseline: about 56 s for a full self-scan of this repository (~1.9k lines, coverage skipped) on a Windows 11 laptop. pylint dominates the runtime. |

**Benefit:** one install and one command replace six tools. A single comparable number
gives a trend over time, and the CI gate turns quality from advice into a rule.

## 10. Business risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| BR-R1 | Score is seen as arbitrary and ignored. | Medium | High | Scoring formula is documented ([Detailed Design §3](../03-design/DETAILED_DESIGN.md#3-health-score-algorithm)) and tunable thresholds are exposed. |
| BR-R2 | Upstream tool changes its JSON output. | Medium | Medium | Each module parses defensively and degrades to an empty result plus a warning ([ADR-0002](../03-design/adr/0002-fault-isolated-audit-runner.md)). |
| BR-R3 | Users expose the web UI to a network, or other websites drive it. | Low | High | Binds to 127.0.0.1 by default and warns on any other host; rejects cross-site and DNS-rebinding requests; documented in [SECURITY.md](../../SECURITY.md). |
| BR-R4 | Coverage audit runs untrusted test code. | Medium | High | Never run for GitHub URLs, uploads or snippets without opt-in; `--skip-coverage` for local folders ([ADR-0008](../03-design/adr/0008-web-ui-request-trust-and-untrusted-code.md), [Threat Model](../08-security/THREAT_MODEL.md)). |

## 11. Glossary

| Term | Meaning |
|---|---|
| Cyclomatic complexity | Number of independent paths through a function (radon). |
| Maintainability index | 0–100 composite of complexity, volume and comments per file (radon). |
| Health score | PyAudit's weighted 0–100 summary of all six audits. |
| Quality gate | A CI step that fails the build when the health score is below `--min-score`. |
| CVE / OSV | Public vulnerability identifiers and the Open Source Vulnerabilities database. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-20 | First baselined version, aligned with release 0.1.0 as built. |
