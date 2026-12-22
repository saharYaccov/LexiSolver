"""Execute all maintained notebooks with the current Python kernel."""
from pathlib import Path
import os
import sys
import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
ROOT = Path(__file__).resolve().parents[1]
cache = ROOT / ".cache"
for d in ("tmp", "mpl", "jupyter", "ipython"):
    (cache / d).mkdir(parents=True, exist_ok=True)
os.environ.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(cache/"tmp"),
    MPLCONFIGDIR=str(cache/"mpl"), JUPYTER_CONFIG_DIR=str(cache/"jupyter"),
    JUPYTER_RUNTIME_DIR=str(cache/"jupyter"), IPYTHONDIR=str(cache/"ipython"))
for p in sorted((ROOT / "notebooks").glob("*.ipynb")):
    print("Executing", p.name, flush=True)
    notebook = nbformat.read(p, as_version=4)
    client = NotebookClient(notebook, timeout=300, kernel_name="python3",
                            resources={"metadata":{"path":str(ROOT)}})
    try:
        client.execute()
    finally:
        nbformat.write(notebook, p)
    print("Completed", p.name, flush=True)

