"""Extend the recorded database sample with bounded, cached Wikimedia checks."""
import argparse
import json
import random
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--project", type=Path, required=True)
p.add_argument("--dir", type=Path, required=True)
p.add_argument("--per-category", type=int, default=150)
p.add_argument("--entity-budget", type=int, default=1200)
a = p.parse_args()
sys.path.insert(0, str(a.project / "code"))
from collect_wiki_v2 import query, dump, key, TARGETS, claims
from verify_db_cache import find_path

rawpath, cachepath = a.dir / "wiki_raw.json", a.dir / "entity_cache.json"
raw = json.loads(rawpath.read_text(encoding="utf8"))
cache = json.loads(cachepath.read_text(encoding="utf8"))
statepath = a.dir / "extension_state.json"
state = json.loads(statepath.read_text()) if statepath.exists() else []
db = sqlite3.connect((a.project / "data/lexicon.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
groups = defaultdict(set)
for w, cat in db.execute("SELECT DISTINCT w.display,e.category FROM words w JOIN evidence e ON w.id=e.word_id"):
    if cat in TARGETS and re.fullmatch(r"[א-ת]{2,16}", w):
        groups[cat].add(w)
db.close()
rng = random.Random(42)
wanted = defaultdict(list)
for cat, words in sorted(groups.items()):
    known = {w for w, rs in raw.items() if any(r["category"] == cat for r in rs)}
    pool = sorted(words - known, key=key)
    rng.shuffle(pool)
    for w in pool[:a.per_category]:
        if w not in state:
            wanted[w].append(cat)
titles = sorted(wanted, key=key)
for i in range(0, len(titles), 40):
    batch = titles[i:i+40]
    response = query("https://he.wikipedia.org/w/api.php", action="query", titles="|".join(batch),
                     prop="pageprops|info", ppprop="disambiguation|wikibase_item", redirects=1)
    pages = {p["title"]: p for p in response["query"].get("pages", [])}
    for w in batch:
        page = pages.get(w, {})
        props = page.get("pageprops", {})
        if "disambiguation" in props or not props.get("wikibase_item"):
            continue
        for cat in wanted[w]:
            records = raw.setdefault(w, [])
            if not any(r["category"] == cat for r in records):
                records.append({"category": cat, "wiki_title": w, "page_id": page["pageid"],
                    "revision_id": page.get("lastrevid"), "qid": props["wikibase_item"],
                    "url": "https://he.wikipedia.org/?curid=" + str(page["pageid"]),
                    "relation": "exact_title_and_project_category_candidate"})
    state.extend(batch)
    dump(rawpath, {w: raw[w] for w in sorted(raw, key=key)})
    dump(statepath, state)
    print("Titles", min(i+40, len(titles)), "/", len(titles), flush=True)

budget = a.entity_budget
def fetch(ids):
    global budget
    missing = sorted(set(ids) - cache.keys())[:budget]
    for i in range(0, len(missing), 50):
        batch = missing[i:i+50]
        response = query("https://www.wikidata.org/w/api.php", action="wbgetentities",
                         ids="|".join(batch), props="claims")
        for q, entity in response.get("entities", {}).items():
            cache[q] = {p: claims(entity, p) for p in ("P31", "P279", "P171")}
        budget -= len(batch)
        dump(cachepath, cache)
        print("New entities", a.entity_budget-budget, "/", a.entity_budget, flush=True)

roots = {(r["qid"], r["category"]) for rs in raw.values() for r in rs}
fetch(q for q, _ in roots)
# Fetch only parents reachable from unresolved candidates, with bounded depth and budget.
frontier = {(q, cat, "start") for q, cat in roots}
seen = set()
for depth in range(6):
    nxt = set()
    for q, cat, mode in frontier:
        marker = (q, cat, mode)
        if marker in seen or find_path(q, cat, cache, TARGETS[cat]):
            continue
        seen.add(marker)
        props = (("P31", "class"), ("P279", "class")) if mode == "start" else (
                 (("P279", "class"),) if mode == "class" else (("P171", "taxon"),))
        if mode == "start" and cat in ("domain_animals", "domain_plants"):
            props += (("P171", "taxon"),)
        for prop, child_mode in props:
            for dest in cache.get(q, {}).get(prop, []):
                if dest not in TARGETS[cat]:
                    nxt.add((dest, cat, child_mode))
    fetch(q for q, _, _ in nxt)
    frontier = nxt
    if not frontier or budget <= 0:
        break
print("Done. Run verify_db_cache.py", flush=True)
