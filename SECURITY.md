# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | ✅ |

## Reporting a vulnerability

Please report vulnerabilities **privately** through GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
(repository **Security** tab → **Report a vulnerability**). Don't open a public issue.

Please include the PyAudit version, Python version and OS, reproduction steps, and the impact.

**What to expect:** an acknowledgement within 7 days and an initial assessment within 14 days.
Fixes for confirmed issues are released as a patch version and credited in the CHANGELOG
unless you prefer to stay anonymous.

## Security model in brief

PyAudit is a **local developer tool**. Before using it on untrusted code, please understand the following:

- **The coverage audit executes the scanned project's test suite.** PyAudit never does this
  for GitHub URLs, uploads or pasted code unless you opt in (`--allow-untrusted-tests` in
  the CLI). It *does* run the tests of a **local folder** you point it at, so use
  `--skip-coverage` for local code you don't trust.
- **`pyaudit web` has no authentication** and is meant for `127.0.0.1` only. It blocks
  cross-site requests and DNS rebinding, but don't bind it to a network interface.
- Scans can read any directory your user can read.

The full analysis, including open findings and their planned fixes, is in the
[Threat Model](docs/08-security/THREAT_MODEL.md).
