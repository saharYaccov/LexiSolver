# Project Requirement Map

| Official component | Evidence in this package | Status |
|---|---|---|
| Part 1: define task, data, metric, and show LLM failure numerically | 20-question fixed benchmark, nine external runs/variants, formal exact scores, answer table, heatmap, and error discussion | Partly documented; sample is small and semantic adjudication incomplete |
| Part 2: dedicated non-LLM model and same-test evaluation | Selected from-scratch 12-layer character Transformer operator classifier; lexical solver path; training metadata and output score | Implemented and documented; full solver score is not the classifier-only score |
| Part 3: improve a general LLM and compare with ablation | Proposed retrieval/validation approach in reports | **Not experimentally demonstrated**; no external LLM wrapper, matched before/after run, or ablation is present |
| Part 4: research report, comparison, analysis, limitations, references | Bilingual reports, tables, figures, 13-paper thematic review, AI disclosure | Prepared, with unresolved data/semantic limitations clearly stated |
| Data deliverable | Question set, all available answers, training inputs, lexical source snapshots, provenance notes | Packaged; external DeepSeek no-thinking transcript is partial |
| Reproducibility | relative paths, score and figure scripts, model metadata, hashes, QA report | Packaged; external provider prompt settings are not fully recoverable |

The report must not claim all four components are experimentally complete until Part 3 is run and semantic benchmark labels are independently reviewed.
