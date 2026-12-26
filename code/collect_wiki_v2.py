"""Collect Wikipedia titles, then validate typed paths in Wikidata. Network only at build time."""
import argparse,json,time,urllib.parse,urllib.request,urllib.error,re
from pathlib import Path
from datetime import datetime,timezone
from tqdm.auto import tqdm
CATS={
"domain_animals":["יונקים","עופות","דגים","חרקים","זוחלים","דו-חיים"],
"domain_food":["מאכלים","מזון"],"domain_food_cakes":["עוגות"],
"domain_food_fruit":["פירות"],"domain_food_spices":["תבלינים"],
"domain_gentilics":["לאומים"],"domain_home":["רהיטים","כלי בית"],
"domain_judaism":["יהדות","חגים יהודיים"],"domain_law_econ":["משפטים","משפט"],
"domain_medicine":["רפואה","מחלות"],"domain_mil_sport_arts":["ענפי ספורט"],
"domain_nature":["תופעות טבע","טבע"],"domain_people":["בני אדם"],
"domain_plants":["צמחים","פרחים","עצים"],"domain_science":["ענפי המדע"],
"domain_tech":["טכנולוגיה"],"modern_tech_culture_slang":["סלנג"],
"nature_science_health":["בריאות"],"verbal_nouns_professions":["מקצועות"]}
# Targets represent narrower concepts. Unmapped categories remain unverified.
TARGETS={
"domain_animals":["Q729"],"domain_plants":["Q756"],"domain_food_fruit":["Q3314483","Q1364"],
"domain_food":["Q2095"],"domain_food_cakes":["Q13276"],"domain_food_spices":["Q42527"],
"domain_home":["Q14745","Q369594"],"domain_law_econ":["Q7748"],
"domain_mil_sport_arts":["Q349","Q2312410"],"domain_nature":["Q1322005"],
"domain_science":["Q2465832"],"domain_tech":["Q11016"],
"domain_medicine":["Q930752","Q11190"],"verbal_nouns_professions":["Q12737077","Q28640"]}
FINAL=str.maketrans("ךםןףץ","כמנפצ")
def key(w):return w.translate(FINAL),w
def query(url,**params):
 params.update(format="json",formatversion=2,maxlag=5)
 addr=url+"?"+urllib.parse.urlencode(params)
 for i in range(7):
  try:
   req=urllib.request.Request(addr,headers={"User-Agent":"HebrewConstraintResearch/2.0 (academic lexical dataset)"})
   with urllib.request.urlopen(req,timeout=60) as f:d=json.load(f)
   if "error" in d:raise RuntimeError(str(d["error"]))
   time.sleep(.8)
   return d
  except (OSError,RuntimeError) as e:
   if i==6:raise
   delay=60 if isinstance(e,urllib.error.HTTPError) and e.code==429 else min(30,2**i)
   print("retry",delay,str(e)[:100],flush=True);time.sleep(delay)
def dump(p,obj):
 tmp=p.with_suffix(p.suffix+".tmp");tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8");tmp.replace(p)
def claims(entity,prop):
 result=[]
 for c in entity.get("claims",{}).get(prop,[]):
  if c.get("rank")=="deprecated":continue
  v=c.get("mainsnak",{}).get("datavalue",{}).get("value",{})
  if isinstance(v,dict) and "id" in v:result.append(v["id"])
 return sorted(set(result))
def collect(out,limit):
 out.mkdir(parents=True,exist_ok=True)
 rawpath=out/"wiki_raw.json"; statepath=out/"collect_state.json"
 raw=json.loads(rawpath.read_text()) if rawpath.exists() else {}
 state=json.loads(statepath.read_text()) if statepath.exists() else {}
 tasks=[(cid,category) for cid,categories in CATS.items() for category in categories]
 for cid,category in tqdm(tasks,desc="Collecting Hebrew Wikipedia categories",unit="category"):
   sk=cid+"|"+category
   if sk in state:continue
   rows=[];cont={}
   while len(rows)<limit:
    d=query("https://he.wikipedia.org/w/api.php",action="query",generator="categorymembers",
      gcmtitle="קטגוריה:"+category,gcmnamespace=0,gcmtype="page",gcmlimit=min(50,limit-len(rows)),
      prop="pageprops|info",ppprop="disambiguation|wikibase_item",**cont)
    rows.extend(d.get("query",{}).get("pages",[]))
    cont=d.get("continue",{})
    if not cont:break
   kept=0
   for page in rows:
    word=page["title"].strip();props=page.get("pageprops",{})
    if "disambiguation" in props or not re.fullmatch(r"[א-ת]{2,16}",word):continue
    q=props.get("wikibase_item")
    if not q:continue
    rec={"category":cid,"wiki_category":category,"page_id":page["pageid"],"revision_id":page.get("lastrevid"),
         "qid":q,"url":"https://he.wikipedia.org/?curid="+str(page["pageid"])}
    lst=raw.setdefault(word,[])
    if not any(x["category"]==cid and x["qid"]==q for x in lst):lst.append(rec);kept+=1
   state[sk]={"seen":len(rows),"kept":kept}
   dump(rawpath,{w:raw[w] for w in sorted(raw,key=key)});dump(statepath,state)
   print(sk,state[sk],flush=True)
 return raw,state
def verify(out,raw):
 cachepath=out/"entity_cache.json"
 cache=json.loads(cachepath.read_text()) if cachepath.exists() else {}
 def get(ids):
  missing=sorted(set(ids)-cache.keys())
  for i in tqdm(range(0,len(missing),50),desc="Caching Wikidata entities",unit="batch",leave=False):
   batch=missing[i:i+50]
   d=query("https://www.wikidata.org/w/api.php",action="wbgetentities",ids="|".join(batch),props="claims")
   for q,e in d.get("entities",{}).items():
    cache[q]={p:claims(e,p) for p in ("P31","P279","P171")}
   dump(cachepath,cache)
   print("entities cached",len(cache),flush=True)
  return {q:cache.get(q,{}) for q in ids}
 # Restrict paths to P31/P279* or P279*, and P171* for biological taxa.
 pairs={(r["qid"],r["category"]) for rs in raw.values() for r in rs if r["category"] in TARGETS}
 get({q for q,cat in pairs})
 paths={pair:{pair[0]:[pair[0]]} for pair in pairs}
 frontier={pair:[(pair[0],"start",[pair[0]])] for pair in pairs}
 solved={pair for pair in pairs if pair[0] in TARGETS[pair[1]]}
 for depth in tqdm(range(22),desc="Following Wikidata type paths",unit="level"):
  nxt={}
  for pair,nodes in frontier.items():
   if pair in solved:continue
   root,cat=pair
   for node,mode,path in nodes:
    ent=cache.get(node,{})
    if mode=="start":
     edges=[("P31","class"),("P279","class")]
     if cat in ("domain_animals","domain_plants"):edges.append(("P171","taxon"))
    elif mode=="class" and depth<4:edges=[("P279","class")]
    elif mode=="taxon" and depth<20:edges=[("P171","taxon")]
    else:edges=[]
    for prop,newmode in edges:
     for dest in ent.get(prop,[]):
      if dest in paths[pair] or len(paths[pair])>=100:continue
      p=path+[prop,dest];paths[pair][dest]=p
      if dest in TARGETS[cat]:
       solved.add(pair);break
      nxt.setdefault(pair,[]).append((dest,newmode,p))
     if pair in solved:break
    if pair in solved:break
  if not nxt:break
  get({q for nodes in nxt.values() for q,mode,path in nodes})
  frontier=nxt
  print("depth",depth+1,"solved",len(solved),"frontier",sum(map(len,nxt.values())),flush=True)
 result={};supported=0;total=0
 for w,records in raw.items():
  for r in records:
   total+=1
   path=next((paths.get((r["qid"],r["category"]),{}).get(t) for t in TARGETS.get(r["category"],[])
              if t in paths.get((r["qid"],r["category"]),{})),None)
   rec=dict(r,verification="type_path" if path else "category_only",type_path=path)
   supported+=bool(path)
   result.setdefault(w,[]).append(rec)
 dump(out/"wiki_word.json",{w:result[w] for w in sorted(result,key=key)})
 dump(out/"manifest.json",{"retrieved_utc":datetime.now(timezone.utc).isoformat(),"source":"Hebrew Wikipedia categorymembers and Wikidata claims",
  "unique_words":len(result),"word_category_pairs":total,"type_path_pairs":supported,
  "type_path_coverage":supported/total if total else 0,"targets":TARGETS,
  "warning":"Type paths are evidence, not calibrated probabilities. Category-only rows are unverified. P171 follows taxonomic parent; P279 follows subclass. No independent human audit.",
  "sort":"Hebrew alphabet, final forms folded for sorting only","attribution":"Wikipedia page URLs and revisions in each record; Wikidata structured data CC0."})
 return result
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);ap.add_argument("--limit",type=int,default=150)
 ap.add_argument("--verify-only",action="store_true");a=ap.parse_args()
 raw=json.loads((a.out/"wiki_raw.json").read_text()) if a.verify_only else collect(a.out,a.limit)[0]
 verify(a.out,raw)
