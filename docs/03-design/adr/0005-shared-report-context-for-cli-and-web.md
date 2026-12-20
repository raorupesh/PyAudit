# 0005. Shared report context and templates for CLI and web

- Status: Accepted
- Date: 2026-09-03

## Context
With a second front end (the web UI), the report risked being implemented twice, with
sorting, summaries and filtering drifting apart between the downloaded HTML and the
in-browser view.

## Decision
- `report/generator.build_report_context()` is the **single** place that sorts findings, picks the summary sentences and computes the grade.
- `report_body.html.j2` is the single body template. The standalone `report.html.j2` and the web `report.html.j2` both include it, and the web app's Jinja loader chains the web and report template directories (`ChoiceLoader`).
- Styles and the theme toggle are inlined, so the standalone file has no external dependencies.

## Consequences
- CLI `--output report.html`, the web view and the web "Download HTML" are guaranteed to show the same content.
- Template changes must be checked in both contexts (standalone and web wrapper).
- The web report currently shows the brand header twice, once from the wrapper and once from the shared body (Roadmap R-11).
