# Maintained notebooks

Run 01_evaluate_and_compare.ipynb to evaluate both saved models and generate figures. Run 02_model_demonstration.ipynb to see example answers and diagnostic evidence. Run 03_reproduce_training.ipynb to inspect the training configuration or start a new search.

All maintained notebooks were executed from beginning to end with a local Python kernel. Training in notebook 03 is disabled by default to preserve the saved results. Historical notebooks are in archive/notebooks.


Notebook 01 also reruns the matched-candidate evaluation. Notebook 03 was executed with training disabled. Separate short CPU smoke tests of both pipelines succeeded.

check_models.ipynb preserves the updated Hebrew comparison and adds an optional Tkinter launcher. Set RUN_UI to True on a desktop to open it. The notebook was executed with RUN_UI False to avoid blocking the kernel.
