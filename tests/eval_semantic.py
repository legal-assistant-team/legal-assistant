import csv

from assistant.legal.semantic import search_semantic

total = top1 = top5 = empty_ok = empty_total = 0
for name in ["my_questions", "threshold_questions"]:
    with open(f"tests/{name}.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            numbers = [r["article"] for r in search_semantic(row["вопрос"])]
            expected = row["статья"]
            if expected == "нет":
                empty_total += 1
                empty_ok += not numbers
                ok = not numbers
            else:
                total += 1
                top1 += numbers[:1] == [expected]
                top5 += expected in numbers
                ok = expected in numbers
            if not ok:
                print("ОШИБКА:", row["вопрос"], numbers)
print(f"recall@5: {top5} из {total}, первое место: {top1} из {total}")
print(f"без ответа честно пусто: {empty_ok} из {empty_total}")
