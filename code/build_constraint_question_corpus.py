"""Build 1,000/100/100 reproducible, feasible Hebrew CSP question examples."""
from __future__ import annotations
import csv, hashlib, json, random, sys
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "code"))
from wiki_constraint import index, CLAUSE_START_TOKEN, CLAUSE_STOP_TOKEN

SEED = 20261228
SPLIT_COUNTS = (("train", 1000), ("validation", 100), ("test", 100))
ALPHABET = "אבגדהוזחטיכלמנסעפצקרשת"
CATEGORIES = {
    "domain_animals": "חיות",
    "domain_food_fruit": "פירות",
    "domain_plants": "צמחים",
    "verbal_nouns_professions": "מקצועות",
    "domain_vegetables": "ירקות",
    "domain_colors": "צבעים",
    "domain_countries": "מדינות",
}
OPS = ("length_eq", "length_ge", "length_le", "starts_with", "ends_with", "contains", "not_contains")


def render(op, value):
    if op == "length_eq": return f"כל מילה באורך בדיוק {value} אותיות."
    if op == "length_ge": return f"כל מילה באורך לפחות {value} אותיות."
    if op == "length_le": return f"כל מילה באורך לכל היותר {value} אותיות."
    if op == "starts_with": return f"כל מילה מתחילה באות {value}."
    if op == "ends_with": return f"כל מילה מסתיימת באות {value}."
    if op == "contains": return f"כל מילה מכילה את האות {value}."
    if op == "not_contains": return f"כל מילה אינה מכילה את האות {value}."
    raise ValueError(op)


def matches(word, op, value):
    if op == "length_eq": return len(word) == value
    if op == "length_ge": return len(word) >= value
    if op == "length_le": return len(word) <= value
    if op == "starts_with": return word.startswith(value)
    if op == "ends_with": return word.endswith(value)
    if op == "contains": return value in word
    if op == "not_contains": return value not in word
    raise ValueError(op)


def make_question(rng, lexicon, used):
    category = rng.choice(tuple(CATEGORIES))
    words = sorted(lexicon.post.get((category, "all", None), set()))
    if len(words) < 3:
        return None
    for _ in range(300):
        requested = rng.choice((2, 2, 3, 3, 4))
        anchor = rng.choice(words)
        k = rng.choices((1, 2, 3, 4, 5), weights=(24, 28, 22, 16, 10), k=1)[0]
        ops = rng.sample(OPS, k=k)
        constraints = []
        for op in ops:
            if op == "length_eq": value = len(anchor)
            elif op == "length_ge": value = rng.randint(2, max(2, len(anchor)))
            elif op == "length_le": value = rng.randint(max(2, len(anchor)), 12)
            elif op == "starts_with": value = anchor[0]
            elif op == "ends_with": value = anchor[-1]
            elif op == "contains": value = rng.choice(sorted(set(anchor)))
            else:
                absent = [c for c in ALPHABET if c not in anchor]
                if not absent: break
                value = rng.choice(absent)
            constraints.append((op, value))
        if len(constraints) != k:
            continue
        eligible = [w for w in words if all(matches(w, op, val) for op, val in constraints)]
        if len(eligible) < requested:
            continue
        question = f"כתוב {requested} {CATEGORIES[category]}. " + " ".join(render(op, val) for op, val in constraints)
        if question in used:
            continue
        used.add(question)
        chosen = sorted(eligible)[:requested]
        return {
            "category": category, "category_label": CATEGORIES[category],
            "requested_count": requested, "question": question,
            "constraints": [{"id": i, "operator": op, "value": val,
                             "text": render(op, val).rstrip("."),
                             "model_text": f"{CLAUSE_START_TOKEN} {render(op, val).rstrip('.')} {CLAUSE_STOP_TOKEN}"}
                            for i, (op, val) in enumerate(constraints, 1)],
            "candidate_count": len(eligible), "gold_answers": chosen,
            "generation_source": "accepted project lexicon and Academy/CBS additions",
        }
    return None


def main():
    lexicon = index(str(PROJECT / "wiki_word/wiki_word.json"))
    rng = random.Random(SEED)
    used, rows = set(), []
    target = sum(n for _, n in SPLIT_COUNTS)
    attempts = 0
    while len(rows) < target and attempts < 500_000:
        attempts += 1
        row = make_question(rng, lexicon, used)
        if row:
            rows.append(row)
    if len(rows) != target:
        raise RuntimeError(f"Only generated {len(rows)} unique feasible questions (wanted {target}); inspect category coverage")
    rng.shuffle(rows)
    cursor = 0
    for split, n in SPLIT_COUNTS:
        for row in rows[cursor:cursor+n]: row["split"] = split
        cursor += n
    data_dir = PROJECT / "data"
    data_dir.mkdir(exist_ok=True)
    questions_path = data_dir / "csp_question_dataset_v2.jsonl"
    with questions_path.open("w", encoding="utf8") as f:
        for i, row in enumerate(rows, 1):
            row["question_id"] = f"CSP{i:04d}"
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    clauses_path = data_dir / "csp_question_constraints_v2.csv"
    with clauses_path.open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["question_id", "split", "category", "question", "constraint_id", "text", "model_text", "operator", "value"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            for clause in row["constraints"]:
                writer.writerow({"question_id": row["question_id"], "split": row["split"],
                    "category": row["category"], "question": row["question"],
                    "constraint_id": clause["id"], "text": clause["text"],
                    "model_text": clause["model_text"], "operator": clause["operator"], "value": clause["value"]})
    counts = Counter(row["split"] for row in rows)
    category_counts = {split: dict(Counter(r["category"] for r in rows if r["split"] == split))
                       for split, _ in SPLIT_COUNTS}
    manifest = {"seed": SEED, "question_counts": dict(counts), "category_counts": category_counts,
                "question_file": questions_path.name, "clause_file": clauses_path.name,
                "question_sha256": hashlib.sha256(questions_path.read_bytes()).hexdigest(),
                "clause_sha256": hashlib.sha256(clauses_path.read_bytes()).hexdigest(),
                "constraint_clause_counts": dict(Counter(c["operator"] for r in rows for c in r["constraints"])),
                "question_level_split": True,
                "important_limit": "Generated from the same accepted lexicon used by the solver; this tests compositional parsing/retrieval, not independent human semantic accuracy."}
    (data_dir / "csp_question_dataset_v2_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
