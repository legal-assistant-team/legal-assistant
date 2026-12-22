import csv
from pathlib import Path

from assistant.core.llm_router import chat
from assistant.legal.semantic import search_articles

SYSTEM = Path("assistant/prompts/answer.txt").read_text(encoding="utf-8-sig")

with open("tests/answer_questions.csv", encoding="utf-8-sig", newline="") as f:
    questions = [row["вопрос"] for row in csv.DictReader(f)]

f = open("notes/answers.csv", "w", encoding="utf-8-sig", newline="")
out = csv.writer(f, delimiter=";")
out.writerow(["вопрос", "найденные статьи", "ответ модели", "названа статья", "названа дата", "верно по тексту"])
for q in questions:
    found = search_articles(q)
    if found:
        context = "\n\n".join(
            f"{r['act']}, ст. {r['article']} {r['title']} (редакция от {r['edition_date']}):\n{r['text'][:1500]}"
            for r in found[:3])
        user = f"Найденные статьи:\n{context}\n\nВопрос: {q}"
    else:
        user = f"Найденные статьи: ничего не найдено.\n\nВопрос: {q}"
    answer = chat([{"role": "system", "content": SYSTEM},
                   {"role": "user", "content": user}], model="llama3.1:8b")["content"]
    numbers = ", ".join(r["article"] for r in found[:3]) or "ничего"
    if found:
        answer += f"\n\nИсточник: {found[0]['act']}, ст. {found[0]['article']}, ред. от {found[0]['edition_date']}. Справочная информация."
    out.writerow([q, numbers, answer, "", "", ""])
    f.flush()
    print("\n###", q, "|", numbers, "\n", answer, flush=True)
f.close()


