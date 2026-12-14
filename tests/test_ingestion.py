import pytest
from src.security.validation import validate_github_url
from src.ingestion.github_loader import scan_files
from src import config as C
def test_url_ok(): assert validate_github_url("https://github.com/a/b.git") == ("a", "b")
@pytest.mark.parametrize("u", ["http://github.com/a/b", "https://evil.com/a/b", "https://github.com/a/b/../c", "https://github.com/a", "git@github.com:a/b.git", "https://github.com/../b"])
def test_url_bad(u):
    with pytest.raises(ValueError): validate_github_url(u)
def test_scan(tmp_path):
    (tmp_path/"a.py").write_text("x=1"); (tmp_path/".env").write_text("K=1")
    (tmp_path/"node_modules").mkdir(); (tmp_path/"node_modules/b.py").write_text("x=1")
    (tmp_path/"big.py").write_text("x" * (C.MAX_FILE_BYTES + 1))
    assert scan_files(tmp_path) == ["a.py"]
