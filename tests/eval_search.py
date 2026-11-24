import csv
from pathlib import Path

from assistant.legal.search import search_articles

CSV_PATH = Path(__file__).parent / "my_questions.csv"

with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

in_top5 = top1 = answerable = 0
no_answer_ok = no_answer_total = 0

for row in rows:
    question, expected = row["вопрос"], row["статья"]
    found = [r["article"] for r in search_articles(question, top_k=5)]

    if expected == "нет":
        no_answer_total += 1
        ok = not found
        no_answer_ok += ok
        print(f"{'OK    ' if ok else 'ОШИБКА'} | нет в базе | вернул: {found} | {question}")
        continue

    answerable += 1
    if expected in found:
        in_top5 += 1
        place = found.index(expected) + 1
        top1 += place == 1
    else:
        place = None
    print(f"{'OK    ' if place else 'ОШИБКА'} | ждали {expected} | место: {place} | {question}")

print()
print(f"Из {answerable} вопросов правильная статья в первых пяти в {in_top5} случаях (recall@5)")
print(f"На первом месте: {top1} из {answerable}")
print(f"Вопросы без ответа в базе: честно пусто в {no_answer_ok} из {no_answer_total}")