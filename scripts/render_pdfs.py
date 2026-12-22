"""Render the Word reports to PDF using a local LibreOffice installation."""
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    binary=shutil.which("soffice")
    if not binary:
        candidate=Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
        if candidate.is_file():
            binary=str(candidate)
    if not binary:
        raise SystemExit("Install LibreOffice or put soffice on PATH.")
    profile=ROOT/".cache/lo_profile"
    profile.mkdir(parents=True,exist_ok=True)
    for lang,folder in (("EN","english"),("HE","hebrew")):
        dest=ROOT/"documentation/project_document"/folder
        source=dest/("Project_Document_Completed_"+lang+".docx")
        subprocess.run([binary,"-env:UserInstallation="+profile.as_uri(),"--headless",
                        "--convert-to","pdf","--outdir",str(dest),str(source)],check=True)
if __name__=="__main__":
    main()

