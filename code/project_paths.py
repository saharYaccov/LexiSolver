from pathlib import Path
import os
ROOT = Path(os.environ.get("NLP_PROJECT_ROOT", Path(__file__).resolve().parents[1])).expanduser().resolve()
CODE = ROOT / "code"
DATA = ROOT / "data"
MODELS = ROOT / "models"
RESULTS = ROOT / "results"
WIKI = ROOT / "wiki_word" / "wiki_word.json"
DATABASE = DATA / "lexicon.sqlite"
