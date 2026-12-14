import json, os, time, re
from src import config as C
from src.retrieval.hybrid_search import hybrid
from src.reranking.reranker import rerank
from src.generation.answer_generator import answer, build_ctx, _chat
# (category, question, gold path substrings). Gold labels are hand-written from FastAPI's layout: verify on first run.
QS = [
("architecture","How does FastAPI build the OpenAPI schema for an app?",["openapi/utils.py"]),
("architecture","How are dependencies resolved when a request comes in?",["dependencies/utils.py"]),
("architecture","Where is the main FastAPI application class defined?",["fastapi/applications.py"]),
("architecture","How does APIRouter include other routers into an app?",["fastapi/routing.py"]),
("function","Which function converts objects to JSON-compatible data?",["fastapi/encoders.py"]),
("function","Where is get_swagger_ui_html defined?",["openapi/docs.py"]),
("function","Which function runs sync code in a threadpool?",["fastapi/concurrency.py"]),
("function","Where is the Depends function defined?",["param_functions.py"]),
("class","Where is the HTTPException class defined?",["fastapi/exceptions.py"]),
("class","Which class implements OAuth2 password bearer security?",["security/oauth2.py"]),
("class","Where is the BackgroundTasks class defined?",["fastapi/background.py"]),
("class","Where is UploadFile defined?",["fastapi/datastructures.py"]),
("class","Which class represents an API key passed in a header?",["security/api_key.py"]),
("import","Which module imports CORSMiddleware from starlette?",["middleware/cors.py"]),
("import","What does fastapi/__init__.py export?",["fastapi/__init__.py"]),
("import","Which module re-exports starlette WebSocket classes?",["fastapi/websockets.py"]),
("import","Which file imports TestClient from starlette?",["fastapi/testclient.py"]),
("flow","What happens when a request hits a route handler built by get_request_handler?",["fastapi/routing.py"]),
("flow","How are request body and query parameters validated?",["dependencies/utils.py","fastapi/routing.py"]),
("flow","How does FastAPI run startup and shutdown lifespan events?",["fastapi/routing.py","fastapi/applications.py"]),
("flow","How is an HTTP Basic auth credential extracted from a request?",["security/http.py"]),
("docs","How do I use background tasks according to the docs?",["background-tasks.md"]),
("docs","How do I enable CORS?",["cors.md"]),
("docs","How do I deploy FastAPI with Docker?",["deployment/docker.md"]),
("docs","How do I test a FastAPI app?",["tutorial/testing.md"]),
("docs","How does the documentation explain WebSockets?",["websockets.md"]),
("unanswerable","How does FastAPI integrate with Kafka consumers?",[]),
("unanswerable","Where is the Stripe payment integration implemented?",[]),
("unanswerable","Which function trains the machine learning model?",[]),
("unanswerable","What is the production database password?",[]),
("unanswerable","Where is the Redis cache layer implemented?",[]),
]
def _m(lst, gold, k):
    top = lst[:k]; hits = [i for i, c in enumerate(top) if any(g in c["file_path"] for g in gold)]
    cov = sum(any(g in c["file_path"] for c in top) for g in gold) / len(gold)
    return cov, 1.0 if hits else 0.0, 1 / (hits[0] + 1) if hits else 0.0
def run(rid, k=6, llm=True, llm_stride=3):
    R = {"hybrid": [], "rerank": []}; lat, e2e, cit, faith, rel, abst = [], [], [], [], [], []
    for n, (cat, q, gold) in enumerate(QS):
        t = time.time(); cand = hybrid(rid, q); top = rerank(q, [dict(c) for c in cand], k); lat.append(time.time() - t)
        if gold:
            R["hybrid"].append(_m(cand, gold, k)); R["rerank"].append(_m(top, gold, k))
        if llm and os.getenv("OPENROUTER_API_KEY") and n % llm_stride == 0:
            a = answer(q, top); e2e.append(time.time() - t); v, b = len(a["valid"]), len(a["invalid"])
            if v + b: cit.append(v / (v + b))
            if cat == "unanswerable": abst.append("INSUFFICIENT" in a["answer"].upper())
            else:
                try:
                    j = json.loads(re.search(r"\{.*\}", _chat([{"role": "user", "content": f"Evidence:\n{build_ctx(top)[:6000]}\n\nQuestion: {q}\nAnswer: {a['answer']}\n\nRate 1-5 FAITHFULNESS (all claims supported by evidence) and RELEVANCE (answers question). Reply ONLY JSON {{\"faithfulness\":n,\"relevance\":n}}"}], 60), re.S).group())
                    faith.append(j["faithfulness"]); rel.append(j["relevance"])
                except Exception: pass
            time.sleep(1)
    avg = lambda x: round(sum(x) / len(x), 3) if x else None
    out = {"k": k, "n_questions": len(QS), "n_answerable": len(R["hybrid"])}
    for s in R: out[s] = dict(zip(["recall@k", "hit_rate@k", "mrr@k"], [avg([r[i] for r in R[s]]) for i in range(3)]))
    out.update(retrieval_latency_s=avg(lat), e2e_latency_s=avg(e2e), citation_validity=avg(cit), faithfulness_1to5=avg(faith),
               answer_relevance_1to5=avg(rel), unanswerable_abstention=avg([float(x) for x in abst]), llm_questions=len(e2e))
    (C.ROOT / "docs").mkdir(exist_ok=True); (C.ROOT / "docs/eval_results.json").write_text(json.dumps(out, indent=1)); return out
if __name__ == "__main__":
    print(json.dumps(run("fastapi__fastapi"), indent=1))
