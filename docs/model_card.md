# Model Card

## Identity

- **Selected run:** `retrained_csp_v2_full_12l_tpe`
- **Checkpoint:** `models/latest/transformer_parser.pt`
- **SHA-256:** `64e9fa77e607a6622ba656ca3b884c7e425ccbe095e4117a8cea4cf1ed6e4074`
- **Role:** seven-way clause-operator classifier used in a deterministic Hebrew constraint solver.
- **Training regime:** supervised from scratch; no next-character or pretrained language-model stage.

## Architecture

Character-level causal Transformer, 12 layers, width 160, 10 attention heads, feed-forward width 320, dropout 0.055146, max input length 64, 2,496,531 parameters. The classifier predicts `length_eq`, `length_ge`, `length_le`, `starts_with`, `ends_with`, `contains`, or `not_contains`.

The runtime wraps one atomic clause in `<c_start>` and `<c_stop>` markers. It parses the Hebrew question into a count, category, and explicit formal constraints, queries an evidence-bearing lexical index, intersects constraint-compatible sets, and returns up to the requested count. If fewer candidates are available, it returns `INSUFFICIENT_EVIDENCE`. The explicit parser controls search; the Transformer interpretation is exposed for diagnostics and agreement checks.

## Training and optimization

The saved metadata reports seed 42, CPU, four threads, 209.17 seconds, selected epoch 3 and trial 1. Optuna searched learning rate, weight decay, dropout, batch size, and balancing mode with a seeded TPE sampler. Four trials are recorded; the SQLite study has two completed and two pruned trials. The selected values are:

| Parameter | Value |
|---|---:|
| Learning rate | 0.0003027183 |
| Weight decay | 0.0006796578 |
| Dropout | 0.0551461 |
| Batch size | 32 |
| Balance | none |
| Epoch selected | 3 |

Selection used validation macro-F1 with validation cross-entropy as a 0.001 tie-break. Validation accuracy/macro-F1 are 1.0/1.0 with loss 0.002596. Held-out generated-clause accuracy/macro-F1 are 1.0/1.0 with loss 0.002897 over 214 clauses.

## Intended use and limits

The classifier is intended to identify formal constraint operators in Hebrew clause text. It does not know whether a word is a fruit, animal, plant, color, vegetable, or country and does not generate lexical answers. Semantic category decisions depend on the retrieval index and its source evidence. The fixed 20-question score (13/20 complete formal outputs) evaluates the complete retrieval/parser path, not this classifier alone.

The generated held-out clauses are not an independent evaluation of semantic word knowledge. Their distribution is derived from the project’s generated templates and lexical resources. The user-supplied 20-question benchmark is small, and model-provider versions/settings for external systems were not consistently recorded.

## Duplicate checkpoint audit

The selected TPE checkpoint and the checkpoint in `retrained_csp_v2_full_12l_random` have identical SHA-256 values. Only the selected TPE file is packaged. The duplicate hash does not establish independent weights or an architecture comparison between those two run labels.
