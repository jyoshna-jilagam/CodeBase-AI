from src.parsing.python_parser import parse_python
from src.chunking.code_chunker import chunk_python
SRC = 'import os\nclass A:\n    """d"""\n    def m(self):\n        pass\n\nasync def f():\n    return 1\n'
def test_parse():
    s, i = parse_python(SRC)
    assert {x["name"]: x["type"] for x in s} == {"A": "class", "m": "method", "f": "async_function"} and i == ["import os"]
def test_chunks():
    ch = chunk_python(dict(repository_id="r", name="r", commit_sha="abc"), "x.py", SRC)
    for c in ch: assert c["start_line"] <= c["end_line"] and c["commit_sha"] == "abc" and c["code"]
    assert [c for c in ch if c["symbol_name"] == "f"][0]["start_line"] == 7
