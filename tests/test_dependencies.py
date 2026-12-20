from pathlib import Path

from pyaudit.audit.dependencies import analyze_dependencies

FIXTURES = Path(__file__).parent / "fixtures"


def test_analyze_dependencies_skips_when_no_requirements_file(tmp_path):
    result = analyze_dependencies(tmp_path)

    assert result.scanned is False
    assert result.vulnerable == []


def test_extract_pyproject_pep621_dependencies(tmp_path):
    from pyaudit.audit.dependencies import _extract_pyproject_dependencies

    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "demo"\ndependencies = ["requests==2.25.0", "flask>=2.0"]\n',
        encoding="utf-8",
    )

    assert _extract_pyproject_dependencies(pyproject) == ["requests==2.25.0", "flask>=2.0"]


def test_extract_pyproject_poetry_dependencies(tmp_path):
    from pyaudit.audit.dependencies import _extract_pyproject_dependencies

    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[tool.poetry.dependencies]\npython = "^3.10"\nrequests = "2.25.0"\nflask = "^2.0"\n',
        encoding="utf-8",
    )

    deps = _extract_pyproject_dependencies(pyproject)

    assert "python" not in deps and not any(d.startswith("python") for d in deps)
    assert "requests" in deps  # bare version = Poetry's implicit caret -> left unpinned
    assert "flask" in deps  # explicit caret -> left unpinned


def test_extract_pyproject_returns_none_when_no_dependencies(tmp_path):
    from pyaudit.audit.dependencies import _extract_pyproject_dependencies

    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[build-system]\nrequires = ["setuptools"]\n', encoding="utf-8")

    assert _extract_pyproject_dependencies(pyproject) is None


def test_extract_pipfile_dependencies(tmp_path):
    from pyaudit.audit.dependencies import _extract_pipfile_dependencies

    pipfile = tmp_path / "Pipfile"
    pipfile.write_text('[packages]\nrequests = "==2.25.0"\nflask = "*"\n', encoding="utf-8")

    deps = _extract_pipfile_dependencies(pipfile)

    assert "requests==2.25.0" in deps
    assert "flask" in deps


def test_analyze_dependencies_falls_back_to_pyproject_when_no_requirements_file(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\ndependencies = []\n', encoding="utf-8"
    )

    # An empty dependency list means _find_manifest finds nothing usable,
    # so this should behave exactly like "no manifest at all" rather than
    # invoking pip-audit.
    result = analyze_dependencies(tmp_path)

    assert result.scanned is False


def _fake_pip_audit(monkeypatch, stdout="", stderr="", returncode=1):
    import subprocess

    from pyaudit.audit import dependencies

    def fake_run(*args, **_kwargs):
        return subprocess.CompletedProcess(args=args, returncode=returncode, stdout=stdout, stderr=stderr)

    monkeypatch.setattr(dependencies.subprocess, "run", fake_run)


def test_pip_audit_failure_with_no_output_is_not_reported_as_clean(tmp_path, monkeypatch):
    """Roadmap R-04: an offline or crashed pip-audit must read as 'not scanned', never '0 vulnerable'."""
    (tmp_path / "requirements.txt").write_text("requests==2.0.0\n", encoding="utf-8")
    _fake_pip_audit(monkeypatch, stdout="", stderr="ConnectionError: Max retries exceeded\n")

    result = analyze_dependencies(tmp_path)

    assert result.scanned is False
    assert result.source_file == "requirements.txt"
    assert "ConnectionError" in result.reason


def test_pip_audit_unexpected_json_is_not_reported_as_clean(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("requests==2.0.0\n", encoding="utf-8")
    _fake_pip_audit(monkeypatch, stdout='{"error": "boom"}')

    assert analyze_dependencies(tmp_path).scanned is False


def test_pip_audit_vulnerabilities_with_exit_code_one_are_reported(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("requests==2.0.0\n", encoding="utf-8")
    report = (
        '{"dependencies": [{"name": "requests", "version": "2.0.0", '
        '"vulns": [{"id": "PYSEC-1", "fix_versions": ["2.31.0"], "description": "bad"}]}]}'
    )
    _fake_pip_audit(monkeypatch, stdout=report, returncode=1)

    result = analyze_dependencies(tmp_path)

    assert result.scanned is True
    assert [v.vulnerability_id for v in result.vulnerable] == ["PYSEC-1"]


def test_missing_manifest_reports_reason(tmp_path):
    assert analyze_dependencies(tmp_path).reason == "no dependency manifest found"
