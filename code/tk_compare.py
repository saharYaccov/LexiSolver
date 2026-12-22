"""Local Tkinter comparison of the two saved constraint classifiers."""
from functools import lru_cache
from pathlib import Path
import sqlite3
from project_paths import ROOT, CODE, MODELS, DATABASE, WIKI
from lexical_csp.transformer import TransformerOperatorModel
from wiki_constraint import parse, index
from chat_models import _value

MODEL_PATHS = {
    "מודל ללא הרחבת מסד · v3": MODELS / "without_db/best.pt",
    "מודל עם הרחבת מסד · v4": MODELS / "with_db/best.pt",
}
EXAMPLES = [
    "כתוב 2 פירות. כל מילה באורך של לפחות 3 אותיות. כל מילה מכילה את האות ר.",
    "כתוב 2 חיות. כל מילה מתחילה באות כ. אסור למילה להכיל את האות ר.",
    "כתוב 2 צמחים. כל מילה באורך לכל היותר 6 אותיות. כל מילה מכילה את האות ל.",
    "כתוב 2 מקצועות. כל מילה מסתיימת באות ת. כל מילה מכילה את האות ד.",
    "כתוב 4 פירות. כל מילה באורך 4 אותיות. אסור למילה להכיל את האות י.",
]

@lru_cache(maxsize=1)
def resources():
    import torch
    torch.set_num_threads(8)
    with sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True) as db:
        categories = dict(db.execute("SELECT id, label FROM categories"))
    models = {name: TransformerOperatorModel.load(path, device="cpu")
              for name, path in MODEL_PATHS.items()}
    return categories, models, index(str(WIKI))

def predict_question(question):
    categories, models, idx = resources()
    count, category, clauses = parse(question, categories)
    results = {}
    for label, model in models.items():
        predictions, details = [], []
        for clause, expected_op, expected_value in clauses:
            op, confidence = model.predict(clause)
            value = _value(clause, op)
            predictions.append((clause, op, value))
            details.append({"clause": clause, "operator": op, "value": value,
                            "confidence": confidence, "expected": expected_op})
        results[label] = {"category": categories[category], "requested": count,
                          "words": idx.search(category, predictions)[:count],
                          "interpretation": details}
    return results

def launch_ui():
    import tkinter as tk
    from tkinter import ttk, messagebox
    bg, panel, fg, accent = "#101522", "#1A2333", "#F2F5FA", "#65D9E8"
    root = tk.Tk()
    root.title("השוואת מודלים")
    root.geometry("760x620")
    root.minsize(620, 500)
    root.configure(bg=bg)
    main = tk.Frame(root, bg=bg, padx=18, pady=16)
    main.pack(fill="both", expand=True)
    tk.Label(main, text="השוואת שני מודלים", bg=bg, fg=fg,
             font=("Arial", 18, "bold")).pack(anchor="e")
    tk.Label(main, text="בחרו שאלה או הקלידו שאלה מפורשת", bg=bg, fg="#AAB6C8",
             font=("Arial", 10)).pack(anchor="e", pady=(3, 12))
    question_var = tk.StringVar(value=EXAMPLES[0])
    box = ttk.Combobox(main, textvariable=question_var, values=EXAMPLES,
                       state="normal", justify="right", font=("Arial", 11))
    box.pack(fill="x", pady=(0, 10))
    results = tk.Frame(main, bg=bg)
    results.pack(fill="both", expand=True)

    def show_explanation(title, text):
        popup = tk.Toplevel(root)
        popup.title("פירוש השאלה")
        popup.configure(bg=panel)
        popup.geometry("500x300")
        tk.Label(popup, text=title, bg=panel, fg=accent,
                 font=("Arial", 12, "bold")).pack(anchor="e", padx=14, pady=(14, 8))
        tk.Label(popup, text=text, bg=panel, fg=fg, font=("Arial", 11),
                 justify="right", anchor="e", wraplength=460).pack(
                     fill="both", expand=True, padx=14, pady=8)
        tk.Button(popup, text="סגירה", command=popup.destroy).pack(anchor="e", padx=14, pady=(0, 12))

    def run_question():
        try:
            answers = predict_question(question_var.get().strip())
        except (ValueError, OSError) as exc:
            messagebox.showerror("שגיאה", str(exc))
            return
        for widget in results.winfo_children():
            widget.destroy()
        for label, result in answers.items():
            explanation = "\n\n".join(
                f"{p['clause']}\n{p['operator']} = {p['value']} · {p['confidence']:.1%}"
                for p in result["interpretation"])
            card = tk.Frame(results, bg=panel, padx=12, pady=10)
            card.pack(fill="x", pady=5)
            header = tk.Frame(card, bg=panel)
            header.pack(fill="x")
            tk.Label(header, text=label, bg=panel, fg=accent,
                     font=("Arial", 11, "bold")).pack(side="right")
            tk.Button(header, text="?", width=3,
                      command=lambda t=label, e=explanation: show_explanation(t, e),
                      bg="#080B10", fg="white", relief="flat").pack(side="left")
            text = ", ".join(result["words"]) or "לא נמצאו מילים מתאימות"
            tk.Label(card, text="תשובה: " + text, bg=panel, fg=fg,
                     font=("Arial", 13), justify="right", wraplength=650).pack(anchor="e", pady=(8, 0))
    tk.Button(main, text="שלח לשני המודלים", command=run_question,
              bg="#17374A", fg=accent, relief="flat", padx=16, pady=8,
              font=("Arial", 11, "bold")).pack(anchor="e", pady=(0, 8))
    root.mainloop()

if __name__ == "__main__":
    launch_ui()

