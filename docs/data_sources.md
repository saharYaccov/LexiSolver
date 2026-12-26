# Dataset provenance and collection notes

This page records what can be verified from files shipped in this project. A local file’s presence is not proof that its source or labels are correct. Unavailable upstream provenance is called out explicitly.

## 1. Constraint clauses

`data/clauses.csv` has 1,122 rows: 898 training, 112 validation and 112 test rows. The `source` field includes `curated`, `original_train` and `qwen`. The seven target classes are `length_eq`, `length_ge`, `length_le`, `starts_with`, `ends_with`, `contains` and `not_contains`. Audit artifacts include `data/qwen_filter_audit.json`, `data/quality.json` and the training run reports. The project files do not provide an independently reproducible prompt/archive for every Qwen-generated row, so this source tag is retained as recorded rather than treated as external validation.

The project uses character-level normalization in code; for example, final Hebrew letter forms are normalized for sorting/feature extraction only where the implementation specifies it. Consult the code path before assuming normalization is identical across every data file.

## 2. Hugging Face word list and synthetic augmentation

`data/hf_hebrew_words.csv` is a local snapshot of [`roni5604/hebrew-words`](https://huggingface.co/datasets/roni5604/hebrew-words), 67,008 rows in this copy. The dataset card identifies the resource as Hebrew words and states CC0-1.0. The source is updated over time, so the local snapshot and hash in `data/hf_augmentation_manifest.json` are the reproducibility reference. The file supplies word contexts; it does not provide the semantic labels used by the project lexicon.

`data/hf_generated_train.csv` contains 2,800 generated examples, 400 for each of the seven supported operator classes. The manifest describes synthetic Hebrew templates using words from the HF snapshot, training-only augmentation, with original validation/test left unchanged. These are generated clause examples, not naturally authored benchmark questions.

## 3. Project lexicon snapshot

`data/lexicon.sqlite` includes 16,820 words, 19 category labels and supporting tables for evidence, edges and morphology. CSV exports are included. `data/manifest.json` records a source type of `snapshot` and a SHA-256 hash, but the upstream snapshot itself is not included and no stable source URL is recorded. Its machine-specific absolute path has been removed from the manifest for portability.

There is a provenance discrepancy: `data/mission3_README.md` attributes category updates to Qwen3 through local Ollama, while the packaged manifest has `qwen_model: null` and does not retain the exact prompt or run. Accordingly, the upstream labeling procedure cannot be fully reproduced from this folder. Treat category membership as a project-provided label, not an independently audited fact.

## 4. Generated JSONL examples

`data/examples/train.jsonl`, `validation.jsonl` and `test.jsonl` contain 21,591, 2,349 and 3,060 rows respectively. `data/manifest.json` reports 3,000 specs while its per-split parse counts are 7,197 + 783 + 1,020 = 9,000, with matching solve and repair counts. This inconsistency cannot be resolved from the manifest alone. This document reports the physical JSONL row counts and flags the manifest mismatch; do not cite 3,000 or 9,000 as a validated unique-spec count until the generation code and identifiers are reconciled.

## 5. Hebrew Wikipedia and Wikidata

`wiki_word/` holds candidates collected from Hebrew Wikipedia category membership and Wikidata claims. Its manifest records 585 unique words, 605 word-category pairs and 260 pairs with a bounded type path (42.98% coverage). It records P31/P279 class/subclass paths, and P171 taxonomic parent paths for taxonomic categories. The review summary accepts 118 pairs, of which 12 are accepted on topic-only evidence. The project explicitly states that topic membership is weaker than a type path and that there was no independent human audit. Coverage is not accuracy.

`verified_db/` contains a separate bounded sample derived from the project lexicon and checked against Hebrew Wikipedia pages and cached Wikidata claims. Its manifest describes up to 50 initial candidates/category, expansion to 150/category, seed 42 and request budget 1,200. A type path is structured evidence, not a calibrated probability or human confirmation. Source page/revision identifiers and evidence are retained in the records where available.

Wikipedia content is generally under the license shown on each page (commonly CC BY-SA with attribution requirements); Wikidata structured data is CC0. Follow the source terms and retain attribution/links when redistributing derived records. Official docs: [MediaWiki Categorymembers](https://www.mediawiki.org/wiki/API:Categorymembers), [Wikidata membership properties](https://www.wikidata.org/wiki/Help:Basic_membership_properties), [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing).

## 6. Hebrew WordNet

`data/omw_hebrew_wordnet.tab` is the Hebrew WordNet component in [Open Multilingual Wordnet](https://github.com/omwn/omw-data), package `omw-he`. OMW’s index declares the WordNet license for this component and cites Noam Ordan and Shuly Wintner’s Hebrew WordNet work. The definitions are retrieval hints in `code/semantic_retrieval.py`; a definition match alone does not add an answer to the verified category index. Consult the included resource header and OMW license/source page before redistribution.

## 7. Manual LLM benchmark

The original prompt and responses are in `data/raw/llm_responses/large_model_answers_original.txt`, copied from `check/large_modle_answer.txt`. User labels are in `data/annotations/large_model_manual_review.csv`, byte-identical to the supplied CSV in `check/`. Four tested labels are Gemini, Qwen, DeepSeek and Meta AI; each has five responses. No provider version, date, sampling configuration or access/API details are documented. The one-annotator human labels are the benchmark reference. The dataset is not a multi-annotator gold set.

## External references

- [`roni5604/hebrew-words`](https://huggingface.co/datasets/roni5604/hebrew-words)
- [MediaWiki API:Categorymembers](https://www.mediawiki.org/wiki/API:Categorymembers)
- [Wikidata basic membership properties](https://www.wikidata.org/wiki/Help:Basic_membership_properties)
- [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)
- [Open Multilingual Wordnet repository and licenses](https://github.com/omwn/omw-data)
- Ordan, N. & Wintner, S. (2008). “Hebrew WordNet: a test case of aligning lexical databases across languages.” LREC 2008. Listed by the OMW Hebrew component metadata.
