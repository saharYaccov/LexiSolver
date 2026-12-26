# Saved models

The selected checkpoints are `without_db/best.pt`, `with_db/best.pt`, and `targeted/best.pt`. All use the 12-layer, 10-head character Transformer architecture with width 160, feed-forward width 320, and a maximum of 64 character positions. Dropout differs between checkpoints.

Training details, selected parameters, and reports are kept beside each run in `code/runs/`. Use `python code/demo.py` for the local demonstration.
