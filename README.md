# 🧩 LexiSolver

**A Hebrew lexical constraint solver** that finds words from a requested category while enforcing exact spelling rules.

> 🎓 **Course:** NLP Final Project<br>
> 👩‍🏫 **Lecturer:** Dr. Rotem Dror<br>
> 👥 **Submitted by:** Sahar and Lior

## 🔎 Project overview

A request can specify a category, a number of words, and rules about letters or word length. LexiSolver combines a character-level Transformer operator classifier with a Hebrew word index and explicit checks.

For a category (c), requested count (k), and constraints Φ, the search aims to return a set (W) such that

\[
|W| = k,\qquad W \subseteq L_c,\qquad
\forall w \in W,\ \forall \phi \in \Phi:\ \phi(w)=\mathrm{true}.
\]

Here, (L_c) is the local lexicon for category (c). The Transformer predicts the type of each constraint; the word index supplies candidates and the rule checker verifies their spelling. The system is designed for inspectable, rule-based answers rather than free-form text generation.

## 🧠 Models

The two final checkpoints use the same character Transformer architecture: **12 layers, 10 attention heads, width 160, feed-forward width 320, and maximum sequence length 64**. They differ in training data:

| Checkpoint | Training data | Original 112-clause test accuracy | Macro F1 | Test cross-entropy |
|---|---|---:|---:|---:|
| [Without database expansion](models/without_db/README.md) | Original clauses, shared Hugging Face word data, and Wikipedia-derived synthetic clauses | 85.71% | 0.8571 | 1.0416 |
| [With database expansion](models/with_db/README.md) | Same shared data plus filtered examples derived from the project SQL word database | 85.71% | 0.8571 | 0.4724 |

Both report 100% on the retained synthetic Wikipedia test. The database-augmented model also reports 100% on its synthetic database test. Those examples share template families with training, so these values do not establish generalization to new linguistic patterns.

## 📊 Answer comparisons

The repository contains two separate answer sets; they use different prompts and must not be compared as one benchmark.

- Six external systems were reviewed on the same 20 questions (55 requested answer slots). The manual audit records: Gemini **50/55**, Claude **53/55**, DeepSeek **52/55**, Qwen **50/55**, Meta AI **53/55**, and Google AI **51/55** valid answer slots. Exact versions and decoding settings were not supplied. Gemini and Google AI are retained as separate labels, but the records do not establish that they are independent model families.
- LexiSolver v3 without database expansion and v4 with expansion were supplied answers to a different set of 20 questions. Both sets passed the manual spelling and category review at **40/40 answer slots** and returned the same answers. This does not show a direct advantage over the external systems because the prompts differ.

Category membership and rare Hebrew words can be ambiguous. These are manual reviews of the supplied responses, not an independently annotated gold-standard benchmark. See the [full bilingual answer analysis](documentation/model_answer_analysis/README.md).

## 🚀 Quick start

Run these commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/demo.py
```

Enter a Hebrew request, for example:

```text
כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י.
```

The optional desktop interface is `code/tk_compare.py` and requires Tkinter and a graphical display. Model checkpoints load from the repository structure; no API key is needed for the local demonstration.

## 📓 Notebooks and reproduction

| Notebook | Purpose |
|---|---|
| [01 — Evaluate and compare](notebooks/01_evaluate_and_compare.ipynb) | Re-evaluate the saved checkpoints and recreate local metrics and figures |
| [02 — Model demonstration](notebooks/02_model_demonstration.ipynb) | Walk through example questions and model outputs |
| [03 — Reproduce training](notebooks/03_reproduce_training.ipynb) | Review training settings and optionally start a new Optuna search |
| [Check models](notebooks/check_models.ipynb) | Inspect the local model comparison and Tkinter demonstration cell |
| [Answer analysis plots](documentation/model_answer_analysis/answer_analysis_plots.ipynb) | Recreate plots for the supplied 20-question answer sets |

Training is not required to run the saved checkpoints. Notebook 03 leaves expensive retraining disabled by default. See [notebook instructions](notebooks/README.md) and [reproduction scripts](scripts/README.md).

## 🗂️ Repository map

| Folder | Contents |
|---|---|
| [`code/`](code/README.md) | Transformer, parser, search, training, and evaluation source |
| [`data/`](data/README.md) | SQL snapshot, clauses, and shared training examples |
| [`wiki_word/`](wiki_word/README.md) | Wikipedia and Wikidata word evidence and search index |
| [`verified_db/`](verified_db/README.md) | Evidence-filtered subset of project database words |
| [`models/`](models/README.md) | Two final checkpoints and documented initialization/ablation checkpoints |
| [`experiments/`](experiments/README.md) | Optuna settings, trial histories, and selected parameters |
| [`notebooks/`](notebooks/README.md) | Maintained executable notebooks |
| [`results/`](results/README.md) | Evaluation reports and per-question results |
| [`documentation/`](documentation/README.md) | Academic reports, figures, answer comparison, and sources |
| [`archive/`](archive/README.md) | Retired notebooks and code retained for project history |

A root-relative path index is available in [`paths.md`](paths.md). Each folder README explains its files and role.

## 🧾 Data sources and attribution

The project SQL snapshot contains **16,820 Hebrew word rows in 19 project categories**. Its labels are project labels, not independently confirmed facts. Project notes describe a local Ollama Qwen3:14b-assisted update; the original prompts and complete verification trail are unavailable.

The shared public word snapshot is [roni5604/hebrew-words on Hugging Face](https://huggingface.co/datasets/roni5604/hebrew-words). The original Hebrew word database is credited to [roni5604/hebrew-words-db](https://github.com/roni5604/hebrew-words-db). Wikipedia and Wikidata evidence is retained with the word records. See [sources and data notes](documentation/sources.md), [SQL data notes](data/README.md), and [word-index documentation](wiki_word/README.md).

## ⚠️ Scope and limitations

- Operator classification accuracy is not the same as end-to-end answer accuracy.
- The category labels and automated evidence checks do not replace independent human review.
- Synthetic evaluation examples reuse template families and may overstate performance on unseen phrasing.
- External model versions and prompt settings are not fully recorded; the manual answer sets are small.
- The repository has no top-level license. Confirm redistribution terms for data and model files before public release.

## 📄 Academic documents

The [original assignment](documentation/project_document/original/מסמך%20הפרויקט.pdf) is preserved under its original filename. Completed reports are available in [English](documentation/project_document/english/README.md) and [Hebrew](documentation/project_document/hebrew/README.md), in Word and PDF formats. The lecturer and submitter details above follow the project information supplied for this repository.
