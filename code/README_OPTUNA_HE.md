# אימון Optuna ואימות מילים

המחברת המעודכנת היא code/train_and_compare.ipynb. המחברת הקודמת נשמרת בשם train_and_compare_before_optuna.ipynb.

הנתונים המקוריים משמשים לאימון, אימות ובדיקה. הרחבה סינתטית לאימון בלבד נוצרת ממילים ממאגר roni5604/hebrew-words ב־Hugging Face, לפי כרטיס המאגר ברישיון CC0. הקובץ המקורי נשמר ב־data/hf_hebrew_words.csv. מניפסט ההרחבה מכיל חתימות SHA-256 ומספרים לפי מחלקה.

Optuna בוחרת פרמטרים לפי Macro F1 באימות. המודלים מאומנים לסיווג אופרטורים מאפס. הריצה החדשה משתמשת באימון מפוקח בלבד. קובצי המודלים, המחקרים והמדדים נשמרים ב־code/runs/optuna_v1.

להתקנת תלויות מתוך code יש להריץ:
    python -m pip install -r requirements_optuna.txt

אחרי הרצת המחברת ניתן לקרוא ל־chat("כתוב 3 חיות. כל מילה מכילה את האות ר.") או ל־chat().

אימות מילים דורש גישה לוויקיפדיה בעברית ול־Wikidata. הקוד בודק תנאים מבניים במפורש ומחפש מסלול קטגוריה דרך P31, P279 או P171. קישורי הראיות מוצגים. אימות נתמך כרגע בבעלי חיים, צמחים ופירות. ראיה ממאגר ידע עשויה להיות חלקית או שגויה. ציון 100% פירושו שכל הבדיקות המוגדרות עברו, ולא הסתברות של 100% לאמת סמנטית. הגבלת API, מיפוי חסר או כיסוי נמוך עשויים למנוע החזרת הכמות המבוקשת. תוצאות API נשמרות במטמון מקומי לשבעה ימים.


Optuna CLI:
python optuna_pipeline.py --out-dir runs/optuna_cli_01 --model 12l_10h --trials 20 --epochs 12 --device mps

Search selection uses validation Macro F1; test is measured once after selection. Per-word percent reports formal constraint match only, not semantic probability. Wikidata evidence is shown separately.

Optuna displays trial progress, and the training scripts show batch progress with tqdm. The separate validated-answer memory is retrieval-time self-improvement; it does not alter model weights. Measure any gain on the unchanged held-out test set.
