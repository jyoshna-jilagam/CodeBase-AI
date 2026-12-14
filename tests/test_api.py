from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app)
def test_health(): assert c.get("/api/v1/health").json()["status"] == "ok"
def test_bad_url(): assert c.post("/api/v1/repositories/index", json={"url": "https://evil.com/a/b"}).status_code == 422
def test_missing(): assert c.get("/api/v1/repositories/nope").status_code == 404
def test_search_missing(): assert c.post("/api/v1/search", json={"repository_id": "nope", "query": "hello"}).status_code == 404
def test_chat_mocked():
    fake = [dict(file_path="a.py", start_line=1, end_line=9, code="x", symbol_name="s", symbol_type="function", language="python")]
    with patch("backend.main._meta", return_value={}), patch("backend.main.hybrid", return_value=fake), \
         patch("backend.main.rerank", return_value=fake), patch("backend.main.STATUS", {"x": "ready"}), \
         patch("src.generation.answer_generator.generate", return_value="Fact [a.py:1-9] and [z.py:1-2]"), \
         patch.dict("os.environ", {"OPENROUTER_API_KEY": "fake"}):
        r = c.post("/api/v1/chat", json={"repository_id": "x", "question": "what is s?"}).json()
    assert r["citations_valid"] == ["a.py:1-9"] and r["citations_invalid"] == ["z.py:1-2"]
