"""Локальный веб-интерфейс юридического помощника.

Запуск из корня проекта:  python -m web.server
Сервер слушает только 127.0.0.1, данные никуда не уходят.
Поиск, ответы, привратник и журнал берутся из пакета assistant.
"""
import json
import re
import sqlite3
import sys
import threading
import time
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from assistant.core.llm_router import LLMError, chat  # noqa: E402
from assistant.exceptions import ActionDenied, PolicyError  # noqa: E402
from assistant.legal import search as keyword_search  # noqa: E402
from assistant.security.audit import init_db, log_action  # noqa: E402
from assistant.security.policy import resolve_allowed  # noqa: E402
from assistant.tools import files  # noqa: E402,F401  (регистрирует инструменты)
from assistant.tools import registry  # noqa: E402

OLLAMA = "http://localhost:11434"
INDEX_HTML = Path(__file__).with_name("index.html")
DEFAULT_ANSWER_PROMPT = (
    "Ты помощник юриста. Всегда отвечай по-русски. "
    "Тебе даны найденные статьи закона и вопрос. Инструменты не вызывай. "
    "Отвечай только по тексту этих статей, своими словами, коротко. "
    "Если в статьях нет ответа, напиши: в базе нет ответа на этот вопрос. "
    "Номер статьи называй в тексте ответа. Не придумывай статьи.")
NO_ANSWER = "В базе нет ответа на этот вопрос."
TOOL_TITLES = {
    "ask": "Вопрос", "find_file": "Поиск файла", "read_file": "Чтение файла",
    "file_size": "Размер файла", "open_file": "Открытие файла",
    "search_legal": "Поиск по закону",
}


def load_settings() -> dict:
    cfg = {}
    path = ROOT / "config.yaml"
    if path.exists():
        import yaml
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    root = cfg.get("allowed_root")
    if not root or not Path(root).is_dir():
        root = str(ROOT / "sandbox-samples")
    db = Path(cfg.get("audit_db") or "audit.db")
    if not db.is_absolute():
        db = ROOT / db
    return {"root": root, "model": cfg.get("model", "llama3.1:8b"),
            "audit_db": str(db)}


def article_sort_key(article: str):
    return [int(x) for x in re.findall(r"\d+", article)]


def short(text: str, limit: int = 240) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


class Job:
    def __init__(self):
        self.id = uuid.uuid4().hex[:12]
        self.state = "running"      # running | confirm | done
        self.confirm = None
        self.result = None
        self.allowed = False
        self.event = threading.Event()
        self.created = time.time()


class App:
    def __init__(self, settings: dict):
        self.settings = settings
        init_db(settings["audit_db"])
        self.jobs: dict[str, Job] = {}
        self._sem = None
        self._sem_failed_at = 0.0
        self._sem_lock = threading.Lock()
        self.index_state = "idle"   # idle | building | ready | unavailable
        self._ollama = (0.0, False)
        self._register_tools()
        prompt = ROOT / "assistant" / "prompts"
        self.system_prompt = self._read(prompt / "system.txt", "")
        self.answer_prompt = self._read(prompt / "answer.txt",
                                        DEFAULT_ANSWER_PROMPT)

    # ---------- служебное ----------
    @staticmethod
    def _read(path: Path, default: str) -> str:
        try:
            return path.read_text(encoding="utf-8-sig")
        except OSError:
            return default

    def ollama_up(self) -> bool:
        checked, state = self._ollama
        if time.time() - checked < 5:
            return state
        try:
            urllib.request.urlopen(OLLAMA + "/api/tags", timeout=1.5).close()
            state = True
        except Exception:
            state = False
        self._ollama = (time.time(), state)
        return state

    def _register_tools(self):
        def search_legal(root, query):
            found, _ = self.find(str(query), 3)
            return "\n".join(f"ст. {r['article']} {r['title']}"
                             for r in found) or "Ничего не найдено"

        def open_file(root, path):
            target = resolve_allowed(path, root)
            size = target.stat().st_size
            return (f"[демо-режим] файл «{path}» найден, {size} байт. "
                    "В демо файл не открывается.")

        registry.register(
            "search_legal", search_legal,
            "Ищет статьи закона по смыслу вопроса.",
            {"type": "object", "properties": {"query": {"type": "string"}},
             "required": ["query"]})
        registry.register(
            "open_file", open_file,
            "Открывает файл из рабочей папки в программе.",
            {"type": "object", "properties": {"path": {"type": "string"}},
             "required": ["path"]})

    # ---------- поиск ----------
    def semantic(self):
        with self._sem_lock:
            if self._sem is not None:
                return self._sem
            if time.time() - self._sem_failed_at < 30 or not self.ollama_up():
                return None
            self.index_state = "building"
            try:
                from assistant.legal import semantic
                self._sem = semantic
                self.index_state = "ready"
            except Exception:
                self._sem_failed_at = time.time()
                self.index_state = "unavailable"
            return self._sem

    def warm_up(self):
        threading.Thread(target=self.semantic, daemon=True).start()

    def find(self, query: str, top_k: int = 5):
        sem = self.semantic()
        if sem is not None:
            try:
                return sem.search_articles(query, top_k), "semantic"
            except Exception:
                self._sem_failed_at = time.time()
        return keyword_search.search_articles(query, top_k), "keywords"

    # ---------- ответы ----------
    def compose(self, question: str, found: list):
        """Возвращает (текст ответа, режим: llm | extract)."""
        if self.ollama_up():
            context = "\n\n".join(
                f"{r['act']}, ст. {r['article']} {r['title']} "
                f"(редакция от {r['edition_date']}):\n{r['text'][:1500]}"
                for r in found[:3])
            try:
                reply = chat(
                    [{"role": "system", "content": self.answer_prompt},
                     {"role": "user", "content":
                      f"Найденные статьи:\n{context}\n\nВопрос: {question}"}],
                    model=self.settings["model"])["content"].strip()
                if reply:
                    return reply, "llm"
            except LLMError:
                pass
        return short(found[0]["text"], 700), "extract"

    def tool_schemas(self):
        return [{"type": "function", "function": {
            "name": name, "description": t["description"],
            "parameters": t["parameters"]}}
            for name, t in registry.TOOLS.items()]

    def run_actions(self, job: Job, calls: list):
        def confirm(name, args):
            job.confirm = {"tool": name, "args": args}
            job.event.clear()
            job.state = "confirm"
            allowed = job.event.wait(120) and job.allowed
            job.state, job.confirm = "running", None
            return allowed

        actions = []
        for call in calls:
            name, args = call.get("name", ""), call.get("arguments") or {}
            item = {"tool": name, "title": TOOL_TITLES.get(name, name),
                    "args": args}
            try:
                item["output"] = str(registry.call_tool(
                    name, args, confirm, self.settings["root"],
                    db_path=self.settings["audit_db"]))
                item["status"] = "done"
            except ActionDenied as e:
                item["status"] = ("declined" if "отказал" in str(e)
                                  else "denied")
                item["output"] = str(e)
            except PolicyError as e:
                item["status"], item["output"] = "denied", str(e)
            except Exception as e:
                item["status"], item["output"] = "error", str(e)
            actions.append(item)
        return actions

    def answer(self, job: Job, question: str):
        found, mode = self.find(question, 5)
        if found:
            text, how = self.compose(question, found)
            named = re.findall(r"(?:ст\.|стать[а-я]*)\s*(\d+(?:\.\d+)*)", text.lower())
            top = next((r for r in found[:3] if r["article"] in named), found[0])
            result = {
                "kind": "law", "answer": text, "how": how, "search": mode,
                "source": {k: top[k] for k in
                           ("act", "article", "title", "edition_date")},
                "others": [{"article": r["article"], "title": r["title"]}
                           for r in [x for x in found if x is not top][:3]],
            }
            self._log("ask", {"question": question}, "allowed",
                      f"ст. {top['article']}")
            return result
        if not self.ollama_up():
            self._log("ask", {"question": question}, "allowed", "нет ответа")
            return {"kind": "none", "answer": NO_ANSWER, "offline": True}
        try:
            reply = chat(
                [{"role": "system", "content": self.system_prompt},
                 {"role": "user", "content": question}],
                tools=self.tool_schemas(), model=self.settings["model"])
        except LLMError:
            return {"kind": "none", "answer": NO_ANSWER, "offline": True}
        calls = [c for c in reply["tool_calls"] if c["name"] != "search_legal"]
        if calls:
            self._log("ask", {"question": question}, "allowed", "действие")
            return {"kind": "actions",
                    "actions": self.run_actions(job, calls)}
        if reply["tool_calls"] or not reply["content"].strip():
            self._log("ask", {"question": question}, "allowed", "нет ответа")
            return {"kind": "none", "answer": NO_ANSWER}
        self._log("ask", {"question": question}, "allowed", "ответ без источника")
        return {"kind": "plain", "answer": reply["content"].strip()}

    def start_job(self, question: str) -> Job:
        now = time.time()
        for key in [k for k, j in self.jobs.items() if now - j.created > 3600]:
            self.jobs.pop(key, None)
        job = Job()
        self.jobs[job.id] = job

        def work():
            try:
                job.result = self.answer(job, question)
            except Exception as e:
                job.result = {"kind": "error", "answer": f"Ошибка: {e}"}
            job.state = "done"

        threading.Thread(target=work, daemon=True).start()
        return job

    def _log(self, tool, args, decision, result):
        try:
            log_action(self.settings["audit_db"], tool, args, decision, result)
        except sqlite3.Error:
            pass

    # ---------- данные для страниц ----------
    def status(self):
        arts = keyword_search.ARTICLES
        dates = sorted({a["edition_date"] for a in arts})
        return {"ollama": self.ollama_up(), "index": self.index_state,
                "model": self.settings["model"], "articles": len(arts),
                "edition": dates[-1] if dates else "",
                "folder": Path(self.settings["root"]).name}

    def articles(self, q: str, offset: int, limit: int):
        q = q.strip().lower()
        rows = [a for a in keyword_search.ARTICLES
                if not q or q in a["title"].lower() or q == a["article"]
                or a["article"].startswith(q)]
        rows.sort(key=lambda a: article_sort_key(a["article"]))
        return {"total": len(rows), "items": [
            {"article": a["article"], "title": a["title"],
             "edition_date": a["edition_date"], "empty": not a["text"].strip()}
            for a in rows[offset:offset + limit]]}

    def article(self, number: str):
        for a in keyword_search.ARTICLES:
            if a["article"] == number:
                return {k: a[k] for k in
                        ("act", "article", "title", "edition_date", "text")}
        return None

    def search(self, q: str):
        found, mode = self.find(q, 8)
        items = []
        for r in found:
            level = ""
            if mode == "semantic":
                level = ("high" if r["score"] >= 0.72
                         else "mid" if r["score"] >= 0.65 else "low")
            items.append({"article": r["article"], "title": r["title"],
                          "edition_date": r["edition_date"],
                          "snippet": short(r["text"]), "level": level})
        return {"mode": mode, "items": items}

    def history(self):
        with sqlite3.connect(self.settings["audit_db"]) as conn:
            rows = conn.execute(
                "SELECT ts, tool, args, decision, result FROM actions "
                "ORDER BY id DESC LIMIT 200").fetchall()
        return [{"ts": ts, "tool": tool, "title": TOOL_TITLES.get(tool, tool),
                 "args": args, "decision": decision, "result": result}
                for ts, tool, args, decision, result in rows]


class Handler(BaseHTTPRequestHandler):
    app: App = None

    def log_message(self, *args):
        pass

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _local_only(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        origin = self.headers.get("Origin")
        if host not in ("127.0.0.1", "localhost"):
            return False
        return not origin or urlparse(origin).hostname in ("127.0.0.1",
                                                           "localhost")

    def _body(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 20000:
            return None
        try:
            data = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    def do_GET(self):
        if not self._local_only():
            return self._json(403, {"error": "forbidden"})
        url = urlparse(self.path)
        qs = {k: v[0] for k, v in parse_qs(url.query).items()}
        app = self.app
        try:
            if url.path == "/":
                return self._send(200, INDEX_HTML.read_bytes(),
                                  "text/html; charset=utf-8")
            if url.path == "/api/status":
                return self._json(200, app.status())
            if url.path == "/api/articles":
                return self._json(200, app.articles(
                    qs.get("q", ""), max(int(qs.get("offset", 0)), 0),
                    min(int(qs.get("limit", 50)), 200)))
            if url.path == "/api/article":
                art = app.article(qs.get("n", ""))
                return (self._json(200, art) if art
                        else self._json(404, {"error": "not found"}))
            if url.path == "/api/search":
                q = qs.get("q", "").strip()
                if not q:
                    return self._json(400, {"error": "empty"})
                return self._json(200, app.search(q[:500]))
            if url.path == "/api/history":
                return self._json(200, app.history())
            if url.path.startswith("/api/job/"):
                job = app.jobs.get(url.path.rsplit("/", 1)[-1])
                if not job:
                    return self._json(404, {"error": "not found"})
                return self._json(200, {"state": job.state,
                                        "confirm": job.confirm,
                                        "result": job.result})
        except ValueError:
            return self._json(400, {"error": "bad request"})
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self._local_only():
            return self._json(403, {"error": "forbidden"})
        data = self._body()
        if data is None:
            return self._json(400, {"error": "bad request"})
        path = urlparse(self.path).path
        if path == "/api/ask":
            question = str(data.get("question", "")).strip()
            if not question:
                return self._json(400, {"error": "empty"})
            return self._json(200, {"job": self.app.start_job(question[:1000]).id})
        if path == "/api/confirm":
            job = self.app.jobs.get(str(data.get("job", "")))
            if not job or job.state != "confirm":
                return self._json(404, {"error": "nothing to confirm"})
            job.allowed = data.get("allow") is True
            job.event.set()
            return self._json(200, {"ok": True})
        self._json(404, {"error": "not found"})


def make_server(app: App, port: int = 8765) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"app": app})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8765
    app = App(load_settings())
    app.warm_up()
    server = make_server(app, port)
    url = f"http://127.0.0.1:{port}/"
    print(f"Юридический помощник: {url}  (остановить: Ctrl+C)")
    print(f"Рабочая папка для файлов: {app.settings['root']}")
    if "--no-browser" not in sys.argv:
        import webbrowser
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
