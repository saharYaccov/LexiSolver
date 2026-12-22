"""Evaluate the saved operator Transformers on fixed questions and project test clauses."""
import csv
import json
import re
import sys
from pathlib import Path

import torch
from torch.nn import functional as F


CASES = [
    {
        "question": "כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י.",
        "category": "domain_food_fruit", "count": 2,
        "gold": [("length_ge", 5), ("contains", "ר"), ("not_contains", "י")],
    },
    {
        "question": "כתוב 2 חיות. כל מילה מתחילה באות כ. כל מילה באורך של לכל היותר 5 אותיות. אסור למילה להכיל את האות ר.",
        "category": "domain_animals", "count": 2,
        "gold": [("starts_with", "כ"), ("length_le", 5), ("not_contains", "ר")],
    },
    {
        "question": "כתוב 2 מקצועות. כל מילה מסתיימת באות ת. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ד.",
        "category": "verbal_nouns_professions", "count": 2,
        "gold": [("ends_with", "ת"), ("length_ge", 5), ("contains", "ד")],
    },
]


def classification_metrics(logits, labels, ops, active_only=False):
    predictions = logits.argmax(1)
    matrix = torch.bincount(labels * len(ops) + predictions,
                            minlength=len(ops) ** 2).reshape(len(ops), len(ops))
    m = matrix.float()
    support = m.sum(1)
    f1 = 2 * m.diag() / (m.sum(0) + support).clamp_min(1)
    included = support > 0 if active_only else torch.ones(len(ops), dtype=torch.bool)
    return {
        "n": len(labels), "accuracy": float(m.diag().sum() / m.sum()),
        "macro_f1": float(f1[included].mean()), "loss": float(F.cross_entropy(logits, labels)),
        "labels_in_macro_f1": [op for op, keep in zip(ops, included.tolist()) if keep],
        "support": dict(zip(ops, map(int, support.tolist()))), "confusion_matrix": matrix.tolist(),
    }


def run_evaluation(project_dir, output_dir, threads=8, cases=None):
    cases = CASES if cases is None else cases
    if not cases or any(not c.get("gold") for c in cases):
        raise ValueError("Provide questions and gold constraints")
    project_dir, output_dir = Path(project_dir).resolve(), Path(output_dir).resolve()
    sys.path.insert(0, str(project_dir / "code"))
    from lexical_csp.transformer import TransformerOperatorModel, OPS
    from wiki_constraint import index, letter_value
    from chat_models import _request, _matches
    import sqlite3

    torch.set_num_threads(threads)
    with sqlite3.connect((project_dir / "data/lexicon.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        categories = dict(db.execute("SELECT id, label FROM categories"))
    lexicon = index(str(project_dir / "wiki_word/wiki_word.json"))
    with (project_dir / "data/clauses.csv").open(encoding="utf-8-sig", newline="") as f:
        test_rows = [(r["text"], OPS.index(r["operator"])) for r in csv.DictReader(f)
                     if r["split"] == "test" and r["operator"] in OPS]
    if not test_rows:
        raise ValueError("No original test clauses")

    def predicted_value(clause, op):
        if op.startswith("length_"):
            nums = re.findall(r"\d+", clause)
            if len(nums) != 1:
                raise ValueError("No unique length value")
            return int(nums[0])
        return letter_value(clause)

    report = {"notes": [
        "Both models use the same categories, word index and explicit value extraction.",
        "Question answers here use predicted operators; production chat uses explicit rules.",
        "Word satisfaction checks spelling constraints only. Category labels are source evidence, not human gold.",
        "Original test is a reused project test set. The hand-written questions are a small diagnostic sample.",
        "Macro F1 on original test uses all seven operators; question F1 uses gold operators present in the supplied clauses."
    ], "operators": list(OPS), "models": {}}
    summary_rows, question_rows = [], []
    for name, folder in [("without_db", "without_db"), ("with_db", "with_db")]:
        checkpoint = project_dir / "models" / folder / "best.pt"
        model = TransformerOperatorModel.load(checkpoint, device="cpu")
        net, codec = model.network, model.codec
        with torch.inference_mode():
            logits = []
            for start in range(0, len(test_rows), 64):
                batch = test_rows[start:start + 64]
                x = torch.tensor([codec.encode(t) for t, _ in batch], dtype=torch.long)
                logits.append(net.classify(x))
            gold_labels = torch.tensor([y for _, y in test_rows], dtype=torch.long)
            heldout = classification_metrics(torch.cat(logits), gold_labels, OPS)

        details, q_logits, q_labels = [], [], []
        total_valid = total_returned = total_requested = exact = 0
        for case in cases:
            count, cat, clauses = _request(case["question"], categories)
            assert count == case["count"] and cat == case["category"] and len(clauses) == len(case["gold"])
            predicted, interpretations = [], []
            usable = True
            for clause, (gold_op, gold_value) in zip(clauses, case["gold"]):
                with torch.inference_mode():
                    ids = torch.tensor([codec.encode(clause)], dtype=torch.long)
                    scores = net.classify(ids)[0]
                op = OPS[int(scores.argmax())]
                confidence = float(scores.softmax(0).max())
                q_logits.append(scores)
                q_labels.append(OPS.index(gold_op))
                try:
                    value = predicted_value(clause, op)
                    predicted.append((clause, op, value))
                except ValueError:
                    value = None
                    usable = False
                interpretations.append({"clause": clause, "gold_operator": gold_op,
                    "gold_value": gold_value, "predicted_operator": op, "predicted_value": value,
                    "confidence": confidence, "correct": op == gold_op and value == gold_value})
            words = lexicon.search(cat, predicted)[:count] if usable else []
            valid = [w for w in words if all(_matches(w, op, value) for op, value in case["gold"])]
            all_correct = all(r["correct"] for r in interpretations)
            exact += int(all_correct)
            total_valid += len(valid)
            total_returned += len(words)
            total_requested += count
            details.append({"question": case["question"], "category": categories[cat],
                            "requested": count, "interpretations": interpretations, "words": words,
                            "valid_words": valid, "exact_interpretation": all_correct})
            question_rows.append({"model": name, "question": case["question"], "words": " | ".join(words),
                                  "valid_words": " | ".join(valid), "requested": count,
                                  "exact_interpretation": all_correct})
        question_metrics = classification_metrics(torch.stack(q_logits), torch.tensor(q_labels),
                                                 OPS, active_only=True)
        question_metrics.update({
            "questions": len(cases), "exact_question_rate": exact / len(cases),
            "requested_words": total_requested, "returned_words": total_returned,
            "valid_words": total_valid, "valid_per_requested": total_valid / total_requested,
            "valid_per_returned": total_valid / total_returned if total_returned else None,
        })
        report["models"][name] = {"checkpoint": str(checkpoint), "original_test": heldout,
                                  "questions": question_metrics, "details": details}
        summary_rows.append({"model": name, "test": "original_test", "n": heldout["n"],
                             "accuracy": heldout["accuracy"], "macro_f1": heldout["macro_f1"],
                             "loss": heldout["loss"], "exact_question_rate": "",
                             "valid_per_requested": ""})
        summary_rows.append({"model": name, "test": "three_questions", "n": question_metrics["n"],
                             "accuracy": question_metrics["accuracy"], "macro_f1": question_metrics["macro_f1"],
                             "loss": question_metrics["loss"], "exact_question_rate": question_metrics["exact_question_rate"],
                             "valid_per_requested": question_metrics["valid_per_requested"]})
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "model_quality_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    for filename, rows in [("model_quality_metrics.csv", summary_rows), ("question_results.csv", question_rows)]:
        with (output_dir / filename).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return report
