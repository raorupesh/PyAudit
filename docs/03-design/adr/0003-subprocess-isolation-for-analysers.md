# 0003. Run heavy analysers as subprocesses via `sys.executable -m`

- Status: Accepted
- Date: 2026-08-22

## Context
pylint, bandit, pip-audit and coverage all have Python APIs, but:
- pylint exits non-zero whenever it finds issues and its in-process API can call `sys.exit`;
- running the *target's* tests in-process would pollute PyAudit's own interpreter state;
- none of the in-process APIs offer a timeout;
- invoking console scripts by name depends on `PATH` and can pick up a different installation.

radon and vulture, by contrast, are simple, side-effect-free parsers.

## Decision
- Run **pylint, bandit, pip-audit and coverage+pytest** as subprocesses using `[sys.executable, "-m", <tool>, ...]` with `capture_output=True`, `timeout=120` and JSON output.
- Use **radon and vulture in-process** through their APIs.

## Consequences
- A tool crash or `sys.exit` can't take down PyAudit; every external step is time-bounded.
- The same interpreter and virtualenv is always used, so there are no `PATH` surprises on Windows.
- Process start-up adds overhead (pylint dominates the ~56 s self-scan).
- Tool output paths are relative to the subprocess CWD and must be re-anchored to the scan root (see Detailed Design §1.2).
