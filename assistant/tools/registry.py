from assistant.exceptions import ActionDenied, PolicyError
from assistant.security.audit import log_action
from assistant.security.policy import decide

TOOLS: dict = {}


def register(name, func, description, parameters):
    TOOLS[name] = {
        "func": func,
        "description": description,
        "parameters": parameters,   # описание аргументов для модели
    }


def call_tool(name: str, args: dict, confirm, root: str,
              db_path: str | None = None):
    def log(decision, result):
        if db_path:
            log_action(db_path, name, args, decision, result)

    if name not in TOOLS:
        log("denied", "неизвестный инструмент")
        raise ActionDenied(f"Неизвестный инструмент: {name}")
    if not isinstance(args, dict):
        log("denied", "аргументы не словарь")
        raise ActionDenied("Аргументы должны быть словарём")
    decision = decide(name)
    if decision == "deny":
        log("denied", "запретил привратник")
        raise ActionDenied(f"Запрещено: {name}")
    if decision == "ask" and not confirm(name, args):
        log("declined", "человек отказал")
        raise ActionDenied(f"Человек отказал: {name}")
    try:
        result = TOOLS[name]["func"](root=root, **args)
    except PolicyError as e:
        log("denied", e)          # например, путь вне папки
        raise
    except Exception as e:
        log("error", e)           # поломка инструмента, не запрет
        raise
    log("allowed", result)
    return result