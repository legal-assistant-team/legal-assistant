import re
 
# «Статья 450.1. Название»: номер может быть с точкой
ARTICLE_RE = re.compile(r"^Статья\s+(\d+(?:\.\d+)*)\.\s*(.+)$", re.MULTILINE)
POINT_RE = re.compile(r"^(\d+)\.\s+(.*)")
 
def parse_articles(raw_text, act, edition_date):
    articles = []
    matches = list(ARTICLE_RE.finditer(raw_text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)
        body = raw_text[m.end():end].strip()
        points = []
        for line in body.splitlines():
            pm = POINT_RE.match(line.strip())
            if pm:
                points.append({"number": pm.group(1), "text": pm.group(2)})
            elif points:
                points[-1]["text"] += " " + line.strip()   # продолжение пункта
        articles.append({
            "act": act, "edition_date": edition_date,
            "article": m.group(1), "title": m.group(2).strip(),
            "points": points, "text": body,
        })
    return articles

def process():
    print("hello legal-assistant/legal/parser")

if __name__ == '__main__':
    process()