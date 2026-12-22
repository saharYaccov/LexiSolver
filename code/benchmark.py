"""Evaluate the recorded three-question comparison without calling external services."""
from pathlib import Path
import json
import time
import sqlite3
import torch
from project_paths import ROOT, CODE, RESULTS, WIKI, DATABASE
from evaluate_models import CASES, run_evaluation
from wiki_constraint import index
from chat_models import _matches

# Transcribed final answers supplied by the project author. No API calls were made.
RECORDED = {
    "Gemini": [["אפרסק", "אפרסמון"], ["כלב", "כבשה"], ["מהנדסת", "מיילדת"]],
    "Google AI": [["אפרסק", "אפרסמון"], ["כלב", "כבשה"], ["מיילדת", "מדענית"]],
}
# Manual review of the final words in this small sample, not independent gold annotation.
# Membership is checked separately from the spelling constraints.
REVIEWED = {
    "domain_food_fruit": {"אפרסק", "אפרסמון", "קרמבולה"},
    "domain_animals": {"כלב", "כבשה"},
    "verbal_nouns_professions": {"מהנדסת", "מיילדת", "מדענית", "אדריכלית"},
}

def valid(word, case):
    return word in REVIEWED[case["category"]] and all(
        _matches(word, op, value) for op, value in case["gold"])

def verify_recorded(words, case, idx):
    """Keep indexed, rule-compliant words, then refill from the evidence index."""
    constraints = [("", op, value) for op, value in case["gold"]]
    eligible = idx.search(case["category"], constraints)
    allowed = set(eligible)
    kept = list(dict.fromkeys(w for w in words if w in allowed))[:case["count"]]
    return (kept + [w for w in eligible if w not in kept])[:case["count"]]

def run():
    torch.set_num_threads(8)
    RESULTS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    report = run_evaluation(ROOT, RESULTS / "local", threads=8)
    elapsed = time.perf_counter() - start
    idx = index(str(WIKI))
    comparison = {"scope": "Three shared questions; author-provided external answers. No external APIs called.",
                  "metric": "Valid requested words / requested words; exact question requires all distinct words valid.",
                  "category_review": "Manual review of this small set only; no independent annotation.",
                  "local_evaluation_seconds": elapsed, "torch_threads": 8, "models": {}}
    for name, model in report["models"].items():
        rows = []
        for case, detail in zip(CASES, model["details"]):
            words = detail["words"]
            good = list(dict.fromkeys(w for w in words if valid(w, case)))
            rows.append({"question": case["question"], "words": words, "valid": good,
                         "requested": case["count"]})
        comparison["models"][name] = summarize(rows)
    for name, answers in RECORDED.items():
        for mode in ["raw", "verified"]:
            rows = []
            for case, original in zip(CASES, answers):
                words = original if mode == "raw" else verify_recorded(original, case, idx)
                good = list(dict.fromkeys(w for w in words if valid(w, case)))
                rows.append({"question": case["question"], "words": words, "valid": good,
                             "requested": case["count"], "changed": words != original})
            comparison["models"][name + (" / verified" if mode == "verified" else "")] = summarize(rows)
    with (ROOT / "results/shared_comparison.json").open("w", encoding="utf8") as f:
        json.dump(comparison, f, ensure_ascii=False, indent=2)
    return report, comparison

def summarize(rows):
    requested = sum(r["requested"] for r in rows)
    correct = sum(min(len(r["valid"]), r["requested"]) for r in rows)
    exact = sum(len(r["valid"]) >= r["requested"] for r in rows)
    return {"valid_words": correct, "requested_words": requested,
            "valid_per_requested": correct / requested, "exact_questions": exact,
            "questions": len(rows), "exact_rate": exact / len(rows), "details": rows}

if __name__ == "__main__":
    _, comparison = run()
    for name, row in comparison["models"].items():
        print(name, row["valid_words"], "/", row["requested_words"], "valid words")

