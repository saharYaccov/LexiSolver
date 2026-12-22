"""Train a word-category reranker on weak type-path labels. Scores are not verification."""
import argparse,json,hashlib
from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import f1_score
def bucket(w):return int(hashlib.sha256(w.encode()).hexdigest()[:8],16)%100
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--wiki",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
 a=ap.parse_args()
 if a.out.exists():raise FileExistsError(a.out)
 a.out.mkdir(parents=True)
 data=json.loads(a.wiki.read_text(encoding="utf8"))
 labels={w:sorted({r["category"] for r in rs if r.get("accepted_for_use",False)}) for w,rs in data.items()}
 labels={w:v for w,v in labels.items() if v}
 train=[w for w in labels if bucket(w)<80];val=[w for w in labels if 80<=bucket(w)<90];test=[w for w in labels if bucket(w)>=90]
 if not train or not val or not test:raise ValueError("Insufficient word splits")
 mlb=MultiLabelBinarizer()
 y=mlb.fit_transform([labels[w] for w in train])
 clf=make_pipeline(TfidfVectorizer(analyzer="char",ngram_range=(2,5),sublinear_tf=True),
                   OneVsRestClassifier(LogisticRegression(max_iter=1000,class_weight="balanced",random_state=42)))
 clf.fit(train,y)
 def metrics(words):
  truth=mlb.transform([labels[w] for w in words]);probs=clf.predict_proba(words)
  pred=(probs>=.5).astype(int)
  top=probs.argmax(axis=1)
  return {"n":len(words),"micro_f1":float(f1_score(truth,pred,average="micro",zero_division=0)),
          "macro_f1":float(f1_score(truth,pred,average="macro",zero_division=0)),
          "top1_hit":sum(bool(truth[i,j]) for i,j in enumerate(top))/len(words)}
 joblib.dump({"model":clf,"classes":list(mlb.classes_)},a.out/"category_reranker.joblib")
 report={"train_words":len(train),"validation":metrics(val),"test":metrics(test),
         "classes":list(mlb.classes_),"split":"SHA256 word 80/10/10",
         "warning":"Evaluates agreement with Wikidata type-path and Wikipedia topic labels, not independent semantic accuracy. Scores are not verification."}
 (a.out/"category_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
