# 0002. Fault-isolated audit runner

- Status: Accepted
- Date: 2026-08-22

## Context
PyAudit orchestrates six third-party analysers over arbitrary user code. Any of them can
fail: the binary is missing, the target uses syntax the tool doesn't support, the tool's
output format changes between versions, or the target's tests hang. If one failure aborts
the whole scan, the user gets nothing, and the most fragile audit (coverage) would
effectively decide whether PyAudit works at all.

## Decision
`runner.run_audit()` wraps every module call in `_safe(name, fn, empty)`:
- On success, it returns the module's result.
- On *any* `Exception`, it records `ModuleWarning(module=name, error=str(e))` and returns an empty result of the right type.

Each module also handles its own *expected* failures (timeouts, bad JSON, `SyntaxError`)
locally, so `_safe` is the last line of defence, not the main one.

## Consequences
- A scan always produces a report and a score (NFR-03).
- Warnings are shown to the user, so a missing section is never silent.
- Risk: a broken module produces an empty result that scores as "clean". Mitigation: warnings are prominent, and audits that cannot run (`scanned=False`, `available=False`) are reported as such.
- The broad `except Exception` is intentional and annotated (`# noqa: BLE001`).
