# Roadmap, Backlog and Known Issues: PyAudit

Each item has an ID (R-xx) that other documents link to. Priority: **P0** fix in the next
patch · **P1** next minor · **P2** later.

---

## 1. Release plan

| Release | Theme | Items |
|---|---|---|
| **0.1.1** (patch) | Security hardening of the web UI and archive handling | R-01, R-02, R-03, R-04, R-06, R-07, R-08: **all done on `main`, not yet tagged** |
| **0.2.0** | Test debt, polish, PyPI | R-16, R-09, R-10, R-11, R-12, R-15, R-17, R-13 |
| **0.3.0** | Reach and integrations | R-14, R-18, R-20, R-05 |

## 2. Backlog

Status: ✅ done on `main` · open otherwise.

| ID | Type | Item | Priority | Source |
|---|---|---|---|---|
| R-01 | Security | ✅ Coverage is never run for GitHub-URL, upload or snippet sources in the web UI; the CLI needs `--allow-untrusted-tests` for GitHub URLs. | P0 | Threat T-01 |
| R-02 | Security | ✅ Host-header allow-list (DNS rebinding) and Origin/Referer check on state-changing requests. | P0 | Threat T-02 |
| R-03 | Bug | ✅ Web UI deletes upload, snippet and GitHub temp dirs after each scan and on failed extraction. | P1 | TD-1, Threat T-06 |
| R-04 | Bug | ✅ A pip-audit run that produces no valid report (for example offline) is now "skipped" with a reason, never "0 vulnerable". | P0 | Operations Guide |
| R-05 | Enhancement | Translate Poetry `^`/`~` ranges into equivalent pip ranges instead of scanning unpinned. | P2 | ADR-0001 |
| R-06 | Security | ✅ Tar link/device members rejected; `filter="data"` applied; archive entry, size and download caps. | P0 | Threat T-04, T-06 |
| R-07 | Enhancement | ✅ History bounded to 50 scans and 200 finished jobs, behind a lock. (Optional on-disk persistence is still open.) | P1 | TD-2, ADR-0004 |
| R-08 | Security | ✅ Jinja autoescaping enabled in the Flask app, with regression tests. | P0 | Threat T-09 |
| R-09 | Quality | Ship a vulture whitelist for Typer commands, Flask routes and dataclass fields to cut 60 %-confidence false positives (16 of PyAudit's own 20 dead-code items). Also remove the 2 remaining genuinely unused items: `cli.CATEGORY_COLOR` and `StaticResult.total_count` (the unused test variable and import were removed with the security fixes). | P1 | TD-4 |
| R-10 | Refactor | Reduce complexity of `cli.scan` (15), `web._prepare_scan_target` (12), `analyze_coverage` (11) and `analyze_dependencies` (11) to ≤ 10. | P1 | TD-5 |
| R-11 | UI | Web report shows the brand header twice; the "Source" `<select>` on the scan form is unstyled. | P1 | Screenshot review |
| R-12 | Bug | Grade bands use `≥ 80` but terminal colour and summary text switch at `> 80`, so a score of exactly 80 is a "B" in yellow with "some issues" wording. Align them. | P1 | Detailed Design §3.2 |
| R-13 | Release | Publish to PyPI with a tag-triggered workflow and Trusted Publishing. | P1 | Release Process §3 |
| R-14 | Feature | Support `/tree/<branch>` URLs and private repos (token from an env var). | P2 | README "Not built yet" |
| R-15 | Feature | Web UI should honour `.pyaudit.toml` thresholds, not just ignore paths. | P1 | README "Not built yet" |
| R-16 | Test | Close the remaining Test Plan gaps; add a `--cov-fail-under=80` CI gate (currently 70 %); add Python 3.13/3.14 to the matrix. | P1 | Test Plan §7 |
| R-17 | Enhancement | Warn on unknown keys or a malformed `.pyaudit.toml` instead of silently using defaults. | P1 | ADR-0006 |
| R-18 | Feature | SARIF output so findings appear in GitHub code scanning. | P2 | User request (anticipated) |
| R-19 | Enhancement | Warn when `--output` has an extension other than `.html`/`.json` (it currently writes HTML silently). | P2 | Code review |
| R-21 | Security | Optional sandbox (container or restricted user) for running a local project's tests in the coverage audit. | P2 | Threat T-01 |
| R-20 | Performance | Run independent audits in parallel (they're mostly subprocess-bound; pylint dominates the ~56 s baseline). | P2 | NFR-01 |

## 3. Known limitations (by design, for now)

- Only Python is supported.
- The web UI is single-user, in-memory and unauthenticated. Cross-site and DNS-rebinding requests are blocked, but it must not be exposed to a network without adding authentication. See [ADR-0004](../03-design/adr/0004-in-memory-background-jobs-for-web-ui.md) and [SECURITY.md](../../SECURITY.md).
- The coverage audit only works when the target's dependencies are importable in PyAudit's environment.
- The score is a cooperative quality signal. Targets can suppress findings with `# nosec` / `# pylint: disable` (Threat T-07).
