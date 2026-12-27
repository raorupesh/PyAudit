import json
import shutil
import tempfile
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, Response, abort, jsonify, render_template, request
from jinja2 import ChoiceLoader, FileSystemLoader, select_autoescape

from pyaudit.config import load_config
from pyaudit.fsutils import extract_archive, merge_ignore_dirs, resolve_github_url
from pyaudit.models import AuditResults
from pyaudit.report.generator import TEMPLATE_DIR as REPORT_TEMPLATE_DIR
from pyaudit.report.generator import build_report_context, generate_html
from pyaudit.report.serialize import results_to_dict
from pyaudit.runner import ModuleWarning, run_audit
from pyaudit.scorer import calculate_health_score

WEB_TEMPLATE_DIR = Path(__file__).parent / "templates"

# Host names a loopback-bound server legitimately answers to. Anything else in
# the Host header means the request was routed here by DNS rebinding.
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

MAX_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_HISTORY = 50
MAX_JOBS = 200

UNTRUSTED_COVERAGE_REASON = (
    "skipped for untrusted source (GitHub URL, upload or pasted code): "
    "running its tests would execute that code on this machine"
)
_STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _safe_name(name: str) -> str:
    cleaned = ''.join(ch if ch.isalnum() or ch in {'-', '_', '.'} else '_' for ch in name).strip()
    return cleaned or 'project'


@dataclass
class ScanTarget:
    """A directory to scan, plus what to clean up afterwards and whether its
    code may be executed (only a local folder the user pointed at is trusted)."""

    path: Path
    label: str
    cleanup_dir: Path | None = None
    trusted: bool = False


def _prepare_upload(uploaded_file) -> ScanTarget:
    filename = uploaded_file.filename or "project.zip"
    temp_dir = Path(tempfile.mkdtemp(prefix="pyaudit-upload-"))
    try:
        archive_path = temp_dir / _safe_name(filename)
        uploaded_file.save(archive_path)

        if archive_path.suffix.lower() == ".py":
            project_dir = temp_dir / "project"
            project_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(archive_path, project_dir / archive_path.name)
            return ScanTarget(project_dir, label=filename, cleanup_dir=temp_dir)

        return ScanTarget(extract_archive(archive_path, temp_dir), label=filename, cleanup_dir=temp_dir)
    except BaseException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def _prepare_scan_target(raw_path: str, github_url: str, code_snippet: str, uploaded_file) -> ScanTarget:
    source = (raw_path or '').strip()
    github = (github_url or '').strip()
    snippet = (code_snippet or '').strip()

    if source:
        target = Path(source).expanduser()
        if not target.is_dir():
            raise ValueError(f"'{source}' is not a directory that exists on this machine.")
        return ScanTarget(target, label=str(target), trusted=True)

    if github:
        project_dir, temp_root = resolve_github_url(github)
        return ScanTarget(project_dir, label=github, cleanup_dir=temp_root)

    if uploaded_file and getattr(uploaded_file, 'filename', None):
        return _prepare_upload(uploaded_file)

    if snippet:
        project_dir = Path(tempfile.mkdtemp(prefix="pyaudit-snippet-"))
        (project_dir / "app.py").write_text(snippet, encoding="utf-8")
        return ScanTarget(project_dir, label="pasted code", cleanup_dir=project_dir)

    raise ValueError("Provide a project path, GitHub URL, uploaded archive, or pasted Python code.")


def _hostname(netloc: str) -> str | None:
    return urlsplit(f"//{netloc}").hostname


def _cross_site_rejection(allowed_hosts: frozenset[str] | None):
    """Return a 403 response if the current request looks cross-site, else None.

    - Host check (DNS rebinding): a rebound attacker page is same-origin with
      itself, so its Origin matches its Host; only the Host *name* gives it away.
    - Origin/Referer check (CSRF): browsers always send Origin on cross-origin
      POSTs. A request with neither header isn't from a browser page, so it
      carries no ambient authority to abuse and is allowed (curl, scripts).
    """
    if allowed_hosts is not None and _hostname(request.host) not in allowed_hosts:
        return jsonify(error="Host not allowed."), 403

    if request.method not in _STATE_CHANGING_METHODS:
        return None

    source = request.headers.get("Origin") or request.headers.get("Referer")
    if source is None:
        return None
    if source == "null" or urlsplit(source).netloc != request.host:
        return jsonify(error="Cross-site request blocked."), 403
    return None


@dataclass
class ScanRecord:
    id: str
    path: str
    score: int
    created_at: str
    results: AuditResults
    coverage_target: int
    warnings: list[ModuleWarning] = field(default_factory=list)


def create_app(allowed_hosts: frozenset[str] | None = LOOPBACK_HOSTS) -> Flask:
    """Build the web UI.

    `allowed_hosts` is the set of Host-header names the server answers to
    (DNS-rebinding protection). Pass None only when deliberately serving on a
    wildcard address, where the reachable names can't be known in advance.
    """
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    app.jinja_loader = ChoiceLoader([
        FileSystemLoader(str(WEB_TEMPLATE_DIR)),
        FileSystemLoader(str(REPORT_TEMPLATE_DIR)),
    ])
    # Flask only autoescapes templates ending in .html/.htm/.xml; ours are
    # *.html.j2, so without this every finding would be rendered as raw HTML.
    app.jinja_env.autoescape = select_autoescape(["html", "j2"])

    scans: dict[str, ScanRecord] = {}
    jobs: dict[str, dict] = {}
    lock = threading.Lock()  # scan threads and request threads share both dicts

    def _store_scan(record: ScanRecord) -> None:
        with lock:
            scans[record.id] = record
            while len(scans) > MAX_HISTORY:
                del scans[next(iter(scans))]

    def _add_job(job_id: str) -> None:
        with lock:
            jobs[job_id] = {"status": "running", "stage": "queued"}
            finished = [k for k, v in jobs.items() if v["status"] != "running"]
            for key in finished[: max(0, len(jobs) - MAX_JOBS)]:
                del jobs[key]

    @app.before_request
    def _guard_cross_site():
        return _cross_site_rejection(allowed_hosts)

    @app.errorhandler(413)
    def _too_large(_error):
        limit_mb = (app.config.get("MAX_CONTENT_LENGTH") or 0) // (1024 * 1024)
        return jsonify(error=f"Upload too large (limit {limit_mb} MB)."), 413

    def _int_field(name: str, default: int) -> int:
        try:
            return int(request.form.get(name, default))
        except ValueError:
            return default

    def _run_job(job_id: str, target: ScanTarget, complexity_threshold: int, coverage_target: int, skip_coverage: bool) -> None:
        def on_stage(name: str) -> None:
            jobs[job_id]["stage"] = name

        try:
            config = load_config(target.path)
            results, warnings = run_audit(
                target.path,
                complexity_threshold=complexity_threshold,
                skip_coverage=skip_coverage or not target.trusted,
                coverage_skip_reason="skipped (--skip-coverage)" if target.trusted else UNTRUSTED_COVERAGE_REASON,
                ignore_dirs=merge_ignore_dirs(config.ignore_paths),
                on_stage=on_stage,
            )
            score = calculate_health_score(results, coverage_target=coverage_target)
            scan_id = uuid.uuid4().hex[:12]
            _store_scan(ScanRecord(
                id=scan_id,
                path=target.label,
                score=score,
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
                results=results,
                coverage_target=coverage_target,
                warnings=warnings,
            ))
            outcome = dict(status="done", stage="done", scan_id=scan_id)
        except Exception as e:  # noqa: BLE001 - reported to the browser, not swallowed
            outcome = dict(status="error", error=str(e))
        finally:
            if target.cleanup_dir is not None:
                shutil.rmtree(target.cleanup_dir, ignore_errors=True)
        # Polling clients may stop waiting as soon as they see a terminal status.
        with lock:
            jobs[job_id].update(outcome)

    @app.get("/")
    def index():
        with lock:
            history = sorted(scans.values(), key=lambda s: s.created_at, reverse=True)
        return render_template("index.html.j2", history=history)

    @app.post("/scan")
    def run_scan():
        try:
            target = _prepare_scan_target(
                request.form.get("path", ""),
                request.form.get("github_url", ""),
                request.form.get("paste_code", ""),
                request.files.get("source_file"),
            )
        except (ValueError, OSError) as exc:  # OSError covers network errors fetching GitHub URLs
            return jsonify(error=str(exc)), 400

        complexity_threshold = _int_field("complexity_threshold", 10)
        coverage_target = _int_field("coverage_target", 80)
        skip_coverage = request.form.get("skip_coverage") == "on"

        job_id = uuid.uuid4().hex[:12]
        _add_job(job_id)
        thread = threading.Thread(
            target=_run_job,
            args=(job_id, target, complexity_threshold, coverage_target, skip_coverage),
            daemon=True,
        )
        thread.start()
        return jsonify(job_id=job_id)

    @app.get("/scan/<job_id>/status")
    def scan_status(job_id: str):
        job = jobs.get(job_id)
        if job is None:
            abort(404)
        return jsonify(**job)

    @app.get("/report/<scan_id>")
    def view_report(scan_id: str):
        record = scans.get(scan_id)
        if record is None:
            abort(404)
        context = build_report_context(record.results, record.score, record.path, record.coverage_target)
        return render_template("report.html.j2", scan_id=scan_id, warnings=record.warnings, **context)

    @app.get("/report/<scan_id>/download/<fmt>")
    def download(scan_id: str, fmt: str):
        record = scans.get(scan_id)
        if record is None:
            abort(404)
        if fmt == "json":
            body = json.dumps(results_to_dict(record.results, record.score), indent=2)
            headers = {"Content-Disposition": f'attachment; filename="pyaudit-{scan_id}.json"'}
            return Response(body, mimetype="application/json", headers=headers)
        if fmt == "html":
            body = generate_html(record.results, record.score, record.path, record.coverage_target)
            headers = {"Content-Disposition": f'attachment; filename="pyaudit-{scan_id}.html"'}
            return Response(body, mimetype="text/html", headers=headers)
        abort(404)

    return app
