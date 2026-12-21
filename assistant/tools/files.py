from pathlib import Path

from assistant.security.policy import resolve_allowed
from assistant.tools.registry import register


def file_size(path: str, root: str) -> str:
    target = resolve_allowed(path, root)
    return f"{target.stat().st_size} байт"


def read_file(path: str, root: str, max_chars: int = 100_000) -> str:
    target = resolve_allowed(path, root)
    with open(target, encoding="utf-8", errors="replace") as f:
        return f.read(max_chars)


def find_file(name: str, root: str) -> str:
    base = Path(root).resolve()
    if not name or "/" in name or "\\" in name or ".." in name:
        return "Укажи часть имени файла без путей"
    found = [str(p.relative_to(base))
             for p in base.rglob(f"*{name}*") if p.is_file()]
    return "\n".join(found[:50]) or "Ничего не найдено"


register(
    "file_size",
    file_size,
    "Возвращает размер файла в байтах.",
    {"type": "object",
     "properties": {"path": {"type": "string",
                              "description": "Путь к файлу в папке"}},
     "required": ["path"]},
)

register(
    "read_file",
    read_file,
    "Читает текстовый файл и возвращает его содержимое.",
    {"type": "object",
     "properties": {"path": {"type": "string",
                              "description": "Путь к файлу в папке"}},
     "required": ["path"]},
)

register(
    "find_file",
    find_file,
    "Ищет файлы по части имени в разрешённой папке.",
    {"type": "object",
     "properties": {"name": {"type": "string",
                              "description": "Часть имени файла"}},
     "required": ["name"]},
)