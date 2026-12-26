"""Offline constraint search over evidence-bearing Wikipedia/Wikidata words."""
import json,re
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from chat_models import _request,_matches,_load_model,ALIASES,NUMBERS

FINAL=str.maketrans("ךםןףץ","כמנפצ")
def sortkey(w):return w.translate(FINAL),w
def letter_value(s):
 vals=re.findall(r'(?:האות|באות|אות)\s+([א-ת])(?![א-ת])',s)
 if len(vals)!=1:raise ValueError("נדרשת אות עברית יחידה בכל אילוץ: "+s)
 return vals[0]
def parse_clause(s):
 # Resolve length bounds before negation, so "לא פחות" is a lower bound.
 nums=re.findall(r'\d+',s)
 is_length=bool(re.search(r'אורך|אותיות|מספר\s+האותיות',s))
 if is_length and nums:
  if len(nums)!=1 or int(nums[0])<1:raise ValueError("נדרש ערך אורך יחיד: "+s)
  if re.search(r'לפחות|מינימום|לא\s+פחות|לכל\s+הפחות',s):op="length_ge"
  elif re.search(r'היותר|מקסימום|לא\s+יותר|לא\s+יעלה|\bעד\s+\d',s):op="length_le"
  elif re.search(r'בדיוק|שווה|\bהוא\b|\bהיא\b|באורך|אורך',s):op="length_eq"
  else:raise ValueError("סוג אילוץ אורך לא מוכר: "+s)
  return op,int(nums[0])
 if nums:raise ValueError("מספר לא צפוי באילוץ: "+s)
 if re.search(r'לא\s+(?:מתחיל|מסתיי|תתחיל|תסתיי)|אסור.*(?:להתחיל|להסתיים)',s):
  raise ValueError("שלילה של התחלה או סיום אינה נתמכת: "+s)
 if re.search(r'מתחיל|תתחיל|הראשונ|פותח|הפותח',s):op="starts_with"
 elif re.search(r'מסתיי|תסתיי|האחרונ|מסיימ|המסיימ|נגמר',s):op="ends_with"
 elif re.search(r'אסור|ללא|אינ[הו]\s+|לא\s+(?:מכיל|תכיל|יכיל|כולל)',s):op="not_contains"
 elif re.search(r'מכיל|תכיל|להכיל|כולל|תכלול|מופיע|להופיע',s):op="contains"
 else:raise ValueError("אילוץ לא מוכר, נדרש ניסוח מפורש: "+s)
 return op,letter_value(s)

def parse(question,categories):
 # Split coordinated clauses before parsing, and refuse ambiguous mixed clauses.
 parts=[x.strip() for x in re.split(r'[.!?;,\n]+|\s+ו(?=כל\s+מילה|אסור|(?:אורך|אורכ(?:ה|ו|ם|ן))\s|אינה\s|אינו\s|אינם\s|אינן\s|המילה\s+)',question.strip()) if x.strip()]
 if not parts:raise ValueError("הבקשה ריקה")
 head=parts[0]
 m=re.search(r'\s+(?=כל\s+מילה|אסור\s|אורך\s+כל|באורך\s|שמתחיל|שמסתיי|שמכיל)',head)
 if m:
  parts=[head[:m.start()],head[m.end():],*parts[1:]]
 count,cat,_=_request(parts[0],categories)
 # Reject unparsed text in the request header, which could hide a constraint.
 residual=parts[0]
 for label in sorted([categories[cat],*ALIASES.get(cat,[])],key=len,reverse=True):
  residual=re.sub(r'(?<![א-ת])'+re.escape(label)+r'(?![א-ת])',' ',residual)
 residual=re.sub(r'(?<![א-ת\d])(?:\d+|'+ '|'.join(sorted(NUMBERS,key=len,reverse=True))+r')(?![א-ת\d])',' ',residual)
 tokens=residual.split()
 allowed={"כתוב","תן","מצא","הצג","לי","בבקשה","מילה","מילים","מהקטגוריה","בקטגוריה","של"}
 if any(t not in allowed for t in tokens):
  raise ValueError("נמצא טקסט שלא פוענח בכותרת הבקשה: "+residual)
 constraints=[]
 for s in parts[1:]:
  # A single clause with two independent predicates must be split or clarified.
  if re.search(r'וגם|וכן|ובנוסף',s):raise ValueError("יש להפריד אילוצים במשפטים נפרדים: "+s)
  constraints.append((s,*parse_clause(s)))
 return count,cat,constraints

class WikiIndex:
 def __init__(self,path):
  self.path=Path(path)
  self.words=json.loads(self.path.read_text(encoding="utf8"))
  manual_path=self.path.with_name("manual_candidates.json")
  if manual_path.exists():
   manual=json.loads(manual_path.read_text(encoding="utf8"))
   for word,item in manual.get("candidates",{}).items():
    records=self.words.setdefault(word,[])
    if not any(r.get("category")==item["category"] and r.get("accepted_for_use") for r in records):
     records.append({"category":item["category"],"accepted_for_use":True,
      "verification":"manual_candidate_not_independently_verified",
      "candidate_review":"assistant_curated_pending_user_review","source_note":item["reason"]})
  self.post=defaultdict(set)
  self.evidence={}
  for word,records in self.words.items():
   for rec in records:
    if not rec.get("accepted_for_use",False):continue
    cat=rec["category"]
    self.evidence[(cat,word)]=rec
    self.post[(cat,"all",None)].add(word)
    self.post[(cat,"length",len(word))].add(word)
    self.post[(cat,"starts_with",word[0])].add(word)
    self.post[(cat,"ends_with",word[-1])].add(word)
    for ch in set(word):self.post[(cat,"contains",ch)].add(word)
  self.categories={k:k for k in ()}
 def search(self,cat,constraints):
  allwords=self.post.get((cat,"all",None),set())
  sets=[]
  for _,op,v in constraints:
   if op=="length_eq":s=self.post.get((cat,"length",v),set())
   elif op in ("length_ge","length_le"):
    lengths=[k for k in self.post if k[0]==cat and k[1]=="length" and (k[2]>=v if op=="length_ge" else k[2]<=v)]
    s=set().union(*(self.post[k] for k in lengths))
   elif op=="not_contains":s=allwords-self.post.get((cat,"contains",v),set())
   else:s=self.post.get((cat,op,v),set())
   sets.append(s)
  result=set.intersection(*sorted(sets,key=len)) if sets else set(allwords)
  return sorted(result,key=lambda w:(
   self.evidence[(cat,w)].get("verification")=="manual_candidate_not_independently_verified",
   sortkey(w)))

@lru_cache(maxsize=2)
def index(path):return WikiIndex(path)

def answer(question,code_dir,run_name,model_name,use_model=True,checkpoint=None,category_model_path=None):
 """Solve from explicit parsed constraints; keep model operator output diagnostic."""
 code_dir=Path(code_dir).resolve()
 db=code_dir.parent/"data"/"lexicon.sqlite"
 import sqlite3
 from chat_models import _value
 with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:
  categories=dict(c.execute("select id,label from categories"))
 count,cat,clauses=parse(question,categories)
 model=_load_model(str(checkpoint or (code_dir/"runs"/run_name/model_name/"transformer_parser.pt"))) if use_model else None
 interpretation=[]
 agreement=True
 for text,op,value in clauses:
  item={"clause":text,"operator":op,"value":value,"used_for_search":True}
  if model:
   pred,conf=model.predict(text)
   try: pred_value=_value(text,pred)
   except ValueError: pred_value=None
   item.update(model_operator=pred,model_value=pred_value,model_confidence=conf,
               agreement=pred==op and pred_value==value)
   agreement=agreement and item["agreement"]
  interpretation.append(item)
 idx=index(str(code_dir.parent/"wiki_word/wiki_word.json"))
 words=idx.search(cat,clauses)
 scores={}
 if category_model_path and words:
  bundle=_category_model(str(category_model_path))
  if cat in bundle["classes"]:
   col=bundle["classes"].index(cat)
   probs=bundle["model"].predict_proba(words)[:,col]
   scores=dict(zip(words,map(float,probs)))
   words=sorted(words,key=lambda w:(-scores[w],sortkey(w)))
 return {"status":"MATCH" if len(words)>=count else "INSUFFICIENT_EVIDENCE",
         "category":categories[cat],"category_id":cat,"requested_count":count,"eligible_count":len(words),
         "words":[{"word":w,"evidence":idx.evidence[(cat,w)],"category_model_score":scores.get(w),
                   "category_semantics_independently_verified":idx.evidence[(cat,w)].get("verification")!="manual_candidate_not_independently_verified"}
                  for w in words[:count]],
         "interpretation":interpretation,"model_agreement":agreement,
         "evidence_note":"The explicit parser controls candidate retrieval. Manual lexical candidates are marked separately and need independent category review."}

@lru_cache(maxsize=2)
def _category_model(path):
 import joblib
 return joblib.load(path)

def suggest_categories(word,model_path,limit=3):
 """Weak-label model suggestions for review only. Scores do not verify membership."""
 bundle=_category_model(str(model_path))
 probs=bundle["model"].predict_proba([word])[0]
 return sorted(zip(bundle["classes"],map(float,probs)),key=lambda x:-x[1])[:limit]
