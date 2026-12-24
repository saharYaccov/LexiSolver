# 🎤 Presenting LexiSolver

**Course:** NLP Final Project · **Lecturer:** Dr. Rotem Dror · **Submitted by:** Sahar and Lior

This outline fits a 15-minute presentation. It separates what was measured from what remains uncertain.

1. **Task and definition (2 min):** Show a Hebrew request and define the formal goal. A result is correct only if it contains (k) words in the requested category and each word satisfies every character rule.
2. **Data and evidence (3 min):** Explain the 16,820-row SQL snapshot, shared Hebrew word data, Wikipedia/Wikidata evidence, and the filtered database subset. Clarify that project category labels and automated evidence are not independent human truth labels.
3. **Model and solver (3 min):** Describe the 12-layer, 10-head character Transformer as an operator classifier. Explain that the lexicon supplies candidate words and explicit checks verify spelling constraints.
4. **Held-out clause results (2 min):** Both checkpoints achieve 85.71% accuracy and macro F1 0.8571 on 112 original test clauses. The with-database model has lower cross-entropy (0.4724 vs 1.0416), while accuracy is tied.
5. **Answer comparisons (3 min):** Use [`model_answer_analysis/`](model_answer_analysis/README.md). External systems share one new 20-question set. LexiSolver v3/v4 answers use a different 20-question set, so these scores are separate and not a direct ranking.
6. **Limits and next steps (2 min):** Discuss template overlap in synthetic tests, rare-word/category ambiguity, small manually reviewed answer sets, and the need for a fixed common benchmark with exact model versions and repeated runs.

## Suggested live demo

Open [`../notebooks/02_model_demonstration.ipynb`](../notebooks/02_model_demonstration.ipynb) or run `python code/demo.py` from the repository root. No internet connection or API key is required for local inference once the dependencies and checkpoints are present.

## Core evaluation distinction

The original clause test measures operator classification. The answer review measures whether returned words satisfy category, count, and spelling constraints. These metrics answer different questions; do not merge them into one score.
