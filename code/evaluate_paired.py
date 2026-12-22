"""Compare the same Optuna candidate with and without database augmentation."""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

import torch
from torch.utils.data import DataLoader, TensorDataset


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--without", type=Path, required=True)
    p.add_argument("--with-db", type=Path, required=True)
    p.add_argument("--db-words", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    sys.path.insert(0, str(a.project / "code"))
    from lexical_csp.transformer import CharacterCodec, TransformerOperatorModel, OPS
    from optuna_pipeline import get_splits, TEMPLATES, metrics
    torch.set_num_threads(8)
    original = get_splits(a.project / "data")
    wiki = json.loads((a.project / "wiki_word/wiki_word.json").read_text(encoding="utf8"))
    db = json.loads(a.db_words.read_text(encoding="utf8"))

    def split(words):
        result = {"train": [], "validation": [], "test": []}
        for w in words:
            n = int(hashlib.sha256(w.encode()).hexdigest()[:8], 16) % 100
            result["train" if n < 80 else "validation" if n < 90 else "test"].append(w)
        return result

    wiki_words = [w for w, rs in wiki.items() if any(r.get("accepted_for_use") for r in rs)]
    db_words = [w for w, rs in db.items() if w not in set(wiki_words)
                and any(r.get("accepted_for_use") and r.get("verification") == "type_path" for r in rs)]

    def generate(words, seed):
        rng = random.Random(seed)
        rows = []
        for op in OPS:
            for word in words:
                if op == "starts_with":
                    char = word[0]
                elif op == "ends_with":
                    char = word[-1]
                elif op == "not_contains":
                    absent = [c for c in "אבגדהוזחטיכלמנסעפצקרשת" if c not in word]
                    if not absent:
                        continue
                    char = rng.choice(absent)
                else:
                    char = rng.choice(word)
                text = rng.choice(TEMPLATES[op]).format(w=word, n=len(word), c=char)
                rows.append((text, OPS.index(op)))
        return rows

    wp, dp = split(wiki_words), split(db_words)
    wg = {s: generate(words, 42 + i) for i, (s, words) in enumerate(wp.items())}
    dg = {s: generate(words, 142 + i) for i, (s, words) in enumerate(dp.items())}
    norm = CharacterCodec.normalize
    seen = {norm(t) for s in ("train", "validation", "test") for t, _ in original[s]}
    seen.update(norm(t) for t, _ in wg["train"] + dg["train"])
    tests = {"original": original["test"],
             "wiki": [(t, y) for t, y in wg["test"] if norm(t) not in seen],
             "database": [(t, y) for t, y in dg["test"] if norm(t) not in seen]}
    # Training script also filters exact training-text duplicates for held-out sets.
    result = {"test_examples": {s: len(rows) for s, rows in tests.items()},
              "test_db_words": len(dp["test"]), "test_wiki_words": len(wp["test"])}
    for name, path in (("without_db", a.without), ("with_db", a.with_db)):
        model = TransformerOperatorModel.load(path)
        codec, net = model.codec, model.network
        scores = {}
        for split_name, rows in tests.items():
            x = torch.tensor([codec.encode(t) for t, _ in rows])
            y = torch.tensor([y for _, y in rows])
            logits, labels = [], []
            with torch.inference_mode():
                for bx, by in DataLoader(TensorDataset(x, y), batch_size=64):
                    logits.append(net.classify(bx))
                    labels.append(by)
            scores[split_name] = metrics(torch.cat(logits), torch.cat(labels))
        result[name] = scores
    result["note"] = "Exploratory matched-candidate comparison. Synthetic examples share templates."
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    for s in tests:
        print(s, [(name, round(result[name][s]["macro_f1"], 4), round(result[name][s]["loss"], 4))
                  for name in ("without_db", "with_db")])


if __name__ == "__main__":
    main()
