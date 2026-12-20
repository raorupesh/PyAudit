import zipfile

import pytest

from pyaudit.fsutils import DEFAULT_IGNORE_DIRS, extract_archive, is_github_url, merge_ignore_dirs


def test_is_github_url_accepts_github_com():
    assert is_github_url("https://github.com/psf/requests")
    assert is_github_url("http://www.github.com/psf/requests")


def test_is_github_url_rejects_non_github():
    assert not is_github_url("/local/path")
    assert not is_github_url("https://gitlab.com/psf/requests")


def test_merge_ignore_dirs_adds_extra_names():
    merged = merge_ignore_dirs(["migrations"])

    assert "migrations" in merged
    assert "venv" in merged


def test_merge_ignore_dirs_no_extra_returns_defaults():
    assert merge_ignore_dirs(None) == DEFAULT_IGNORE_DIRS
    assert merge_ignore_dirs([]) == DEFAULT_IGNORE_DIRS


def test_extract_archive_rejects_path_traversal(tmp_path):
    archive_path = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("../../evil.txt", "pwned")

    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ValueError):
        extract_archive(archive_path, destination)


def test_extract_archive_extracts_normal_zip(tmp_path):
    archive_path = tmp_path / "good.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("project/app.py", "print('hi')")

    destination = tmp_path / "dest"
    destination.mkdir()

    result = extract_archive(archive_path, destination)

    assert (result / "app.py").read_text(encoding="utf-8") == "print('hi')"


# --------------------------------------------- Threat Model T-04 / T-06

def _tar_with(tmp_path, *members):
    import io
    import tarfile

    archive_path = tmp_path / "evil.tar.gz"
    with tarfile.open(archive_path, "w:gz") as tf:
        for info, payload in members:
            tf.addfile(info, io.BytesIO(payload) if payload is not None else None)
    return archive_path


def test_extract_archive_rejects_tar_symlink_escape(tmp_path):
    import tarfile

    link = tarfile.TarInfo("project/escape")
    link.type = tarfile.SYMTYPE
    link.linkname = str(tmp_path / "outside")
    payload = b"pwned"
    through_link = tarfile.TarInfo("project/escape/evil.txt")
    through_link.size = len(payload)
    archive_path = _tar_with(tmp_path, (link, None), (through_link, payload))

    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ValueError, match="link"):
        extract_archive(archive_path, destination)
    assert not (tmp_path / "outside").exists()


def test_extract_archive_rejects_tar_hardlink(tmp_path):
    import tarfile

    hard = tarfile.TarInfo("project/passwd")
    hard.type = tarfile.LNKTYPE
    hard.linkname = "/etc/passwd"
    archive_path = _tar_with(tmp_path, (hard, None))

    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ValueError, match="link"):
        extract_archive(archive_path, destination)


def test_extract_archive_extracts_normal_tar(tmp_path):
    import tarfile

    payload = b"print('hi')"
    info = tarfile.TarInfo("project/app.py")
    info.size = len(payload)
    archive_path = _tar_with(tmp_path, (info, payload))

    destination = tmp_path / "dest"
    destination.mkdir()

    assert (extract_archive(archive_path, destination) / "app.py").read_bytes() == payload


def test_extract_archive_rejects_oversized_archive(tmp_path, monkeypatch):
    from pyaudit import fsutils

    monkeypatch.setattr(fsutils, "MAX_EXTRACTED_BYTES", 10)
    archive_path = tmp_path / "bomb.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project/big.py", "x" * 1000)

    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ValueError, match="limit"):
        extract_archive(archive_path, destination)
    assert list(destination.iterdir()) == []


def test_extract_archive_rejects_too_many_members(tmp_path, monkeypatch):
    from pyaudit import fsutils

    monkeypatch.setattr(fsutils, "MAX_ARCHIVE_MEMBERS", 2)
    archive_path = tmp_path / "many.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        for i in range(3):
            zf.writestr(f"project/m{i}.py", "")

    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ValueError, match="too many"):
        extract_archive(archive_path, destination)


def test_copy_limited_stops_oversized_download():
    import io

    from pyaudit.fsutils import _copy_limited

    with pytest.raises(ValueError, match="limit"):
        _copy_limited(io.BytesIO(b"x" * 100), io.BytesIO(), limit=10, chunk_size=8)
