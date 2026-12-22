# Project data

This folder contains the original project SQL snapshot and the shared training materials. lexicon.sqlite contains 16,820 word rows and 19 project categories. words_categories.csv is the saved SQL export. lexicon_features.csv adds spelling features. The category labels are project labels and are not independently verified facts.

The mission3_README.md records an update using local Ollama Qwen3:14b. The original prompts and complete verification history are unavailable. sql_snapshot.json and manifest.json describe the historical snapshot. Original provenance files retain their historical paths.

clauses.csv contains 898 training, 112 validation and 112 test clauses. hf_hebrew_words.csv is the local snapshot credited to roni5604/hebrew-words. hf_generated_train.csv contains synthetic training clauses based on that snapshot. The augmentation manifest records its generation and checksums. The original validation and test clauses remain fixed.

examples contains older parse, solve and repair question splits. These are associated research data and are not the primary input to the final operator training. wikidata_cache.sqlite is retained research cache. Review redistribution rights for the SQL data before public release.

Credit the original repository identified by the author at https://github.com/roni5604/hebrew-words-db and the shared dataset at https://huggingface.co/datasets/roni5604/hebrew-words.


## SQLite structure

| Table | Rows | Meaning |
|---|---:|---|
| words | 16,820 | Display spelling, normalized spelling, letter count and lexical status |
| categories | 19 | Category identifiers and Hebrew labels |
| evidence | 16,820 | Word-to-category relations, source and human-verification fields |
| edges | 0 | Reserved category relationships |
| morphology | 0 | Reserved morphological analysis |
| metadata | 1 | Snapshot metadata |

The evidence relation is project_label. The empty relationship and morphology tables do not supply additional evidence.
