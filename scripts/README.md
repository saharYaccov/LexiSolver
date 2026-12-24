# 🛠️ Reproduction helpers

Run commands from the repository root with the project Python environment.

| Script | Purpose |
|---|---|
| `execute_notebooks.py` | Execute the maintained notebooks and save their outputs |
| `build_figures.py` | Rebuild English and Hebrew evaluation figures from recorded metrics |
| `build_reports.py` | Build the bilingual Word project reports |
| `verify_project.py` | Check key model, data, result, and notebook artifacts |
| `build_inventory.py` | Generate `documentation/file_inventory.md` with repository-relative paths and SHA-256 values |
| `create_notebooks.py` | Recreate maintained notebook sources from the project definitions |
| `render_pdfs.py` | Render the Word project reports to PDF with local LibreOffice |
| `update_check_notebook.py` | Adapt the archived check notebook to the maintained project layout |

To regenerate the inventory:

```bash
python scripts/build_inventory.py
```

To execute the maintained notebooks before rebuilding the main project reports:

```bash
python scripts/execute_notebooks.py
python scripts/build_reports.py
```

The training notebook keeps expensive retraining disabled by default. Running the evaluation and report workflows does not require a new Optuna search.
