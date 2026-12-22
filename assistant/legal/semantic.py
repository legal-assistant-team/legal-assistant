import hashlib
import json
import math
import urllib.request
from pathlib import Path

from assistant.legal.search import ARTICLES

CACHE = Path(__file__).parent / "embeddings.cache"


def embed(texts):
    req = urllib.request.Request(
        "http://localhost:11434/api/embed",
        data=json.dumps({"model": "bge-m3", "input": texts}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as response:
        vectors = json.load(response)["embeddings"]
    result = []
    for v in vectors:
        length = math.sqrt(sum(x * x for x in v))
        result.append([x / length for x in v])
    return result


def load_vectors():
    texts = [a["title"] + "\n" + a["text"] for a in ARTICLES]
    key = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()
    if CACHE.exists():
        saved = json.loads(CACHE.read_text(encoding="utf-8"))
        if saved["key"] == key:
            return saved["vectors"]
    vectors = []
    for i in range(0, len(texts), 16):
        vectors += embed(texts[i:i + 16])
        print(f"index: {len(vectors)}/{len(texts)}", flush=True)
    CACHE.write_text(json.dumps({"key": key, "vectors": vectors}), encoding="utf-8")
    return vectors


VECTORS = load_vectors()


def search_semantic(query, top_k=5, min_score=0.61):
    q = embed([query])[0]
    scored = [(sum(x * y for x, y in zip(q, v)), a) for v, a in zip(VECTORS, ARTICLES)]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**{k: a[k] for k in ("act", "article", "title", "edition_date", "text")},
             "score": round(s, 3)} for s, a in scored[:top_k] if s >= min_score]



search_articles = search_semantic
