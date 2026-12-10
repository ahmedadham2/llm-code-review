import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from diffreview import diff, llm, rules, report
from diffreview.cli import main

DIFF = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,8 @@
 import sqlite3
+
+def add(item, bucket=[]):
+    bucket.append(item)
+    return bucket
 
 def find(db, name):
+    return db.execute(f"SELECT * FROM u WHERE n = '{name}'")
"""


def test_parse_line_numbers():
    f = diff.parse(DIFF)[0]
    assert f.path == "app.py"
    assert f.added[3].startswith("def add")
    assert 8 in f.added


def test_rules_find_bugs():
    found = {(x["rule"], x["line"]) for x in rules.check(diff.parse(DIFF))}
    assert ("mutable-default", 3) in found
    assert ("sql-string-build", 8) in found


def test_rules_ignore_comments_and_clean_code():
    d = "+++ b/a.py\n@@ -0,0 +1,2 @@\n+# except:\n+x = 1\n"
    assert rules.check(diff.parse(d)) == []


def test_llm_drops_invented_locations():
    files = diff.parse(DIFF)
    items = [{"file": "app.py", "line": 3, "severity": "high", "message": "m", "suggestion": "s"},
             {"file": "app.py", "line": 99, "severity": "high", "message": "fake", "suggestion": "s"},
             {"file": "other.py", "line": 3, "severity": "high", "message": "fake", "suggestion": "s"}]
    out = llm.validate(items, files)
    assert [o["line"] for o in out] == [3]


def test_parse_findings_tolerates_chatter():
    txt = 'Sure! ```json\n{"findings":[{"file":"a","line":1}]}\n``` done'
    assert len(llm.parse_findings(txt)) == 1
    assert llm.parse_findings("no json here") == []


class FakeOllama(BaseHTTPRequestHandler):
    def do_POST(self):
        assert self.path == "/api/chat"
        self.rfile.read(int(self.headers["Content-Length"]))
        body = json.dumps({"message": {"content": json.dumps({"findings": [
            {"file": "app.py", "line": 8, "severity": "high", "message": "llm says injection",
             "suggestion": "parameterise"}]})}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def test_end_to_end_with_fake_ollama(tmp_path, monkeypatch, capsys):
    srv = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("OLLAMA_HOST", f"http://127.0.0.1:{srv.server_port}")
    d = tmp_path / "d.diff"
    d.write_text(DIFF)
    code = main(["--diff-file", str(d), "--format", "json"])
    srv.shutdown()
    out = json.loads(capsys.readouterr().out)
    assert code == 1
    assert any("LLM pass" in n for n in out["notes"])
    assert len(out["findings"]) == 2  # llm duplicate of the SQL rule is merged


def test_falls_back_when_ollama_down(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")
    d = tmp_path / "d.diff"
    d.write_text(DIFF)
    code = main(["--diff-file", str(d)])
    out = capsys.readouterr().out
    assert "LLM pass skipped" in out and code == 1


def test_fail_on_never(tmp_path, capsys):
    d = tmp_path / "d.diff"
    d.write_text(DIFF)
    assert main(["--diff-file", str(d), "--provider", "rules", "--fail-on", "never"]) == 0
