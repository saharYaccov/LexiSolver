"""Sample project dictionary pairs and verify exact Hebrew Wikipedia titles via Wikidata."""
import argparse
import json
import random
import re
import shutil
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path
from tqdm.auto import tqdm


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--per-category", type=int, default=50)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    if a.per_category < 1:
        raise ValueError("per-category must be positive")
    sys.path.insert(0, str(a.project / "code"))
    from collect_wiki_v2 import query, dump, TARGETS, key

    db = sqlite3.connect((a.project / "data/lexicon.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    pairs = db.execute("SELECT DISTINCT w.display,e.category FROM words w JOIN evidence e ON w.id=e.word_id").fetchall()
    db.close()
    by_cat = defaultdict(set)
    for word, cat in pairs:
        if cat in TARGETS and re.fullmatch(r"[א-ת]{2,16}", word):
            by_cat[cat].add(word)
    a.out.mkdir(parents=True)
    wiki_dir = a.project / "wiki_word"
    shutil.copyfile(wiki_dir / "entity_cache.json", a.out / "entity_cache.json")
    wiki = json.loads((wiki_dir / "wiki_word.json").read_text(encoding="utf8"))
    raw = {}
    # Reuse source-backed exact-title type paths for matching database pairs.
    for w, records in wiki.items():
        for r in records:
            if (w in by_cat.get(r["category"], set()) and r.get("verification") == "type_path"
                    and r.get("wiki_title", w) == w):
                raw.setdefault(w, []).append({k: r[k] for k in
                    ("category", "wiki_title", "page_id", "revision_id", "qid", "url") if k in r})
    rng = random.Random(a.seed)
    wanted = defaultdict(list)
    for cat, words in sorted(by_cat.items()):
        known = {w for w, rs in raw.items() if any(r["category"] == cat for r in rs)}
        pool = sorted(words - known, key=key)
        rng.shuffle(pool)
        for w in pool[:a.per_category]:
            wanted[w].append(cat)
    titles = sorted(wanted, key=key)
    for i in tqdm(range(0, len(titles), 40), desc="Collecting exact Wikipedia titles", unit="batch"):
        batch = titles[i:i+40]
        response = query("https://he.wikipedia.org/w/api.php", action="query", titles="|".join(batch),
                         prop="pageprops|info", ppprop="disambiguation|wikibase_item", redirects=1)
        pages = {p["title"]: p for p in response["query"].get("pages", [])}
        for w in batch:
            # Do not accept redirects or disambiguation pages.
            page = pages.get(w, {})
            props = page.get("pageprops", {})
            if "disambiguation" in props or not props.get("wikibase_item"):
                continue
            for cat in wanted[w]:
                raw.setdefault(w, []).append({"category": cat, "wiki_title": w,
                    "page_id": page["pageid"], "revision_id": page.get("lastrevid"),
                    "qid": props["wikibase_item"], "url": "https://he.wikipedia.org/?curid=" + str(page["pageid"]),
                    "relation": "exact_title_and_project_category_candidate"})
        print("Titles", min(i+40, len(titles)), "/", len(titles), flush=True)
    raw = {w: raw[w] for w in sorted(raw, key=key)}
    dump(a.out / "wiki_raw.json", raw)
    print("Candidate collection complete. Run expand_db_cache.py, extend_verified_db.py, then verify_db_cache.py.", flush=True)



if __name__ == "__main__":
    main()
