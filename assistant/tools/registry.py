from assistant.exceptions import ActionDenied
from assistant.security.policy import decide

TOOLS: dict = {}


def register(name, func, description, parameters):
    TOOLS[name] = {
        "func": func,
        "description": description,
        "parameters": parameters,   # описание аргументов для модели
    }


def call_tool(name: str, args: dict, confirm, root: str):
    if name not in TOOLS:
        raise ActionDenied(f"Неизвестный инструмент: {name}")
    if not isinstance(args, dict):
        raise ActionDenied("Аргументы должны быть словарём")
    decision = decide(name)
    if decision == "deny":
        raise ActionDenied(f"Запрещено: {name}")
    if decision == "ask" and not confirm(name, args):
        raise ActionDenied(f"Человек отказал: {name}")
    return TOOLS[name]["func"](root=root, **args)