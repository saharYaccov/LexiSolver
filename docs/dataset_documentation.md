# Dataset Documentation

## Inventory and roles

| Resource | Observed size | Role and caveat |
|---|---:|---|
| `data/training/csp_question_dataset_v2.jsonl` | 1,000 train / 100 validation / 100 test questions | Generated CSP question corpus. It supports operator-clause preparation and synthetic evaluation; it is not the 20-question external benchmark. |
| `data/training/csp_question_constraints_v2.csv` | Constraint clauses with a manifest SHA-256 | Labeled operator clauses derived from the question corpus. Used with the run inputs. |
| `data/training/hf_generated_train.csv` | 2,800 synthetic rows, 400 per operator | Training-only Hebrew template augmentation. It is not naturally authored language or a semantic gold set. |
| `data/training/hf_hebrew_words.csv` | 67,008 rows in this snapshot | Local snapshot of `roni5604/hebrew-words`; supplies word contexts, not semantic category labels. The dataset card declares CC0-1.0. |
| `data/lexicon/lexicon.sqlite` | 16,820 words; 19 category labels | Project lexical snapshot. Source URL and complete original labeling workflow are not fully recorded; labels are project-provided. |
| `data/lexicon/semantic_lexicon_v2.json` | 1,236 records | Accepted semantic retrieval records. Includes selected Academy terminology and other source types. Full Academy article text is not present and was not used to pretrain the Transformer. |
| `data/lexicon/wiki_word/wiki_word.json` | 587 unique keys in source snapshot | Hebrew Wikipedia-derived candidate words with article IDs/links and Wikidata evidence fields. Not every candidate is accepted. |
| `data/lexicon/verified_db/verified_db_words.json` | 77 keys in source snapshot | Accepted project candidates with retained Wikidata/Wikipedia evidence; type-path evidence is not human validation. |
| `data/benchmark/questions.json` | 20 questions | Fixed benchmark questions from the latest supplied reference list. |
| `data/benchmark/all_model_answers.json` | 200 model-question rows | LexiSolver plus nine external model runs/variants. DeepSeek without thinking has only nine supplied answers; missing rows are explicitly marked. |

## Data source and collection notes

The Hebrew word list is a local snapshot of [roni5604/hebrew-words](https://huggingface.co/datasets/roni5604/hebrew-words). The 2,800 augmentation examples were generated using Hebrew templates and words from this snapshot, 400 for each supported operator class. The saved manifest marks these as training-only augmentation and records hashes.

The project lexicon is a snapshot in SQLite. Its manifest does not provide a retrievable upstream URL or full original labeling prompts. Adjacent project notes mention Qwen3/Ollama category updates, but the packaged manifest has no model or exact prompt record. That attribution is therefore not treated as reproducible provenance.

Candidate retrieval also uses Hebrew Wikipedia category pages and structured Wikidata claims (P31/P279 and, in taxonomy cases, P171). The evidence links and IDs are retained. Topic-category evidence, type-path evidence, and human verification are different notions. A type path is structured evidence, not a calibrated probability or a human-reviewed gold label.

The semantic lexicon contains selected Academy terminology entries. It does not contain full Academy articles. Terms can contribute to retrieval where accepted by the runtime; this does not mean the operator Transformer was trained on article text.

## Preparation and model input

The question corpus is split at question level into 1,000/100/100 records. The run metadata contains matching question and clause SHA-256 values. Each clause is represented as Hebrew characters (not subword tokens) and wrapped in `<c_start>` / `<c_stop>` tokens. The output label is one of seven constraint operators. Final Hebrew letters are not transliterated; the runtime’s sort-key normalization is separate from the word spelling returned to users.

Synthetic clauses and the 20 fixed evaluation prompts are distinct files. The 20 prompts do not appear in the training input manifest, but the artifacts do not provide an independent audit proving that no template or word pattern overlaps. Do not claim distributional independence beyond the documented split.

## Relationship to architecture and measured contribution

Character-level input is aligned with requirements such as exact length, first/last character, containment, and exclusion. The label set directly matches these operators. The additional Hebrew word snapshot improves the range of strings used when constructing synthetic clauses; it does not itself teach the model semantic categories. The lexical sources affect candidate availability in the full solver.

Measured results include 100% operator accuracy and macro-F1 on 214 generated held-out clauses, plus 13/20 complete formal solver outputs on the separate user-supplied benchmark. The 214 clauses are generated from project resources and do not show semantic generalization. No controlled ablation isolates the causal effect of Academy entries, Wikipedia/Wikidata additions, or Hugging Face augmentation on the 20-question score. The data contribution is therefore described as design support and lexical coverage, not as a proven cause of an accuracy increase.

## Benchmark answer provenance

The latest user-supplied final answer transcript is preserved as a sanitized text source under `data/raw_sources/`. Demo-password strings were removed; they were not used as credentials and are not copied into the package. The comparison notebook remains in `code/notebooks/` as an earlier analysis artifact; it contains a four-system subset and is not the complete final answer roster. Current tables re-score the supplied transcript with ten systems (LexiSolver plus nine external runs/variants).

External model dates, provider routes, temperature, exact product versions, and API settings are incomplete. Two Meta AI runs are retained separately. DeepSeek with and without DeepThink are separate systems. The no-thinking transcript stops after Q09 and is not filled from another response.

## Licensing and redistribution

The Hugging Face dataset card states CC0-1.0. Wikipedia page text and images follow per-page licenses, commonly CC BY-SA; retain attribution. Wikidata structured data is CC0. The small evidence photos are credited and licensed individually in `assets/evidence/README.md`. Review all upstream license terms before publishing the complete repository.
