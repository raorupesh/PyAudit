# 0004. In-memory background jobs with polling for the web UI

- Status: Accepted
- Date: 2026-09-03

## Context
A full scan takes tens of seconds to minutes. A synchronous HTTP request would time out
in some browsers and give no progress feedback. The web UI is a single-user, local tool
(BR-09, assumption A-3), so adding a task queue (Celery/RQ) and a database would be
disproportionate.

## Decision
- `POST /scan` validates input, creates `jobs[job_id] = {"status": "running", "stage": "queued"}`, starts a **daemon `threading.Thread`**, and returns the job ID immediately.
- The runner's `on_stage` callback writes the current module name into the job dict.
- The browser polls `GET /scan/<job_id>/status` until `done` or `error`.
- Finished scans are stored as `ScanRecord`s in a process-local `scans` dict, which also serves as the session history.
- Flask runs with `threaded=True`.

## Consequences
- No extra infrastructure; live per-stage progress.
- State is lost on restart. Growth is bounded: the last 50 scans and 200 finished jobs are kept, behind a lock shared by request and scan threads (Roadmap R-07).
- Not suitable for multi-user or multi-process deployment. That would need a persistent store and a real job queue (a superseding ADR).
- Request-level trust (Host and Origin checks) is covered separately in [ADR-0008](0008-web-ui-request-trust-and-untrusted-code.md).
