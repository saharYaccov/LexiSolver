"""List project files with absolute paths and SHA-256 checksums."""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"documentation/file_inventory.md"
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()
def main():
    lines=["# Local file inventory","",
           "Paths are absolute on the machine where this inventory was generated. Rebuild it after moving the project.",
           "Temporary caches and this inventory itself are excluded.","",
           "| Absolute path | Bytes | SHA-256 |","|---|---:|---|"]
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p==OUT or any(x in {".cache",".venv","__pycache__",".ipynb_checkpoints",".git"} for x in p.parts):
            continue
        lines.append(f"| {p} | {p.stat().st_size} | {digest(p)} |")
    OUT.write_text("\n".join(lines)+"\n",encoding="utf8")
if __name__=="__main__":
    main()

