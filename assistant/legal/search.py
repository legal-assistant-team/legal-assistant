import json
import re
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "gk_rf_ch29.json"


def _load() -> list[dict]:
    articles = []
    for path in sorted(DATA_PATH.parent.glob("*.json")):
        if path.name == "gk_rf_ch29_init.json":  # duplicate of chapter 29
            continue
        with open(path, encoding="utf-8") as f:
            articles += json.load(f)
    return articles


STOP = {
    "когда", "можно", "нужно", "какой", "какие", "какая", "каком",
    "если", "чтобы", "этого", "такое", "может", "могут",
}


def _stems(text: str) -> set[str]:
    """Превращает текст в набор основ слов (первые 5 букв), без стоп-слов."""
    words = re.findall(r"\w+", text.lower())
    return {w[:5] for w in words if len(w) >= 4 and w[:5] not in STOP}

ARTICLES = _load() 

import math

MIN_SCORE = 2.0  # порог, потом подберём по тестовым вопросам

for a in ARTICLES:
    a["_title_stems"] = _stems(a["title"])
    a["_text_stems"] = _stems(a["text"])

# В скольких статьях встречается каждая основа (чем реже, тем она важнее)
N = len(ARTICLES)
DF: dict[str, int] = {}
for a in ARTICLES:
    for s in a["_title_stems"] | a["_text_stems"]:
        DF[s] = DF.get(s, 0) + 1


def search_articles(query: str, top_k: int = 5) -> list[dict]:
    q = _stems(query)
    results = []
    for a in ARTICLES:
        score = 0.0
        for s in q:
            if s not in DF:
                continue
            idf = math.log(1 + N / DF[s])
            if s in a["_title_stems"]:
                score += 3 * idf  # совпадение в заголовке весит втрое больше
            if s in a["_text_stems"]:
                score += idf
        if score >= MIN_SCORE:
            results.append({
                "act": a["act"],
                "article": a["article"],
                "title": a["title"],
                "edition_date": a["edition_date"],
                "text": a["text"],
                "score": round(score, 3),
            })
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_k]