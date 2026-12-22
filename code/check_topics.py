"""Inspect direct Wikipedia category memberships for proposed fruit, cake and spice words."""
import argparse,json
from pathlib import Path
from collect_wiki_v2 import query,dump
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--dir",type=Path,required=True);a=ap.parse_args()
 raw=json.loads((a.dir/"wiki_raw.json").read_text())
 seeds=json.loads((a.dir/"seed_candidates.json").read_text())
 wanted={"domain_food_fruit","domain_food_cakes","domain_food_spices"}
 ids={r["page_id"] for w,rs in raw.items() for r in rs if r["category"] in wanted and w in seeds[r["category"]].split()}
 path=a.dir/"topic_categories.json";cache=json.loads(path.read_text()) if path.exists() else {}
 ids=sorted(ids)
 for i in range(0,len(ids),20):
  batch=ids[i:i+20]
  if all(str(x) in cache for x in batch):continue
  cats={str(x):[] for x in batch};cont={}
  while True:
   d=query("https://he.wikipedia.org/w/api.php",action="query",pageids="|".join(map(str,batch)),
           prop="categories",cllimit=500,**cont)
   for p in d["query"]["pages"]:
    cats[str(p["pageid"])].extend(c["title"].removeprefix("קטגוריה:") for c in p.get("categories",[]))
   cont=d.get("continue",{})
   if not cont:break
  cache.update(cats);dump(path,cache)
  print("pages",min(i+20,len(ids)),"/",len(ids),flush=True)
if __name__=="__main__":main()
