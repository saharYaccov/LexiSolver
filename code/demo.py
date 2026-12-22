"""Load either or both saved models for an offline Hebrew demonstration."""
from project_paths import CODE, MODELS
from wiki_constraint import answer

NAMES = ("without_db", "with_db")

def ask(question, model_name=None):
    names = NAMES if model_name is None else (model_name,)
    if any(name not in NAMES for name in names):
        raise ValueError("Choose without_db or with_db")
    return {name: answer(question, CODE, "saved", name,
                        checkpoint=MODELS / name / "best.pt") for name in names}

def chat(question=None, model_name=None, verbose=False):
    def display(q):
        results = ask(q, model_name)
        for name, result in results.items():
            print(name, "—", result["status"])
            print(", ".join(w["word"] for w in result["words"]) or "אין מספיק מילים")
            if verbose:
                print(result)
        return results
    if question is not None:
        return display(question)
    while True:
        try:
            q = input("שאלה (exit ליציאה): ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("exit", "quit", "יציאה"):
            break
        if q:
            try:
                display(q)
            except ValueError as exc:
                print("נדרשת הבהרה:", exc)

if __name__ == "__main__":
    chat()

