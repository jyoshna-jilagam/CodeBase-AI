import os, requests, pandas as pd, streamlit as st
API = os.getenv("API_URL", "http://localhost:8000") + "/api/v1"
st.set_page_config("CodeBase AI", "🧠", layout="wide")
def call(m, p, **k):
    try:
        r = requests.request(m, API + p, timeout=300, **k)
        if r.status_code >= 400: st.error(r.json().get("detail", r.text)); return None
        return r.json()
    except Exception as e: st.error(f"API unreachable: {e}"); return None
def show(c):
    with st.expander(f"{c['file_path']}:{c['start_line']}-{c['end_line']} · {c['symbol_type']} {c['symbol_name']}"):
        st.code(c["code"], language="python" if c["language"] == "python" else "markdown")
ss = st.session_state; ss.setdefault("hist", []); ss.setdefault("evidence", [])
page = st.sidebar.radio("CodeBase AI", ["Dashboard", "Connect Repository", "Repository Overview", "Codebase Chat", "Code Search", "Evidence Explorer"])
repos = call("GET", "/repositories") or []
ids = [r["repository_id"] for r in repos if r["status"] == "ready"]
rid = st.sidebar.selectbox("Repository", ids) if ids else None

if page == "Dashboard":
    st.title("🧠 CodeBase AI — Repository Intelligence Copilot")
    a, b, c = st.columns(3); a.metric("Repositories", len(repos)); b.metric("Ready", len(ids)); c.metric("Files", sum(r["file_count"] for r in repos))
    if repos: st.dataframe(pd.DataFrame(repos)[["repository_id", "status", "file_count", "commit_sha", "ingested_at"]], use_container_width=True)
elif page == "Connect Repository":
    st.title("Connect Repository")
    url = st.text_input("Public GitHub URL", "https://github.com/fastapi/fastapi")
    if st.button("Index repository") and url:
        r = call("POST", "/repositories/index", json={"url": url}); r and st.success(r)
    st.button("Refresh status")
    for r in repos: st.write(f"**{r['repository_id']}** — {r['status']}")
elif page == "Repository Overview":
    st.title("Repository Overview")
    d = call("GET", f"/repositories/{rid}") if rid else None
    if d:
        st.caption(f"{d['url']} · commit {d['commit_sha'][:10]} · {d['ingested_at']} · license file: {d['license_file']}")
        a, b = st.columns(2)
        a.subheader("Files by language"); a.bar_chart(pd.Series(d["languages"]))
        b.subheader("Chunks by symbol type"); b.bar_chart(pd.Series(d["chunk_stats"]))
        st.metric("Files", d["file_count"]); st.metric("Chunks", sum(d["chunk_stats"].values()))
    else: st.info("Index a repository first.")
elif page == "Codebase Chat":
    st.title("Codebase Chat")
    for m in ss.hist:
        with st.chat_message(m["role"]): st.markdown(m["content"])
    q = st.chat_input("Ask about the code…")
    if q and rid:
        ss.hist.append({"role": "user", "content": q})
        with st.chat_message("user"): st.markdown(q)
        with st.chat_message("assistant"):
            with st.spinner("Retrieving and answering…"):
                r = call("POST", "/chat", json={"repository_id": rid, "question": q})
            if r:
                st.markdown(r["answer"])
                st.caption(f"mode: {r['mode']} · valid citations: {len(r['citations_valid'])} · invalid: {len(r['citations_invalid'])} · {r['latency_ms']:.0f} ms")
                ss.evidence = r["evidence"]; ss.hist.append({"role": "assistant", "content": r["answer"]})
                for c in r["evidence"]: show(c)
elif page == "Code Search":
    st.title("Code Search")
    q = st.text_input("Query (natural language or identifier)")
    a, b, c = st.columns(3); k = a.slider("Top K", 1, 20, 6); lang = b.selectbox("Language", [None, "python", "markdown"]); rr = c.checkbox("Rerank", True)
    if q and rid:
        r = call("POST", "/search", json={"repository_id": rid, "query": q, "top_k": k, "language": lang, "rerank": rr})
        if r:
            st.caption(f"{len(r['results'])} results · {r['latency_ms']:.0f} ms"); ss.evidence = r["results"]
            for c in r["results"]: st.write(f"score rerank={c.get('rerank_score')} rrf={c.get('rrf')}"); show(c)
else:
    st.title("Evidence Explorer")
    f = st.text_input("Filter by path or symbol")
    ev = [c for c in ss.evidence if f.lower() in (c["file_path"] + c["symbol_name"]).lower()]
    st.caption(f"{len(ev)} evidence chunks from your last search/chat")
    for c in ev: show(c)
