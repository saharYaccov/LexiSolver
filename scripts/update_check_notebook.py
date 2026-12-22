"""Adapt the author's archived check notebook to the LexiSolver layout."""
from pathlib import Path
import nbformat as nb
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/"archive/notebooks/check_models.ipynb"
n=nb.read(source,as_version=4)
n.cells[1].source="""from pathlib import Path
import os, sys, json
cwd = Path.cwd().resolve()
project_dir = Path(os.environ["NLP_PROJECT_ROOT"]).resolve() if "NLP_PROJECT_ROOT" in os.environ else next(
    p for p in (cwd, *cwd.parents) if (p / "code/project_paths.py").is_file())
sys.path.insert(0, str(project_dir / "code"))
from evaluate_models import run_evaluation, CASES
check_dir = project_dir / "results/check_models"
print("פרויקט", project_dir)
print("תיקיית דוחות", check_dir)
for name in ("without_db", "with_db"):
    path = project_dir / "models" / name / "best.pt"
    if not path.is_file():
        raise FileNotFoundError(path)
    print(name, path)"""
n.cells[3].source="""for i, case in enumerate(CASES, 1):
    print(f"{i}. {case['question']}")"""
n.cells[5].source="""RECOMPUTE = True
if RECOMPUTE:
    report = run_evaluation(project_dir, check_dir, threads=8, cases=CASES)
else:
    report = json.loads((check_dir / "model_quality_report.json").read_text(encoding="utf8"))
print("נשמרו דוחות בתיקייה", check_dir)"""
n.cells[10].source="""## קובצי הפלט

הדוחות נשמרים ב־`results/check_models` תחת שורש הפרויקט. המילון וערכי האילוצים משותפים לשני המודלים. בדיקה זו משתמשת בתחזיות המפעילים של כל מודל לחיפוש המילים. בהדגמה הרגילה קיימת גם בדיקת הסכמה עם המנתח המפורש."""
n.cells[15].source="""# ממשק Tkinter מקומי להשוואת שני המודלים
try:
    import tkinter as tk
except ImportError:
    tk = None
from tk_compare import launch_ui, predict_question

# Test the same prediction logic without opening a window.
for label, result in predict_question(CASES[0]["question"]).items():
    print(label, result["words"])

RUN_UI = False  # Set to True on a desktop to open the window.
if RUN_UI and tk is None:
    raise RuntimeError("Tkinter is unavailable in this Python installation.")
if RUN_UI:
    launch_ui()
else:
    print("הממשק מוכן. להפעלה הגדירו RUN_UI = True או הריצו את code/tk_compare.py")"""
n.cells[16].cell_type="markdown"
n.cells[16].source="""הממשק פותח חלון מקומי ומאפשר בחירה או הקלדה של שאלה. כפתור השאלה מציג את תחזיות המפעילים וציוני הביטחון. סגירת החלון מחזירה את השליטה למחברת. בסביבה ללא תצוגה יש להשאיר את RUN_UI כבוי."""
n.cells[16].pop("outputs",None)
n.cells[16].pop("execution_count",None)
for c in n.cells:
    if c.cell_type=="code":
        c.outputs=[]
        c.execution_count=None
n.metadata["kernelspec"]={"display_name":"Python 3","language":"python","name":"python3"}
nb.write(n,ROOT/"notebooks/check_models.ipynb")

