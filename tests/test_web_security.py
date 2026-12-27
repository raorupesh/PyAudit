"""Security regression tests for the local web UI (Threat Model T-01, T-02, T-06, T-09)."""
import threading
import time

import pytest
from flask import render_template

from pyaudit.models import (
    AuditResults,
    ComplexityResult,
    CoverageResult,
    DeadCodeResult,
    DependencyResult,
    SecurityIssue,
    SecurityResult,
    StaticIssue,
    StaticResult,
)
from pyaudit.report.generator import build_report_context
from pyaudit.runner import ModuleWarning
from pyaudit.web import app as web_app

XSS = "<script>alert(1)</script>"


def _empty_results(**overrides) -> AuditResults:
    fields = dict(
        complexity=ComplexityResult(),
        static=StaticResult(),
        deadcode=DeadCodeResult(),
        security=SecurityResult(),
        dependencies=DependencyResult(),
        coverage=CoverageResult(),
    )
    fields.update(overrides)
    return AuditResults(**fields)


@pytest.fixture(name="fake_audit")
def fake_audit_fixture(monkeypatch):
    """Replace the real (slow) audit with a recorder so route tests stay fast."""
    calls = []

    def fake_run_audit(target, **kwargs):
        calls.append({"target": target, "exists_during_scan": target.exists(), **kwargs})
        return _empty_results(), []

    monkeypatch.setattr(web_app, "run_audit", fake_run_audit)
    return calls


@pytest.fixture(name="client")
def client_fixture():
    app = web_app.create_app()
    app.config["TESTING"] = True
    return app.test_client()


def _wait_for_job(client, job_id, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        data = client.get(f"/scan/{job_id}/status").get_json()
        if data["status"] != "running":
            return data
        time.sleep(0.02)
    raise AssertionError("scan job did not finish")


# ------------------------------------------------------------------ T-09: XSS

def test_web_templates_are_autoescaped():
    app = web_app.create_app()
    assert app.jinja_env.autoescape("report.html.j2") is True
    assert app.jinja_env.autoescape("index.html.j2") is True


def test_web_report_escapes_finding_text():
    app = web_app.create_app()
    results = _empty_results(
        static=StaticResult(issues=[StaticIssue(file=f"{XSS}.py", line=1, column=0, symbol="x", message=XSS, category="error")]),
        security=SecurityResult(issues=[SecurityIssue(file="a.py", line=1, severity="high", confidence="high", test_id="B1", issue=XSS)]),
    )
    context = build_report_context(results, 50, project_name=XSS)
    with app.test_request_context("/"):
        html = render_template(
            "report.html.j2", scan_id="abc", warnings=[ModuleWarning(module="static", error=XSS)], **context
        )
    assert XSS not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


# ------------------------------------------------- T-02: cross-site requests

def test_cross_origin_scan_request_is_rejected(client, fake_audit):
    response = client.post("/scan", data={"paste_code": "x = 1"}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert fake_audit == []


@pytest.mark.usefixtures("fake_audit")
def test_null_origin_scan_request_is_rejected(client):
    response = client.post("/scan", data={"paste_code": "x = 1"}, headers={"Origin": "null"})
    assert response.status_code == 403


@pytest.mark.usefixtures("fake_audit")
def test_cross_site_referer_without_origin_is_rejected(client):
    response = client.post("/scan", data={"paste_code": "x = 1"}, headers={"Referer": "https://evil.example/page"})
    assert response.status_code == 403


@pytest.mark.usefixtures("fake_audit")
def test_same_origin_scan_request_is_accepted(client):
    response = client.post("/scan", data={"paste_code": "x = 1"}, headers={"Origin": "http://localhost"})
    assert response.status_code == 200
    _wait_for_job(client, response.get_json()["job_id"])


def test_dns_rebinding_host_header_is_rejected(client):
    response = client.get("/", base_url="http://attacker.example:8765")
    assert response.status_code == 403


def test_loopback_host_header_is_accepted(client):
    assert client.get("/", base_url="http://127.0.0.1:8765").status_code == 200


@pytest.mark.usefixtures("fake_audit")
def test_host_check_can_be_disabled_for_explicit_network_binding():
    app = web_app.create_app(allowed_hosts=None)
    assert app.test_client().get("/", base_url="http://192.168.1.20:8765").status_code == 200


# --------------------------------------------- T-01: untrusted code execution

def test_untrusted_source_never_runs_coverage(client, fake_audit):
    response = client.post("/scan", data={"paste_code": "x = 1"})  # skip_coverage left unchecked
    _wait_for_job(client, response.get_json()["job_id"])
    assert fake_audit[0]["skip_coverage"] is True
    assert "untrusted" in fake_audit[0]["coverage_skip_reason"]


def test_local_path_still_honours_coverage_choice(client, fake_audit, tmp_path):
    response = client.post("/scan", data={"path": str(tmp_path)})
    _wait_for_job(client, response.get_json()["job_id"])
    assert fake_audit[0]["skip_coverage"] is False


# ----------------------------------------------------- T-06: resource limits

def test_temp_dir_is_removed_after_scan(client, fake_audit, monkeypatch):
    cleaning = threading.Event()
    resume = threading.Event()
    remove = web_app.shutil.rmtree

    def paused_cleanup(path, **kwargs):
        if fake_audit and path == fake_audit[0]["target"]:
            cleaning.set()
            resume.wait(5)
        return remove(path, **kwargs)

    monkeypatch.setattr(web_app.shutil, "rmtree", paused_cleanup)
    response = client.post("/scan", data={"paste_code": "x = 1"})
    job_id = response.get_json()["job_id"]
    try:
        assert cleaning.wait(5)
        assert client.get(f"/scan/{job_id}/status").get_json()["status"] == "running"
    finally:
        resume.set()
    assert _wait_for_job(client, job_id)["status"] == "done"
    assert fake_audit[0]["exists_during_scan"] is True
    assert not fake_audit[0]["target"].exists()


@pytest.mark.usefixtures("fake_audit")
def test_local_path_is_never_deleted(client, tmp_path):
    response = client.post("/scan", data={"path": str(tmp_path)})
    _wait_for_job(client, response.get_json()["job_id"])
    assert tmp_path.exists()


def test_oversized_upload_returns_json_413():
    app = web_app.create_app()
    app.config["MAX_CONTENT_LENGTH"] = 100
    response = app.test_client().post("/scan", data={"paste_code": "x" * 1000})
    assert response.status_code == 413
    assert "error" in response.get_json()


@pytest.mark.usefixtures("fake_audit")
def test_scan_history_is_bounded(client, monkeypatch):
    monkeypatch.setattr(web_app, "MAX_HISTORY", 3)
    for _ in range(5):
        job = client.post("/scan", data={"paste_code": "x = 1"}).get_json()["job_id"]
        _wait_for_job(client, job)
    assert client.get("/").data.count(b"View report") == 3
