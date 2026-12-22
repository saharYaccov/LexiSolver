"""Add exact-title project dictionary pairs with existing Wikipedia/Wikidata evidence."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--project", type=Path, required=True)
p.add_argument("--dir", type=Path, required=True)
a = p.parse_args()
sys.path.insert(0, str(a.project / "code"))
from collect_wiki_v2 import TARGETS, key

db = sqlite3.connect((a.project / "data/lexicon.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
categories = {}
for word, cat in db.execute("SELECT DISTINCT w.display,e.category FROM words w JOIN evidence e ON w.id=e.word_id"):
    if cat in TARGETS:
        categories.setdefault(word, set()).add(cat)
db.close()
wiki = json.loads((a.project / "wiki_word/wiki_word.json").read_text(encoding="utf8"))
rawpath = a.dir / "wiki_raw.json"
raw = json.loads(rawpath.read_text(encoding="utf8"))
for word, records in wiki.items():
    if word not in categories:
        continue
    for record in records:
        if record.get("wiki_title", word) != word or not record.get("qid"):
            continue
        for cat in sorted(categories[word]):
            existing = raw.setdefault(word, [])
            if any(r["category"] == cat for r in existing):
                continue
            entry = {k: record[k] for k in ("page_id", "revision_id", "qid", "url") if k in record}
            existing.append({**entry, "wiki_title": word, "category": cat,
                             "relation": "exact_title_and_project_category_candidate"})
rawpath.write_text(json.dumps({w: raw[w] for w in sorted(raw, key=key)}, ensure_ascii=False, indent=2), encoding="utf8")
print("Candidate pairs", sum(map(len, raw.values())))
