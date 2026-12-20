# PyAudit Documentation

PyAudit is documented across the full software development life cycle. Each phase has
its own folder. Requirements carry IDs (BR → FR/NFR) that are traced through design,
tests and the roadmap.

![SDLC lifecycle](images/sdlc-lifecycle.png)

## Documents by phase

| Phase | Document | What it answers |
|---|---|---|
| **1. Planning** | [Project Charter](01-planning/PROJECT_CHARTER.md) | Why the project exists, scope, milestones, RACI, project risks |
| **2. Requirements** | [Business Requirements (BRD)](02-requirements/BRD.md) | Business problem, objectives, stakeholders, BR-01 – BR-13, cost-benefit |
| | [Software Requirements (SRS)](02-requirements/SRS.md) | Use cases, FR-01 – FR-19, NFR-01 – NFR-09, user stories with acceptance criteria |
| **3. Design** | [Architecture](03-design/ARCHITECTURE.md) | Context, layers, components, runtime and deployment views, quality scenarios, tech debt |
| | [Detailed Design](03-design/DETAILED_DESIGN.md) | Module contracts, scoring algorithm (with a worked example), config and JSON schemas, HTTP API |
| | [Architecture Decision Records](03-design/adr/README.md) | Eight ADRs: pip-audit vs safety, fault isolation, subprocesses, web jobs, shared templates, config, scoring, web request trust |
| **4. Implementation** | [Development Guide](04-development/DEVELOPMENT_GUIDE.md) | Setup, coding standards, branching and PR workflow, Definition of Done, how to add an audit |
| | [CONTRIBUTING](../CONTRIBUTING.md) | Contribution essentials |
| **5. Testing** | [Test Plan and Report](05-testing/TEST_PLAN.md) | Strategy, **requirements traceability matrix**, latest results, coverage, gaps, UAT checklist |
| **6. Release** | [Release, CI/CD and Deployment](06-release/RELEASE_PROCESS.md) | Pipeline, SemVer policy, release checklist, deployment topologies, rollback |
| | [CHANGELOG](../CHANGELOG.md) | What changed, release by release |
| **7. Operations** | [Operations and Support Guide](07-operations/OPERATIONS_GUIDE.md) | Reading reports, troubleshooting matrix, routine maintenance |
| **Security** | [Threat Model](08-security/THREAT_MODEL.md) | DFD, STRIDE analysis, controls, open findings |
| | [SECURITY policy](../SECURITY.md) | How to report vulnerabilities |
| **Maintenance** | [Roadmap and Known Issues](09-maintenance/ROADMAP.md) | Prioritised backlog (R-01 – R-21), release plan |

## Traceability at a glance

```text
BRD  BR-01 … BR-13            business need
  └─► SRS  FR-01 … FR-19, NFR-01 … NFR-09     testable requirement
        ├─► Architecture / Detailed Design / ADR-0001 … 0008   how it's built
        ├─► Test Plan  traceability matrix + gaps G-1 … G-8    how it's verified
        └─► Roadmap    R-01 … R-21                              what's next
Threat Model  T-01 … T-12 ─► Roadmap (security items)
```

## Diagrams

All diagrams are **docs-as-code**: Mermaid sources in [`diagrams/`](diagrams), rendered
to PNG in [`images/`](images) with `sh scripts/render-diagrams.sh`.

| Diagram | Used in |
|---|---|
| [SDLC lifecycle](images/sdlc-lifecycle.png) | This page, Project Charter |
| [As-is vs to-be](images/as-is-to-be.png) | BRD |
| [System context](images/system-context.png) | SRS, Architecture |
| [Use cases](images/use-cases.png) | SRS |
| [Component architecture](images/component-architecture.png) | Architecture |
| [Data model](images/data-model.png) | Architecture |
| [CLI scan sequence](images/scan-sequence-cli.png) | Architecture |
| [Web scan sequence](images/scan-sequence-web.png) | Architecture |
| [Web job lifecycle](images/web-job-state.png) | Architecture |
| [Config precedence](images/config-precedence.png) | Architecture |
| [Dependency manifest resolution](images/dependency-resolution.png) | Architecture |
| [Health score](images/health-score.png) | Detailed Design |
| [CI pipeline](images/ci-pipeline.png) | Release Process |
| [Deployment](images/deployment.png) | Architecture, Release Process |
| [Git workflow](images/git-workflow.png) | Development Guide |
| [Threat model DFD](images/threat-model-dfd.png) | Threat Model |
| [Delivery milestones](images/delivery-timeline.png) | Project Charter |

## Screenshots

Captured from a real self-audit of this repository on 2026-12-20, after the security fixes (score 85/B).

| CLI | HTML report |
|---|---|
| ![CLI](images/screenshots/cli-output.png) | ![HTML report](images/screenshots/html-report.png) |
| **Web UI: new scan** | **Web UI: report** |
| ![Web home](images/screenshots/web-home.png) | ![Web report](images/screenshots/web-report.png) |
