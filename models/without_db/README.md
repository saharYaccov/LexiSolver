# Without database augmentation

best.pt is the selected trial 1, epoch 3 checkpoint. Training used 4,326 examples from original clauses, shared HF-derived clauses and Wikipedia-derived synthetic clauses. The extra filtered SQL subset was excluded.

The original test accuracy is 85.71%, macro F1 is 0.8571 and loss is 1.0416. The synthetic Wikipedia test accuracy is 100%. See `code/runs/wiki_optuna_v3/` for its report, settings, parameters, and trial records.

