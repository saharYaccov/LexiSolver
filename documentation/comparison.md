# Comparison of the four systems

## Scope

The project author supplied the final answers labeled Gemini and Google AI. The precise versions, system prompts, sampling settings, costs and response times were not recorded. Google AI may itself use Gemini. These labels do not establish independent model families. No external API was called during this evaluation.

The local models were evaluated on the same three questions using predicted operators. Category lookup and value extraction are shared. The answers below were reviewed for category and spelling in this small sample. This is not an independent annotated benchmark.

| Question | Gemini | Google AI | Without DB | With DB |
|---|---|---|---|---|
| 1, fruits | אפרסק, אפרסמון | אפרסק, אפרסמון | אפרסק, קרמבולה | אפרסק, קרמבולה |
| 2, animals | כלב, כבשה | כלב, כבשה | כבשה, כלב | כבשה, כלב |
| 3, professions | מהנדסת, מיילדת | מיילדת, מדענית | אדריכלית, מהנדסת | אדריכלית, מהנדסת |

| Measure | Gemini | Google AI | Without DB | With DB |
|---|---:|---:|---:|---:|
| Exact questions | 3/3 | 3/3 | 3/3 | 3/3 |
| Valid words per requested | 6/6 | 6/6 | 6/6 | 6/6 |
| Original operator accuracy | Not tested | Not tested | 85.71% | 85.71% |
| Original operator macro F1 | Not tested | Not tested | 0.8571 | 0.8571 |
| Original operator loss | Not tested | Not tested | 1.0416 | 0.4724 |

The main shared measure requires the requested number of distinct words, each satisfying the category and all constraints. The 112-clause original test is a separate local operator classification task. Its results cannot be directly compared to the external answers. Both local models misclassify 16 clauses. Eight exact-length clauses become contains, and eight contains clauses become not-contains.

## Data and model differences

Both models start from the same 12-layer, 10-head checkpoint and use shared original clauses, HF-derived training examples and Wikipedia-based synthetic clauses. The without_db run has 4,326 training examples. The with_db run has 4,648 and adds a filtered SQL-derived word subset. Both runs use seed 42 and eight CPU threads. The linked original GitHub corpus is credited to roni5604 at https://github.com/roni5604/hebrew-words-db. Both models use the shared HF snapshot roni5604/hebrew-words. The SQL snapshot and linked repository cannot be established as identical from the retained records.

| Selected setting | Without DB | With DB |
|---|---|---|
| Trial and epoch | 1 and 3 | 3 and 4 |
| Learning rate | 5.6752e-5 | 1.8785e-5 |
| Weight decay | 1.2674e-6 | 0.0009164 |
| Dropout | 0.2925 | 0.0616 |
| Batch and balance | 16, sampler | 16, weighted loss |
| Search time | 579.2 s | 561.4 s |
| Wiki synthetic test accuracy | 100% | 100% |
| DB synthetic test accuracy | Not in selected report | 100% |

The selected models differ in hyperparameters as well as data. A matched comparison at trial 1, epoch 3 gives the same accuracy and losses of 1.0416 without DB and 0.6144 with DB. This is one seed on shared synthetic templates. Repeated experiments are needed for a robust conclusion.

## Output verification ablation

The offline verifier receives known constraints, keeps indexed valid words and refills from the evidence index. Both external systems score 6/6 before and after verification. The verifier changed two answers out of three for each system because some valid words lacked index coverage. It replaced אפרסמון with קרמבולה in both cases. This is an index-coverage limitation. The experiment uses known constraints and does not test a live tool call.

The displayed Gemini reasoning incorrectly rejected מדענית for lacking ד, although its final answer was valid. No repeatable external failure was established on a large test. The original project requirement for such evidence remains open. Run a larger independently reviewed benchmark with fixed prompts before claiming improvement. Raw results and ablation outputs are in results/shared_comparison.json.

