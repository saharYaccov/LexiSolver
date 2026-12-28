# Related Work and Data Sources

## Verifiable instruction following and constraint benchmarks

1. Zhou, J. et al. (2023). [Instruction-Following Evaluation for Large Language Models](https://arxiv.org/abs/2311.07911). arXiv:2311.07911. IFEval uses objectively checkable instruction constraints, motivating an explicit, repeatable formal rubric here.
2. Jiang, Y. et al. (2024). [FollowBench: A Multi-level Fine-grained Constraints Following Benchmark for Large Language Models](https://aclanthology.org/2024.acl-long.257/). ACL 2024. FollowBench adds constraints in levels, a useful comparison for the 1–5 constraint groups in this project.
3. Qin, Y. et al. (2024). [InFoBench: Evaluating Instruction Following Ability in Large Language Models](https://aclanthology.org/2024.findings-acl.772/). Findings of ACL 2024. It decomposes instructions into requirements and reports requirement-level compliance, which supports separating complete-solution and clause-level measures.
4. Chen, X. et al. (2024). [The SIFo Benchmark: Investigating the Sequential Instruction Following Ability of Large Language Models](https://aclanthology.org/2024.findings-emnlp.92/). Findings of EMNLP 2024. It evaluates multi-step instruction following and discusses order and objective verification challenges.
5. Dussolle, A. et al. (2025). [M-IFEval: Multilingual Instruction-Following Evaluation](https://arxiv.org/abs/2502.04688). arXiv:2502.04688. Its multilingual results motivate language-specific tests rather than assuming English scores transfer to Hebrew.
6. Uzan, E. and Pinter, Y. (2026). [CharBench: Evaluating the Role of Tokenization in Character-Level Tasks](https://ojs.aaai.org/index.php/AAAI/article/download/40615/44576). AAAI 2026. The benchmark examines character-level tasks and tokenization-related difficulty, closely related to exact Hebrew letter constraints.
7. [The Ability of Large Language Models to Evaluate Constraint-satisfaction in Agent Responses to Open-ended Requests](https://arxiv.org/abs/2409.14371) (2024). arXiv:2409.14371. The work studies constraint evaluation and counting errors, relevant to separating answer generation from validation.

## Character and byte-level language processing

8. Clark, J. H. et al. (2022). [CANINE: Pre-training an Efficient Tokenization-Free Encoder for Language Representation](https://aclanthology.org/2022.tacl-1.5/). TACL 10, 73–91. CANINE studies character-sequence encoders and provides background for direct character input.
9. Xue, L. et al. (2022). [ByT5: Towards a Token-Free Future with Pre-trained Byte-to-Byte Models](https://aclanthology.org/2022.tacl-1.17/). TACL 10. ByT5 motivates byte-level processing across languages; LexiSolver instead uses a compact character-level operator classifier trained from scratch.
10. Nicosia, M. and Piccinno, F. (2022). [Byte-Level Massively Multilingual Semantic Parsing](https://aclanthology.org/2022.mmnlu-1.3/). MMNLU-22. It evaluates byte-level parsing across 51 languages and contextualizes low-resource/multilingual design choices.

## Symbolic reasoning, testing, and hybrid systems

11. Pan, L. et al. (2023). [Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning](https://aclanthology.org/2023.findings-emnlp.248/). Findings of EMNLP 2023. It is a related hybrid paradigm: language-model interpretation can be coupled to symbolic solvers; this project’s implemented path uses explicit rules and retrieval but has not demonstrated an improved-LLM wrapper.
12. Ribeiro, M. T. et al. (2020). [Beyond Accuracy: Behavioral Testing of NLP Models with CheckList](https://aclanthology.org/2020.acl-main.442/). ACL 2020. CheckList motivates structured test cases and error slices rather than a single aggregate score.
13. Tafjord, O., Dalvi, B., and Clark, P. (2021). [ProofWriter: Generating Implications, Proofs, and Abductive Statements over Natural Language](https://aclanthology.org/2021.findings-acl.317/). Findings of ACL-IJCNLP 2021. It offers a benchmark perspective on explicit reasoning and proof-oriented evaluation.

## Data and evidence resources

- [Hebrew words dataset card](https://huggingface.co/datasets/roni5604/hebrew-words) — local snapshot, 67,008 rows, card license CC0-1.0.
- [MediaWiki Categorymembers API](https://www.mediawiki.org/wiki/API:Categorymembers) — source collection interface.
- [Wikidata basic membership properties](https://www.wikidata.org/wiki/Help:Basic_membership_properties) and [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing).
- [Open Multilingual Wordnet data and licensing](https://github.com/omwn/omw-data).
- [Academy of the Hebrew Language terminology search](https://terms.hebrew-academy.org.il/) — selected lexical terms, not full Academy article text.
