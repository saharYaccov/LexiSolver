"""Build supervised clause augmentation for the v2 CSP question corpus."""
from pathlib import Path
from optuna_pipeline import prepare

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    rows, counts = prepare(ROOT / "data", per_class=400, seed=42)
    print(f"Wrote {len(rows)} training clauses to data/hf_generated_train.csv")
    print("Per operator:", dict(counts))
