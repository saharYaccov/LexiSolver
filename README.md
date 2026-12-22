# LexiSolver

LexiSolver answers Hebrew word puzzles by finding words that match a category and spelling constraints. For example, it can return two fruits containing ר, with at least five letters and no י.

## Start here

The project was prepared locally at /Users/shryqb/Desktop/LexiSolver. The absolute paths below describe the original local environment. The code resolves paths from the project root, so the folder can also be moved. Set NLP_PROJECT_ROOT to an absolute path if needed.

| Folder | Purpose |
|---|---|
| code | Model, search, training and evaluation code |
| data | Original SQL snapshot, clause splits and shared training data |
| wiki_word | Wikipedia and Wikidata evidence and search index |
| verified_db | Evidence-filtered words from the project database |
| models | Two final checkpoints, initialization and paired comparison checkpoint |
| experiments | Original Optuna reports, settings, trial histories and study databases |
| notebooks | Maintained notebooks with successful local execution outputs |
| results | Recomputed local evaluation and recorded external comparison |
| documentation | Academic reports, comparison, figures and user guidance |
| scripts | Notebook, figure and report generation tools |
| archive | Historical notebooks and retired code |

See paths.md for absolute local paths. Each folder has its own README.

## Install and run

Use a Python environment compatible with the versions in requirements.txt. The local verification used CPU inference. From a terminal on the prepared machine

    cd /Users/shryqb/Desktop/LexiSolver
    python3 -m venv /Users/shryqb/Desktop/LexiSolver/.venv
    /Users/shryqb/Desktop/LexiSolver/.venv/bin/python -m pip install -r /Users/shryqb/Desktop/LexiSolver/requirements.txt
    /Users/shryqb/Desktop/LexiSolver/.venv/bin/python /Users/shryqb/Desktop/LexiSolver/code/demo.py

Type a Hebrew request and enter exit to stop. Use explicit sentences for each constraint. A supported example is

    כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י.

Open notebooks with JupyterLab from the same environment. Run the maintained notebooks in numerical order. Notebook 01 evaluates both checkpoints and builds figures. Notebook 02 demonstrates the models. Notebook 03 shows training settings and leaves expensive retraining disabled by default.

## What the models learned

Both models are 12-layer, 10-head character Transformers that classify constraint operators. Both use original Hebrew clauses, a shared Hebrew word snapshot from Hugging Face, and synthetic examples based on Wikipedia words. The with_db model additionally uses a filtered subset of the project SQL corpus. The without_db model excludes that additional subset. The GitHub source credited by the project author is roni5604/hebrew-words-db, maintained by roni5604. The shared Hugging Face source is roni5604/hebrew-words. The available records do not prove that the SQL snapshot is identical to the GitHub repository.

| Held-out measure | Without DB | With DB |
|---|---:|---:|
| Original clause accuracy | 85.71% | 85.71% |
| Original clause macro F1 | 0.8571 | 0.8571 |
| Original clause cross-entropy | 1.0416 | 0.4724 |
| Synthetic Wikipedia accuracy | 100% | 100% |
| Three shared questions | 3/3 | 3/3 |
| Valid requested words on shared questions | 6/6 | 6/6 |

The original test contains 112 clauses. The three-question comparison is a small manual review, and the external systems were not tested on the 112 clause labels. The lower loss does not establish a general accuracy improvement. See documentation/comparison.md and the experiment reports for details.

## How to present the system

1. Show the question and explain its category, requested count and constraints.
2. Run the demonstration notebook or chat command and show both answers.
3. Explain that the production parser uses explicit rules and the Transformer reports diagnostic operator predictions. The separate evaluation path uses predicted operators to search.
4. Show the original test results and the three-question comparison with their different scopes.
5. Explain the evidence limits, especially category labels and the small external sample.

The returned words are checked against stored spelling and category evidence. Evidence is not a calibrated probability or independent human validation. The report explains remaining limitations and the assignment requirements that still need additional experiments.

## Reproduce

    /Users/shryqb/Desktop/LexiSolver/.venv/bin/python /Users/shryqb/Desktop/LexiSolver/scripts/execute_notebooks.py
    /Users/shryqb/Desktop/LexiSolver/.venv/bin/python /Users/shryqb/Desktop/LexiSolver/scripts/build_reports.py

The first command overwrites maintained notebook outputs and local evaluation figures. The second rebuilds the Word documents from the retained results. For a new training run, use notebook 03 and select a new output directory. Training is not required to load the saved checkpoints.

## Attribution and publication checks

Credit to roni5604 for the original Hebrew words repository identified by the author at https://github.com/roni5604/hebrew-words-db and the shared dataset at https://huggingface.co/datasets/roni5604/hebrew-words. The local dataset manifest records CC0 for the Hugging Face card. Wikipedia and Wikidata references are stored with evidence records. The SQL snapshot has project labels and a documented local Ollama Qwen3:14b update. The original prompts and full verification history are unavailable.

Before any future public release, confirm redistribution rights for the SQL snapshot and project-created data, check source attribution and review the reports. No license for the entire repository is asserted here. Historical notebook outputs retain their original paths for provenance.


Additional guides are at /Users/shryqb/Desktop/LexiSolver/documentation/presentation.md and /Users/shryqb/Desktop/LexiSolver/documentation/sources.md. Run scripts/verify_project.py to repeat the integrity checks. Both training pipelines also passed a one-trial, one-epoch CPU smoke test.

The updated check notebook is /Users/shryqb/Desktop/LexiSolver/notebooks/check_models.ipynb. Its optional Tkinter interface can also be opened with python3 /Users/shryqb/Desktop/LexiSolver/code/tk_compare.py. The expanded comparison is at /Users/shryqb/Desktop/LexiSolver/documentation/expanded_comparison.md.
