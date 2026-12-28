"""Interactive comparison of saved Hebrew constraint classifiers and a shared lexicon."""
from functools import lru_cache
from pathlib import Path
import re
import sqlite3
import torch

CODE_DIR = Path(__file__).resolve().parent
ALIASES = {
    "domain_animals": ["בעלי חיים", "שמות של בעלי חיים", "חיות", "חיה"],
    "domain_food": ["מזון", "אוכל", "מאכלים"],
    "domain_food_fruit": ["פירות", "פרי"],
    "domain_food_cakes": ["עוגות", "עוגה"],
    "domain_food_spices": ["תבלינים", "תבלין"],
    "domain_plants": ["צמחים", "צמח"],
    "domain_tech": ["טכנולוגיה"],
    "verbal_nouns_professions": ["מקצועות", "מקצוע"],
    "domain_colors": ["צבעים", "צבע", "גוונים", "גוון"],
    "domain_vegetables": ["ירקות", "ירק", "ירק מאכל"],
    "domain_countries": ["מדינות", "מדינה", "ארצות", "ארץ"],
}
NUMBERS = {"אחד": 1, "אחת": 1, "שני": 2, "שתי": 2, "שתיים": 2,
           "שלוש": 3, "שלושה": 3, "ארבע": 4, "ארבעה": 4,
           "חמש": 5, "חמישה": 5, "שש": 6, "שישה": 6,
           "שבע": 7, "שבעה": 7, "שמונה": 8, "תשע": 9, "תשעָה": 9, "עשר": 10, "עשרה": 10}

def _match_phrase(text, phrase):
    return re.search(r"(?<![א-ת])" + re.escape(phrase) + r"(?![א-ת])", text)

def _request(question, categories):
    if not question.strip():
        raise ValueError("יש להזין שאלה.")
    parts = [p.strip() for p in re.split(r"[.!?;,\n]+|\s+ו(?=כל\s+מילה|אסור\s|(?:אורך|אורכ(?:ה|ו|ם|ן))\s|אינה\s|אינו\s|אינם\s|אינן\s|המילה\s)", question.strip()) if p.strip()]
    if not parts:
        raise ValueError("השאלה ריקה.")
    # Also support a constraint attached to the first sentence.
    split = re.search(r"\s+(?=כל\s+מילה|אסור\s|באורך\s|שמתחיל|שמסתיי|שמכיל)", parts[0])
    if split:
        parts = [parts[0][:split.start()], parts[0][split.end():], *parts[1:]]
    head, clauses = parts[0], parts[1:]
    numbers = re.findall(r"(?<![א-ת\d])(\d+|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")(?![א-ת\d])", head)
    if len(numbers) != 1:
        raise ValueError("יש לציין כמות אחת במשפט הראשון.")
    count = int(numbers[0]) if numbers[0].isdigit() else NUMBERS[numbers[0]]
    if not 1 <= count <= 100:
        raise ValueError("הכמות צריכה להיות בין 1 ל־100.")
    matches = {cid for cid, label in categories.items()
               if any(_match_phrase(head, alias) for alias in [label, *ALIASES.get(cid, [])])}
    # Prefer a specific category when both it and a parent label occur.
    if len(matches) != 1:
        raise ValueError("יש לציין קטגוריה אחת שמופיעה במילון.")
    return count, matches.pop(), clauses

def _value(clause, op):
    nums = re.findall(r"(?<![א-ת\d])\d+(?![א-ת\d])", clause)
    letters = re.findall(r"(?:האות|באות|אות)\s+([א-ת])(?![א-ת])", clause)
    if op.startswith("length_"):
        if len(nums) != 1 or letters or int(nums[0]) < 1:
            raise ValueError(f"המודל חזה {op}, אך לא נמצא ערך אורך יחיד במשפט.")
        return int(nums[0])
    if len(letters) != 1 or nums:
        raise ValueError(f"המודל חזה {op}, אך לא נמצאה אות יחידה במשפט.")
    return letters[0]

def _matches(word, op, value):
    if op == "length_eq": return len(word) == value
    if op == "length_ge": return len(word) >= value
    if op == "length_le": return len(word) <= value
    if op == "starts_with": return word.startswith(value)
    if op == "ends_with": return word.endswith(value)
    if op == "contains": return value in word
    if op == "not_contains": return value not in word
    raise ValueError(f"Unknown operator: {op}")

@lru_cache(maxsize=2)
def _load_model(checkpoint):
    from lexical_csp.transformer import TransformerOperatorModel
    return TransformerOperatorModel.load(Path(checkpoint), device="cpu")

def compare_question(question, code_dir=None, run_name="comparison_seed42"):
    code_dir = Path(code_dir or CODE_DIR).resolve()
    db = code_dir.parent / "data" / "lexicon.sqlite"
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
        categories = dict(conn.execute("SELECT id, label FROM categories"))
        count, category, clauses = _request(question, categories)
        candidates = conn.execute(
            "SELECT DISTINCT w.display, w.normalized FROM words w JOIN evidence e ON w.id=e.word_id "
            "WHERE e.category=? AND e.relation='project_label' ORDER BY w.normalized",
            (category,)).fetchall()
    results = {}
    for name in ("12l_10h", "18l_16h"):
        checkpoint = code_dir / "runs" / run_name / name / "transformer_parser.pt"
        if not checkpoint.is_file():
            results[name] = {"status": "MISSING_MODEL", "path": str(checkpoint)}
            continue
        model = _load_model(str(checkpoint))
        predictions = []
        try:
            for clause in clauses:
                op, confidence = model.predict(clause)
                value = _value(clause, op)
                predictions.append({"clause": clause, "operator": op, "value": value,
                                    "confidence": round(confidence, 4)})
            words = [display for display, norm in candidates
                     if all(_matches(norm, p["operator"], p["value"]) for p in predictions)]
            results[name] = {"status": "SAT" if len(words) >= count else "UNKNOWN",
                             "category": categories[category], "interpretation": predictions,
                             "words": words[:count] if len(words) >= count else [],
                             "eligible_count": len(words)}
        except ValueError as exc:
            results[name] = {"status": "CLARIFICATION", "interpretation": predictions, "reason": str(exc)}
    return results

def chat(question=None, run_name="comparison_seed42"):
    """chat() starts a loop; chat('...') compares one question."""
    def show(q):
        try:
            results = compare_question(q, run_name=run_name)
            for name, result in results.items():
                print(f"\n=== {name} ===")
                print("מצב:", result["status"])
                if "category" in result:
                    print("קטגוריה:", result["category"])
                for p in result.get("interpretation", []):
                    print(f'  {p["clause"]} → {p["operator"]}({p["value"]})  [{p["confidence"]:.3f}]')
                if "words" in result:
                    print("תשובה:", ", ".join(result["words"]) or "אין מספיק מילים לפי הפירוש")
                if "reason" in result: print(result["reason"])
                if "path" in result: print(result["path"])
            return results
        except ValueError as exc:
            print("בקשת הבהרה:", exc)
            return None
    if question is not None:
        return show(question)
    print("הקלד שאלת אילוצים. יציאה באמצעות exit.")
    while True:
        try:
            q = input("שאלה: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"exit", "quit", "יציאה"}:
            break
        if q:
            show(q)
