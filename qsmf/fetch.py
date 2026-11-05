"""Fetch: downloads a public GitHub repository so it can be scanned.

Only the repository's source archive (a .zip) is downloaded over HTTPS; nothing
from it is executed. Git does not need to be installed.
"""

import io
import re
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

MAX_DOWNLOAD_BYTES = 150 * 1024 * 1024
MAX_FILES = 20_000

_URL = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?"
    r"(?:/tree/(?P<ref>[^/]+)(?:/(?P<subdir>.+?))?)?/?$"
)
_SHORT = re.compile(r"^(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+)$")


class FetchError(Exception):
    """A problem the user can act on (bad link, private repository, no internet)."""


def parse_github_url(text):
    """Return (owner, repo, ref, subdir) from a GitHub link or an 'owner/repo' shorthand.

    ref is None for the default branch. Branch names containing '/' are not supported.
    """
    text = text.strip()
    m = _URL.match(text) or _SHORT.match(text)
    if not m:
        raise FetchError("That is not a GitHub repository link. Example: https://github.com/owner/repository")
    d = m.groupdict()
    return d["owner"], d["repo"], d.get("ref"), d.get("subdir")


def safe_extract(archive, destination):
    """Extract a zip file, refusing entries that would be written outside the destination."""
    destination = Path(destination).resolve()
    members = archive.infolist()
    if len(members) > MAX_FILES:
        raise FetchError(f"The archive has more than {MAX_FILES} files, which is too large to analyse here.")
    for member in members:
        target = (destination / member.filename).resolve()
        if destination != target and destination not in target.parents:
            raise FetchError("The archive contains an unsafe file path and was not extracted.")
    archive.extractall(destination)


def fetch_github(url, timeout=60):
    """Download a repository and return (folder to scan, display name)."""
    owner, repo, ref, subdir = parse_github_url(url)
    archive_url = f"https://github.com/{owner}/{repo}/archive/{ref or 'HEAD'}.zip"
    request = urllib.request.Request(archive_url, headers={"User-Agent": "qsmf"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(MAX_DOWNLOAD_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise FetchError(f"{owner}/{repo} was not found. Check the link; private repositories cannot be read.") from exc
        raise FetchError(f"GitHub returned an error ({exc.code}). Try again in a moment.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchError("Could not reach GitHub. Check the internet connection, or use a sample app or a zip file.") from exc
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise FetchError("The repository is larger than 150 MB, which is too large to analyse here.")
    folder = Path(tempfile.mkdtemp(prefix="qsmf_gh_"))
    try:
        safe_extract(zipfile.ZipFile(io.BytesIO(data)), folder)
    except zipfile.BadZipFile as exc:
        raise FetchError("GitHub did not return a valid archive. Try again in a moment.") from exc
    tops = [p for p in folder.iterdir() if p.is_dir()]
    root = tops[0] if len(tops) == 1 else folder      # GitHub wraps everything in one folder
    if subdir:
        root = root / subdir
        if not root.is_dir():
            raise FetchError(f"The folder '{subdir}' does not exist in {owner}/{repo}.")
    return root, f"{owner}/{repo}" + (f" ({ref})" if ref else "") + (f" / {subdir}" if subdir else "")
