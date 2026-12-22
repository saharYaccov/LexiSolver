"""Compare completed runs. Rank by validation loss, never by test score."""
import argparse
import csv
import json
from pathlib import Path

def compare(root):
    rows = []
    for path in sorted(Path(root).glob("*/training.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        a, m = r["architecture"], r["metrics"]
        rows.append(dict(model=r.get("model_name", path.parent.name), layers=a["layers"],
            heads=a["heads"], width=a["width"], parameters=r["parameters"],
            best_epoch=r["best_epoch"], seed=r["seed"], val_loss=m["validation"]["loss"],
            val_accuracy=m["validation"]["accuracy"], test_accuracy=m["test"]["accuracy"],
            seconds=r.get("elapsed_seconds")))
    return sorted(rows, key=lambda r: r["val_loss"])

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    a = p.parse_args()
    rows = compare(a.root)
    if not rows:
        raise SystemExit("No completed runs found")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
