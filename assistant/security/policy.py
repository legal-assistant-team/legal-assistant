from pathlib import Path
from assistant.exceptions import PathNotAllowed

def resolve_allowed(user_path:str, allowed_root: str) -> Path:
    """Вщзвращает настоящий путь, если он внутри allowed_root,
    иначе выбрасывает PathNotAlliwed."""
    root = Path(allowed_root).resolve()
    target = (root / user_path).resolve()
    if not target.is_relative_to(root):
        raise PathNotAllowed(f'Путь вне разрешённой папки: {user_path}')
    return target