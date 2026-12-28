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

CLAUSE_START_TOKEN = "<c_start>"
CLAUSE_STOP_TOKEN = "<c_stop>"


def _predicate_count(sentence):
    """Count independent CSP predicates in one required period-delimited sentence."""
    length = int(bool(re.search(r"(?:אורך|באורך|מספר\s+האותיות|אותיות)", sentence)))
    starts = int(bool(re.search(r"מתחיל|תתחיל|הראשונ|פותח", sentence)))
    ends = int(bool(re.search(r"מסתיי|תסתיי|האחרונ|מסיימ|נגמר", sentence)))
    negative = int(bool(re.search(r"אינ[הו]|אינם|אינן|אסור|ללא|לא\s+(?:מכיל|תכיל|יכיל|כולל)", sentence)))
    positive = int(bool(re.search(r"מכיל|מכילה|מכילים|תכיל|להכיל|כולל|תכלול|מופיע|להופיע", sentence)))
    # A negative contains predicate is one predicate, not two.
    if negative and positive:
        positive = 0
    return length + starts + ends + negative + positive


def parse(question,categories):
    """Parse a strict question: one header plus one atomic constraint per period."""
    question = question.strip()
    if not question.endswith("."):
        raise ValueError("כל משפט, כולל כל אילוץ, חייב להסתיים בנקודה.")
    sentences = [part.strip() for part in question[:-1].split(".") if part.strip()]
    if len(sentences) < 2:
        raise ValueError("נדרשת כותרת ואחריה לפחות משפט אילוץ אחד.")
    header, constraint_sentences = sentences[0], sentences[1:]
    count, cat, header_constraints = _request(header, categories)
    if header_constraints or _predicate_count(header):
        raise ValueError("הכותרת צריכה לכלול רק כמות וקטגוריה; כתבו כל אילוץ במשפט נפרד.")
    constraints = []
    for number, sentence in enumerate(constraint_sentences, start=1):
        if _predicate_count(sentence) != 1:
            raise ValueError(
                f"משפט אילוץ {number} מכיל אפס או כמה תנאים. כתבו תנאי אחד במשפט והוסיפו נקודה."
            )
        op, value = parse_clause(sentence)
        constraints.append((sentence, op, value))
    return count, cat, constraints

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
  # The training variant with_db used these Wikidata-verified records, so
  # inference must expose the same evidence-bearing candidates too.
  db_path=self.path.parent.parent/"verified_db"/"verified_db_words.json"
  if db_path.is_file():
   verified=json.loads(db_path.read_text(encoding="utf8"))
   for word,records in verified.items():
    for record in records:
     if not record.get("accepted_for_use") or record.get("verification")!="type_path":
      continue
     existing=self.words.setdefault(word,[])
     if not any(r.get("category")==record.get("category") and
                r.get("verification")=="type_path" for r in existing):
      existing.append(dict(record))
  semantic_path=self.path.parent.parent/"data"/"semantic_lexicon_v2.json"
  if semantic_path.is_file():
   semantic=json.loads(semantic_path.read_text(encoding="utf8"))
   for record in semantic.get("records",[]):
    if record.get("accepted_for_use"):
     self.words.setdefault(record["word"],[]).append(dict(record))
  self.post=defaultdict(set)
  self.evidence={}
  evidence_rank={"type_path":0,"academy_dictionary_category":1,
                 "academy_dictionary_plus_curated_category":1,
                 "official_statistics_country_label":1,"curated_common_color":2,
                 "curated_common_fruit":2}
  generic_labels={"פרי","צמח","צמחים","חיה","חיות","בעל","בעלי","חיים","צבע","צבעים","ירק","ירקות","מדינה","מדינות","ארץ","ארצות"}
  for word,records in self.words.items():
   for rec in records:
    if not rec.get("accepted_for_use",False):continue
    verification=rec.get("verification")
    if verification not in evidence_rank:continue
    cat=rec["category"]
    if word in generic_labels or len(word)<2 or not re.fullmatch(r"[א-תךםןףץ]+",word):continue
    if cat in {"domain_animals","domain_food_fruit","domain_plants","domain_professions","verbal_nouns_professions","domain_vegetables"} and word.endswith(("יים","יות","ים","ות")):
     continue
    key=(cat,word)
    prior=self.evidence.get(key)
    if prior is None or evidence_rank[verification] < evidence_rank.get(prior.get("verification"),99):
     self.evidence[key]=rec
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
 categories.update({"domain_colors":"צבעים","domain_vegetables":"ירקות","domain_countries":"מדינות"})
 count,cat,clauses=parse(question,categories)
 model=_load_model(str(checkpoint or (code_dir/"runs"/run_name/model_name/"transformer_parser.pt"))) if use_model else None
 interpretation=[]
 agreement=True
 for clause_number,(text,op,value) in enumerate(clauses, start=1):
  item={"constraint_id":clause_number,"clause":text,"operator":op,"value":value,"used_for_search":True,
        "model_input":f"{CLAUSE_START_TOKEN} {text} {CLAUSE_STOP_TOKEN}"}
  if model:
   tagged=f"{CLAUSE_START_TOKEN} {text} {CLAUSE_STOP_TOKEN}"
   pred,conf=model.predict(tagged)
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
 result={"status":"MATCH" if len(words)>=count else "INSUFFICIENT_EVIDENCE",
         "category":categories[cat],"category_id":cat,"requested_count":count,"eligible_count":len(words),
         "words":[{"word":w,"evidence":idx.evidence[(cat,w)],"category_model_score":scores.get(w),
                   "formal_checks":[_explain_check(w,text,op,value) for text,op,value in clauses],
                   "category_semantics_independently_verified":idx.evidence[(cat,w)].get("verification")=="type_path"}
                  for w in words[:count]],
         "constraint_count":len(clauses),"constraint_segments":[
          {"constraint_id":i,"text":text,"start_token":CLAUSE_START_TOKEN,"stop_token":CLAUSE_STOP_TOKEN}
          for i,(text,_,_) in enumerate(clauses,start=1)],
         "interpretation":interpretation,"model_agreement":agreement,
         "evidence_note":"The explicit parser controls candidate retrieval. Manual lexical candidates are marked separately and need independent category review."}
 return explain_answer(result)

@lru_cache(maxsize=2)
def _category_model(path):
 import joblib
 return joblib.load(path)

def _explain_check(word, text, op, value):
 """Return a transparent explanation for one deterministic formal check."""
 passed=_matches(word,op,value)
 if op.startswith("length_"):
  observed=f"אורך {len(word)} אותיות"
 elif op=="starts_with":
  observed=f"מתחילה באות {word[0]}"
 elif op=="ends_with":
  observed=f"מסתיימת באות {word[-1]}"
 elif op=="contains":
  observed=f"האות {value} {'נמצאת' if passed else 'אינה נמצאת'} במילה"
 elif op=="not_contains":
  observed=f"האות {value} {'אינה נמצאת' if passed else 'נמצאת'} במילה"
 else:
  observed=f"בדיקת {op}"
 return {"constraint":text,"operator":op,"value":value,"passed":bool(passed),
         "observed":observed,"explanation_he":f"{'עבר' if passed else 'נכשל'}: {text} ({observed})."}

def explain_answer(result):
 """Describe only checks and source evidence already present in the result."""
 category=result.get("category","הקטגוריה המבוקשת")
 for item in result.get("words",[]):
  source=item.get("evidence",{})
  source_name=source.get("source_title") or source.get("source") or "מקור הקורפוס"
  verification=source.get("verification","")
  if verification=="type_path":
   membership=f"ראיית הקטגוריה: מסלול סוג ב־Wikidata ({source_name})."
  elif verification.startswith("academy_dictionary"):
   membership=f"ראיית הקטגוריה: הופעה במילון האקדמיה ({source_name}); נדרשת בדיקת אדם לאימות סמנטי."
  else:
   membership=f"ראיית הקטגוריה: {source_name}; זו ראיית מקור ולא תווית אנושית מכוילת."
  checks=item.get("formal_checks",[])
  item["explanation_he"]=(f"{item['word']} הוחזרה לקטגוריית {category}. "
      + " ".join(check["explanation_he"] for check in checks) + " " + membership)
 result["explanation_note"]="ההסבר נגזר מבדיקות הקוד וממקור הרשומה. הוא אינו הסתברות ואינו הופך ראיית קטגוריה לאימות אנושי."
 return result

def suggest_categories(word,model_path,limit=3):
 """Weak-label model suggestions for review only. Scores do not verify membership."""
 bundle=_category_model(str(model_path))
 probs=bundle["model"].predict_proba([word])[0]
 return sorted(zip(bundle["classes"],map(float,probs)),key=lambda x:-x[1])[:limit]
