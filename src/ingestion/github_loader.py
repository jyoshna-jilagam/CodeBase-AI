import json, os, re, shutil, subprocess, time
from collections import Counter
from src import config as C
from src.security.validation import validate_github_url

SECRET = re.compile(r"(\.env|\.pem|\.key|id_rsa|secret|credential)", re.I)

def _git(args, cwd=None, timeout=180):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          timeout=timeout, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})

def scan_files(root):
    out = []
    for p in root.rglob("*"):
        if not p.is_file() or p.is_symlink(): continue
        rel = p.relative_to(root); parts = rel.parts
        if any(x in C.EXCLUDE_DIRS for x in parts): continue
        if parts[0] == "docs" and not (len(parts) > 1 and parts[1] == "en"): continue  # skip translations
        if p.suffix not in C.SUPPORTED_EXT or SECRET.search(p.name): continue
        if p.stat().st_size > C.MAX_FILE_BYTES: continue
        out.append(rel.as_posix())
    return sorted(out)

def ingest_repo(url, force=False):
    owner, name = validate_github_url(url)
    rid = f"{owner}__{name}"
    dest = C.REPO_DIR / rid
    if dest.exists() and force: shutil.rmtree(dest)
    try:
        if not dest.exists():
            C.REPO_DIR.mkdir(parents=True, exist_ok=True)
            _git(["clone", "--depth", "1", "--single-branch", f"https://github.com/{owner}/{name}.git", str(dest)])
        sha = _git(["rev-parse", "HEAD"], cwd=dest).stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f"Clone failed: {getattr(e, 'stderr', e)}")
    files = scan_files(dest)
    lic = next((f.name for f in dest.iterdir() if f.name.upper().startswith("LICENSE")), None)
    meta = {"repository_id": rid, "url": url, "name": name, "owner": owner, "commit_sha": sha,
            "ingested_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "file_count": len(files),
            "languages": dict(Counter(C.SUPPORTED_EXT[f[f.rfind('.'):]] for f in files)), "license_file": lic, "files": files}
    C.META_DIR.mkdir(parents=True, exist_ok=True)
    (C.META_DIR / f"{rid}.json").write_text(json.dumps(meta, indent=1))
    return meta
