import hashlib, json, re
from src import config as C
from src.parsing.python_parser import parse_python

def _mk(meta, path, lang, name, typ, s, e, lines, parent="module", doc="", imports=""):
    code = "\n".join(lines[s-1:e])
    cid = hashlib.sha1(f"{meta['repository_id']}|{path}|{s}|{e}|{code}".encode()).hexdigest()[:16]
    return dict(chunk_id=cid, repository_id=meta["repository_id"], repository=meta["name"], file_path=path, language=lang,
                symbol_name=name, symbol_type=typ, parent=parent, start_line=s, end_line=e, code=code,
                docstring=doc, imports=imports, commit_sha=meta["commit_sha"])

def _split(meta, path, lang, name, typ, s, e, lines, parent, doc, imports):
    if e - s + 1 <= C.MAX_CHUNK_LINES:
        return [_mk(meta, path, lang, name, typ, s, e, lines, parent, doc, imports)]
    out = []
    for a in range(s, e + 1, C.MAX_CHUNK_LINES):
        b = min(a + C.MAX_CHUNK_LINES - 1, e)
        out.append(_mk(meta, path, lang, name, typ, a, b, lines, parent, doc if a == s else "", imports))
    return out

def chunk_python(meta, path, src):
    lines = src.splitlines()
    try:
        syms, imps = parse_python(src)
    except SyntaxError:   # graceful fallback: fixed windows
        return [_mk(meta, path, "python", f"window:{a}", "text", a, min(a+59, len(lines)), lines) for a in range(1, len(lines)+1, 60)]
    imp_txt = "; ".join(imps)[:600]
    out = []
    if imps:
        out.append(_mk(meta, path, "python", "imports", "imports", 1, min(len(lines), 40), lines, imports=imp_txt))
    for s in syms:
        end = s["end"]
        if s["type"] == "class":  # class chunk = header/docstring region; methods become their own chunks
            kids = [k for k in syms if k["parent"] == s["name"] and s["start"] <= k["start"] <= s["end"]]
            if kids: end = max(s["start"], min(end, kids[0]["start"] - 1))
        out += _split(meta, path, "python", s["name"], s["type"], s["start"], end, lines, s["parent"], s["doc"], imp_txt)
    if not syms and lines:
        out += _split(meta, path, "python", path.split("/")[-1], "module", 1, len(lines), lines, "module", "", imp_txt)
    return out

def chunk_markdown(meta, path, src):
    lines = src.splitlines(); heads = [i+1 for i, l in enumerate(lines) if re.match(r"^#{1,4} ", l)]
    if not heads: heads = [1]
    if heads[0] != 1: heads.insert(0, 1)
    out = []
    for i, s in enumerate(heads):
        e = (heads[i+1] - 1) if i+1 < len(heads) else len(lines)
        title = lines[s-1].lstrip("# ").strip() or path
        if e >= s: out += _split(meta, path, "markdown", title[:80], "doc_section", s, e, lines, "module", "", "")
    return out

def chunk_repo(meta):
    base = C.REPO_DIR / meta["repository_id"]; chunks = []
    for rel in meta["files"]:
        try: src = (base / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError): continue
        chunks += chunk_python(meta, rel, src) if rel.endswith(".py") else chunk_markdown(meta, rel, src)
    chunks = [c for c in chunks if c["code"].strip()]
    (C.META_DIR / f"{meta['repository_id']}_chunks.jsonl").write_text("\n".join(json.dumps(c) for c in chunks), encoding="utf-8")
    return chunks
