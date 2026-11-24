from pathlib import Path

from assistant.exceptions import PathNotAllowed

RESERVED = {"CON", "PRN", "AUX", "NUL",
            *(f"COM{i}" for i in range(1, 10)),
            *(f"LPT{i}" for i in range(1, 10))}


def resolve_allowed(user_path: str, allowed_root: str) -> Path:
    """Возвращает настоящий путь, если он внутри allowed_root,
    иначе выбрасывает PathNotAllowed."""
    try:
        root = Path(allowed_root).resolve()
        target = (root / user_path).resolve()
    except (OSError, ValueError) as e:
        raise PathNotAllowed(f"Некорректный путь: {user_path}") from e

    if not target.is_relative_to(root):
        raise PathNotAllowed(f"Путь вне разрешённой папки: {user_path}")

    for part in target.relative_to(root).parts:
        base = part.split(".")[0].upper()
        if ":" in part or part.endswith((".", " ")) or base in RESERVED:
            raise PathNotAllowed(f"Недопустимое имя в пути: {user_path}")
    return target

RISK = {
    "find_file": "low",
    "read_file": "low",
    "file_size": "low",
    "search_legal": "low",
    "web_search": "low",
    "system_info": "low",
    "list_processes": "low",
    "fetch_url": "medium",
    "open_url": "medium",
    "open_file": "medium",
    "run_program": "medium",
    "delete_file": "high",
}


def decide(tool_name: str) -> str:
    """Возвращает 'allow', 'ask' или 'deny'."""
    if not isinstance(tool_name, str):
        return "deny"
    risk = RISK.get(tool_name)
    if risk is None:
        return "deny"       # неизвестный инструмент: запрещено
    if risk == "low":
        return "allow"      # чтение: можно сразу
    return "ask"            # средний и высокий риск: спросить человека
