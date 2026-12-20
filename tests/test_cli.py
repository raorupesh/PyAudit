import typer
import pytest

from pyaudit.cli import _resolve_scan_target


def test_resolve_scan_target_valid_local_path(tmp_path):
    target, display_name, temp_root = _resolve_scan_target(str(tmp_path))

    assert target == tmp_path
    assert display_name == str(tmp_path)
    assert temp_root is None


def test_resolve_scan_target_missing_local_path_exits(tmp_path):
    with pytest.raises(typer.Exit):
        _resolve_scan_target(str(tmp_path / "does-not-exist"))


def test_resolve_scan_target_detects_github_url_without_network(monkeypatch, tmp_path):
    from pyaudit import fsutils

    def fake_resolve(_url):
        return tmp_path, tmp_path

    monkeypatch.setattr(fsutils, "resolve_github_url", fake_resolve)

    target, display_name, temp_root = _resolve_scan_target("https://github.com/psf/requests")

    assert target == tmp_path
    assert display_name == "https://github.com/psf/requests"
    assert temp_root == tmp_path


# ------------------------------------------- Threat Model T-01 (CLI side)

def _scan_github_url(monkeypatch, tmp_path, *extra_args):
    from typer.testing import CliRunner

    from pyaudit import cli, fsutils
    from pyaudit.models import (
        AuditResults, ComplexityResult, CoverageResult, DeadCodeResult,
        DependencyResult, SecurityResult, StaticResult,
    )

    download = tmp_path / "download"
    download.mkdir()
    monkeypatch.setattr(fsutils, "resolve_github_url", lambda _url: (download, download))
    calls = []

    def fake_run_audit(_target, **kwargs):
        calls.append(kwargs)
        empty = AuditResults(ComplexityResult(), StaticResult(), DeadCodeResult(),
                             SecurityResult(), DependencyResult(), CoverageResult())
        return empty, []

    monkeypatch.setattr(cli, "run_audit", fake_run_audit)
    result = CliRunner().invoke(cli.app, ["scan", "https://github.com/example/repo", *extra_args])
    assert result.exit_code == 0, result.output
    return calls[0]


def test_github_scan_skips_untrusted_tests_by_default(monkeypatch, tmp_path):
    kwargs = _scan_github_url(monkeypatch, tmp_path)

    assert kwargs["skip_coverage"] is True
    assert "--allow-untrusted-tests" in kwargs["coverage_skip_reason"]


def test_github_scan_runs_tests_only_when_explicitly_allowed(monkeypatch, tmp_path):
    kwargs = _scan_github_url(monkeypatch, tmp_path, "--allow-untrusted-tests")

    assert kwargs["skip_coverage"] is False


def test_local_scan_is_unaffected_by_untrusted_guard(monkeypatch, tmp_path):
    from typer.testing import CliRunner

    from pyaudit import cli

    calls = []
    monkeypatch.setattr(cli, "run_audit", lambda _target, **kw: calls.append(kw) or (_empty(), []))
    result = CliRunner().invoke(cli.app, ["scan", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert calls[0]["skip_coverage"] is False


def _empty():
    from pyaudit.models import (
        AuditResults, ComplexityResult, CoverageResult, DeadCodeResult,
        DependencyResult, SecurityResult, StaticResult,
    )
    return AuditResults(ComplexityResult(), StaticResult(), DeadCodeResult(),
                        SecurityResult(), DependencyResult(), CoverageResult())
