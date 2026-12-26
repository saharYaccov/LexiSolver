# Evaluation Metrics — Hebrew CSP Project

The project has three distinct evaluation tracks. Their percentages have different units and must not be pooled or compared as if they were one test.

## 1. Manual LLM benchmark (human-labeled answer-level metric)

For each model-question row in `data/annotations/large_model_manual_review.csv`, `correct=1` means the user judged the complete response correct and `correct=0` means incorrect. The CSV label is the reference.

$$	ext{Manual Answer Accuracy}=rac{\sum_i y_i}{N_{\mathrm{labeled\ responses}}}	imes100$$

There are 20 rows (4 models × 5 questions), 17 labeled correct: **85.0%** overall. Per model: Gemini 2/5 = 40%; Qwen 5/5 = 100%; DeepSeek 5/5 = 100%; Meta AI 5/5 = 100%. This is complete-response accuracy on the small supplied prompt set, according to one annotator. It is not word-level accuracy, does not validate model versions, and does not demonstrate statistical generalization. No per-difficulty label is supplied; category-level summaries may be calculated from the five prompts, but have very small denominators.

## 2. Dedicated Transformer operator classification

The classifier chooses one of seven operator labels for a clause. On the original held-out operator test, the reported `accuracy` is the number of correctly classified clause rows divided by 112. `macro_f1` is the unweighted mean of per-class F1 over the seven classes. All three evaluated checkpoints report 0.8571 (85.7%) accuracy and macro-F1. This measures clause-operator classification, not whether a full answer contains the right words.

Reported test loss is cross-entropy on this same classification task: `without_db` 1.0416, `with_db` 0.4724, `new_targeted` 0.7660. Loss is not a percentage. Equal accuracy with different loss means confidence/error severity differs; it does not show a change in the number of correct classifications.

## 3. Transformer-driven end-to-end evaluation

The evaluation uses eight targeted questions. **Exact Solution Accuracy** counts a question only when the requested number of distinct words is returned and every word satisfies all formal constraints and accepted category evidence:

$$	ext{Exact Solution Accuracy}=rac{\#	ext{fully valid questions}}{\#	ext{evaluated questions}}	imes100$$

Observed: 2/8 = 25% for each checkpoint. The **Constraint Satisfaction Score (CSS)** is the satisfied formal constraints for requested word slots divided by all requested slots × constraints; missing slots receive zero and excess answers do not add points. Observed CSS is 31.37%. Partial rate is non-exact questions with some satisfied formal constraint: 25%; failure rate is questions with no satisfied formal constraint: 50%. Completion rate is the share returning the requested number: 25%. Semantic type-path accuracy is reported separately; evidence is Wikidata structured evidence, not human semantic validation.

The separate `targeted_solver_report.json` is an explicit parser and index/solver route. It reports 8/8 formal solutions and 3/8 with complete type-path evidence. This is not the Transformer-driven exact-solution result; it uses deterministic rules and lexical retrieval.

## 4. Not measured / interpretation

The current artifacts do not provide comparable LLM and dedicated-system outputs on the same manually rated test set, latency measurements, calibrated confidence, a multi-annotator agreement statistic, or a statistically powered broad benchmark. Do not claim a head-to-head winner from the existing percentages. “95% accuracy” is not established.
