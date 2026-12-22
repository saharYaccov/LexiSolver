"""Generate matching English and Hebrew reports from the retained experiment outputs."""
from pathlib import Path
import json
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
def read(p):
    return json.loads((ROOT / p).read_text(encoding="utf8"))

REFS = [
 ("Vaswani et al. (2017)", "Attention Is All You Need", "NeurIPS", "https://arxiv.org/abs/1706.03762"),
 ("Sennrich, Haddow & Birch (2016)", "Neural Machine Translation of Rare Words with Subword Units", "ACL", "https://arxiv.org/abs/1508.07909"),
 ("Kudo & Richardson (2018)", "SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing", "EMNLP System Demonstrations", "https://arxiv.org/abs/1808.06226"),
 ("Devlin et al. (2019)", "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding", "NAACL", "https://arxiv.org/abs/1810.04805"),
 ("Brown et al. (2020)", "Language Models are Few-Shot Learners", "NeurIPS", "https://arxiv.org/abs/2005.14165"),
 ("Wei et al. (2022)", "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models", "NeurIPS", "https://arxiv.org/abs/2201.11903"),
 ("Kojima et al. (2022)", "Large Language Models are Zero-Shot Reasoners", "NeurIPS", "https://arxiv.org/abs/2205.11916"),
 ("Lewis et al. (2020)", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "NeurIPS", "https://arxiv.org/abs/2005.11401"),
 ("Karpukhin et al. (2020)", "Dense Passage Retrieval for Open-Domain Question Answering", "EMNLP", "https://arxiv.org/abs/2004.04906"),
 ("Schick et al. (2023)", "Toolformer: Language Models Can Teach Themselves to Use Tools", "NeurIPS", "https://arxiv.org/abs/2302.04761"),
 ("Akiba et al. (2019)", "Optuna: A Next-generation Hyperparameter Optimization Framework", "KDD", "https://arxiv.org/abs/1907.10902"),
 ("Sokolova & Lapalme (2009)", "A systematic analysis of performance measures for classification tasks", "Information Processing & Management 45(4), 427–437", "https://doi.org/10.1016/j.ipm.2009.03.002"),
]
# Every pair has the same factual content in English and Hebrew.
PAGES = [
 [
 ("title", "LexiSolver", "LexiSolver"),
 ("subtitle", "Hebrew lexical constraints | Final project report", "אילוצים מילוליים בעברית | דוח פרויקט הגמר"),
 ("h", "1. Introduction", "1. מבוא"),
 ("p", "A lexical constraint specifies properties of a word, such as its length or its first letter. A user may request several words from a category that satisfy several rules at once. Hebrew makes this task useful for studying the difference between fluent text and exact character operations. LexiSolver combines a small character Transformer with a searchable word index.",
 "אילוץ מילולי מגדיר תכונות של מילה, כגון אורכה או האות הראשונה שלה. המשתמש יכול לבקש כמה מילים מקטגוריה שעומדות בכמה כללים יחד. בעברית המשימה מאפשרת לבחון את ההבדל בין טקסט שוטף לפעולות מדויקות על אותיות. LexiSolver משלב Transformer קטן ברמת התו עם מפתח חיפוש למילים."),
 ("p", "We compare two fine-tuned local checkpoints, one without the additional verified database subset and one with it. Both achieve 85.71% operator accuracy on 112 original test clauses. The selected database-augmented checkpoint has lower cross-entropy loss, 0.4724 versus 1.0416. On three shared questions both local systems and the recorded Gemini and Google AI answers satisfy the reviewed constraints. This small sample cannot establish general LLM failure.",
 "אנו משווים שני צ׳קפוינטים מקומיים שעברו התאמה, אחד ללא תוספת תת־קבוצת המסד שנבדקה ואחד איתה. שניהם משיגים דיוק של 85.71% בסיווג מפעילים ב־112 פסוקיות מבחן מקוריות. למודל הנבחר עם תוספת המסד שגיאת cross-entropy נמוכה יותר, 0.4724 לעומת 1.0416. בשלוש שאלות משותפות שתי המערכות המקומיות והתשובות המתועדות של Gemini ו־Google AI עומדות באילוצים שנבדקו. מדגם קטן זה אינו מוכיח כשל כללי של מודלי שפה גדולים."),
 ("fig", "performance_summary", "Accuracy on the original 112 operator clauses, evaluated locally.", "דיוק במבחן המקומי של 112 פסוקיות מפעיל מקוריות."),
 ("h", "Research questions", "שאלות המחקר"),
 ("p", "Can a compact classifier identify the intended operator? Does adding evidence-filtered database vocabulary improve held-out performance? Can a deterministic verifier correct or replace unsupported outputs while preserving the requested count? We evaluate each question separately because operator accuracy, word validity and evidence coverage measure different things.",
 "האם מסווג קטן יכול לזהות את המפעיל המבוקש? האם הוספת אוצר מילים מהמסד שסונן לפי ראיות משפרת ביצועים במבחן? האם בודק דטרמיניסטי יכול לתקן או להחליף פלט ללא ראיות מספיקות תוך שמירה על הכמות המבוקשת? כל שאלה נבדקת בנפרד משום שדיוק מפעילים, תקינות מילים וכיסוי ראיות הם מדדים שונים."),
 ],
 [
 ("h", "2. Related work", "2. עבודה קשורה"),
 ("p", "Attention allows contextual interactions between positions [1]. Subword methods address rare words through reusable units [2, 3], while BERT learns contextual representations through pretraining [4]. Our classifier instead uses character inputs and a supervised operator head. This makes spelling explicit but limits transfer to unfamiliar phrasing.",
 "מנגנון הקשב מאפשר קשרים בין מיקומים בהקשר [1]. שיטות תת־מילים מטפלות במילים נדירות באמצעות יחידות חוזרות [2, 3], ו־BERT לומד ייצוגים הקשריים באימון מקדים [4]. המסווג שלנו משתמש בתווים ובראש סיווג מפוקח. הכתיב מפורש בייצוג, אך ההכללה לניסוחים חדשים מוגבלת."),
 ("p", "Few-shot prompting can adapt general language models without changing weights [5]. Chain-of-thought and zero-shot reasoning prompts can improve some reasoning tasks [6, 7]. Such results do not guarantee exact Hebrew letter counting. An explanation may sound convincing while its final word violates a rule, so we check the word itself.",
 "הנחיה עם דוגמאות יכולה להתאים מודל שפה כללי בלי לשנות משקולות [5]. הנחיות חשיבה מדורגת וחשיבה ללא דוגמאות עשויות לסייע במשימות מסוימות [6, 7]. תוצאות אלה אינן מבטיחות ספירת אותיות מדויקת בעברית. הסבר עשוי להישמע משכנע גם כשהמילה אינה עומדת בכלל, ולכן אנו בודקים את המילה עצמה."),
 ("p", "Retrieval-augmented generation and dense passage retrieval connect generation to external evidence [8, 9]. Toolformer explores learned tool use [10]. Our verifier uses a simpler explicit index and rule checks. It supplies inspectable evidence, although its coverage is limited by the index and category mappings.",
 "שיטות יצירה בסיוע אחזור ואחזור קטעים צפוף מקשרות יצירה לראיות חיצוניות [8, 9]. Toolformer בוחן שימוש נלמד בכלים [10]. הבודק שלנו משתמש במפתח חיפוש מפורש ובבדיקת כללים פשוטה יותר. הראיות ניתנות לבדיקה, אך הכיסוי מוגבל על ידי המפתח ומיפוי הקטגוריות."),
 ("p", "Optuna searches hyperparameters using trial histories and pruning [11]. Classification metrics can emphasize different error costs [12]. We report accuracy and macro F1 alongside cross-entropy, since confidence can change even when predicted classes do not. The experiments use a fixed test split and validation-based selection.",
 "Optuna מחפש פרמטרי אימון באמצעות ניסויים ועצירה מוקדמת [11]. מדדי סיווג מדגישים סוגים שונים של שגיאות [12]. אנו מדווחים דיוק ו־macro F1 לצד cross-entropy, שכן הביטחון יכול להשתנות בלי שינוי במחלקות החזויות. הניסויים משתמשים בחלוקת מבחן קבועה ובבחירה לפי אימות."),
 ],
 [
 ("h", "3. Task, data and evaluation", "3. משימה, נתונים והערכה"),
 ("p", "A request gives a category, a count and constraints. Supported operators are exact, minimum and maximum length, starts with, ends with, contains and does not contain. A correct response contains the requested number of distinct words in the category, each satisfying every rule. Final Hebrew letter forms are folded for sorting only. Matching uses the stored spelling.",
 "בקשה כוללת קטגוריה, כמות ואילוצים. המפעילים הנתמכים הם אורך מדויק, מזערי ומרבי, מתחיל, מסתיים, מכיל ואינו מכיל. תשובה נכונה כוללת את מספר המילים הייחודיות המבוקש בקטגוריה, וכל מילה עומדת בכל הכללים. צורות סופיות מנורמלות לצורך מיון בלבד. ההתאמה משתמשת בכתיב השמור."),
 ("p", "The original clause file has 898 training, 112 validation and 112 test clauses. The shared training pipeline also uses synthetic Hebrew templates with words from the local Hugging Face snapshot roni5604/hebrew-words. Wikipedia and Wikidata supplied evidence for 117 accepted word types, split 94/12/11. These yield 77 synthetic test clauses. The additional database subset contains 77 distinct words, split 46/10/11, after excluding words already in the accepted Wikipedia pool.",
 "בקובץ הפסוקיות המקורי יש 898 פסוקיות אימון, 112 אימות ו־112 בדיקה. תהליך האימון המשותף משתמש גם בתבניות עבריות סינתטיות עם מילים מהעותק המקומי של roni5604/hebrew-words ב־Hugging Face. ויקיפדיה וויקינתונים סיפקו ראיות ל־117 מילים שהתקבלו, בחלוקה 94/12/11. מהן נוצרו 77 פסוקיות מבחן סינתטיות. תוספת המסד כוללת 77 מילים ייחודיות בחלוקה 46/10/11, לאחר הסרת מילים שכבר נכללו במאגר ויקיפדיה שהתקבל."),
 ("p", "The SQL snapshot contains 16,820 rows and 19 project categories. Project documentation records a Qwen3:14b update via local Ollama, but the original prompts and complete verification history are unavailable. The author credits roni5604 for the original Hebrew words repository. Both models use the shared HF snapshot. The with-database model additionally uses the filtered SQL subset. The local records do not establish that the SQL snapshot is identical to the linked GitHub repository.",
 "עותק ה־SQL מכיל 16,820 שורות ו־19 קטגוריות פרויקט. תיעוד הפרויקט מציין עדכון באמצעות Qwen3:14b ב־Ollama מקומי, אך ההנחיות המקוריות והיסטוריית האימות המלאה אינן זמינות. היוצר roni5604 מקבל קרדיט על מאגר המילים העבריות המקורי. שני המודלים משתמשים בעותק המשותף מ־HF. מודל המסד משתמש גם בתת־קבוצת SQL מסוננת. הרשומות המקומיות אינן מוכיחות שצילום ה־SQL זהה למאגר GitHub המקושר."),
 ("fig", "dataset_distribution", "Counts refer to original clauses and accepted word types, which are different units.", "הספירות מתייחסות לפסוקיות מקור ולמילים שהתקבלו, שהן יחידות שונות."),
 ],
 [
 ("h", "4. External LLM comparison", "4. השוואה למודלי שפה חיצוניים"),
 ("p", "The project author supplied final answers labeled Gemini and Google AI. Exact model versions, system prompts, sampling settings, costs and response times were not recorded. The three user prompts are reproduced below. Google AI may refer to a Google product using Gemini, so independence of the two systems is unknown.",
 "מחבר הפרויקט סיפק תשובות סופיות שסומנו Gemini ו־Google AI. גרסאות מדויקות, הנחיות מערכת, הגדרות דגימה, עלויות וזמני תגובה לא תועדו. שלוש שאלות המשתמש מופיעות להלן. ייתכן ש־Google AI הוא מוצר של Google המשתמש ב־Gemini, ולכן עצמאות המערכות אינה ידועה."),
 ("q", "1. כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י.",
 "1. כתוב 2 פירות. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ר. אסור למילה להכיל את האות י."),
 ("q", "2. כתוב 2 חיות. כל מילה מתחילה באות כ. כל מילה באורך של לכל היותר 5 אותיות. אסור למילה להכיל את האות ר.",
 "2. כתוב 2 חיות. כל מילה מתחילה באות כ. כל מילה באורך של לכל היותר 5 אותיות. אסור למילה להכיל את האות ר."),
 ("q", "3. כתוב 2 מקצועות. כל מילה מסתיימת באות ת. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ד.",
 "3. כתוב 2 מקצועות. כל מילה מסתיימת באות ת. כל מילה באורך של לפחות 5 אותיות. כל מילה מכילה את האות ד."),
 ("p", "Both recorded systems returned six reviewed valid words across the three questions. We found no final-answer failure in this sample. Gemini's supplied reasoning incorrectly rejected מדענית for lacking ד, although the word contains it. This is an error in the displayed reasoning, not the final answer. The assignment's requirement to demonstrate repeatable LLM failure on a larger fixed test remains unmet.",
 "שתי המערכות המתועדות החזירו שש מילים שנבדקו ונמצאו תקינות בשלוש השאלות. לא נמצא כשל בתשובה הסופית במדגם זה. בהסבר שסופק מ־Gemini נדחתה בטעות מדענית בטענה שאין בה ד, אף שהיא מכילה אותה. זו שגיאה בהסבר המוצג, ולא בתשובה הסופית. הדרישה להדגים כשל חוזר של מודלי שפה במבחן קבוע וגדול יותר טרם מולאה."),
 ],
 [
 ("h", "5. Dedicated model", "5. מודל ייעודי"),
 ("p", "The dedicated network encodes normalized characters with special boundary and padding tokens, capped at 64 positions. It uses 12 causal Transformer blocks, width 160, 10 attention heads and a feed-forward width of 320. Sinusoidal positions are added to embeddings. Mean, maximum and final-token representations are concatenated and passed to a seven-class linear head. The operator loss is cross-entropy.",
 "הרשת הייעודית מקודדת תווים מנורמלים עם סמני גבול וריפוד, עד 64 מיקומים. היא משתמשת ב־12 בלוקי Transformer סיבתיים, רוחב 160, עשרה ראשי קשב ורוחב 320 בשכבת ההזנה. להטמעות מתווסף קידוד מיקום סינוסואידלי. ייצוגי ממוצע, מקסימום ותו אחרון מחוברים לראש ליניארי של שבע מחלקות. פונקציית השגיאה היא cross-entropy."),
 ("p", "Both searches initialize each trial from the same saved 12-layer checkpoint. AdamW settings are tuned with Optuna, including learning rate, weight decay, dropout, batch size and balancing. The selection score combines original and Wikipedia validation macro F1 with a small loss penalty. Database validation is excluded from selection. Early stopping and pruning limit work. The retained runs used seed 42 and eight CPU threads.",
 "שני החיפושים מתחילים כל ניסוי מאותו צ׳קפוינט שמור של 12 שכבות. Optuna מכוון את הגדרות AdamW, ובהן קצב למידה, דעיכת משקולות, dropout, גודל מנה ואיזון. ציון הבחירה משלב macro F1 של אימות המקור וויקיפדיה עם קנס שגיאה קטן. אימות המסד אינו משמש לבחירה. עצירה מוקדמת וסינון ניסויים מגבילים את העבודה. הריצות השמורות השתמשו בזרע 42 ובשמונה תהליכוני CPU."),
 ("p", "Without DB selected trial 1, epoch 3, learning rate 5.6752e-5, decay 1.2674e-6, dropout 0.2925, batch 16 and sampler balancing. With DB selected trial 3, epoch 4, learning rate 1.8785e-5, decay 0.0009164, dropout 0.0616, batch 16 and weighted loss. Search times were 579.2 and 561.4 seconds respectively. These are recorded search runtimes, not per-query latency.",
 "ללא מסד נבחר ניסוי 1, תקופה 3, קצב למידה 5.6752e-5, דעיכה 1.2674e-6, dropout של 0.2925, מנה 16 ואיזון sampler. עם מסד נבחר ניסוי 3, תקופה 4, קצב למידה 1.8785e-5, דעיכה 0.0009164, dropout של 0.0616, מנה 16 ושגיאה משוקללת. זמני החיפוש היו 579.2 ו־561.4 שניות בהתאמה. אלה זמני חיפוש מתועדים, ולא זמני תשובה לשאלה."),
 ("fig", "validation_loss", "Validation loss for each selected trial. Training loss was not retained in these histories.", "שגיאת אימות בכל ניסוי נבחר. שגיאת האימון לא נשמרה בהיסטוריות אלה."),
 ],
 [
 ("h", "6. Tool-assisted LLM output", "6. פלט מודל שפה בסיוע כלי"),
 ("p", "We implemented an offline postprocessor for the recorded external answers. Given the known category and constraints, it keeps distinct words present in the evidence index and satisfying all spelling rules. It fills missing slots from the sorted index. If evidence is insufficient, the method returns fewer words. The implementation uses gold constraints for this diagnostic experiment, so it does not test an end-to-end LLM tool call.",
 "מימשנו עיבוד פלט מקומי לתשובות החיצוניות המתועדות. בהינתן הקטגוריה והאילוצים הידועים, הוא שומר מילים ייחודיות הנמצאות במפתח הראיות ועומדות בכל כללי הכתיב. מקומות חסרים מושלמים מהמפתח הממוין. כשאין מספיק ראיות מוחזרות פחות מילים. הניסוי האבחוני משתמש באילוצים ידועים מראש ולכן אינו בודק קריאת כלי מקצה לקצה ממודל שפה."),
 ("p", "The ablation compares raw recorded answers with the same answers after processing. Both conditions score 6/6 reviewed valid words for each external system. The verifier changed two of three answers for each system because some valid words were absent from the index. For example, אפרסמון was replaced by קרמבולה. Replacement indicates missing index coverage, not that the original word is wrong.",
 "ניסוי ההשוואה בודק את התשובות המתועדות לפני העיבוד ואחריו. בשני המצבים התקבלו 6 מתוך 6 מילים תקינות שנבדקו בכל מערכת חיצונית. הבודק שינה שתי תשובות מתוך שלוש בכל מערכת משום שחלק מהמילים התקינות לא נמצאו במפתח. לדוגמה, אפרסמון הוחלפה בקרמבולה. ההחלפה מעידה על חוסר כיסוי במפתח ואינה קובעת שהמילה המקורית שגויה."),
 ("p", "No new external API calls or GPU training were performed for this postprocessing experiment. Original external usage and cost are unknown. The method requires a reliable category index and a parser; a wrong category can still produce an incorrect answer. A future live experiment should pass extracted constraints and record API usage, latency and failures on a larger frozen test.",
 "בניסוי עיבוד הפלט לא בוצעו קריאות API חיצוניות חדשות או אימון GPU. היקף השימוש החיצוני המקורי ועלותו אינם ידועים. השיטה דורשת מפתח קטגוריות ומנתח אמינים, וקטגוריה שגויה עדיין עלולה להוביל לתשובה שגויה. ניסוי עתידי עם מודל פעיל צריך להעביר אילוצים שחולצו ולתעד שימוש ב־API, זמני תגובה וכשלים במבחן קבוע וגדול יותר."),
 ("h", "How to interpret the local demonstration", "כיצד לפרש את ההדגמה המקומית"),
 ("p", "The production demo parses explicit Hebrew constraints, then searches using Transformer-predicted operators when they agree with the parser. Disagreement causes abstention. The dedicated evaluation separately searches with predicted operators without this agreement gate. A softmax confidence is an operator score, not a calibrated probability that a word belongs to a category.",
 "בהדגמה המעשית מנותחים אילוצים עבריים מפורשים, והחיפוש משתמש במפעילי ה־Transformer כאשר הם תואמים למנתח. באי־הסכמה המערכת נמנעת מתשובה. ההערכה הייעודית מחפשת לפי מפעילים חזויים ללא בדיקת ההסכמה. ביטחון softmax הוא ציון מפעיל ואינו הסתברות מכוילת להשתייכות מילה לקטגוריה."),
 ],
 [
 ("h", "7. Results and comparison", "7. תוצאות והשוואה"),
 ("p", "The primary shared metric is exact question success, requiring two distinct valid words. Word validity is also reported per requested word. On the three shared prompts, Gemini, Google AI and both local systems each score 3/3 questions and 6/6 words. These are manually reviewed examples, not a representative external benchmark.",
 "המדד המשותף הראשי הוא הצלחה מלאה בשאלה, המחייבת שתי מילים תקינות וייחודיות. מדווחת גם תקינות לכל מילה מבוקשת. בשלוש השאלות המשותפות Gemini, Google AI ושתי המערכות המקומיות משיגים כל אחד 3/3 שאלות ו־6/6 מילים. אלה דוגמאות שנבדקו ידנית ואינן מבחן חיצוני מייצג."),
 ("fig", "constraint_satisfaction", "Valid words divided by requested words on the same questions.", "מילים תקינות חלקי מספר המילים המבוקש באותן שאלות."),
 ("p", "On the separate 112-clause test both local models score 96/112 accuracy and macro F1 0.8571. The majority-class and uniform random reference rates are both 1/7 on this balanced test. Both score 1.000 on the 77 synthetic Wikipedia clauses. The augmented model also scores 1.000 on 77 synthetic database clauses. External systems were not evaluated on these clause labels.",
 "במבחן הנפרד של 112 פסוקיות שני המודלים המקומיים משיגים 96/112 דיוק ו־macro F1 של 0.8571. שיעור הייחוס של מחלקת הרוב ושל ניחוש אחיד הוא 1/7 במבחן מאוזן זה. שניהם משיגים 1.000 ב־77 פסוקיות ויקיפדיה סינתטיות. המודל עם המסד משיג גם 1.000 ב־77 פסוקיות מסד סינתטיות. המערכות החיצוניות לא נבדקו על תוויות הפסוקיות האלה."),
 ],
 [
 ("h", "8. Analysis and discussion", "8. ניתוח ודיון"),
 ("fig", "error_analysis", "Errors by true class on the original held-out clauses.", "שגיאות לפי מחלקת אמת בפסוקיות המבחן המקוריות."),
 ("p", "Each local model misclassifies eight exact-length clauses as contains and eight contains clauses as not-contains. The confusion suggests sensitivity to subtle phrasing and negation. The test does not identify a causal mechanism. The selected with-DB model has lower original-test loss, 0.4724 versus 1.0416, while accuracy is unchanged. On matched trial 1 at epoch 3, loss is 0.6144 versus 1.0416 and accuracy remains equal. A single seed does not establish a reliable benefit.",
 "כל מודל מקומי מסווג שמונה פסוקיות אורך מדויק כמכיל ושמונה פסוקיות מכיל כלא מכיל. הבלבול מצביע על רגישות להבדלי ניסוח ולשלילה. המבחן אינו מזהה מנגנון סיבתי. למודל הנבחר עם המסד שגיאת מבחן מקורית נמוכה יותר, 0.4724 לעומת 1.0416, והדיוק לא השתנה. בניסוי 1 התואם בתקופה 3, השגיאה היא 0.6144 לעומת 1.0416 והדיוק נשאר זהה. זרע יחיד אינו מוכיח יתרון יציב."),
 ("p", "The synthetic tests share template families with training, so perfect scores may reflect template familiarity. Category evidence is not human gold. Only 260 of 605 Wikipedia word-category pairs had a type path, and 12 accepted pairs used weaker topic evidence. Coverage is not accuracy. The SQL labels are project labels, and only a small filtered subset was used for augmentation.",
 "מבחנים סינתטיים חולקים משפחות תבניות עם האימון, ולכן ציון מושלם עשוי לשקף היכרות עם תבניות. ראיות קטגוריה אינן אמת מידה אנושית. רק ל־260 מתוך 605 זוגות מילה־קטגוריה בוויקיפדיה היה מסלול טיפוס, ו־12 זוגות שהתקבלו הסתמכו על ראיית נושא חלשה יותר. כיסוי אינו דיוק. תוויות SQL הן תוויות פרויקט ורק תת־קבוצה מסוננת קטנה שימשה לתוספת האימון."),
 ("h", "9. Conclusion and limitations", "9. סיכום ומגבלות"),
 ("p", "The local approach gives inspectable, constrained answers without external inference calls. It requires labeled examples and a maintained lexicon. The sample provides no evidence that the external models are worse, and their speed and cost cannot be compared from the available records. Next steps are a larger independently annotated test, repeated seeds, matched prompts and a live tool-assisted comparison. The project uses a literature review in place of newly hand-annotated data. AI assistance was used for code, figures and report drafting. The authors must verify the sources and results before submission.",
 "הגישה המקומית מספקת תשובות מוגבלות וניתנות לבדיקה ללא קריאות חיזוי חיצוניות. היא דורשת דוגמאות מתויגות ומילון מתוחזק. המדגם אינו מוכיח שהמודלים החיצוניים חלשים יותר, והרשומות אינן מאפשרות להשוות מהירות ועלות. צעדים הבאים הם מבחן גדול עם תיוג עצמאי, זרעים חוזרים, הנחיות תואמות והשוואה חיה בסיוע כלי. הפרויקט כולל סקירת ספרות במקום נתונים חדשים שתויגו ידנית. סיוע AI שימש לקוד, לתרשימים ולכתיבת טיוטת הדוח. על המחברים לבדוק את המקורות והתוצאות לפני ההגשה."),
 ],
]

def prop(parent, tag, val=None):
    el=OxmlElement(tag)
    if val is not None: el.set(qn("w:val"), str(val))
    parent.append(el)
    return el
def direction(paragraph, he):
    if he:
        paragraph.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        paragraph._p.get_or_add_pPr().find(qn("w:jc")).set(qn("w:val"),"start")
        pr=paragraph._p.get_or_add_pPr()
        bidi=OxmlElement("w:bidi")
        pr.insert_element_before(bidi,"w:spacing","w:ind","w:jc","w:textDirection","w:rPr")
def text_run(p, text, he, bold=False, size=None):
    # Keep Latin identifiers and numbers in left-to-right runs inside Hebrew paragraphs.
    chunks=re.split(r"([A-Za-z0-9][A-Za-z0-9 ._:/%+–-]*[A-Za-z0-9%]|[A-Za-z0-9])",text) if he else [text]
    for chunk in chunks:
        if not chunk: continue
        run=p.add_run(chunk)
        run.bold=bold
        run.font.name="Arial"
        if size: run.font.size=Pt(size)
        if he:
            is_he=bool(re.search(r"[\u0590-\u05ff]",chunk))
            prop(run._r.get_or_add_rPr(),"w:rtl", "1" if is_he else "0")
            prop(run._r.get_or_add_rPr(),"w:lang", "he-IL" if is_he else "en-US")
def paragraph(doc, text, he=False, style=None, size=None):
    p=doc.add_paragraph(style=style)
    direction(p,he)
    text_run(p,text,he,size=size)
    return p
def add_table(doc, rows, he=False):
    table=doc.add_table(rows=0, cols=len(rows[0]))
    table.style="Table Grid"
    table.alignment=WD_TABLE_ALIGNMENT.RIGHT if he else WD_TABLE_ALIGNMENT.CENTER
    if he: prop(table._tbl.tblPr,"w:bidiVisual")
    for i,row in enumerate(rows):
        cells=table.add_row().cells
        for cell,value in zip(cells,row):
            p=cell.paragraphs[0]
            is_he=he or bool(re.search(r"[\u0590-\u05ff]",str(value)))
            direction(p,is_he)
            text_run(p,str(value),is_he,bold=i==0,size=9)
            p.paragraph_format.space_after=Pt(2)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
def generate(he=False):
    lang="he" if he else "en"
    doc=Document()
    sec=doc.sections[0]
    if he:
        bidi=OxmlElement("w:bidi")
        sec._sectPr.insert_element_before(bidi,"w:docGrid")
    sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
    sec.top_margin=Inches(.72); sec.bottom_margin=Inches(.72)
    sec.left_margin=Inches(.85); sec.right_margin=Inches(.85)
    normal=doc.styles["Normal"]
    normal.font.name="Arial"; normal.font.size=Pt(11)
    normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.line_spacing=1.12
    for style in ("Title","Subtitle","Heading 1","Heading 2"):
        doc.styles[style].font.name="Arial"
    for pi,page in enumerate(PAGES):
        if pi: doc.add_page_break()
        for item in page:
            kind=item[0]
            if kind=="fig":
                p=doc.add_paragraph()
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(str(ROOT/"documentation/figures"/lang/(item[1]+".png")),width=Inches(5.05))
                cap=paragraph(doc,item[3] if he else item[2],he,size=9)
                cap.paragraph_format.space_after=Pt(4)
            else:
                txt=item[2] if he else item[1]
                style={"title":"Title","subtitle":"Subtitle","h":"Heading 1"}.get(kind)
                p=paragraph(doc,txt,he,style,size=10 if kind=="q" else None)
                if kind=="q":
                    p.paragraph_format.space_after=Pt(4)
        if pi==3:
            add_table(doc, [
                ["Model","Fruits","Animals","Professions"] if not he else ["מודל","פירות","חיות","מקצועות"],
                ["Gemini","אפרסק, אפרסמון","כלב, כבשה","מהנדסת, מיילדת"],
                ["Google AI","אפרסק, אפרסמון","כלב, כבשה","מיילדת, מדענית"],
            ],he)
        if pi==4:
            add_table(doc, [
                ["Setting","Without DB","With DB"] if not he else ["הגדרה","ללא מסד","עם מסד"],
                ["Layers / heads","12 / 10","12 / 10"] if not he else ["שכבות / ראשים","12 / 10","12 / 10"],
                ["Training examples","4,326","4,648"] if not he else ["דוגמאות אימון","4,326","4,648"],
                ["Best trial / epoch","1 / 3","3 / 4"] if not he else ["ניסוי / תקופה נבחרים","1 / 3","3 / 4"],
            ],he)
        if pi==6:
            local=read("results/local/model_quality_report.json")
            shared=read("results/shared_comparison.json")["models"]
            rows=[["Model","Shared exact","Words valid","Clause accuracy","Clause loss"] if not he else
                  ["מודל","שאלות תקינות","מילים תקינות","דיוק פסוקיות","שגיאת פסוקיות"]]
            for name,label in [("Gemini","Gemini"),("Google AI","Google AI"),("without_db","Without DB" if not he else "ללא מסד"),("with_db","With DB" if not he else "עם מסד")]:
                v=shared[name]
                m=local["models"].get(name,{}).get("original_test",{})
                rows.append([label, str(v["exact_questions"])+"/"+str(v["questions"]),
                             str(v["valid_words"])+"/"+str(v["requested_words"]),
                             ("%.2f%%"%(100*m["accuracy"])) if m else "—",
                             ("%.4f"%m["loss"]) if m else "—"])
            add_table(doc,rows,he)
    doc.add_page_break()
    paragraph(doc,"10. References" if not he else "10. מקורות",he,"Heading 1")
    paragraph(doc,"Titles are retained in their original language." if not he else "שמות המאמרים נשמרו בשפת המקור.",he)
    for i,(author,title,venue,url) in enumerate(REFS,1):
        p=paragraph(doc,f"[{i}] {author}. {title}. {venue}. {url}",he,size=9)
        p.paragraph_format.space_after=Pt(4)
    paragraph(doc, "Data and software sources" if not he else "מקורות נתונים ותוכנה",he,"Heading 2")
    paragraph(doc, "roni5604, hebrew-words-db — https://github.com/roni5604/hebrew-words-db\nroni5604/hebrew-words — https://huggingface.co/datasets/roni5604/hebrew-words\nHebrew Wikipedia and Wikidata — https://he.wikipedia.org/ and https://www.wikidata.org/\nPyTorch — https://pytorch.org/ | Optuna — https://optuna.org/",he,size=9)
    dest=ROOT/"documentation/project_document"/("hebrew" if he else "english")/("Project_Document_Completed_HE.docx" if he else "Project_Document_Completed_EN.docx")
    doc.save(dest)
    print(dest)
if __name__ == "__main__":
    generate(False)
    generate(True)

