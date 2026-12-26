"""Offline constraint answers using the local project lexicon only."""
from pathlib import Path
import sqlite3
import re
from chat_models import _request, _matches, _load_model, _value
def explicit_operator(clause):
    """Conservative rules for the supported Hebrew forms."""
    if re.search(r"אסור|לא\s+(?:תכיל|יכיל|מכילה|יכילו)|ללא", clause): return "not_contains"
    if re.search(r"מתחיל|תתחיל|הראשונה|פותחת|הפותחת", clause): return "starts_with"
    if re.search(r"מסתיי|תסתיי|האחרונה|מסיימת|המסיימת|נגמר", clause): return "ends_with"
    if re.search(r"לפחות|מינימום|לכל הפחות|לא פחות", clause): return "length_ge"
    if re.search(r"לכל היותר|מקסימום|לא יותר|עד\s+\d", clause): return "length_le"
    if re.search(r"בדיוק|שווה|באורך", clause): return "length_eq"
    if re.search(r"מכיל|תכיל|להכיל|כולל|תכלול|מופיע|מופיעה", clause): return "contains"
    raise ValueError("לא ניתן לאמת באופן עצמאי את האילוץ: " + clause)

def value_for(clause, op):
    if op.startswith("length_"):
        vals = re.findall(r"\d+", clause)
        if len(vals)!=1 or int(vals[0])<1: raise ValueError("נדרש ערך אורך יחיד.")
        return int(vals[0])
    vals = re.findall(r"(?:האות|באות|אות)\s+([א-ת])(?![א-ת])", clause)
    if len(vals)!=1: raise ValueError("נדרשת אות עברית אחת בכל אילוץ.")
    return vals[0]

def local_answer(question, code_dir, run_name, model_name):
    code_dir = Path(code_dir).resolve()
    checkpoint = code_dir / "runs" / run_name / model_name / "transformer_parser.pt"
    if not checkpoint.is_file():
        return {"status":"MISSING_MODEL", "words":[], "reason":str(checkpoint)}
    dbpath = code_dir.parent / "data" / "lexicon.sqlite"
    with sqlite3.connect(dbpath.as_uri()+"?mode=ro", uri=True) as conn:
        cats = dict(conn.execute("SELECT id,label FROM categories"))
        count, cat, clauses = _request(question, cats)
        candidates = conn.execute(
            "SELECT DISTINCT w.display,w.normalized FROM words w JOIN evidence e ON w.id=e.word_id "
            "WHERE e.category=? AND e.relation='project_label' ORDER BY w.normalized", (cat,)).fetchall()
    model = _load_model(str(checkpoint))
    constraints, predicted, interpretation = [], [], []
    for clause in clauses:
        op = explicit_operator(clause)
        val = value_for(clause, op)
        pred, confidence = model.predict(clause)
        model_val = _value(clause, pred)
        constraints.append((op, val))
        predicted.append((pred, model_val))
        interpretation.append({"clause":clause, "model_operator":pred,
                               "validated_operator":op, "confidence":confidence})
    ranked = []
    for display, norm in candidates:
        checks = [_matches(norm, op, val) for op, val in constraints]
        model_checks = [_matches(norm, op, val) for op, val in predicted]
        # Return only words that satisfy the explicit request and the model's parse.
        if all(checks) and all(model_checks):
            ranked.append({"word":display, "constraint_match_percent":100.0, "confidence_note":"Structural match only; local category is unverified"})
    ranked.sort(key=lambda r:r["word"])
    return {"status":"LOCAL_MATCH" if len(ranked)>=count else "INSUFFICIENT_LOCAL",
            "category":cats[cat], "requested_count":count, "returned_count":min(count,len(ranked)),
            "words":ranked[:count], "interpretation":interpretation,
            "category_evidence":"project_label (unverified)", "eligible_count":len(ranked)}

def show_local(question, code_dir, run_name, model_name):
    try:
        result = local_answer(question, code_dir, run_name, model_name)
    except (ValueError, FileNotFoundError, sqlite3.Error) as exc:
        print("בקשת הבהרה:", exc)
        return None
    print("מצב:", result["status"])
    if "category" in result:
        print("קטגוריה:", result["category"], "(לפי המילון המקומי)")
        print("כמות מבוקשת:", result["requested_count"], "| נמצאו:", result["returned_count"])
    for row in result["words"]:
        print(f'{row["word"]} ({row["constraint_match_percent"]:.0f}% התאמה לאילוצים)')
    if result.get("reason"): print(result["reason"])
    for item in result.get("interpretation", []):
        if item["model_operator"] != item["validated_operator"]:
            print("המודל והבדיקה המקומית חלוקים:", item["clause"])
    return result
