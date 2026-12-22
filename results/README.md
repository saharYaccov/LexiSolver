# Recomputed results

local contains the operator test report, metrics CSV and question outputs. shared_comparison.json contains the three shared questions, reviewed answers and offline verification ablation. The local evaluation was executed with eight CPU threads. Its elapsed time covers evaluation and model loading, not external service latency.

The external answers were supplied by the project author. Their versions and costs are unknown. See documentation/comparison.md for a readable comparison.


verification.json records local integrity checks. training_smoke_summary.json records a one-trial, one-epoch CPU smoke test of each training pipeline. These temporary test checkpoints were discarded. The released models remain unchanged.
