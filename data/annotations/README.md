# Manual annotations

`large_model_manual_review.csv` is the user-provided manual review table, copied without edits from `check/large_model_manual_review.csv`. The original remains in `check/` for compatibility. Schema: `question_number`, `model`, `question`, `answer`, `correct`. `correct=1` means the user judged the full response correct; `correct=0` means incorrect. Do not overwrite these labels with automatic validation. The CSV contains 20 model-question rows: four models and five questions each.

`../raw/llm_responses/large_model_answers_original.txt` preserves the original prompt and response archive. See `../../check/review_large_model_answers.ipynb` for the interactive review notebook.
