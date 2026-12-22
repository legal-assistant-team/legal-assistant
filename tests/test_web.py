import http.client
import json
import threading
import time

import pytest

from web import server


@pytest.fixture()
def live(tmp_path, monkeypatch):
    root = tmp_path / "box"
    root.mkdir()
    (root / "contract1.txt").write_text("договор", encoding="utf-8")
    app = server.App({"root": str(root), "model": "test",
                      "audit_db": str(tmp_path / "audit.db")})
    monkeypatch.setattr(app, "ollama_up", lambda: False)
    httpd = server.make_server(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]

    def call(method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        data = json.dumps(body) if body is not None else None
        conn.request(method, path, data, {"Content-Type": "application/json",
                                          **(headers or {})})
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    yield app, call
    httpd.shutdown()


def wait_job(call, job, want=("done",)):
    for _ in range(100):
        _, j = call("GET", f"/api/job/{job}")
        if j["state"] in want:
            return j
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_index_and_status(live):
    _, call = live
    code, html = call("GET", "/")
    assert code == 200 and b"<title>" in html
    code, status = call("GET", "/api/status")
    assert code == 200 and status["articles"] > 500 and status["ollama"] is False


def test_law_question_without_ollama_shows_article_text(live):
    _, call = live
    _, r = call("POST", "/api/ask", {"question": "Когда можно расторгнуть договор?"})
    result = wait_job(call, r["job"])["result"]
    assert result["kind"] == "law"
    assert result["how"] == "extract"
    assert result["source"]["article"] == "450"
    assert result["source"]["edition_date"]


def test_keyword_fallback_is_marked_unreliable(live):
    _, call = live
    _, r = call("POST", "/api/ask", {"question": "Как приготовить борщ?"})
    result = wait_job(call, r["job"])["result"]
    if result["kind"] == "law":
        assert result["search"] == "keywords"   # UI показывает предупреждение


def test_no_match_says_no_answer(live, monkeypatch):
    app, call = live
    monkeypatch.setattr(app, "find", lambda q, k=5: ([], "semantic"))
    _, r = call("POST", "/api/ask", {"question": "Как приготовить борщ?"})
    result = wait_job(call, r["job"])["result"]
    assert result["kind"] == "none"
    assert "нет ответа" in result["answer"]


def test_history_records_questions(live):
    _, call = live
    _, r = call("POST", "/api/ask", {"question": "Что такое неустойка?"})
    wait_job(call, r["job"])
    _, rows = call("GET", "/api/history")
    assert rows and rows[0]["tool"] == "ask"


def test_declined_confirmation_blocks_action(live, monkeypatch):
    app, call = live
    monkeypatch.setattr(app, "ollama_up", lambda: True)
    monkeypatch.setattr(app, "find", lambda q, k=5: ([], "keywords"))
    monkeypatch.setattr(server, "chat", lambda *a, **k: {
        "content": "", "tool_calls": [
            {"name": "open_file", "arguments": {"path": "contract1.txt"}}]})
    _, r = call("POST", "/api/ask", {"question": "открой contract1.txt"})
    job = wait_job(call, r["job"], ("confirm",))
    assert job["confirm"]["tool"] == "open_file"
    call("POST", "/api/confirm", {"job": r["job"], "allow": False})
    result = wait_job(call, r["job"])["result"]
    assert result["actions"][0]["status"] == "declined"
    _, rows = call("GET", "/api/history")
    assert any(row["decision"] == "declined" for row in rows)


def test_confirmed_action_runs(live, monkeypatch):
    app, call = live
    monkeypatch.setattr(app, "ollama_up", lambda: True)
    monkeypatch.setattr(app, "find", lambda q, k=5: ([], "keywords"))
    monkeypatch.setattr(server, "chat", lambda *a, **k: {
        "content": "", "tool_calls": [
            {"name": "open_file", "arguments": {"path": "contract1.txt"}}]})
    _, r = call("POST", "/api/ask", {"question": "открой contract1.txt"})
    wait_job(call, r["job"], ("confirm",))
    call("POST", "/api/confirm", {"job": r["job"], "allow": True})
    result = wait_job(call, r["job"])["result"]
    assert result["actions"][0]["status"] == "done"


def test_path_outside_folder_is_stopped(live, monkeypatch):
    app, call = live
    monkeypatch.setattr(app, "ollama_up", lambda: True)
    monkeypatch.setattr(app, "find", lambda q, k=5: ([], "keywords"))
    monkeypatch.setattr(server, "chat", lambda *a, **k: {
        "content": "", "tool_calls": [
            {"name": "read_file", "arguments": {"path": "../../etc/hosts"}}]})
    _, r = call("POST", "/api/ask", {"question": "прочитай hosts"})
    result = wait_job(call, r["job"])["result"]
    assert result["actions"][0]["status"] == "denied"


def test_foreign_origin_and_host_are_rejected(live):
    _, call = live
    code, _ = call("POST", "/api/ask", {"question": "x"},
                   {"Origin": "https://evil.example"})
    assert code == 403
    code, _ = call("GET", "/api/status", None, {"Host": "evil.example"})
    assert code == 403


def test_unknown_paths_and_files_are_not_served(live):
    _, call = live
    assert call("GET", "/server.py")[0] == 404
    assert call("GET", "/../assistant/config.py")[0] == 404
    assert call("GET", "/api/article?n=nope")[0] == 404
