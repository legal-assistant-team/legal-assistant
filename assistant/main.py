from assistant.config import load_config
from assistant.exceptions import PolicyError
from assistant.security.audit import init_db, denied_actions
from assistant.tools import files  # noqa: F401  (регистрирует инструменты)
from assistant.tools.registry import TOOLS, call_tool


def confirm(tool: str, args: dict) -> bool:
    """Любой ответ, кроме явного «да», считается отказом."""
    try:
        answer = input(f"Разрешить {tool} {args}? (да/нет): ")
    except (EOFError, KeyboardInterrupt):
        return False
    return answer.strip().lower() == "да"

def parse_line(line: str):
    """'file_size path=a.txt' -> ('file_size', {'path': 'a.txt'})"""
    parts = line.split()
    name = parts[0]
    args = {}
    for part in parts[1:]:
        if "=" not in part:
            raise ValueError(
                f"Аргумент должен быть вида ключ=значение: {part}")
        key, value = part.split("=", 1)
        args[key] = value
    return name, args


def main():
    cfg = load_config()
    init_db(cfg["audit_db"])
    print("Ручной режим. Пример: file_size path=a.txt")
    print("Команды: tools (список инструментов), "
          "denied (запрещённые действия), exit (выход)")
    while True:
        try:
            line = input("> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if line == "exit":
            break
        if not line:
            continue
        if line == "tools":
            print(", ".join(sorted(TOOLS)) or "Инструментов нет")
            continue
        if line == "denied":
            for row in denied_actions(cfg["audit_db"]):
                print(row)
            continue
        try:
            name, args = parse_line(line)
            print(call_tool(name, args, confirm, cfg["allowed_root"],
                            db_path=cfg["audit_db"]))
        except PolicyError as e:
            print(f"[Остановлено] {e}")
        except Exception as e:
            print(f"[Ошибка] {e}")


if __name__ == "__main__":
    main()