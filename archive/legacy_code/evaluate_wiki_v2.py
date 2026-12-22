import argparse,json,sqlite3,sys,time,random
from pathlib import Path
from collections import Counter
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--project",type=Path,required=True)
 ap.add_argument("--wiki",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
 a=ap.parse_args();sys.path.insert(0,str(a.project/"code"));sys.path.insert(0,str(Path(__file__).parent))
 from chat_models import _request,_matches
 from offline_chat import explicit_operator,value_for
 from wiki_constraint import parse,WikiIndex
 db=sqlite3.connect((a.project/"data/lexicon.sqlite").as_uri()+"?mode=ro",uri=True)
 cats=dict(db.execute("select id,label from categories"));db.close()
 start=time.perf_counter();idx=WikiIndex(a.wiki);build=time.perf_counter()-start
 report={"index_build_seconds":build,"splits":{}}
 for split in ("validation","test"):
  rows=[json.loads(s) for s in (a.project/f"data/examples/{split}.jsonl").read_text().splitlines()]
  rows=[r for r in rows if r["task"]=="parse"]
  stats=Counter();errors=[]
  for r in rows:
   gold=r["spec"];q=r["question"]
   for name in ("old_rules","v2"):
    try:
     if name=="old_rules":
      count,cat,cs=_request(q,cats)
      cons=[(explicit_operator(s),value_for(s,explicit_operator(s))) for s in cs]
     else:
      count,cat,cs=parse(q,cats);cons=[(op,v) for _,op,v in cs]
     ok=count==gold["count"] and cat==gold["category"] and sorted(cons)==sorted(map(tuple,gold["constraints"]))
     stats[name+"_exact"]+=int(ok)
     if name=="v2":
      words=idx.search(cat,cs)
      stats["wiki_full_count"]+=int(len(words)>=count)
    except (ValueError,KeyError) as e:
     stats[name+"_error"]+=1
     if name=="v2" and len(errors)<10:errors.append({"question":q,"error":str(e)})
  report["splits"][split]={"n":len(rows),**dict(stats),"sample_errors":errors}
 # Time only indexing versus an equivalent scan of the same type-supported words.
 cat="domain_animals";cs=[("","contains","ר")]
 pool=idx.post.get((cat,"all",None),set());loops=3000
 start=time.perf_counter()
 for _ in range(loops):idx.search(cat,cs)
 report["indexed_seconds"]=time.perf_counter()-start
 start=time.perf_counter()
 for _ in range(loops):sorted((w for w in pool if _matches(w,"contains","ר")),key=lambda w:w)
 report["scan_seconds"]=time.perf_counter()-start
 exact_words=sorted(pool);target=exact_words[len(exact_words)//2] if exact_words else ""
 start=time.perf_counter()
 for _ in range(50000): (cat,target) in idx.evidence
 report["exact_hash_50000_seconds"]=time.perf_counter()-start
 start=time.perf_counter()
 for _ in range(50000): target in exact_words
 report["exact_list_50000_seconds"]=time.perf_counter()-start
 report["timing_note"]="Warm in-memory microbenchmarks, same category and predicate. Contains includes sorting; exact tests membership only."
 a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
