# Evaluation Protocol

## Fixed benchmark

The benchmark has 20 unique prompts, Q01–Q20. It covers fruits (5), animals (5), colors (3), vegetables (3), countries (2), and plants (2). Constraint counts are 1 (5 questions), 2 (5), 3 (5), 4 (3), and 5 (2). All complete model transcripts use the same IDs and supplied question set; DeepSeek without thinking has only Q01–Q09 in its transcript.

## Primary metric

**Formal exact-solution accuracy** is the fraction of questions with exactly the requested number of unique answer words, all satisfying the question’s length and letter constraints, and without lexical forms explicitly marked invalid in the source comparison notebook. There is no partial credit. `1` means a complete formal answer; `0` means the answer is incomplete, absent, duplicated, or violates a checked rule.

The evaluation code uses Unicode code-point length on the Hebrew spelling supplied, without niqqud. It checks exact length, required first/last letters, required containment, and prohibited letters. The same fixed 20 prompts are the denominator for every row. Missing transcript rows are counted as 0 in the score and also reported separately as coverage.

## Secondary metrics

- **Constraint-count weighted score:** each complete answer receives `10 × number_of_constraints`; the denominator is the same maximum summed over all 20 questions. This is a question-level weighting, not a per-word micro-average.
- **Word-form precision:** formally valid returned words divided by all returned words. It does not penalize missing answers in the numerator’s denominator and is not the primary metric.
- **Strict unverified-word adjustment:** the notebook’s only explicit `UNVERIFIED` terms, אדריה and אפרור in LexiSolver Q07, are excluded. This yields 12/20 for LexiSolver. It is not a full semantic category audit.
- **Wilson 95% interval:** descriptive interval for each 20-item proportion. Because systems share prompts, overlapping intervals do not constitute a paired significance test.

## Semantic validity and interpretation

The official task definition requires category membership as well as formal constraints. The current stored comparison rubric does not contain human judgments for every word and answer. Therefore the headline numbers are labelled **formal** and must not be called fully human-verified semantic exact accuracy. The evidence index helps inspect rare terms but does not provide a gold decision for every output.

Question satisfiability is also not independently proven. A model response saying “no solution” is scored as not completing the requested word list in this benchmark. It should not be interpreted as proof that no valid lexical assignment exists.

## Heatmap

`results/figures/heatmap_exact_solutions.png` displays the primary binary result. Green means a complete formally valid answer under the source rubric; red means no complete valid answer (including no response, partial response, or formal/lexical error). The caption in both reports repeats the semantic verification limitation.

## Results and small-sample caution

Scores use 20 questions. One additional correct answer changes a score by 5 percentage points. The responses are paired by question, but model configuration metadata and complete prompts/settings are not available for every external provider. The results are descriptive and do not justify broad claims of statistical superiority or general language ability.
