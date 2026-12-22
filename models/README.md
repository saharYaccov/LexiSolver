# Saved models

without_db/best.pt and with_db/best.pt are the two final trained checkpoints. Both use 12 layers, 10 heads, width 160, feed-forward width 320 and a maximum of 64 character positions. Dropout differs between the selected checkpoints.

The base folder contains the common initialization and an earlier comparison checkpoint. The paired folder contains the with-database trial 1 checkpoint for the matched ablation. Load the final checkpoints through code/demo.py or TransformerOperatorModel.load. Training details and metrics are in experiments.

