# Threat Model: PyAudit

| Field | Value |
|---|---|
| Document ID | PYA-SEC-001 |
| Version | 1.1 (security fixes on main, not yet released) |
| Method | Data-flow diagram + STRIDE per element |
| Last reviewed | 2026-12-20 (findings T-01/02/04/06/09 fixed, unreleased) |
| Related | [SECURITY.md](../../SECURITY.md) · [Architecture §8](../03-design/ARCHITECTURE.md#8-cross-cutting-concepts) |

---

## 1. Scope and assumptions

- PyAudit runs **on the user's own machine or CI runner**, with that user's privileges.
- The web UI is intended for **one local user on loopback** (assumption A-3 in the BRD).
- Code being scanned may be **untrusted**: uploaded archives, pasted snippets, arbitrary public GitHub repos.
- The analyser packages (pylint, bandit, …) are trusted, installed from PyPI.

## 2. Assets

| Asset | Why it matters |
|---|---|
| Host integrity | PyAudit can execute code (coverage audit) and write files (archive extraction). |
| Local files and source code | The web UI can read any directory the user can, and reports reveal file paths and findings. |
| Integrity of the score and gate | CI decisions depend on it. |
| Availability of the developer machine | Large uploads or zip bombs could exhaust disk or memory. |

## 3. Data-flow diagram and trust boundaries

![Threat model DFD](../images/threat-model-dfd.png)

Entry points: CLI arguments · web form fields (`path`, `github_url`, `source_file`,
`paste_code`) · GitHub archive contents · the target project's files (including its tests
and `# nosec` / `# pylint: disable` comments) · `.pyaudit.toml` · analyser JSON output.

## 4. Threats (STRIDE)

Risk = Likelihood × Impact (L/M/H). Status: **Mitigated**, **Partially mitigated**, **Open** or **Accepted**.

| ID | STRIDE | Threat | L | I | Risk | Existing controls | Status | Recommendation |
|---|---|---|---|---|---|---|---|---|
| T-01 | Elevation of privilege | **Coverage audit executes untrusted code.** `coverage run -m pytest` imports and runs the target's tests and `conftest.py`. For GitHub URLs, uploads and snippets this would be arbitrary code execution as the user. | M | H | High | **Web UI:** coverage is always skipped for GitHub URL, upload and snippet sources; only a local folder is trusted (`ScanTarget.trusted`). **CLI:** GitHub URL scans skip coverage unless `--allow-untrusted-tests` is passed. The skip reason is shown in the report. Tests: `test_untrusted_source_never_runs_coverage`, `test_github_scan_skips_untrusted_tests_by_default` | **Mitigated** (unreleased fix) | Running a *local* untrusted folder still executes its tests. Use `--skip-coverage`, or a sandbox (Roadmap R-21) |
| T-02 | Spoofing / CSRF | **Cross-site request forgery and DNS rebinding against the local web UI.** Any web page could make the browser submit `POST /scan` to `127.0.0.1:8765`; combined with T-01 that was drive-by code execution. A DNS-rebound attacker page is same-origin with itself, so it could also read reports. | M | H | High | `before_request` guard: (1) the Host header name must be in the allowed set (loopback names by default), which defeats DNS rebinding; (2) state-changing requests whose `Origin` (or, failing that, `Referer`) is not the server's own origin, or is `null`, get 403. Verified in a real browser: an auto-submitting form on `127.0.0.1:8800` was rejected with 403. Tests: 7 in `test_web_security.py` | **Mitigated** (unreleased fix) | Requests with neither header (curl, scripts) are allowed because they carry no ambient browser authority |
| T-03 | Tampering | **Zip-slip / path traversal** in uploaded or downloaded archives (`../../x`, absolute paths). | M | H | High | `_reject_unsafe_members` checks every member name resolves inside the destination before extraction | Mitigated | none |
| T-04 | Tampering | **Tar symlink / hard-link escape.** A `.tar.gz` symlink member pointing outside the destination, followed by a file written *through* it, defeats name-only validation. | L | H | Medium | Link, hard-link and device members are rejected (`_reject_tar_links`), and the stdlib `filter="data"` is applied where available. Tests: `test_extract_archive_rejects_tar_symlink_escape`, `…_tar_hardlink` | **Mitigated** (unreleased fix) | none |
| T-05 | Information disclosure | The web UI can scan **any directory the user can read** and shows paths and findings. Binding to a non-loopback address exposes this to the network. | L | H | Medium | Default host `127.0.0.1`; CLI warning on non-loopback host; UI banner. A specific `--host` address keeps the Host check; a wildcard (`0.0.0.0`) disables it | Partially mitigated | Add authentication before any non-loopback use |
| T-06 | Denial of service | **Unbounded uploads and archives, unbounded history, leaked temp dirs.** | M | M | Medium | `MAX_CONTENT_LENGTH` 100 MB (JSON 413); archives capped at 20,000 entries and 500 MB uncompressed; GitHub downloads capped at 500 MB; history capped at 50 scans and finished jobs at 200; temp dirs are deleted after every web scan and on failed extraction. Tests in `test_web_security.py` and `test_fsutils.py` | **Mitigated** (unreleased fix) | Concurrent scans are still unbounded (one thread each). Acceptable for a single local user |
| T-07 | Tampering (results) | **Target code can suppress its own findings** with `# nosec`, `# pylint: disable` or `.bandit` config, inflating its score. | M | M | Medium | none | Accepted | Treat the score as a cooperative quality signal, not an adversarial security verdict. A future option could report suppression counts. |
| T-08 | Spoofing / SSRF | **GitHub URL handling** could be abused to fetch other hosts. | L | M | Low | Host allow-list (`github.com`, `www.github.com`); request URLs are built from hard-coded `https://api.github.com` and `https://github.com` | Mitigated | none |
| T-09 | Tampering (XSS) | **Malicious finding text injected into HTML.** File names (which may contain `<`, `>` on Linux/macOS), messages and advisory descriptions from a scanned repo are rendered into reports. Before the fix the **web UI did not escape them**: Flask only autoescapes templates ending in `.html`, and PyAudit's are `*.html.j2`. | M | H | High | Both the standalone report and the Flask app use `select_autoescape(["html", "j2"])`; client-side table JS uses `textContent`. Tests: `test_web_templates_are_autoescaped`, `test_web_report_escapes_finding_text` | **Mitigated** (unreleased fix) | none |
| T-10 | Information disclosure | Error messages returned to the browser include local paths. | L | L | Low | Loopback only | Accepted | none |
| T-11 | Supply chain | A vulnerable or compromised PyAudit dependency. | L | H | Medium | CI self-audit runs pip-audit on `pyproject.toml` on every push; minimum-version pins | Partially mitigated | Add a lock file / hashes for CI; enable Dependabot alerts |
| T-12 | Repudiation | No audit log of web scans. | L | L | Low | none | Accepted | Not needed for a single-user local tool |

## 5. Security controls in place (verified in code)

| Control | Location |
|---|---|
| Archive member path validation (zip-slip) | `fsutils._reject_unsafe_members`, tested by `test_extract_archive_rejects_path_traversal` |
| Loopback-only default bind and exposure warning | `cli.web` (`--host` default `127.0.0.1`) |
| Hard-coded HTTPS hosts and request timeouts for GitHub | `fsutils.resolve_github_url` (30 s API, 60 s archive) |
| No `shell=True`; argument lists only | All `subprocess.run` calls in `pyaudit/audit/` |
| Subprocess timeouts | 120 s per analyser |
| Uploaded filename sanitisation | `web.app._safe_name` |
| HTML autoescaping (standalone report and web UI) | `report/generator._env`, `web.app.create_app` |
| Host-header allow-list and Origin/Referer check on state-changing requests | `web.app._cross_site_rejection` |
| Untrusted sources never execute tests in the web UI; CLI needs `--allow-untrusted-tests` | `web.app.ScanTarget.trusted`, `cli.scan` |
| Tar link/device rejection and `filter="data"`; archive entry, size and download caps | `fsutils._reject_tar_links`, `_enforce_archive_limits`, `_copy_limited` |
| Upload size limit, bounded history, temp-dir cleanup | `web.app.create_app` (`MAX_CONTENT_LENGTH`, `MAX_HISTORY`, `_run_job` `finally`) |
| Justified `# nosec` suppressions only | `fsutils.py` (B202 ×2, B310 ×2) |
| Self-audit of security findings and dependency CVEs | CI `self-audit` job |

## 6. Remediation status

T-01, T-02, T-04, T-06 and T-09 were found during the 2026-12-20 review and fixed on
`main` (to ship as 0.1.1), with 25 security regression tests added (30 new tests in total). Each fix was also verified against a running
server: with curl for the cross-site and Host checks, and in a real browser for the
CSRF attack page and the normal UI flow.

Remaining open work:
- **T-05:** authentication, if the web UI is ever meant to be reachable from a network.
- **T-01 (local folders):** sandboxed execution of a local project's tests (Roadmap R-21).
- **T-11:** lock file with hashes for CI.
