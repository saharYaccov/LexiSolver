# Source code

project_paths.py resolves absolute paths from the project root. demo.py provides the interactive demonstration. wiki_constraint.py parses explicit Hebrew constraints and searches the evidence index. chat_models.py contains shared parsing and matching helpers. The production parser checks model-predicted operators against explicit constraints. Search uses the predictions when they agree, and abstains on disagreement.

evaluate_models.py evaluates the saved classifiers using predicted operators. benchmark.py adds the recorded external comparison and offline verifier. train_wiki_optuna_v3.py trains without the extra database subset. train_wiki_optuna.py trains with it and replays reference candidates. evaluate_paired.py measures matched checkpoints. optuna_pipeline.py provides shared data and training utilities.

The collection and review scripts document how the evidence was gathered. They may contact external services if run. They were not run during local preparation.


tk_compare.py provides the optional Tkinter interface. It accepts a typed question or an example and shows both model answers. The question-mark buttons display operator predictions and confidence scores. Tkinter and a desktop display are required. Launch /Users/shryqb/Desktop/LexiSolver/code/tk_compare.py with Python.
