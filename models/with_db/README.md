# With database augmentation

best.pt is the selected trial 3, epoch 4 checkpoint. Training used 4,648 examples, including the shared data and synthetic clauses from the filtered SQL subset.

The original test accuracy is 85.71%, macro F1 is 0.8571 and loss is 0.4724. Synthetic Wikipedia and database test accuracy are both 100%. These synthetic tests share template families with training. See `code/runs/wiki_optuna_v4/` for its report, settings, parameters, paired evaluation, and trial records.

