import csv

from assistant.legal.semantic import search_semantic

with open("tests/my_questions.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        found = search_semantic(row["вопрос"])
        numbers = [r["article"] for r in found]
        expected = row["статья"]
        place = numbers.index(expected) + 1 if expected in numbers else None
        print(expected, "| место:", place, "| лучший балл:", found[0]["score"], "|", numbers)
