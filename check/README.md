# Checks and benchmark artifacts

`check_models.ipynb` runs the local model evaluation and records the eight-question diagnostic. `evaluate_models.py` contains evaluation logic. `large_modle_answer.txt` is the supplied prompt/response archive and `large_model_manual_review.csv` holds the human labels (1 correct, 0 incorrect). `review_large_model_answers.ipynb` supports interactive review. Reports in JSON/CSV correspond to distinct tracks; metric definitions are in `evaluation_metrics.md`. Notebook outputs have been cleared so no local machine paths are embedded.
