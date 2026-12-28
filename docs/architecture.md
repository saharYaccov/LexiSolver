# LexiSolver Architecture

```text
Hebrew question
      │
      ├── explicit question parser ── requested count, category, atomic constraints
      │                                     │
      ├── character-level Transformer ── operator predictions for diagnostics
      │                                     │
      └── evidence-bearing Hebrew lexical index
                       │
              constraint set intersections
                       │
              deterministic formal checks
                       │
     requested words or INSUFFICIENT_EVIDENCE
```

The trained network is not an autoregressive answer-word generator. It classifies clause operators. `wiki_constraint.py` parses the prompt and controls candidate search with explicit rules; the Transformer prediction is reported as an interpretation and can be compared against the explicit operator. The answer word and its evidence record come from the lexical index.

The index merges accepted candidates from `wiki_word/wiki_word.json`, `verified_db_words.json`, and `semantic_lexicon_v2.json`. It builds postings by category, length, first letter, last letter, and containment. It intersects sets for requested constraints, ranks evidence, and returns up to the requested count. If the index contains fewer candidates than requested, the status is `INSUFFICIENT_EVIDENCE`.

## Components

- **Parser:** Hebrew header and one atomic constraint sentence at a time.
- **Model input:** character sequence with `<c_start>` and `<c_stop>` markers.
- **Model output:** one of seven operator classes.
- **Retrieval data:** lexical category records with source metadata.
- **Validation:** exact deterministic length/letter predicates.
- **Result:** answer words plus evidence, formal checks, and an insufficiency status.

## Important distinction

The current 20-question output evaluates the complete system path. It cannot be attributed to Transformer weights alone because explicit parsing and lexical retrieval govern the candidate words. Similarly, a source evidence flag is not a calibrated confidence score or a human-verified semantic label.
