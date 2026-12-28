from pathlib import Path
import hashlib
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS = ROOT / "code" / "runs"
MODEL = REPORTS / "unused.npz"
def sources():
    return {"clause_examples": DATA / "clauses.csv", "lexicon": DATA / "words_categories.csv",
            "question_examples": DATA / "examples/train.jsonl"}
def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
