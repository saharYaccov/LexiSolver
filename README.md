# LexiSolver

LexiSolver is a Hebrew lexical constraint-solving project. Given a category, requested count, and spelling rules, the system searches a local word index and checks each candidate against the formal constraints. A character-level Transformer classifies constraint operators; the explicit search and validation pipeline determines candidate words.

## Current models and results

| Checkpoint | Operator test accuracy | Macro F1 | Test loss | Eight-question end-to-end exact accuracy |
|---|---:|---:|---:|---:|
| [without_db](models/without_db/README.md) | 85.71% | 0.8571 | 1.0416 | 25% |
| [with_db](models/with_db/README.md) | 85.71% | 0.8571 | 0.4724 | 25% |
| [targeted](models/targeted/README.md) | 85.71% | 0.8571 | 0.7660 | 25% |

The operator test has 112 clauses. End-to-end results use eight diagnostic questions: CSS 31.37%, partial rate 25%, and failure rate 50% for each checkpoint. These measures assess different stages of the system. The separate explicit rule-based solver returned formally valid complete answers for 8/8 questions; a complete Wikidata type-path category evidence check was available for 3/8. Formal spelling validity and category correctness are reported separately.

A separate manual benchmark evaluates four external model labels on five prompts each. The user marked 17/20 responses correct (85%): Gemini 2/5, Qwen 5/5, DeepSeek 5/5, and Meta AI 5/5. Provider versions and generation settings were not recorded. The labels are the user's judgments, not an independently annotated gold set. The records are in [`data/annotations/large_model_manual_review.csv`](data/annotations/large_model_manual_review.csv).

## Run the project

From the repository root, install the dependencies and start the local demonstration:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/demo.py
```

The active training/ comparison notebook is [`code/train_and_compare.ipynb`](code/train_and_compare.ipynb). The diagnostic notebook is [`check/check_models.ipynb`](check/check_models.ipynb). Saved checkpoints can be used without retraining. To reproduce training, see [`code/README.md`](code/README.md).

## Data and sources

The repository includes the project lexicon and clause dataset, a snapshot of [`roni5604/hebrew-words`](https://huggingface.co/datasets/roni5604/hebrew-words), Hebrew Wikipedia/Wikidata evidence, and the Hebrew component from [Open Multilingual Wordnet](https://github.com/omwn/omw-data). The local manifests and caveats are documented in [`docs/data_sources.md`](docs/data_sources.md). Literature context is summarized in [`docs/literature_review.md`](docs/literature_review.md).

## Reports and metrics

The final bilingual Word reports and figures are in [`reports/`](reports/). Metric definitions for the manual and dedicated-model evaluations are in [`check/evaluation_metrics.md`](check/evaluation_metrics.md). Reported metrics are tied to their stated datasets and should not be treated as interchangeable.

## AI tools

OpenAI Codex (GPT-6) assisted with code review and organization, analysis of local data and evaluation outputs, documentation and report drafting, and chart generation. OpenAI web search was used to locate and check literature sources and data-resource documentation. Gemini, Qwen, DeepSeek, and Meta AI responses were benchmarked outputs, not automatic training labels. User labels are preserved in the included CSV.

## Repository map

| Path | Contents |
|---|---|
| [`code/`](code/README.md) | Source, training and semantic-retrieval code, saved Optuna runs |
| [`data/`](data/README.md) | Project lexicon, clause data, augmentation resources, manual labels |
| [`wiki_word/`](wiki_word/README.md) | Hebrew Wikipedia and Wikidata word index and evidence |
| [`verified_db/`](verified_db/README.md) | Evidence-filtered project lexicon candidates |
| [`models/`](models/README.md) | Three selected checkpoints |
| [`check/`](check/README.md) | Model evaluation, answer review notebook, and reports |
| [`docs/`](docs/data_sources.md) | Data provenance and literature review |
| [`reports/`](reports/README.md) | Current English and Hebrew reports and charts |
