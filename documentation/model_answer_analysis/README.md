# 📊 Model answer analysis

This folder contains the latest supplied answer comparison. It preserves the two distinct test sets and does not combine their scores.

## 📁 Files

- [`Model_Answers_Comparison_EN.docx`](Model_Answers_Comparison_EN.docx) — English report with the external model answers, question-level results, local v3/v4 answers, charts, and limitations.
- [`Model_Answers_Comparison_HE.docx`](Model_Answers_Comparison_HE.docx) — matching Hebrew report with right-to-left tables.
- [`answer_analysis_plots.ipynb`](answer_analysis_plots.ipynb) — executed Python notebook using pandas, seaborn, and matplotlib. It creates validity bars, a question heatmap, difficulty-level curves, and a 3D descriptive plot.
- [`answer_data.json`](answer_data.json) — supplied prompts, final answers, requested counts, and the manual validity labels used by the notebook.
- [`figures/`](figures/) — Hebrew and English exports used by the reports.

## 📐 Metrics

For model (m) and question (q), the valid-item share is

\[
V_{m,q}=\frac{\text{manually accepted answer slots}_{m,q}}
{\text{requested answer slots}_{q}}.
\]

A question counts as fully correct only when all requested answer slots are accepted. External systems share one set of 20 questions and 55 requested answer slots. The LexiSolver v3/v4 results use a different set of 20 questions and 40 requested slots, so their scores are not directly comparable with the external scores.

## ⚠️ Review limits

The validity labels are a manual review of the supplied answers, not an independently annotated gold standard. Rare words and category membership can be ambiguous. Exact external model versions and decoding settings were not provided. Gemini and Google AI are listed as supplied labels; the available records do not prove they are separate model families.

Run the notebook from this folder with the project Python environment. It reads `answer_data.json` beside the notebook and saves figures under `figures/`.
