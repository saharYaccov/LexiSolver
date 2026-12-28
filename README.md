# LexiSolver

> **A Hebrew constraint-solving research project** built around a character-level operator classifier and a transparent lexical retrieval solver.

## 🧭 Contents

- [Project at a glance](#project-at-a-glance)
- [Research result](#research-result)
- [Selected model and architecture](#selected-model-and-architecture)
- [Dataset and data preparation](#dataset-and-data-preparation)
- [Repository map](#repository-map)
- [Reproduce the benchmark](#reproduce-the-benchmark)
- [Academic project requirements](#academic-project-requirements)
- [Sources, evidence, and licensing](#sources-evidence-and-licensing)
- [AI use](#ai-use)

## Project at a glance

LexiSolver studies Hebrew constraint-satisfaction prompts such as “return three fruits, each exactly five letters long and containing ר.” The task combines semantic category membership with exact character-level rules and a requested answer count.

The package includes the latest selected checkpoint, its runtime and training inputs, the fixed 20-question benchmark, outputs from the dedicated system and nine external model runs, reproducible scoring tables, a green/red heatmap, evidence photos for six uncommon lexical items, and Hebrew and English academic reports.

**Project information**

| Item | Information |
|---|---|
| Course | NLP Final Project (official course number not present in the supplied guideline) |
| Lecturer | Dr. Rotem Dror — confirm full official course listing before submission |
| Students | Sahar and Lior — full legal names to confirm |
| Institution | [TO BE CONFIRMED] |
| Academic year | 2026–2027 |

## Research result

The primary benchmark score is **formal exact-solution accuracy**: a question earns 1 only when the response contains exactly the requested number of unique words and every returned word satisfies the written length and letter constraints. All other responses earn 0. The benchmark has 20 questions, so each item changes the score by five percentage points.

| System | Complete formal solutions | Score | Transcript coverage |
|---|---:|---:|---:|
| Claude Sonnet 5.6 | 18/20 | 90% | 20/20 |
| Meta AI Muse Spark 1.3 — run 1 | 17/20 | 85% | 20/20 |
| Meta AI Muse Spark 1.3 — run 2 | 16/20 | 80% | 20/20 |
| GLM 5.3 Flash (Vibe) | 16/20 | 80% | 20/20 |
| DeepSeek (DeepThink) | 15/20 | 75% | 20/20 |
| LexiSolver | 13/20 | 65% | 20/20 |
| Perplexity | 13/20 | 65% | 20/20 |
| Gemini | 8/20 | 40% | 20/20 |
| DeepSeek without thinking | 6/20 | 30% | **9/20** |
| Grok | 6/20 | 30% | 20/20 |

These are **formal** scores, not a claim that every word belongs to its semantic category. Category membership was not independently adjudicated for every response. The DeepSeek without-thinking transcript is incomplete after Q09; its 30% is a lower-bound score with missing questions counted as failures and must not be compared as a full run.

![Green cells are complete formal solutions; red cells are incomplete or invalid responses.](results/figures/heatmap_exact_solutions.png)

## Selected model and architecture

The selected artifact is `models/latest/transformer_parser.pt`, copied from `retrained_csp_v2_full_12l_tpe`. It is a **12-layer character-level causal Transformer operator classifier**, trained from scratch. It has width 160, 10 attention heads, feed-forward width 320, maximum input length 64, dropout 0.0551, and 2,496,531 parameters. It predicts seven constraint operators; it does not generate answer words.

At inference time, the explicit Hebrew parser extracts the requested category, quantity, and constraints. Candidate words come from the local evidence-bearing lexical index; deterministic set operations and formal checks control retrieval. The Transformer operator prediction is diagnostic in this solver path and does not independently produce the returned words. See [the model card](docs/model_card.md).

Optuna used a seeded TPE search with four trials (two completed and two pruned in the saved study), selecting trial 1 and epoch 3 by validation macro-F1 with cross-entropy as a small tie-break. The operator classifier reached 100% accuracy and macro-F1 on 214 generated held-out clauses. This is not 100% end-to-end answer accuracy: the separate 20-question result is 13/20 (65%) for the solver output under the formal benchmark rubric.

## Dataset and data preparation

The training inputs contain 1,000 generated constraint questions for training, 100 for validation, and 100 for testing; an additional 2,800 synthetic clause examples were generated from the local Hebrew word snapshot, 400 for each of seven operator classes. The word snapshot `roni5604/hebrew-words` has 67,008 rows in this copy. It contributes Hebrew word contexts, not semantic labels. The operator examples are separated from the fixed 20-question answer benchmark.

Runtime lexical resources include the project SQLite lexicon (16,820 words and 19 labels), accepted Hebrew Wikipedia/Wikidata records, and a 1,236-record semantic lexicon containing selected Academy terminology and other documented entries. Academy article text is **not** the Transformer’s pretraining corpus: the Transformer is trained on labeled operator clauses. The selected terminology supports lexical retrieval. This package does not contain a controlled ablation proving that a particular source caused an answer-score gain.

Detailed counts, source links, collection methods, normalization, split rules, provenance caveats, and the distinction between training, retrieval, and benchmark data are in [Dataset Documentation](docs/dataset_documentation.md).

## Repository map

| Folder | Contents |
|---|---|
| [`data/`](data/README.md) | Fixed questions, all model answers, training inputs, lexical resources, and sanitized source transcript |
| [`models/`](models/README.md) | Selected TPE checkpoint and verified model metadata |
| [`code/`](code/README.md) | Inference/training modules, benchmark scorer, figure builder, and source comparison notebook |
| [`results/`](results/README.md) | Per-question scores, aggregate metrics, CSV heatmap matrix, and charts |
| [`reports/`](reports/README.md) | Independent Hebrew and English reports in Markdown, Word, and PDF |
| [`docs/`](docs/README.md) | Architecture, evaluation protocol, data provenance, and project requirement mapping |
| [`assets/`](assets/README.md) | Attributed local evidence photos for uncommon words |
| [`references/`](references/README.md) | Peer-reviewed and preprint literature references |
| [`reproducibility/`](reproducibility/README.md) | Source manifest, checksums, and final QA record |

Every folder has a local README with its contents and use.

## Reproduce the benchmark

From the repository root, in a Python environment with the dependencies listed in `code/requirements.txt`:

```bash
python code/evaluate_benchmark.py
python code/make_figures.py
```

The first command regenerates the normalized questions, all-model answer files, per-question scores, and aggregate metrics. The second writes the model-by-question green/red heatmap and summary charts. No internet access is needed for these evaluation artifacts.

To run the selected solver against the same 20 questions, use the documented wrapper in `code/run_selected_model.py`. Runtime paths are relative to this repository. Training again is not needed to inspect the checked-in checkpoint or reports.

## Academic project requirements

The report maps the task, LLM failures, dedicated model, results, discussion, and literature review to the supplied project guideline. **Part 3 (an empirically improved general-purpose LLM with an ablation) is not demonstrated by the current code or results.** LexiSolver is a dedicated hybrid retrieval system; it does not wrap or improve Gemini, DeepSeek, Claude, or another LLM. The reports describe a proposed retrieval-plus-validator experiment and mark its results as pending rather than claiming compliance.

The reports include a 13-paper thematic related-work section, satisfying the guideline’s alternative literature-review route. The 20-question benchmark is not presented as a large annotated gold dataset.

## Sources, evidence, and licensing

The package retains the source locations and hashes in [`reproducibility/source_manifest.json`](reproducibility/source_manifest.json). The checkpoint is about 9.6 MB and below GitHub’s standard 100 MB per-file limit. Wikimedia Commons photo credits and license links are in [`assets/evidence/README.md`](assets/evidence/README.md). Wikipedia and Wikidata records retain their source links; their existence is not a human semantic gold label.

No GitHub upload has been performed. The source project remains unchanged.

## AI use

OpenAI Codex (GPT‑6) was used to inspect and organize project files, build deterministic scoring/visualization utilities, and draft/edit documentation. OpenAI web search was used to locate and verify research references and public lexical/image sources. Gemini, Meta AI, Claude, DeepSeek, Perplexity, GLM 5.3 Flash (Vibe), and Grok are evaluated systems; their outputs are preserved as submitted and are not treated as automatic gold labels. All numbers are generated from the packaged answer transcript and rubric.
