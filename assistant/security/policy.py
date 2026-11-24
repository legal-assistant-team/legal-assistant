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