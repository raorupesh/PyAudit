# 0008. Web UI request trust (Host + Origin checks) and never executing untrusted code

- Status: Accepted
- Date: 2026-12-20

## Context
The 2026-12-20 threat model review found that the local web UI could be driven by
*other websites* in the user's browser:
- `POST /scan` accepted `multipart/form-data` with no CSRF protection, so any page could submit a scan.
- A DNS-rebinding page is same-origin with itself, so it could also read results.
- The coverage audit runs the scanned project's test suite. When the scan target was an attacker's GitHub repo, upload or snippet, those two problems together gave **drive-by remote code execution**.
- Jinja autoescaping was silently off in the web UI, because Flask only escapes templates ending in `.html` and ours are `*.html.j2`.

The web UI has no user accounts, and adding them would be disproportionate for a
single-user local tool (ADR-0004).

## Decision
1. **Host allow-list.** Every request's Host *name* must be in an allowed set: loopback names by default, plus the bound address when it's specific. A wildcard bind (`0.0.0.0`) disables this check, and the CLI warns about that.
2. **Origin check instead of CSRF tokens.** State-changing requests whose `Origin` (falling back to `Referer`) is not exactly the server's own origin, or is `null`, get 403. Requests with neither header are allowed: browsers always send `Origin` on cross-origin POSTs, so a missing header means a non-browser client that carries no ambient authority. This needs no session state or template changes, unlike synchronizer tokens.
3. **Trust follows the source.** Only a local folder the user typed is trusted to execute. GitHub URLs, uploads and snippets never run tests in the web UI. In the CLI, GitHub URLs need `--allow-untrusted-tests`. The skip reason is shown in the report.
4. **Explicit autoescape** with `select_autoescape(["html", "j2"])` in the Flask app, matching the standalone report.
5. **Resource limits and cleanup**: 100 MB uploads; 20,000 entries and 500 MB per archive; 500 MB downloads; tar link/device members rejected; history capped; temp copies deleted after every scan.

## Consequences
- Drive-by attacks are blocked even if one control fails: the Origin check stops the request, and the trust rule stops execution.
- Verified by 25 security tests and, against a running server, with curl and a real browser attack page (403).
- Users who browse to the UI by a LAN hostname must bind to that specific address, or accept a wildcard bind with the Host check off.
- Coverage numbers for GitHub URLs now need an explicit opt-in flag, a small usability cost that favours safety.
- Authentication is still absent. Network exposure remains unsupported (Threat Model T-05).
