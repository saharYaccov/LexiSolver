# Presenting LexiSolver

A 15-minute presentation can follow this sequence.

1. **2 minutes** — Introduce the Hebrew word-puzzle task. Show the fruit question in the demonstration notebook and explain the three constraints.
2. **3 minutes** — Show the original SQL categories, Wikipedia evidence and shared word snapshot. Explain which extra words were used only by the with-DB model.
3. **3 minutes** — Explain the character Transformer in plain language. It predicts the type of each constraint. The search index retrieves words and checks their spelling. The demo abstains when the model and explicit parser disagree.
4. **3 minutes** — Show the comparison table and original operator metrics. Both local models achieve 85.71% accuracy. The with-DB selected checkpoint has lower cross-entropy.
5. **2 minutes** — Show the three shared questions and the recorded Gemini and Google AI answers. All four systems passed this small sample. Explain why the sample cannot establish broad superiority.
6. **2 minutes** — Discuss error types, missing evidence, synthetic templates and future evaluation. Explain the difference between a model confidence score and verified category membership.

Use the notebook at /Users/shryqb/Desktop/LexiSolver/notebooks/02_model_demonstration.ipynb for the live example. Use /Users/shryqb/Desktop/LexiSolver/documentation/comparison.md for the comparison table. No internet or API key is needed for the demonstration.

