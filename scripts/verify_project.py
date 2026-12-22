"""Verify retained artifacts without network access or retraining."""
from pathlib import Path
import hashlib
import json
import sqlite3
import zipfile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()
def main():
    checks={}
    original=ROOT/"documentation/project_document/original"
    pdfs=list(original.glob("*.pdf"))
    checks["original_pdf_copies_identical"]=len(pdfs)==2 and len({digest(p) for p in pdfs})==1
    for p in (ROOT/"data").glob("*.sqlite"):
        with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as db:
            checks["sqlite_"+p.name]=db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    for p in sorted((ROOT/"notebooks").glob("*.ipynb")):
        n=json.loads(p.read_text())
        cells=[c for c in n["cells"] if c["cell_type"]=="code"]
        checks["executed_"+p.name]=bool(cells) and all(c.get("execution_count") is not None and
            not any(o.get("output_type")=="error" for o in c.get("outputs",[])) for c in cells)
    for tag in ("without_db","with_db"):
        p=ROOT/"models"/tag/"best.pt"
        checks["checkpoint_"+tag]=p.is_file() and p.stat().st_size>0
        settings=json.loads((ROOT/"experiments"/tag/"settings.json").read_text())
        checks["original_hash_"+tag]=digest(ROOT/"data/clauses.csv")==settings["original_sha256"]
        checks["wiki_hash_"+tag]=digest(ROOT/"wiki_word/wiki_word.json")==settings["wiki_sha256"]
        checks["hf_hash_"+tag]=digest(ROOT/"data/hf_generated_train.csv")==settings["hf_sha256"]
    settings=json.loads((ROOT/"experiments/with_db/settings.json").read_text())
    checks["database_hash"]=digest(ROOT/"verified_db/verified_db_words.json")==settings["verified_db_sha256"]
    for lang,folder in (("EN","english"),("HE","hebrew")):
        p=ROOT/"documentation/project_document"/folder/("Project_Document_Completed_"+lang+".docx")
        with zipfile.ZipFile(p) as z:
            xml=ET.fromstring(z.read("word/document.xml"))
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        checks["document_"+lang]=bool(xml.findall(".//w:p",ns))
        if lang=="HE":
            checks["hebrew_rtl"]=bool(xml.findall(".//w:bidi",ns)) and bool(xml.findall(".//w:rtl",ns))
    result={"checks":checks,"checkpoint_sha256":{tag:digest(ROOT/"models"/tag/"best.pt") for tag in ("without_db","with_db")},
            "all_passed":all(checks.values())}
    (ROOT/"results/verification.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result,indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)
if __name__=="__main__":
    main()

