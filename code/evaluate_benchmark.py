"""Re-score the 20 shared questions using the rubric in the supplied notebook.

Primary label: complete formal solution (requested count, unique output count,
all returned words satisfy length/letter rules, and no notebook-marked invalid
lexical form). Semantic category membership is not independently adjudicated.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = [
    ("Q01", "כתוב 3 פירות. כל מילה באורך בדיוק 3 אותיות."),
    ("Q02", "כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות."),
    ("Q03", "כתוב 3 צבעים. כל מילה באורך בדיוק 4 אותיות."),
    ("Q04", "כתוב 2 ירקות. כל מילה באורך בדיוק 6 אותיות."),
    ("Q05", "כתוב 3 מדינות. כל מילה באורך בדיוק 5 אותיות."),
    ("Q06", "כתוב 2 פירות. כל מילה באורך בדיוק 4 אותיות. כל מילה מתחילה באות ת."),
    ("Q07", "כתוב 3 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מכילה את האות ר."),
    ("Q08", "כתוב 2 ירקות. כל מילה באורך בדיוק 4 אותיות. כל מילה אינה מכילה את האות א."),
    ("Q09", "כתוב 3 צבעים. כל מילה באורך בדיוק 5 אותיות ומסתיימת באות ם."),
    ("Q10", "כתוב 2 צמחים. כל מילה באורך בדיוק 6 אותיות ומתחילה באות ש."),
    ("Q11", "כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות כ. כל מילה מכילה את האות ר."),
    ("Q12", "כתוב 3 פירות. כל מילה באורך בדיוק 4 אותיות. כל מילה מכילה את האות ו. כל מילה אינה מכילה את האות ל."),
    ("Q13", "כתוב 2 ירקות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות ב. כל מילה אינה מכילה את האות י."),
    ("Q14", "כתוב 3 מדינות. כל מילה באורך בדיוק 6 אותיות. כל מילה מכילה את האות ר. כל מילה מסתיימת באות ה."),
    ("Q15", "כתוב 2 צבעים. כל מילה באורך בדיוק 4 אותיות. כל מילה מתחילה באות כ. כל מילה אינה מכילה את האות א."),
    ("Q16", "כתוב 2 חיות. כל מילה באורך בדיוק 6 אותיות. כל מילה מתחילה באות צ. כל מילה מכילה את האות י. כל מילה אינה מכילה את האות ל."),
    ("Q17", "כתוב 3 פירות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות א. כל מילה מכילה את האות ר. כל מילה אינה מכילה את האות ת."),
    ("Q18", "כתוב 2 צמחים. כל מילה באורך בדיוק 6 אותיות. כל מילה מסתיימת באות ה. כל מילה מכילה את האות ר. כל מילה אינה מכילה את האות מ."),
    ("Q19", "כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות נ. כל מילה מכילה את האות מ. כל מילה אינה מכילה את האות א. כל מילה מסתיימת באות ה."),
    ("Q20", "כתוב 2 פירות. כל מילה באורך בדיוק 6 אותיות. כל מילה מתחילה באות ת. כל מילה מכילה את האות ו. כל מילה אינה מכילה את האות ל. כל מילה מסתיימת באות ת."),
]
ANSWERS = {
    "LexiSolver": ["אגס ענב שסק", "אגוטי אגמיה", "אדום אפור ורוד", "כרובית עגבניה", "בלגיה בלרוס ברזיל", "תאנה תפוז", "אדריה אפרור ארגוס", "בטטה דלעת", "לא נמצאו מועמדים", "שופרית שלהבית", "לא נמצאו מועמדים", "חבוש מנגו תפוז", "לא נמצאו מועמדים", "גרמניה טורקיה ניגריה", "כחול כתום", "לא נמצאו מועמדים", "אפרסק", "אלוורה ארנריה", "לא נמצאו מועמדים", "לא נמצאו מועמדים"],
    "Gemini": ["תות ענב לוז", "נמרים ינשוף", "אדום כתום ורוד", "מלפפון צנונית", "צרפת ברזיל מצרים", "תפוח תאנה", "נמרים ארנבת עורבים", "כרוב תירס", "חומים אפורים כסופים", "שושנים שקדיות", "כרישים כרכרים", "תפוח תותי אנונה", "בטטה בצלים", "רומניה אלבניה סרביה", "כחול כתום", "צבאים צפרדע", "אגסים אפרסמון אננסים", "רקפות דרדרות", "נמרים נמלים", "תותים תפוזים"],
    "Meta AI Muse Spark 1.3 (run 1)": ["אגס תות תמר", "ארנבת צפרדע", "אדום ירוק צהוב", "מלפפון עגבניה", "ישראל פולין מצרים", "תפוח תאנה", "ארנבת ברווז קרפדה", "כרוב פלפל", "לבנים חומים קרמים", "שושנים שיבולת", "כנרית כרישה", "תפוח חבוש מנגו", "בטטות בולבוס", "גרמניה רומניה ארמניה", "כחול כתום", "צבועים ציפורה", "אפרסק ארזים אורזים", "גרבריה נוריתה", "נמייה נמורה", "תפוחית תפוזית"],
    "Claude Sonnet 5.6": ["תות אגס תמר", "ארנבת צפרדע", "אדום ירוק כחול", "מלפפון כרובית", "ישראל מצרים לבנון", "תאנה תפוז", "ארנבת צפרדע חרגול", "כרוב דלעת", "אדמדם כתמתם כרכום", "שומשום שיבולת", "כרכדן כרוון", "תפוז תפוח חרוב", "בצלצל בטטות", "גרמניה רומניה קוריאה", "כחול כתום", "צפעוני צרצרים", "אפרסק", "כוסברה ערברבה", "נמייה נימפה", "לא נמצא פתרון"],
    "Meta AI Muse Spark 1.3 (run 2)": ["תות אגס ענב", "ארנבת חתולה", "אדום ירוק צהוב", "מלפפון כרובית", "ישראל פולין דנמרק", "תפוח תאנה", "ארנבת ציפור ברווז", "כרוב פלפל", "לבנים חומים זהבים", "שיבולת שעועית", "כנרית כרישה", "תפוח אגוז מנגו", "בטטות בצלכם", "גרמניה רומניה טורקיה", "כחול כתום", "צדפיות צבועית", "אפרסק ארזים אורזים", "כוסברה גרברה", "נמייה נמרתה", "תפוחית תפוזית"],
    "DeepSeek (no thinking; partial transcript)": ["תאן אגס תמר", "אריה צבוע", "כחול ירוק אדום", "מלפפון עגבניה", "צרפת ספרד סוריה", "תאנה תפוח", "ברווז ארנבת חרגול", "כרוב תירס", "אדמדם כתמתם", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-"],
    "Perplexity": ["תות תמר אגס", "ציפור צפרדע", "אדום כחול ירוק", "מלפפון עגבניה", "מצרים לבנון רוסיה", "תאנה תפוז", "ציפור צפרדע ארנבת", "בצל פלפל", "אדמדם לבנים חומים", "שיבולת שומשום", "כנרית", "תפוז תפוח קיוי", "בטטות", "גרמניה רומניה תורכיה", "כחול כתום", "צבועים צרצרים", "לא נמצא פתרון מלא", "לא נמצא פתרון מלא", "לא נמצא פתרון", "תפוזות תפוחות"],
    "DeepSeek (DeepThink)": ["אגס תמר תות", "חרגול ברווז", "כחול ירוק אדום", "מלפפון עגבניה", "צרפת ספרד סוריה", "תאנה תפוח", "חרגול ברווז ארנבת", "כרוב תירס", "חומים לבנים זהבים", "שיבולת שושנים", "כנרית כרוון", "תפוח אגוז מנגו", "בטטות בצלצל", "גרמניה טורקיה רומניה", "כחול כתום", "צבועים צפירים", "אפרסק ארבוז", "כוסברה אשכריה", "אין פתרון תקף", "תפוחית תותיות"],
    "GLM 5.3 Flash (Vibe)": ["אגס ענב תמר", "ברווז יגואר", "כחול אדום סגול", "עגבניה מלפפון", "מצרים עיראק לבנון", "תאנה תפוח", "יגואר לוטרה ברווז", "כרוב סלרי", "אדמדם חומים לבנים", "שעועית שומשון", "כנרית כנריות", "תפוז מנגו קיוי", "בצלות בטטות", "גרמניה טורקיה רומניה", "כתום כסוף", "צבועים צרצרים", "אפרסק", "כוסברה שרכייה", "-", "תפוחות תפוזות"],
    "Grok": ["אגס תות תמר", "ארנבת לביאה", "אדום כחול ירוק", "עגבניה מלפפון", "ישראל צרפת ספרד", "תפוח תפוז", "ארנבת ברדלס רקון", "גזר סלק", "אדומים כחולים ירוקים", "שושנה שיבולת", "כרכדן כרמל", "תפוז תות אגוז", "בצל בטטה", "גרמניה ארגנטינה", "כחול כתום", "ציפור ציפורן", "אגס אפרסק אתרוג", "שושנה שרפה", "נמרה נמלה", "תפוח תפוז"],
}
INVALID = {("Q11", "כרמל"), ("Q16", "ציפורן"), ("Q09", "זהבים"), ("Q17", "ארבוז"),
           ("Q20", "תפוזות"), ("Q20", "תפוחות"), ("Q20", "תפוחית"), ("Q20", "תותיות")}
UNVERIFIED = {("Q07", "אדריה"), ("Q07", "אפרור")}
NO_WORD_RESPONSES = {"-", "לא נמצאו מועמדים", "לא נמצא פתרון", "לא נמצא פתרון מלא", "אין פתרון תקף"}
MODEL_SUBMITTED_QUESTION_COUNTS = {"DeepSeek (no thinking; partial transcript)": 9}


def parse_rules(text: str) -> dict:
    get = lambda pattern: (m.group(1) if (m := re.search(pattern, text)) else None)
    return {"requested": int(get(r"כתוב (\d)")), "length": int(get(r"בדיוק (\d)")),
            "starts": get(r"מתחילה באות (\S)\."), "ends": get(r"מסתיימת באות (\S)\."),
            "contains": get(r"מילה מכילה את האות (\S)\."), "excludes": get(r"אינה מכילה את האות (\S)\.")}


def valid(qid: str, word: str, rule: dict, strict: bool = False) -> bool:
    return (len(word) == rule["length"]
            and (not rule["starts"] or word.startswith(rule["starts"]))
            and (not rule["ends"] or word.endswith(rule["ends"]))
            and (not rule["contains"] or rule["contains"] in word)
            and (not rule["excludes"] or rule["excludes"] not in word)
            and (qid, word) not in INVALID
            and not (strict and (qid, word) in UNVERIFIED))


def wilson95(successes: int, total: int) -> tuple[float, float]:
    if total == 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = successes / total
    denom = 1 + z*z/total
    center = (p + z*z/(2*total)) / denom
    margin = z*((p*(1-p)/total + z*z/(4*total*total))**0.5)/denom
    return (100*(center-margin), 100*(center+margin))


def evaluate() -> tuple[list[dict], list[dict]]:
    detail, summary = [], []
    rules = {qid: parse_rules(question) for qid, question in QUESTIONS}
    n_constraints = {qid: 1 + sum(bool(rules[qid][k]) for k in ("starts", "ends", "contains", "excludes")) for qid, _ in QUESTIONS}
    for model, answers in ANSWERS.items():
        points, strict_full, valid_words, returned_words = 0, 0, 0, 0
        weighted_points = weighted_denominator = 0
        full_count = 0
        for (qid, question), raw in zip(QUESTIONS, answers):
            words = [] if raw in NO_WORD_RESPONSES else raw.split()
            good = [w for w in words if valid(qid, w, rules[qid])]
            full = len(good) == rules[qid]["requested"] and len(words) == rules[qid]["requested"] and len(set(words)) == len(words)
            strict_good = [w for w in words if valid(qid, w, rules[qid], strict=True)]
            strict = len(strict_good) == rules[qid]["requested"] and len(words) == rules[qid]["requested"] and len(set(words)) == len(words)
            supplied = int(int(qid[1:]) <= MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS)))
            detail.append({"model": model, "id": qid, "question": question, "answer": raw,
                           "response_supplied": bool(supplied),
                           "words": words, "valid_formal_words": good, "requested": rules[qid]["requested"],
                           "returned_count": len(words), "constraint_count": n_constraints[qid],
                           "exact_formal_solution": full, "strict_unverified_word_adjusted_solution": strict,
                           "status": "FULL" if full else "INCOMPLETE_OR_INVALID"})
            full_count += int(full); strict_full += int(strict)
            points += int(full) * 10
            weighted_points += int(full) * n_constraints[qid] * 10
            weighted_denominator += n_constraints[qid] * 10
            valid_words += len(good); returned_words += len(words)
        ci_low, ci_high = wilson95(full_count, len(QUESTIONS))
        summary.append({"model": model, "questions": len(QUESTIONS), "exact_formal_solutions": full_count,
                        "response_coverage_questions": MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS)),
                        "response_coverage_percent": 100 * MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS)) / len(QUESTIONS),
                        "exact_solution_accuracy_percent": 100 * full_count / len(QUESTIONS),
                        "wilson_95_ci_low_percent": ci_low, "wilson_95_ci_high_percent": ci_high,
                        "weighted_constraint_count_percent": 100 * weighted_points / weighted_denominator,
                        "strict_unverified_word_adjusted_solutions": strict_full,
                        "strict_unverified_word_adjusted_percent": 100 * strict_full / len(QUESTIONS),
                        "formally_valid_returned_words": valid_words, "returned_words": returned_words,
                        "word_form_precision_percent": 100 * valid_words / returned_words if returned_words else None,
                        "metric_caveat": "Semantic category membership is not independently adjudicated."})
    return detail, summary


def write_benchmark(detail: list[dict], summary: list[dict]) -> None:
    benchmark = ROOT / "data/benchmark"
    question_rows = [{"id": qid, "question_he": text,
                      "category_he": re.match(r"כתוב \d+\s+(.+?)\.", text).group(1),
                      **parse_rules(text)} for qid, text in QUESTIONS]
    (benchmark / "questions.json").write_text(json.dumps(question_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (benchmark / "questions_he.txt").write_text("\n".join(f"{qid}\t{text}" for qid, text in QUESTIONS) + "\n", encoding="utf-8")
    with (benchmark / "all_model_answers.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "question_he", "model", "answer_he", "response_supplied"])
        writer.writeheader()
        for qid, question in QUESTIONS:
            for model in ANSWERS:
                supplied = int(int(qid[1:]) <= MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS)))
                writer.writerow({"id": qid, "question_he": question, "model": model, "answer_he": ANSWERS[model][int(qid[1:]) - 1], "response_supplied": bool(supplied)})
    answer_rows = [{"id": qid, "question_he": question, "model": model,
                    "answer_he": ANSWERS[model][int(qid[1:]) - 1],
                    "response_supplied": bool(int(qid[1:]) <= MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS)))}
                   for qid, question in QUESTIONS for model in ANSWERS]
    (benchmark / "all_model_answers.json").write_text(json.dumps(answer_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "results/tables/question_scores.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = list(detail[0])
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(detail)
    with (ROOT / "results/tables/model_metrics.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = list(summary[0]); writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(summary)
    text = ["# Shared benchmark answers", "", "The current answer archive contains the latest supplied 20-question reference set and preserves separate runs as separate systems.", ""]
    for qid, question in QUESTIONS:
        text += [f"## {qid}", f"**שאלה:** {question}"]
        for model in ANSWERS:
            raw = ANSWERS[model][int(qid[1:]) - 1]
            supplied = int(qid[1:]) <= MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS))
            text.append(f"- **{model}:** {raw if raw != '-' else 'לא סופקה תשובה ברשומה'}" + ("" if supplied else " *(לא סופק במקור)*"))
        text.append("")
    (benchmark / "all_model_answers.md").write_text("\n".join(text), encoding="utf-8")
    txt = ["LEXISOLVER SHARED BENCHMARK — RAW RESPONSE TRANSCRIPTION", "", "Source: user-supplied final-answer transcript. Password-like demo strings were removed. Separate model runs remain separate.", ""]
    for qid, question in QUESTIONS:
        txt += [f"{qid} | {question}"]
        for model in ANSWERS:
            raw = ANSWERS[model][int(qid[1:]) - 1]
            supplied = int(qid[1:]) <= MODEL_SUBMITTED_QUESTION_COUNTS.get(model, len(QUESTIONS))
            txt.append(f"  MODEL={model} | ANSWER={raw if raw != '-' else '[NO RESPONSE IN SOURCE]'} | SUBMITTED={'yes' if supplied else 'no'}")
        txt.append("")
    (benchmark / "all_model_answers.txt").write_text("\n".join(txt), encoding="utf-8")


if __name__ == "__main__":
    details, metrics = evaluate()
    write_benchmark(details, metrics)
    out = ROOT / "results/tables/metrics_summary.json"
    out.write_text(json.dumps({"metric_definition": "Exact formal solution accuracy; same 20 prompts; 10 points per complete answer.", "models": metrics}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Scored", len(QUESTIONS), "questions x", len(ANSWERS), "models")
    for item in metrics:
        print(item["model"], f"{item['exact_formal_solutions']}/20 ({item['exact_solution_accuracy_percent']:.1f}%)", "weighted", f"{item['weighted_constraint_count_percent']:.1f}%")
