"""End-to-end evaluation of the saved v3/v4 Hebrew operator models."""
import csv
import json
import re
import sys
from pathlib import Path

import torch
from torch.nn import functional as F


MODEL_FOLDERS = {"without_db": "wiki_optuna_v3", "with_db": "wiki_optuna_v4"}
FINAL_LETTERS = str.maketrans("ךםןףץ", "כמנפצ")


def _sortkey(word):
    return word.translate(FINAL_LETTERS), word


def _gold_matches(word, op, value, matches):
    if op == "not_starts_with":
        return not word.startswith(value)
    if op == "not_ends_with":
        return not word.endswith(value)
    return matches(word, op, value)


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


def run_evaluation(project_dir, output_dir, threads=8, cases=None, model_paths=None):
    """Evaluate final answers. Each case has question, category, count, clauses, and gold."""
    cases = [] if cases is None else cases
    if not cases or any(not c.get("gold") or len(c.get("clauses", [])) != len(c["gold"]) for c in cases):
        raise ValueError("Each case needs gold constraints and one isolated clause per constraint")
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
    with (project_dir / "data/clauses.csv").open(encoding="utf-8-sig", newline="") as stream:
        test_rows = [(row["text"], OPS.index(row["operator"])) for row in csv.DictReader(stream)
                     if row["split"] == "test" and row["operator"] in OPS]
    if not test_rows:
        raise ValueError("No original held-out test clauses")

    def value_for_prediction(clause, op):
        if op.startswith("length_"):
            numbers = re.findall(r"\d+", clause)
            if len(numbers) != 1:
                raise ValueError("No unique length value")
            return int(numbers[0])
        return letter_value(clause)

    report = {
        "metric_definitions": {
            "exact_solution_accuracy": "Exact requested count, distinct words, all explicit constraints, and accepted type_path semantic evidence.",
            "constraint_satisfaction_score": "Satisfied gold constraints divided by requested_count times constraint_count; missing slots score zero; excess answers are excluded.",
            "partial_solution_rate": "Non-exact questions with at least one satisfied formal constraint.",
            "failure_rate": "Questions with zero satisfied formal constraints.",
            "semantic_evidence": "Only accepted_for_use entries with verification=type_path count as category-verified.",
        },
        "notes": [
            "v3 and v4 are loaded from relative project paths and use the same category index.",
            "The 20 questions are manually decomposed into isolated constraint clauses; count and category are read from each original question.",
            "The operator Transformer predicts each clause type. Constraint values are read from the gold annotation because the classifier predicts operator type, not values.",
            "The solver only proposes words with accepted Wikidata type_path evidence. This is structured evidence, not human annotation.",
            "not_starts_with and not_ends_with are gold constraints unsupported by the current seven-class model; they remain in end-to-end answer scoring and are reported as unsupported classifier labels.",
            "The 20 questions are a diagnostic test set supplied for this project, not a broad independent benchmark.",
        ],
        "operators": list(OPS), "models": {},
    }
    summary_rows, question_rows = [], []
    if model_paths is None:
        model_paths = {name: project_dir / "code/runs" / folder / "best.pt"
                       for name, folder in MODEL_FOLDERS.items()}
    else:
        model_paths = {name: Path(path).resolve() for name, path in model_paths.items()}
    for model_name, checkpoint in model_paths.items():
        if not checkpoint.is_file():
            raise FileNotFoundError(checkpoint)
        model = TransformerOperatorModel.load(checkpoint, device="cpu")
        net, codec = model.network, model.codec
        heldout_metrics = None
        try:
            with torch.inference_mode():
                heldout_logits = []
                for start in range(0, len(test_rows), 64):
                    batch = test_rows[start:start + 64]
                    x = torch.tensor([codec.encode(text) for text, _ in batch], dtype=torch.long)
                    heldout_logits.append(net.classify(x))
                heldout_labels = torch.tensor([label for _, label in test_rows], dtype=torch.long)
                heldout_metrics = classification_metrics(torch.cat(heldout_logits), heldout_labels, OPS)
        except AssertionError as exc:
            print(f"אזהרה: דילוג על מדד original_test עבור {model_name}: {exc!r}")

        details = []
        exact_questions = partial_questions = failure_questions = 0
        total_satisfied = total_possible = total_returned = total_semantic = total_requested = 0
        supported_clauses = correct_supported_clauses = 0
        question_logits, question_labels = [], []
        for case in cases:
            count, category, _ = _request(case["question"], categories)
            if count != case["count"] or category != case["category"]:
                raise ValueError(f"Gold count/category mismatch: {case['question']}")
            gold = [(op, value) for op, value in case["gold"]]
            trusted_words = sorted((
                word for (cat, word), evidence in lexicon.evidence.items()
                if cat == category and evidence.get("verification") == "type_path"
            ), key=_sortkey)
            predicted_constraints, interpretations = [], []
            parse_ok = True
            for clause, (gold_op, gold_value) in zip(case["clauses"], gold):
                with torch.inference_mode():
                    scores = net.classify(torch.tensor([codec.encode(clause)], dtype=torch.long))[0]
                predicted_op = OPS[int(scores.argmax())]
                confidence = float(scores.softmax(0).max())
                predicted_value = None
                try:
                    predicted_value = value_for_prediction(clause, predicted_op)
                except ValueError:
                    parse_ok = False
                supported = gold_op in OPS
                if supported:
                    supported_clauses += 1
                    correct_supported_clauses += int(predicted_op == gold_op and predicted_value == gold_value)
                    question_logits.append(scores)
                    question_labels.append(OPS.index(gold_op))
                predicted_constraints.append((predicted_op, predicted_value))
                interpretations.append({
                    "clause": clause, "gold_operator": gold_op, "gold_value": gold_value,
                    "predicted_operator": predicted_op, "predicted_value": predicted_value,
                    "operator_supported_by_model": supported, "correct": predicted_op == gold_op and predicted_value == gold_value,
                    "confidence": confidence,
                })

            # Candidate generation uses each model's predicted operators and the
            # independently annotated values. If the predicted class cannot parse
            # the value, that model returns no candidates for this question.
            usable = parse_ok and all(value is not None for _, value in predicted_constraints)
            if usable:
                words = [word for word in trusted_words
                         if all(_matches(word, op, value) for op, value in predicted_constraints)][:count]
            else:
                words = []
            per_word = []
            satisfied = 0
            valid_words = []
            for word in words[:count]:
                checks = [_gold_matches(word, op, value, _matches) for op, value in gold]
                hit_count = sum(checks)
                satisfied += hit_count
                semantic_verified = lexicon.evidence[(category, word)].get("verification") == "type_path"
                if all(checks) and semantic_verified:
                    valid_words.append(word)
                per_word.append({"word": word, "satisfied_constraints": hit_count,
                                 "constraint_count": len(gold), "checks": checks,
                                 "semantic_type_path_verified": semantic_verified})
            possible = count * len(gold)
            exact = len(words) == count and len(set(words)) == count and len(valid_words) == count
            partial = not exact and satisfied > 0
            failure = not exact and not partial
            status = "EXACT" if exact else "PARTIAL" if partial else "FAILURE"
            exact_questions += int(exact)
            partial_questions += int(partial)
            failure_questions += int(failure)
            total_satisfied += satisfied
            total_possible += possible
            total_returned += len(words)
            total_semantic += sum(row["semantic_type_path_verified"] for row in per_word)
            total_requested += count
            details.append({
                "question": case["question"], "category": categories[category], "category_id": category,
                "requested": count, "constraint_count": len(gold), "gold_constraints": gold,
                "interpretations": interpretations, "words": words, "valid_words": valid_words,
                "per_word": per_word, "satisfied_constraints": satisfied, "possible_constraints": possible,
                "constraint_score": satisfied / possible if possible else 0.0,
                "exact_solution": exact, "status": status,
            })
            question_rows.append({
                "model": model_name, "question": case["question"], "category": category,
                "constraint_count": len(gold), "requested": count, "returned": len(words),
                "words": " | ".join(words), "valid_words": " | ".join(valid_words),
                "status": status, "exact_solution": exact,
                "satisfied_constraints": satisfied, "possible_constraints": possible,
                "constraint_score": satisfied / possible if possible else 0.0,
                "semantic_type_path_words": sum(row["semantic_type_path_verified"] for row in per_word),
            })
        question_metrics = {
            "questions": len(cases),
            "exact_solution_accuracy": exact_questions / len(cases),
            "constraint_satisfaction_score": total_satisfied / total_possible if total_possible else 0.0,
            "partial_solution_rate": partial_questions / len(cases),
            "failure_rate": failure_questions / len(cases),
            "completion_rate": sum(len(d["words"]) == d["requested"] for d in details) / len(cases),
            "semantic_type_path_accuracy": total_semantic / total_returned if total_returned else 0.0,
            "semantic_type_path_words": total_semantic, "returned_words": total_returned,
            "requested_words": total_requested,
            "supported_operator_clause_count": supported_clauses,
            "unsupported_operator_clause_count": sum(len(c["gold"]) for c in cases) - supported_clauses,
            "supported_operator_accuracy": correct_supported_clauses / supported_clauses if supported_clauses else 0.0,
            "operator_macro_f1": (classification_metrics(torch.stack(question_logits),
                                      torch.tensor(question_labels), OPS, active_only=True)["macro_f1"]
                                  if question_logits else None),
        }
        report["models"][model_name] = {
            "checkpoint": str(checkpoint.relative_to(project_dir)),
            "original_test": heldout_metrics, "questions": question_metrics, "details": details,
        }
        if heldout_metrics is not None:
            summary_rows.append({"model": model_name, "test": "original_operator_test",
                                 "n": heldout_metrics["n"], "accuracy": heldout_metrics["accuracy"],
                                 "macro_f1": heldout_metrics["macro_f1"], "loss": heldout_metrics["loss"]})
        summary_rows.append({"model": model_name, "test": "20_user_questions",
                             **{key: value for key, value in question_metrics.items()
                                if isinstance(value, (int, float))}})

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "model_quality_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    for filename, rows in (("model_quality_metrics.csv", summary_rows),
                           ("question_results.csv", question_rows)):
        with (output_dir / filename).open("w", encoding="utf-8-sig", newline="") as stream:
            fieldnames = list(dict.fromkeys(key for row in rows for key in row))
            writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
    return report
