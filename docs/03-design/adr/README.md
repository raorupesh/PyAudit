# Architecture Decision Records

We record significant design decisions as short ADRs, using
[Michael Nygard's format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions):
**Context → Decision → Consequences**. ADRs are immutable once accepted. To change a
decision, add a new ADR that *supersedes* the old one and update the old one's status.

ADRs 0001–0007 were recorded retrospectively on 2026-12-20. Each is dated by the commit
that introduced the decision. ADR-0008 was written at the time of its decision.

| # | Title | Status | Date |
|---|---|---|---|
| [0001](0001-use-pip-audit-instead-of-safety.md) | Use pip-audit instead of safety for dependency CVEs | Accepted | 2026-08-22 |
| [0002](0002-fault-isolated-audit-runner.md) | Fault-isolated audit runner | Accepted | 2026-08-22 |
| [0003](0003-subprocess-isolation-for-analysers.md) | Run heavy analysers as subprocesses via `sys.executable -m` | Accepted | 2026-08-22 |
| [0004](0004-in-memory-background-jobs-for-web-ui.md) | In-memory background jobs with polling for the web UI | Accepted | 2026-09-03 |
| [0005](0005-shared-report-context-for-cli-and-web.md) | Shared report context and templates for CLI and web | Accepted | 2026-09-03 |
| [0006](0006-pyaudit-toml-config-precedence.md) | `.pyaudit.toml` per-project config; CLI flag wins | Accepted | 2026-09-03 |
| [0007](0007-weighted-penalty-health-score.md) | Weighted-penalty health score with per-category caps | Accepted | 2026-08-22 |
| [0008](0008-web-ui-request-trust-and-untrusted-code.md) | Web UI request trust (Host + Origin checks); never execute untrusted code | Accepted | 2026-12-20 |

## Template

```markdown
# NNNN. Title

- Status: Proposed | Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
What forces are at play? What problem are we solving?

## Decision
What we decided, stated in full sentences.

## Consequences
What becomes easier, what becomes harder, what we must now watch.
```
