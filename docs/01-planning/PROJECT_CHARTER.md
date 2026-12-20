# Project Charter: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-PLN-001 |
| Version | 1.0 |
| Sponsor and maintainer | Rupeshwar Rao |
| Licence | MIT |
| Last updated | 2026-12-20 |

---

## 1. Vision

> **Any Python developer can get an honest, prioritised picture of their codebase's
> health in one command, for free, and can make that picture a rule in CI.**

## 2. Problem statement

Code-quality tooling for Python is mature but fragmented: six tools, six formats, no shared
severity scale and no single signal. Hosted platforms that unify them need accounts, tokens
or uploading source code. The full analysis is in the [BRD §2](../02-requirements/BRD.md#2-business-problem).

## 3. Objectives

| ID | Objective | Measure |
|---|---|---|
| OBJ-1 | Unify six audits behind one command | `pyaudit scan <path>` |
| OBJ-2 | One comparable score | 0–100 plus A–F, in every output format |
| OBJ-3 | Enforceable quality | `--ci --min-score`; PyAudit gates itself at 75 |
| OBJ-4 | Zero cost | No accounts, keys or paid services |
| OBJ-5 | Browser access | Local web UI |
| OBJ-6 | Regression visibility | `pyaudit compare` |

## 4. Scope summary

**In:** Python projects; six audits; scoring; terminal/HTML/JSON reports; CI gate; compare;
local web UI; public GitHub URLs; `.pyaudit.toml`.

**Out (0.1):** other languages, private repos, hosted multi-user service, auto-fix, IDE plugins.

Full scope is in the [BRD §5](../02-requirements/BRD.md#5-scope).

## 5. Deliverables

| # | Deliverable | Status |
|---|---|---|
| D1 | Installable Python package with a `pyaudit` console script | Done (0.1.0) |
| D2 | Six audit adapters and the fault-isolated runner | Done |
| D3 | Health score and grade | Done |
| D4 | Terminal, HTML and JSON reports | Done |
| D5 | CI quality gate and `compare` | Done |
| D6 | Local web UI | Done |
| D7 | GitHub Actions pipeline (test matrix and self-audit) | Done |
| D8 | SDLC documentation set (this `docs/` tree) | Done |
| D9 | PyPI publication | Planned (Roadmap R-13) |

## 6. Approach and methodology

Development is **iterative and incremental**: each increment adds a usable vertical slice
(CLI first, then reports, then web and remote scanning) and is verified by tests and by
PyAudit auditing itself. Decisions with lasting consequences are recorded as
[ADRs](../03-design/adr/README.md). Work flows through short-lived branches and pull
requests gated by CI (see the [Development Guide](../04-development/DEVELOPMENT_GUIDE.md#4-branching-and-pull-request-workflow)).

![SDLC lifecycle](../images/sdlc-lifecycle.png)

## 7. Milestones

![Delivery milestones](../images/delivery-timeline.png)

| Milestone | Date | Content |
|---|---|---|
| M1: Core CLI | 2026-08-22 | CLI, six audits, scoring, HTML/JSON reports, tests |
| M2: Extensions | 2026-09-03 | Web UI, GitHub URL scans, `.pyaudit.toml`, CI pipeline, redesigned report |
| M3: Licensing | 2026-11-15 | MIT licence |
| M4: SDLC documentation | 2026-12-20 | Requirements, design, ADRs, test plan, release and ops docs, governance files |
| M4b: Security hardening | 2026-12-20 | Fixes for the threat-model findings (to be released as 0.1.1) |
| M5: 0.2.0 (planned) | to be decided | Test-debt closure, web temp cleanup, branch URLs; see the [Roadmap](../09-maintenance/ROADMAP.md) |

The M1–M3 dates are commit dates from the repository history.

## 8. Stakeholders and responsibilities (RACI)

R = Responsible · A = Accountable · C = Consulted · I = Informed

| Activity | Maintainer | Contributors | Users (developers / leads) | CI system |
|---|---|---|---|---|
| Requirements and roadmap | A, R | C | C (issues) | none |
| Architecture and ADRs | A, R | C | none | none |
| Implementation | A | R | none | none |
| Testing | A | R | none | R (automated) |
| Code review and merge | A, R | C | none | R (gate) |
| Release and CHANGELOG | A, R | I | I | none |
| Security reports | A, R | none | R (reporting) | none |

## 9. Project risk register

| ID | Risk | Probability | Impact | Owner | Response |
|---|---|---|---|---|---|
| PR-1 | An upstream analyser changes its CLI or JSON format | Medium | Medium | Maintainer | Defensive parsing, fault isolation, CI on every push surfaces breakage early |
| PR-2 | Single-maintainer bus factor | High | Medium | Maintainer | Documentation set, ADRs and CONTRIBUTING lower onboarding cost |
| PR-3 | Score formula perceived as arbitrary | Medium | High | Maintainer | Published formula, worked example, ADR-0007, tunable thresholds |
| PR-4 | Web UI misused as a network service | Low | High | Maintainer | Loopback default, runtime warning, SECURITY.md, threat model |
| PR-5 | Test debt in scoring and CLI layers | Medium | High | Maintainer | Coverage raised from 50 % to 70 % with the security fixes; remaining Test Plan gaps scheduled for 0.2.0 |
| PR-6 | pylint is GPL-2.0-or-later | Low | Low | Maintainer | Used as a separate process, not vendored or linked; documented in the BRD |

## 10. Success criteria (project level)

- All Must-priority business requirements implemented (**met**, see the [SRS §7](../02-requirements/SRS.md#7-requirements-status-summary)).
- CI green on Python 3.10–3.12, with self-audit ≥ 75 (**met**: 85).
- Every requirement traced to a verification method (**met**, see the [Test Plan §4](../05-testing/TEST_PLAN.md#4-requirements-traceability-matrix)).
- Unit-test coverage ≥ 80 % (**not yet met**: 70 %; planned for 0.2.0).
- No open High-risk threats (**met**: T-01, T-02, T-04, T-06 and T-09 fixed on 2026-12-20; see the [Threat Model](../08-security/THREAT_MODEL.md)).
