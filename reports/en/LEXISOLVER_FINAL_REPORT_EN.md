# LexiSolver: Hebrew Constraint Satisfaction with a Character-Level Classifier and Evidence-Aware Retrieval

**NLP Final Project | Academic year 2026–2027**  
**Lecturer:** Dr. Rotem Dror (confirm official listing)  
**Students:** Sahar and Lior (full surnames to confirm)  
**Institution / course number:** [TO BE CONFIRMED]

## Abstract

This project evaluates Hebrew word-list prompts that combine semantic categories, character-level constraints, and an exact output count. The selected dedicated model is a 12-layer character-level causal Transformer trained from scratch to classify seven constraint operators. The complete LexiSolver path also parses Hebrew instructions, retrieves candidates from an evidence-bearing local lexical index, intersects constraint-specific sets, and checks formal predicates. It does not generate answer words with the Transformer.

The fixed benchmark contains 20 questions and responses from LexiSolver and nine external runs or variants. Under the reproducible formal exact-solution rubric, LexiSolver completes 13/20 questions (65%). Claude Sonnet 5.6 completes 18/20 (90%), and the strongest Meta AI run completes 17/20 (85%). This score checks answer count and character constraints; category membership has not been independently adjudicated for every word. A separate generated-clause test reports 100% operator accuracy and macro-F1 on 214 examples, which must not be confused with end-to-end answer accuracy. The supplied transcript for DeepSeek without thinking contains only Q01–Q09 and is reported as incomplete.

## 1. Introduction

Exact Hebrew word constraints are easy to state but unforgiving: every returned word must have the requested spelling length, satisfy positive and negative letter conditions, belong to a semantic category, and appear in the requested quantity. A single violating word or a short list makes the whole answer incomplete. This makes the task suitable for objective checking, while the semantic category introduces a separate lexical-knowledge requirement.

The project’s evidence supports a narrow conclusion. The dedicated classifier learns operator labels well on generated held-out clauses, and the full retrieval-based solver returns complete formal outputs for 13 of the 20 benchmark prompts. Several general-purpose models score higher on this small sample. The result does not establish broad superiority for any system.

## 2. Research problem

Can a Hebrew constraint solver identify formal character requirements and return a complete set of semantically relevant words? The challenge has two parts: parsing constraints over Hebrew characters and having enough well-supported candidates in each category. Character-level correctness does not guarantee category correctness, and lexical evidence does not guarantee the corpus contains enough candidates.

## 3. Objectives and research questions

1. Measure complete formal compliance for the dedicated solver and supplied general-purpose model outputs on one fixed 20-question set.
2. Document the architecture, training procedure, data sources, and limits of the selected TPE checkpoint.
3. Describe a retrieval-and-validation improvement for general-purpose LLMs and identify what experiment remains necessary to establish it.
4. Analyze failure types: wrong character conditions, incomplete lists, missing evidence, and uncertain category membership.

## 4. Related work

Instruction-following benchmarks such as IFEval, FollowBench, and InFoBench emphasize objectively verifiable requirements and decomposition of complex instructions. SIFo studies sequential constraints, while M-IFEval shows why multilingual evaluation cannot be inferred from English-only results. These works motivate fixed prompts, explicit criteria, and separate coverage reporting. They also show that aggregate response quality can hide individual constraint failures.

Character-based models such as CANINE and byte-level ByT5 avoid relying solely on subword boundaries. Byte-level semantic parsing across 51 languages provides multilingual context. LexiSolver uses a smaller character-level classifier for a narrower operator-label task; it does not reproduce the scale or pretraining of those systems. CharBench’s character-level focus is directly relevant to letter counting, though this project’s benchmark is too small to support broad conclusions.

Logic-LM demonstrates a hybrid design in which language-model interpretation is paired with symbolic solvers. LexiSolver shares the general idea of separating linguistic interpretation from deterministic constraints, but the implemented path is a dedicated parser and lexical retrieval system rather than a wrapper that improves an external LLM. CheckList motivates test slices and behavioral error analysis; ProofWriter provides a related example of explicit reasoning evaluation. The 13 sources are listed in Section 23.

## 5. Task definition

An input specifies a category, an integer count, and one to five constraints per word. Constraints cover exact length, first letter, last letter, required letters, and excluded letters. A complete formal answer contains exactly the requested number of unique words, and each word satisfies every stated character condition. A semantic exact answer additionally requires each word to belong to the requested category. The benchmark score reported here validates the formal portion and preserves a caveat for semantic verification.

## 6. Dataset construction

The evaluation set contains 20 fixed prompts: five fruit questions, five animal questions, three color questions, three vegetable questions, two country questions, and two plant questions. Constraint counts are five questions each at one, two, and three constraints; three at four constraints; and two at five constraints. The exact Hebrew prompts are reproduced in Appendix A and in `data/benchmark/questions_he.txt`.

The training corpus has 1,000 generated questions for training, 100 for validation, and 100 for testing. A further 2,800 synthetic clauses (400 per operator class) were constructed with words from a 67,008-row Hebrew word-list snapshot. The word list supplies lexical contexts, not semantic labels. Runtime retrieval uses a project SQLite snapshot, accepted Wikipedia/Wikidata records, and 1,236 selected semantic-lexicon records, including Academy terminology. Full Academy articles were not used as Transformer pretraining text. The precise source and split caveats are in `docs/dataset_documentation.md`.

The 20-question benchmark is separate from the generated 100-question test split. The artifacts do not prove that no lexical or template patterns overlap. External model outputs were collected from the supplied final transcript. Product versions, prompt settings, dates, provider routes, and sampling parameters are incomplete. Two Meta AI runs are kept separate. DeepSeek with and without DeepThink are separate entries; the no-thinking transcript is missing Q10–Q20.

## 7. Hebrew processing challenges

Hebrew words are written right-to-left, and exact counting must use the supplied spelling without niqqud. Final letters count as ordinary letters. A plausible-looking substring or a repeated form can still violate length or category. Transliteration and spelling variants can change counts. Rare species and plant names need source review, and a title or image alone may not prove that the exact Hebrew spelling belongs to the requested category.

## 8. Evaluation methodology

The primary metric is formal exact-solution accuracy:

`number of complete formally valid answers / 20 × 100`.

There is no partial credit. Duplicates, wrong counts, absent answers, or any word failing a checked character condition receive zero for that question. Unicode code-point length is used. The scoring code retains the comparison notebook’s explicit invalid-form exclusions. The secondary constraint-count-weighted score gives a fully correct question `10 × its constraint count`; this is not a per-word constraint micro-average. Word-form precision is valid returned words divided by returned words and can conceal missing answers, so it is secondary.

Wilson 95% intervals are descriptive only. At n=20, one item changes the estimate by five points; model comparisons are paired by prompt and no paired significance test is claimed. Semantic category membership remains unreviewed for many model words, so the primary table is explicitly labelled formal.

## 9. LLM baseline experiments

Nine external model runs or variants are included: Gemini; Meta AI Muse Spark 1.3 run 1; Meta AI Muse Spark 1.3 run 2; Claude Sonnet 5.6; DeepSeek without thinking (partial transcript); DeepSeek with DeepThink; GLM 5.3 Flash (Vibe); Perplexity; and Grok. They are compared with LexiSolver on Q01–Q20. The source transcript provides outputs but lacks complete, independently verifiable configuration details for every provider. These are archived responses, not fresh reruns in a controlled API environment.

Typical observed errors include correct-looking words with the wrong length, a response with fewer words than requested, orthographic or category ambiguity, and unsupported claims that a list meets all constraints. Some models explicitly state that they could not find a complete answer. The exact per-question outputs are in `data/benchmark/all_model_answers.csv` and `.txt`.

## 10. Dedicated model architecture

The selected checkpoint is `retrained_csp_v2_full_12l_tpe/transformer_parser.pt` (9.6 MB; SHA-256 in `models/latest/model_manifest.json`). It has 12 causal Transformer layers, width 160, 10 heads, feed-forward width 320, maximum input length 64, dropout 0.055146, and 2,496,531 parameters. Character sequences are wrapped in `<c_start>` and `<c_stop>` markers. The classifier outputs one of seven constraint operators: exact/minimum/maximum length, starts with, ends with, contains, or not contains.

The inference system uses an explicit Hebrew parser and evidence-aware lexical index. The parser’s formal constraints control retrieval; the model’s predicted operator is diagnostic in this code path. The network does not produce fruit/animal names. This distinction matters when interpreting the 20-question solver result.

## 11. Model training and optimization

Training is supervised from scratch with no next-character pretraining. The recorded run used seed 42, CPU, four threads, and 209.17 seconds. Optuna used a seeded TPE sampler and four trials; two were completed and two pruned. Trial 1, epoch 3 was selected by validation macro-F1 with cross-entropy as a 0.001 tie-break. Selected values: learning rate 0.0003027183, weight decay 0.0006796578, dropout 0.0551461, batch size 32, and no class balancing.

Validation accuracy and macro-F1 are both 1.0 (loss 0.002596). The generated held-out clause split has 214 clauses, accuracy and macro-F1 of 1.0 (loss 0.002897). This set comes from project-generated operator examples and does not independently test category semantics or the full answer pipeline.

## 12. Improved LLM / proposed improvement

The current project includes deterministic constraint parsing, lexical retrieval, and post-retrieval formal checks. It does **not** contain a demonstrated adapter that calls one of the external general-purpose LLMs and improves its benchmark output. It also has no matched before/after experiment or ablation. Therefore Part 3 is not experimentally complete.

A testable next method is to ask an LLM for candidate words, pass each candidate through the lexical evidence index and deterministic character validator, and then ask for replacements only when the candidate set is short. Required comparisons are (a) original LLM output, (b) output with retrieval, (c) output with retrieval plus validator, and (d) an ablation without lexical evidence, all on the same prompts. API calls, cost, model/version, exact prompt, and rejected candidates should be logged. No result is claimed until that experiment is run.

## 13. Experimental setup

All score files use the 20 fixed IDs. The selected solver output is preserved from `final_check.py` as a sanitized JSON file. External outputs come from the latest supplied response transcript. The scorer writes per-question records and a model summary; the figure builder uses the same score CSV. No internet call is required to reproduce the local score and graphs. A clean environment and commands are described in `code/README.md`.

## 14. Results

| System | Full formal solutions | Accuracy | Wilson 95% interval | Weighted score | Transcript coverage |
|---|---:|---:|---:|---:|---:|
| Claude Sonnet 5.6 | 18/20 | 90% | 69.9–97.2% | 82.7% | 20/20 |
| Meta AI Muse Spark 1.3 (run 1) | 17/20 | 85% | 64.0–94.8% | 76.9% | 20/20 |
| Meta AI Muse Spark 1.3 (run 2) | 16/20 | 80% | 58.4–91.9% | 71.2% | 20/20 |
| GLM 5.3 Flash (Vibe) | 16/20 | 80% | 58.4–91.9% | 67.3% | 20/20 |
| DeepSeek (DeepThink) | 15/20 | 75% | 53.1–88.8% | 67.3% | 20/20 |
| LexiSolver | 13/20 | 65% | 43.3–81.9% | 50.0% | 20/20 |
| Perplexity | 13/20 | 65% | 43.3–81.9% | 50.0% | 20/20 |
| Gemini | 8/20 | 40% | 21.9–61.3% | 25.0% | 20/20 |
| DeepSeek (no thinking; partial) | 6/20 | 30%* | 14.5–51.9%* | 17.3%* | 9/20 |
| Grok | 6/20 | 30% | 14.5–51.9% | 17.3% | 20/20 |

*For the partial DeepSeek run, missing Q10–Q20 count as failures, so 30% is a lower bound rather than a complete-run estimate.*  
**Table 1. Formal exact-solution results on the shared 20-question benchmark.**

![Exact formal solution heatmap](../../results/figures/heatmap_exact_solutions.png)

**Figure 1. Green indicates a complete answer under the formal scoring rubric; red indicates an incomplete or invalid response. Semantic category membership is not independently confirmed for every word.**

![Overall score comparison](../../results/figures/model_accuracy_overview.png)

**Figure 2. Formal exact-solution accuracy by system.**

![Score by number of constraints](../../results/figures/accuracy_by_constraints.png)

**Figure 3. Mean formal exact-solution accuracy across the ten systems by constraint-count slice. Missing DeepSeek no-thinking outputs count as failures; the heatmap preserves per-system results.**

## 15. Comparative analysis

Claude and the first Meta AI run lead this particular formal comparison. The two Meta runs differ by one complete answer. LexiSolver is tied with Perplexity at 65%, below the strongest external runs and above Gemini, Grok, and the incomplete no-thinking DeepSeek transcript. These rankings describe only this small response set. The confidence intervals are broad, and no claim of statistically significant difference is made.

LexiSolver’s 100% operator-classification result and 65% solver result measure different units and tasks. The former is an operator label on generated clauses; the latter is complete word-list output from parser-plus-index retrieval. Reporting one as the other would be misleading.

## 16. Error analysis

The primary failure patterns are too few candidates or no answer, one or more words violating character conditions, and rare or morphological forms whose semantic category is unclear. Exact length is especially brittle in Hebrew because spelling variants and inflection change the count. For retrieval, a zero-candidate result may reflect index coverage rather than proof of impossibility. For external systems, a self-reported note that a word meets a condition is not a substitute for counting and checking the submitted spelling.

Question-level outcomes and returned words are retained in the CSV; the table makes partial answers visible even though the primary metric awards zero. The current evaluation has not established that every red case is semantically impossible or that every green cell is category-correct.

## 17. Lexical evidence and word verification

Six less familiar LexiSolver outputs are linked to public references and licensed illustrative photographs. The images aid identification; they do not prove that the exact Hebrew term belongs to a category. In particular, the Academy terminology result for שופרית maps to *Hedypnois*, while horticultural sources also use שופרית/סרקניה for *Sarracenia*. The LexiSolver answer’s intended sense therefore needs review. The exact spelling אדריה was marked unverified in the source notebook; the related *Somateria* image is not proof of that Hebrew spelling.

| Term | Question | Evidence note | Image/source |
|---|---|---|---|
| אדריה | Q07 | Exact spelling not independently verified; related taxon is *Somateria* (Hebrew page title uses אדרית) | [`somateria.jpg`](../../assets/evidence/somateria.jpg) · [Hebrew article](https://he.wikipedia.org/wiki/אדרית) · [Commons file](https://commons.wikimedia.org/wiki/File:Somateria_mollissima.jpg) |
| אפרור | Q07 | Haifa Zoo identifies אפרור אפריקני as *Psittacus erithacus* | [`psittacus.jpg`](../../assets/evidence/psittacus.jpg) · [Haifa Zoo](https://www.haifazoo.co.il/animal/אפרור-אפריקני-גאקו/) · [Commons file](https://commons.wikimedia.org/wiki/File:Psittacus_erithacus_.jpg) |
| ארגוס | Q07 | Commons species gallery lists Hebrew name ארגוס גדול for *Argusianus argus* | [`argusianus.jpg`](../../assets/evidence/argusianus.jpg) · [Commons taxonomy](https://commons.wikimedia.org/wiki/Argusianus_argus) · [photo file](https://commons.wikimedia.org/wiki/File:Argusianus_argus_argus_(linnaeus).jpg) |
| שופרית | Q10 | Academy entry gives שופרית for *Hedypnois*; another horticultural usage applies it to *Sarracenia*. Sense is ambiguous here. | [`sarracenia_purpurea.jpg`](../../assets/evidence/sarracenia_purpurea.jpg) · [Academy term](https://terms.hebrew-academy.org.il/munnah/44313_1/שׁוֹפָרִית) · [Commons file](https://commons.wikimedia.org/wiki/File:Sarracenia_purpurea.jpg) |
| שלהבית | Q10 | KKL identifies several *Phlomis* species by names beginning שלהבית | [`phlomis.jpg`](../../assets/evidence/phlomis.jpg) · [KKL species entry](https://www.kkl.org.il/wild-flower/plants/572.aspx) · [Commons file](https://commons.wikimedia.org/wiki/File:Phlomis_fruticosa.jpg) |
| ארנריה | Q18 | Academy terminology dictionary lists אָרֵנַרְיָה / *Arenaria* | [`arenaria.jpg`](../../assets/evidence/arenaria.jpg) · [Academy entry](https://terms.hebrew-academy.org.il/munnah/43816_1/אָרֵנַרְיָה) · [Commons file](https://commons.wikimedia.org/wiki/File:20190429Arenaria_serpyllifolia.jpg) |

**Table 2. Evidence and photo references for six less familiar LexiSolver terms.**

## 18. Discussion

The experiments show that an operator classifier can fit a constrained clause-label task very well on generated held-out examples, while the complete solver remains limited by lexical coverage and answer completeness on a separate 20-question set. The external models also make count and spelling mistakes, but several score higher than the dedicated system. This suggests that improving the operator classifier alone is not enough: candidate coverage, category validation, and a transparent abstention policy matter.

The data sources have distinct roles. Synthetic clauses support operator learning; the HF word list supplies strings for augmentation; project and public lexical records supply retrieval candidates; the benchmark responses supply evaluation outputs. No experiment isolates one data source as the cause of the observed answer score. Future work should use a human-reviewed category lexicon and a larger, fixed, independently checked question set.

## 19. Limitations

The benchmark contains 20 prompts. External model settings and exact version metadata are incomplete. The no-thinking DeepSeek transcript is partial. Semantic category membership and question satisfiability have not been independently audited for every item. The source comparison notebook’s lexical exclusions are limited and do not constitute a complete gold lexicon. The training test is synthetic and shares project resources. No external-LLM improvement experiment, cost record, or ablation is present. The course metadata lacks full student names, institution, and course number.

## 20. Threats to validity

**Construct validity:** formal rules are reproducible, but category truth is not fully measured. **Internal validity:** model generations may differ in provider version, prompt, and sampling configuration. **External validity:** a 20-question set cannot represent general Hebrew CSP behavior. **Data validity:** project labels and candidate evidence may contain omissions or mistakes. **Selection validity:** the notebook’s invalid-form list is manually curated and incomplete. **Statistical validity:** estimates have wide intervals and are not paired significance tests.

## 21. Conclusion and future work

LexiSolver combines a from-scratch character-level operator classifier with explicit Hebrew parsing and evidence-aware retrieval. The selected system returns 13 complete formal solutions out of 20. The strongest supplied external run returns 18/20. The model’s 100% generated-clause operator score does not imply 100% answer accuracy or semantic understanding.

Next steps are to independently adjudicate category membership and satisfiability, expand the benchmark with a fixed held-out set, recover external model configuration details, and implement a matched LLM-plus-retrieval-plus-validator experiment with ablations and cost tracking. Until then, Part 3 remains a proposal rather than a measured improvement.

## 22. Academic AI-use disclosure

OpenAI Codex (GPT‑6) assisted with code inspection and organization, reproducible scoring and graph scripts, and report drafting/editing. OpenAI web search supported source discovery and verification. The external model responses in the benchmark were supplied as observed outputs and evaluated as systems; they were not used as automatic ground-truth annotations. The authors remain responsible for checking names, sources, category labels, and all results before submission.

## 23. References

See [`references/BIBLIOGRAPHY.md`](../../references/BIBLIOGRAPHY.md) for 13 full source entries and links, grouped by theme. The list includes instruction-following evaluation, character/byte modeling, symbolic/hybrid systems, and behavior testing.

## Appendix A. Fixed Hebrew question set

| ID | Prompt |
|---|---|
| Q01 | כתוב 3 פירות. כל מילה באורך בדיוק 3 אותיות. |
| Q02 | כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות. |
| Q03 | כתוב 3 צבעים. כל מילה באורך בדיוק 4 אותיות. |
| Q04 | כתוב 2 ירקות. כל מילה באורך בדיוק 6 אותיות. |
| Q05 | כתוב 3 מדינות. כל מילה באורך בדיוק 5 אותיות. |
| Q06 | כתוב 2 פירות. כל מילה באורך בדיוק 4 אותיות. כל מילה מתחילה באות ת. |
| Q07 | כתוב 3 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מכילה את האות ר. |
| Q08 | כתוב 2 ירקות. כל מילה באורך בדיוק 4 אותיות. כל מילה אינה מכילה את האות א. |
| Q09 | כתוב 3 צבעים. כל מילה באורך בדיוק 5 אותיות ומסתיימת באות ם. |
| Q10 | כתוב 2 צמחים. כל מילה באורך בדיוק 6 אותיות ומתחילה באות ש. |
| Q11 | כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות כ. כל מילה מכילה את האות ר. |
| Q12 | כתוב 3 פירות. כל מילה באורך בדיוק 4 אותיות. כל מילה מכילה את האות ו. כל מילה אינה מכילה את האות ל. |
| Q13 | כתוב 2 ירקות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות ב. כל מילה אינה מכילה את האות י. |
| Q14 | כתוב 3 מדינות. כל מילה באורך בדיוק 6 אותיות. כל מילה מכילה את האות ר. כל מילה מסתיימת באות ה. |
| Q15 | כתוב 2 צבעים. כל מילה באורך בדיוק 4 אותיות. כל מילה מתחילה באות כ. כל מילה אינה מכילה את האות א. |
| Q16 | כתוב 2 חיות. כל מילה באורך בדיוק 6 אותיות. כל מילה מתחילה באות צ. כל מילה מכילה את האות י. כל מילה אינה מכילה את האות ל. |
| Q17 | כתוב 3 פירות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות א. כל מילה מכילה את האות ר. כל מילה אינה מכילה את האות ת. |
| Q18 | כתוב 2 צמחים. כל מילה באורך בדיוק 6 אותיות. כל מילה מסתיימת באות ה. כל מילה מכילה את האות ר. כל מילה אינה מכילה את האות מ. |
| Q19 | כתוב 2 חיות. כל מילה באורך בדיוק 5 אותיות. כל מילה מתחילה באות נ. כל מילה מכילה את האות מ. כל מילה אינה מכילה את האות א. כל מילה מסתיימת באות ה. |
| Q20 | כתוב 2 פירות. כל מילה באורך בדיוק 6 אותיות. כל מילה מתחילה באות ת. כל מילה מכילה את האות ו. כל מילה אינה מכילה את האות ל. כל מילה מסתיימת באות ת. |

**Table 3. Exact benchmark prompts used for the final answer transcription and scoring.**
