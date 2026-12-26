# Targeted checkpoint

`best.pt` is the targeted Optuna checkpoint added after the earlier `without_db` and `with_db` runs. It was evaluated on the same 112-clause operator-classification test at 85.71% accuracy and macro F1 0.8571 (cross-entropy 0.7660). On the separate eight-question targeted solver set, exact formal completion was 2/8 (25%); semantic type-path evidence covered 3/8. The checkpoint does not improve the measured exact completion rate over the earlier checkpoints. See `reports/English_Report.docx` and `check/targeted_solver_report.json` for details.
