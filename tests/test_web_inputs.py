import shutil

from pyaudit.web.app import _prepare_scan_target


class FakeUpload:
    def __init__(self, filename, payload):
        self.filename = filename
        self.payload = payload

    def save(self, destination):
        with open(destination, "wb") as fh:
            fh.write(self.payload)


def test_prepare_scan_target_accepts_snippet():
    target = _prepare_scan_target("", "", "print('hello')\n", None)

    assert target.path.is_dir()
    assert (target.path / "app.py").read_text(encoding="utf-8") == "print('hello')"
    assert target.trusted is False
    assert target.cleanup_dir == target.path
    shutil.rmtree(target.cleanup_dir)


def test_prepare_scan_target_accepts_uploaded_python_file():
    uploaded = FakeUpload("demo.py", b"print('uploaded')\n")

    target = _prepare_scan_target("", "", "", uploaded)

    assert target.path.is_dir()
    assert (target.path / "demo.py").read_text(encoding="utf-8") == "print('uploaded')\n"
    assert target.trusted is False
    assert target.label == "demo.py"
    shutil.rmtree(target.cleanup_dir)


def test_prepare_scan_target_local_path_is_trusted_and_never_cleaned(tmp_path):
    target = _prepare_scan_target(str(tmp_path), "", "", None)

    assert target.path == tmp_path
    assert target.trusted is True
    assert target.cleanup_dir is None


def test_failed_upload_extraction_removes_its_temp_dir(monkeypatch, tmp_path):
    import tempfile

    temp_dir = tmp_path / "upload"
    temp_dir.mkdir()
    monkeypatch.setattr(tempfile, "mkdtemp", lambda prefix="": str(temp_dir))
    uploaded = FakeUpload("not-an-archive.zip", b"definitely not a zip")

    try:
        _prepare_scan_target("", "", "", uploaded)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for an invalid archive")
    assert not temp_dir.exists()
