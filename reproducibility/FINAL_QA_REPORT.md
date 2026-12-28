# Final package QA

## Scope

The package is built from the selected `retrained_csp_v2_full_12l_tpe` checkpoint and the final supplied 20-question response transcript. It is not a GitHub upload. The prior comparison notebook remains clearly labelled as a source/audit artifact and is not used as the full external-model roster.

## Data and score checks

- 20 fixed Hebrew questions were scored for LexiSolver and nine external model runs/variants.
- The final roster includes Gemini, two Meta AI Muse Spark 1.3 runs, Claude Sonnet 5.6, DeepSeek with and without DeepThink, GLM 5.3 Flash (Vibe), Perplexity, and Grok.
- DeepSeek without thinking has only Q01–Q09 in the supplied transcript. The other 11 rows are missing, shown as red in the heatmap, and counted as failures in its 30% lower-bound score.
- Score regeneration completed using `code/evaluate_benchmark.py`.
- Chart regeneration completed using `code/make_figures.py`; the heatmap contains 10 rows and 20 question columns.
- The selected model runner completed all 20 prompts using the included checkpoint and runtime lexical paths.

## Formal exact-solution results

| System | Correct | Accuracy | Supplied response coverage |
|---|---:|---:|---:|
| Claude Sonnet 5.6 | 18/20 | 90% | 20/20 |
| Meta AI Muse Spark 1.3 (run 1) | 17/20 | 85% | 20/20 |
| Meta AI Muse Spark 1.3 (run 2) | 16/20 | 80% | 20/20 |
| GLM 5.3 Flash (Vibe) | 16/20 | 80% | 20/20 |
| DeepSeek (DeepThink) | 15/20 | 75% | 20/20 |
| LexiSolver | 13/20 | 65% | 20/20 |
| Perplexity | 13/20 | 65% | 20/20 |
| Gemini | 8/20 | 40% | 20/20 |
| DeepSeek (no thinking; partial) | 6/20 | 30% lower bound | 9/20 |
| Grok | 6/20 | 30% | 20/20 |

The score enforces exact requested count, unique outputs, exact spelling-length rules, letter constraints, and the explicit invalid-form list. It does not constitute a complete independent semantic-category review. Green heatmap cells mean complete formal solutions; red cells mean incomplete, invalid, or missing responses.

## Rendering and file checks

- Hebrew and English Markdown reports, Word documents, and PDFs were generated.
- Every rendered page was visually reviewed. Model labels and constraint-count summaries no longer overlap. Tables keep rows intact, repeat header rows across pages, and include the six local evidence photos with source links.
- Both report appendices contain the complete Q01–Q20 prompt set.
- The raw supplied response transcript is preserved after removal of a demonstration-credential line. No actual credentials are included.
- Model checkpoint SHA-256: `64e9fa77e607a6622ba656ca3b884c7e425ccbe095e4117a8cea4cf1ed6e4074`.

## Remaining academic limit

The 20-prompt score is a small formal benchmark, not a large semantic gold evaluation. The course guideline’s empirical general-LLM improvement/ablation component is identified as pending; no result is invented for it.
