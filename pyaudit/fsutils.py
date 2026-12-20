import json
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_IGNORE_DIRS = {
    "venv", ".venv", "__pycache__", ".git", "node_modules",
    "build", "dist", ".tox", ".mypy_cache", ".pytest_cache", "site-packages",
}


def iter_python_files(root: Path, ignore_dirs: set[str] | None = None):
    """Yield every .py file under root, skipping ignored directory names.

    Only checks path components *below* root — an ignored name appearing in
    root's own ancestry (e.g. scanning a project that happens to live inside
    a folder called "venv" or "site-packages") must not exclude everything.
    """
    ignore_dirs = ignore_dirs if ignore_dirs is not None else DEFAULT_IGNORE_DIRS
    for path in root.rglob("*.py"):
        rel_parts = path.relative_to(root).parts
        if any(part in ignore_dirs for part in rel_parts):
            continue
        yield path


def relative_path(file_path: Path, root: Path) -> str:
    try:
        return str(file_path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(file_path)


def count_total_lines(root: Path, ignore_dirs: set[str] | None = None) -> int:
    total = 0
    for file_path in iter_python_files(root, ignore_dirs):
        try:
            total += sum(1 for _ in file_path.open(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
    return total


def merge_ignore_dirs(extra: list[str] | None) -> set[str]:
    """Combine the built-in ignore list with extra names from `.pyaudit.toml`
    (`[pyaudit.ignore] paths = [...]`). Entries are directory/file *names*
    matched anywhere in the tree — the same semantics as the built-in
    defaults — not path globs."""
    if not extra:
        return DEFAULT_IGNORE_DIRS
    return DEFAULT_IGNORE_DIRS | set(extra)


def is_github_url(value: str) -> bool:
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and parsed.netloc.lower() in {"github.com", "www.github.com"}


# Limits for untrusted archives (uploads, GitHub downloads): stop zip/tar bombs
# and runaway downloads from filling the disk.
MAX_ARCHIVE_MEMBERS = 20_000
MAX_EXTRACTED_BYTES = 500 * 1024 * 1024
MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024


def _enforce_archive_limits(member_count: int, total_bytes: int) -> None:
    if member_count > MAX_ARCHIVE_MEMBERS:
        raise ValueError(f"Archive has too many entries ({member_count} > {MAX_ARCHIVE_MEMBERS}).")
    if total_bytes > MAX_EXTRACTED_BYTES:
        raise ValueError(
            f"Archive expands to {total_bytes // (1024 * 1024)} MB, over the "
            f"{MAX_EXTRACTED_BYTES // (1024 * 1024)} MB limit."
        )


def _reject_tar_links(members: list[tarfile.TarInfo]) -> None:
    """A symlink or hard link member can point outside the destination, and a
    later member written *through* it escapes, even though every member's
    name looks safe. Device and FIFO members have no place in a source tree."""
    for member in members:
        if member.issym() or member.islnk() or member.isdev():
            raise ValueError(f"Archive contains a link or special file, which isn't allowed: {member.name!r}")


def _reject_unsafe_members(names: list[str], destination: Path) -> None:
    """Guard against zip-slip / tar path traversal: a member name containing
    `../` (or an absolute path) could otherwise write outside `destination`."""
    dest = destination.resolve()
    for name in names:
        if (dest / name).resolve() == dest or dest in (dest / name).resolve().parents:
            continue
        raise ValueError(f"Archive contains an unsafe path outside the destination: {name!r}")


def extract_archive(archive_path: Path, destination: Path) -> Path:
    if zipfile.is_zipfile(archive_path):
        with zipfile.ZipFile(archive_path) as archive:
            infos = archive.infolist()
            # file_size is enforced on read (zipfile stops there and checks the CRC), so it can't lie.
            _enforce_archive_limits(len(infos), sum(info.file_size for info in infos))
            _reject_unsafe_members(archive.namelist(), destination)
            archive.extractall(destination)  # nosec B202 - member paths and sizes validated above
    elif tarfile.is_tarfile(archive_path):
        with tarfile.open(archive_path) as archive:
            members = archive.getmembers()
            _enforce_archive_limits(len(members), sum(member.size for member in members))
            _reject_unsafe_members([member.name for member in members], destination)
            _reject_tar_links(members)
            # Defence in depth: the stdlib "data" filter (3.12+, backported to
            # 3.10.12 / 3.11.4) also strips setuid bits and absolute paths.
            safe_filter = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
            archive.extractall(destination, **safe_filter)  # nosec B202 - members validated above
    else:
        raise ValueError("Unsupported archive type. Upload a .zip, .tar.gz, or .tgz file.")

    children = [p for p in destination.iterdir() if not p.name.startswith('.')]
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return destination


def resolve_github_url(repo_url: str) -> tuple[Path, Path]:
    """Download and extract a GitHub repo's default branch to a temp directory.

    Returns `(project_dir, temp_root)` — `project_dir` is where the scan
    should point, `temp_root` is the directory the caller should clean up
    (it may be an ancestor of `project_dir` when the archive contained a
    single nested top-level folder, as GitHub's archives always do).
    """
    parsed = urlparse(repo_url.strip())
    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise ValueError("Only GitHub repository URLs are supported.")

    parts = [part for part in parsed.path.split('/') if part and part != '.git']
    if len(parts) < 2:
        raise ValueError("Use a GitHub URL in the form https://github.com/owner/repo.")

    owner, repo = parts[:2]
    repo = repo.removesuffix('.git')
    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    api_request = Request(api_url, headers={"Accept": "application/vnd.github+json", "User-Agent": "PyAudit"})
    with urlopen(api_request, timeout=30) as response:  # nosec B310 - scheme/host are hardcoded https://api.github.com above
        payload = json.load(response)

    default_branch = payload.get("default_branch") or "main"
    archive_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{default_branch}.zip"

    temp_dir = Path(tempfile.mkdtemp(prefix="pyaudit-github-"))
    archive_path = temp_dir / f"{repo}-{default_branch}.zip"
    try:
        with urlopen(archive_url, timeout=60) as response, open(archive_path, "wb") as fh:  # nosec B310 - scheme/host are hardcoded https://github.com above
            _copy_limited(response, fh, MAX_DOWNLOAD_BYTES)
        return extract_archive(archive_path, temp_dir), temp_dir
    except BaseException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def _copy_limited(source, destination, limit: int, chunk_size: int = 1024 * 1024) -> None:
    copied = 0
    while chunk := source.read(chunk_size):
        copied += len(chunk)
        if copied > limit:
            raise ValueError(f"Download exceeds the {limit // (1024 * 1024)} MB limit.")
        destination.write(chunk)
