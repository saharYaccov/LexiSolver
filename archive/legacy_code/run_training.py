"""Train one architecture on the bundled clauses."""
import argparse
import json
import time
from pathlib import Path
from training import train_transformer

ARCHITECTURES = {
    "12l_10h": dict(width=160, heads=10, layers=12, ff=320, dropout=0.1, max_len=64),
    "18l_16h": dict(width=256, heads=16, layers=18, ff=512, dropout=0.1, max_len=64),
    "8l_6h": dict(width=96, heads=6, layers=8, ff=192, dropout=0.1, max_len=64),
}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=ARCHITECTURES, required=True)
    p.add_argument("--out", type=Path, required=True, help="New output directory")
    p.add_argument("--epochs", type=int, default=60)
    p.add_argument("--lm-epochs", type=int, default=8)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--device", default="cpu")
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(f"Output already exists: {a.out}")
    a.out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    report = train_transformer(ARCHITECTURES[a.model], a.out / "transformer_parser.pt",
        a.out / "training.json", epochs=a.epochs, lm_epochs=a.lm_epochs,
        seed=a.seed, threads=a.threads, device=a.device)
    report["elapsed_seconds"] = time.monotonic() - start
    report["model_name"] = a.model
    (a.out / "training.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {a.out.resolve()}", flush=True)

if __name__ == "__main__":
    main()
