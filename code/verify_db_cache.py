"""Find bounded Wikidata type paths using recorded claims, without network requests."""
import argparse
import json
import sys
from collections import Counter, deque
from pathlib import Path


# Reviewed exceptions where a broad graph path is misleading.
EXCLUDE = {("מבחש", "domain_food"): "Bar utensil", ("לגליזציה", "domain_law_econ"): "Legal process, ambiguous category"}


def find_path(root, cat, cache, targets):
    if root in targets:
        return [root]
    queue = deque([(root, "start", [root], 0)])
    seen = {(root, "start")}
    while queue:
        node, mode, path, depth = queue.popleft()
        if mode == "start":
            edges = [("P31", "class"), ("P279", "class")]
            if cat in ("domain_animals", "domain_plants"):
                edges.append(("P171", "taxon"))
        elif mode == "class" and depth < 4:
            edges = [("P279", "class")]
        elif mode == "taxon" and depth < 8:
            edges = [("P171", "taxon")]
        else:
            edges = []
        for prop, next_mode in edges:
            for dest in cache.get(node, {}).get(prop, []):
                next_path = path + [prop, dest]
                if dest in targets:
                    return next_path
                marker = (dest, next_mode)
                if marker not in seen and len(seen) < 100:
                    seen.add(marker)
                    queue.append((dest, next_mode, next_path, depth + 1))
    return None


def build(directory, targets):
    raw = json.loads((directory / "wiki_raw.json").read_text(encoding="utf8"))
    cache = json.loads((directory / "entity_cache.json").read_text(encoding="utf8"))
    accepted = {}
    counts = Counter()
    for word, records in raw.items():
        for record in records:
            cat = record["category"]
            if (word, cat) in EXCLUDE:
                continue
            path = find_path(record["qid"], cat, cache, targets.get(cat, []))
            # Human instances can reach the biological animal class via Q5.
            # The project category refers to ordinary animal names.
            if path and cat == "domain_animals" and "Q5" in path:
                continue
            if path:
                accepted.setdefault(word, []).append({**record, "type_path": path,
                    "verification": "type_path", "accepted_for_use": True,
                    "source": "project_database_plus_wikidata"})
                counts[cat] += 1
    (directory / "verified_db_words.json").write_text(
        json.dumps(accepted, ensure_ascii=False, indent=2), encoding="utf8")
    summary = {"candidate_pairs": sum(map(len, raw.values())), "verified_pairs": sum(counts.values()),
               "verified_words": len(accepted), "pairs_by_category": dict(counts),
               "warning": "Exact Hebrew title and recorded Wikidata type path, without human verification. "
                          "Missing paths are excluded. Database category labels are hypotheses."}
    (directory / "db_verification_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--dir", type=Path, required=True)
    a = p.parse_args()
    sys.path.insert(0, str(a.project / "code"))
    from collect_wiki_v2 import TARGETS
    build(a.dir, TARGETS)
