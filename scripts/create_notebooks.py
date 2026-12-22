"""Create the maintained notebooks. Run them with a local Python kernel."""
from pathlib import Path
import nbformat as nb
ROOT=Path(__file__).resolve().parents[1]
BOOT='''from pathlib import Path
import os, sys
here = Path.cwd().resolve()
root = Path(os.environ["NLP_PROJECT_ROOT"]).resolve() if "NLP_PROJECT_ROOT" in os.environ else next(
    p for p in (here, *here.parents) if (p / "code/project_paths.py").is_file())
sys.path.insert(0, str(root / "code"))
print("Project root:", root)
'''
def write(name, cells):
    n=nb.v4.new_notebook(metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}})
    n.cells=[nb.v4.new_markdown_cell(s) if kind=="md" else nb.v4.new_code_cell(s) for kind,s in cells]
    nb.write(n,ROOT/"notebooks"/name)
write("01_evaluate_and_compare.ipynb",[
 ("md","# Evaluate and compare LexiSolver\n\nThis notebook loads both saved checkpoints, evaluates the original operator test and the three shared questions, and builds the bilingual figures. External answers are recorded user-supplied outputs. No external API is called."),
 ("code",BOOT),
 ("md","## Run the evaluation\n\nAccuracy is the fraction of correctly classified clauses. Macro F1 averages the seven operator scores. Word validity on the shared questions is reviewed separately from operator accuracy."),
 ("code","from benchmark import run\nreport, comparison = run()\nfor name, m in report['models'].items():\n    print(name, 'original accuracy:', round(m['original_test']['accuracy'] * 100, 2), '%', 'macro F1:', round(m['original_test']['macro_f1'], 4))\nfor name, m in comparison['models'].items():\n    print(name, 'valid words:', m['valid_words'], '/', m['requested_words'], 'exact questions:', m['exact_questions'], '/', m['questions'])"),
 ("md","## Matched-candidate ablation\n\nCompare trial 1 at epoch 3 with and without the additional database examples."),
 ("code","import subprocess\nsubprocess.run([sys.executable, str(root / 'code/evaluate_paired.py'), '--project', str(root), '--without', str(root / 'models/without_db/best.pt'), '--with-db', str(root / 'models/paired/with_db_trial_001.pt'), '--db-words', str(root / 'verified_db/verified_db_words.json'), '--out', str(root / 'results/paired_evaluation.json')], check=True);"),
 ("md","## Create figures\n\nThe saved training logs contain validation loss. Training loss was not recorded in the retained trial histories."),
 ("code","sys.path.insert(0, str(root / 'scripts'))\nfrom build_figures import build\nbuild()\nfrom IPython.display import Image, display\ndisplay(Image(filename=str(root / 'documentation/figures/en/accuracy_comparison.png')))"),
 ("md","## Interpretation\n\nThe two local models tie on original test accuracy. The three shared questions are a small diagnostic sample and do not establish broad LLM failure. Google AI and Gemini answers were supplied by the author, without recorded version or cost metadata.")
])
write("02_model_demonstration.ipynb",[
 ("md","# Demonstration\n\nBoth models are loaded from local checkpoints. The search index checks spelling constraints against evidence-bearing words. The production parser checks explicit rules against predicted operators. Search uses the predictions when they agree and abstains on disagreement."),
 ("code",BOOT),
 ("code","from demo import ask, chat\nquestion = 'כתוב 2 חיות. כל מילה מתחילה באות כ. כל מילה באורך של לכל היותר 5 אותיות. אסור למילה להכיל את האות ר.'\nanswers = ask(question)\nfor name, result in answers.items():\n    print(name, result['status'], [w['word'] for w in result['words']])"),
 ("md","## Inspect full output\n\nUse chat(question) for words, or ask(question) for structured evidence and confidence diagnostics. Use chat() in an interactive notebook for repeated questions."),
 ("code","chat('כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י.', model_name='with_db', verbose=True);")
])
write("03_reproduce_training.ipynb",[
 ("md","# Reproduce training\n\nTraining can take many minutes on CPU and writes new experiment folders. It is disabled by default to protect the released checkpoints. Set RUN_TRAINING to True to run both searches locally. The retained reports record the original settings and runtimes."),
 ("code",BOOT),
 ("code","import json\nfor name in ('without_db', 'with_db'):\n    settings = json.loads((root / 'experiments' / name / 'settings.json').read_text())\n    report = json.loads((root / 'experiments' / name / 'report.json').read_text())\n    print(name, settings['train_examples'], report['best_params'], report['elapsed_seconds'])"),
 ("code","RUN_TRAINING = False\nif RUN_TRAINING:\n    import subprocess, datetime\n    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')\n    out = root / 'results' / ('reproduction_' + stamp)\n    for script, target in [('train_wiki_optuna_v3.py', 'without_db'), ('train_wiki_optuna.py', 'with_db')]:\n        command = [sys.executable, str(root / 'code' / script), '--project', str(root), '--out', str(out / target), '--threads', '8']\n        if target == 'with_db':\n            command += ['--reference-report', str(out / 'without_db' / 'report.json'), '--previous-search', str(out / 'without_db' / 'best.pt')]\n        subprocess.run(command, check=True)\nelse:\n    print('Training disabled. Existing checkpoints and reports remain unchanged.')\n")
])
