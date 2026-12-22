import io
import json

from assistant.core import llm_router


def test_chat_parses_tool_call(monkeypatch):
    answer = {"message": {"content": "", "tool_calls": [
        {"function": {"name": "file_size", "arguments": {"path": "a.txt"}}}]}}
    monkeypatch.setattr(llm_router.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(json.dumps(answer).encode()))

    result = llm_router.chat([{"role": "user", "content": "размер a.txt"}], model="test")

    assert result == {"content": "", "tool_calls": [
        {"name": "file_size", "arguments": {"path": "a.txt"}}]}
