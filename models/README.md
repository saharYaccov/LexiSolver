# Saved models

The selected checkpoints are `without_db/best.pt`, `with_db/best.pt`, and the targeted `targeted/best.pt`. All use the 12-layer, 10-head character Transformer architecture with width 160, feed-forward width 320, and a maximum of 64 character positions. Dropout differs between the selected checkpoints.

The base folder contains the common initialization and an earlier comparison checkpoint. The paired folder contains the with-database trial 1 checkpoint for the matched ablation. Load checkpoints through `code/demo.py` or `TransformerOperatorModel.load`. Training details and metrics are in `code/runs/` and `reports/`.
