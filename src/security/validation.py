import re
_URL = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
def validate_github_url(url: str):
    """Return (owner, repo) or raise ValueError."""
    if not isinstance(url, str) or len(url) > 200:
        raise ValueError("Invalid URL")
    m = _URL.match(url.strip())
    if not m or m.group(1) in (".", "..") or m.group(2) in (".", ".."):
        raise ValueError("Only public https://github.com/<owner>/<repo> URLs are allowed")
    return m.group(1), m.group(2)
