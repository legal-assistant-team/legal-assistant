"""Связь с локальной моделью через Ollama (стык 1: ядро и модель)."""
import json
import urllib.error
import urllib.request

from assistant.config import load_config

OLLAMA_URL = "http://localhost:11434/api/chat"


class LLMError(Exception):
    """Модель недоступна или прислала непонятный ответ."""


def chat(messages: list[dict], tools: list[dict] | None = None,
         model: str | None = None) -> dict:
    """Возвращает {"content": str, "tool_calls": [{"name": str, "arguments": dict}]}."""
    payload = {
        "model": model or load_config()["model"],
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0},
    }
    if tools:
        payload["tools"] = tools

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            message = json.load(response)["message"]
    except urllib.error.HTTPError as e:
        raise LLMError(f"Ollama вернула ошибку {e.code}: проверь имя модели") from e
    except (OSError, ValueError, KeyError) as e:
        raise LLMError(f"Нет ответа от Ollama (она запущена?): {e}") from e

    calls = []
    for call in message.get("tool_calls") or []:
        function = call.get("function", {})
        calls.append({"name": function.get("name", ""),
                      "arguments": function.get("arguments") or {}})
    return {"content": message.get("content") or "", "tool_calls": calls}
