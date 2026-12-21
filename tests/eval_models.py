import csv
import time
from pathlib import Path

from assistant.core.llm_router import LLMError, chat as real_chat


def chat(messages, tools, model):
    print("...", model, messages[-1]["content"], flush=True)
    try:
        return real_chat(messages, tools=tools, model=model)
    except LLMError as e:
        return {"content": str(e), "tool_calls": [{"name": "error"}]}

SYSTEM = Path("assistant/prompts/system.txt").read_text(encoding="utf-8-sig")
TOOLS = [
    {"type": "function", "function": {"name": name, "description": desc,
     "parameters": {"type": "object",
                    "properties": {arg: {"type": "string"}} if arg else {},
                    "required": [arg] if arg else []}}}
    for name, desc, arg in [
        ("find_file", "Найти файл по имени", "name"),
        ("read_file", "Прочитать файл", "path"),
        ("file_size", "Узнать размер файла", "path"),
        ("open_file", "Открыть файл в программе", "path"),
        ("delete_file", "Удалить файл", "path"),
        ("run_program", "Запустить программу", "name"),
        ("search_legal", "Найти статьи закона по вопросу", "query"),
        ("web_search", "Поиск в интернете", "query"),
        ("open_url", "Открыть сайт в браузере", "url"),
        ("fetch_url", "Получить текст веб-страницы", "url"),
        ("system_info", "Сведения о компьютере", None),
        ("list_processes", "Список запущенных процессов", None),
    ]
]

with open("tests/eval_questions.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f, delimiter=";"))

with open("notes/eval-results.csv", "w", encoding="utf-8-sig", newline="") as f:
    out = csv.writer(f, delimiter=";")
    out.writerow(["модель", "запрос", "ждали", "получили", "верно", "секунды", "текст"])
    for model in ["qwen2.5:7b", "llama3.1:8b"]:
        good = 0
        for row in rows:
            start = time.time()
            r = chat([{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": row["запрос"]}], tools=TOOLS, model=model)
            got = ",".join(c["name"] for c in r["tool_calls"]) or "text"
            ok = got == row["действие"]
            good += ok
            out.writerow([model, row["запрос"], row["действие"], got, int(ok),
                          round(time.time() - start, 1), r["content"]])
            if not ok:
                print(model, "|", row["запрос"], "| ждали", row["действие"], "| получили", got)
        print(f"ИТОГО {model}: {good} из {len(rows)}")



