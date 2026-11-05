import io
import zipfile

import pytest

from qsmf.fetch import FetchError, parse_github_url, safe_extract


@pytest.mark.parametrize("text, expected", [
    ("https://github.com/owner/repo", ("owner", "repo", None, None)),
    ("https://github.com/owner/repo/", ("owner", "repo", None, None)),
    ("github.com/owner/my-repo.git", ("owner", "my-repo", None, None)),
    ("owner/repo.py", ("owner", "repo.py", None, None)),
    ("https://github.com/owner/repo/tree/dev", ("owner", "repo", "dev", None)),
    ("https://github.com/owner/repo/tree/main/src/app", ("owner", "repo", "main", "src/app")),
])
def test_parse_github_url(text, expected):
    assert parse_github_url(text) == expected


@pytest.mark.parametrize("text", ["", "https://gitlab.com/a/b", "https://github.com/onlyowner", "not a link",
                                  "https://evil.example/github.com/a/b"])
def test_rejects_other_links(text):
    with pytest.raises(FetchError):
        parse_github_url(text)


def test_safe_extract_blocks_path_escape(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("../outside.txt", "x")
    with pytest.raises(FetchError):
        safe_extract(zipfile.ZipFile(buffer), tmp_path / "dest")
    assert not (tmp_path / "outside.txt").exists()


def test_safe_extract_normal_archive(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("pkg/a.py", "x = 1")
    safe_extract(zipfile.ZipFile(buffer), tmp_path)
    assert (tmp_path / "pkg" / "a.py").read_text() == "x = 1"
