"""Build bilingual figures from actual saved evaluation and training records."""
from pathlib import Path
import sys
import json
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from bidi.algorithm import get_display

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "documentation" / "figures"
def read(path):
    return json.loads(path.read_text(encoding="utf8"))
def build():
    local = read(ROOT / "results/local/model_quality_report.json")
    shared = read(ROOT / "results/shared_comparison.json")
    tags = ("without_db", "with_db")
    settings = [read(ROOT / "experiments" / t / "settings.json") for t in tags]
    reports = [read(ROOT / "experiments" / t / "report.json") for t in tags]
    histories = [read(ROOT / "experiments" / t / ("trial_%03d.json" % r["best_trial"]))
                 for t, r in zip(tags, reports)]
    with (ROOT / "data/clauses.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for lang in ("en", "he"):
        he = lang == "he"
        def tr(en, heb):
            return get_display(heb) if he else en
        def finish(fig, name):
            folder = OUT / lang
            folder.mkdir(parents=True, exist_ok=True)
            fig.tight_layout()
            fig.savefig(folder / (name + ".png"), dpi=170, bbox_inches="tight")
            plt.close(fig)
        labels = [tr("Without DB", "ללא מסד"), tr("With DB", "עם מסד")]
        plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10})
        # Counts represent different kinds of examples and are labelled accordingly.
        fig, ax = plt.subplots(figsize=(7, 3.8))
        splits = ["train", "validation", "test"]
        original = [sum(r["split"] == s for r in rows) for s in splits]
        wiki = [settings[0]["wiki_words"][s] for s in splits]
        db = [settings[1]["verified_db_words"][s] for s in splits]
        x = list(range(3)); width=.25
        for offset, vals, label in [(-width, original, tr("Original clauses", "פסוקיות מקור")),
                                    (0, wiki, tr("Wiki words", "מילות ויקי")),
                                    (width, db, tr("DB words", "מילות מסד"))]:
            bars=ax.bar([i+offset for i in x], vals, width, label=label)
            ax.bar_label(bars, padding=2, fontsize=8)
        ax.set_xticks(x, [tr("Train","אימון"),tr("Validation","אימות"),tr("Test","בדיקה")])
        ax.set_ylabel(tr("Count","מספר")); ax.set_title(tr("Dataset splits","חלוקת הנתונים"))
        ax.legend(); finish(fig,"dataset_distribution")
        fig, axes = plt.subplots(1,2,figsize=(8,3.5))
        for ax, key, title in zip(axes, ("original","wiki"),
                                  [tr("Original clauses","פסוקיות מקור"),tr("Wiki templates","תבניות ויקי")]):
            for label, hist in zip(labels,histories):
                ax.plot([v["epoch"] for v in hist], [v["validation"][key]["loss"] for v in hist],
                        marker="o", label=label)
            ax.set_title(title); ax.set_xlabel(tr("Epoch","תקופת אימון"))
            ax.set_ylabel(tr("Validation loss","שגיאת אימות")); ax.legend()
        fig.suptitle(tr("Best-trial validation loss","שגיאת אימות בניסוי הנבחר"))
        finish(fig,"validation_loss")
        fig, ax=plt.subplots(figsize=(7,3.8))
        names=["Gemini","Google AI","without_db","with_db"]
        vals=[100*shared["models"][n]["exact_rate"] for n in names]
        bars=ax.bar([tr("Gemini","ג׳מיני"),"Google AI",*labels],vals,color=["#547b9b","#547b9b","#258376","#258376"])
        ax.bar_label(bars,fmt="%.0f%%",padding=3)
        ax.set_ylim(0,112); ax.set_ylabel(tr("Exact questions (%)","שאלות תקינות (%)"))
        ax.set_title(tr("Three shared questions","שלוש שאלות משותפות"))
        finish(fig,"accuracy_comparison")
        fig, ax=plt.subplots(figsize=(7,3.8))
        vals=[100*shared["models"][n]["valid_per_requested"] for n in names]
        bars=ax.bar([tr("Gemini","ג׳מיני"),"Google AI",*labels],vals,color="#258376")
        ax.bar_label(bars,fmt="%.0f%%",padding=3); ax.set_ylim(0,112)
        ax.set_ylabel(tr("Valid words / requested (%)","מילים תקינות מתוך המבוקשות (%)"))
        ax.set_title(tr("Constraint satisfaction: six words","עמידה באילוצים: שש מילים"))
        finish(fig,"constraint_satisfaction")
        fig, ax=plt.subplots(figsize=(7,3.8))
        ops=local["operators"]
        heb=["אורך שווה","אורך מזערי","אורך מרבי","מתחיל","מסתיים","מכיל","לא מכיל"]
        for j,(tag,label) in enumerate(zip(tags,labels)):
            m=local["models"][tag]["original_test"]["confusion_matrix"]
            errors=[sum(row)-row[i] for i,row in enumerate(m)]
            bars=ax.bar([i+(j-.5)*.35 for i in range(len(ops))],errors,.35,label=label)
            ax.bar_label(bars,padding=2,fontsize=8)
        ax.set_xticks(range(len(ops)),[tr(x,y) for x,y in zip(ops,heb)],rotation=25,ha="right")
        ax.set_ylabel(tr("Incorrect clauses","פסוקיות שגויות"))
        ax.set_title(tr("Original test errors by class","שגיאות לפי סוג במבחן המקורי"))
        ax.legend(); finish(fig,"error_analysis")
        fig, ax=plt.subplots(figsize=(7,3.8))
        vals=[100*local["models"][t]["original_test"]["accuracy"] for t in tags]
        bars=ax.bar(labels,vals,color="#258376",width=.5)
        ax.bar_label(bars,fmt="%.2f%%",padding=3); ax.set_ylim(0,110)
        ax.set_ylabel(tr("Clause accuracy (%)","דיוק פסוקיות (%)"))
        ax.set_title(tr("Original held-out test (112 clauses)","מבחן מקורי: 112 פסוקיות"))
        finish(fig,"performance_summary")
if __name__ == "__main__":
    build()

