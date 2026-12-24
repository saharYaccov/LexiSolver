# 📈 Recomputed results

This folder stores the local operator-classification evaluation, question-level output, and paired-model comparisons.

- [`local/`](local/README.md) contains the current local model report and CSV outputs.
- [`check_models/`](check_models/README.md) contains results from the Tkinter/check-models workflow.
- `shared_comparison.json` records the earlier three-question answer review and offline-verifier ablation. It is retained as a historical result, not the current 20-question comparison.
- `verification.json` records local integrity checks.
- `training_smoke_summary.json` records one-trial, one-epoch CPU smoke runs. Temporary smoke-test checkpoints were discarded.

See the [current answer analysis](../documentation/model_answer_analysis/README.md) for the newly supplied external and LexiSolver answer sets. Those sets use different questions and are evaluated separately.
