"""Resolve candidate Hebrew titles to Wikipedia pages. Categories are hypotheses until typed."""
from pathlib import Path
import argparse,json,re
from collect_wiki_v2 import query,dump,key,CATS
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True)
 ap.add_argument("--seeds",type=Path,required=True);a=ap.parse_args()
 rawpath=a.out/"wiki_raw.json";raw=json.loads(rawpath.read_text()) if rawpath.exists() else {}
 statepath=a.out/"title_state.json";state=json.loads(statepath.read_text()) if statepath.exists() else []
 seeds=json.loads(a.seeds.read_text())
 pairs={}
 for cat,words in seeds.items():
  for w in words.split():
   if re.fullmatch(r"[א-ת]{2,16}",w):pairs.setdefault(w,[]).append(cat)
 titles=sorted(pairs,key=key)
 for i in range(0,len(titles),40):
  batch=titles[i:i+40]
  if all(w in state for w in batch):continue
  d=query("https://he.wikipedia.org/w/api.php",action="query",titles="|".join(batch),
          redirects=1,prop="pageprops|info",ppprop="disambiguation|wikibase_item")
  q=d["query"];redirects={x["from"]:x["to"] for x in q.get("normalized",[])+q.get("redirects",[])}
  pages={p["title"]:p for p in q.get("pages",[]) if "missing" not in p}
  for w in batch:
   title=w;seen=set()
   while title in redirects and title not in seen:seen.add(title);title=redirects[title]
   p=pages.get(title,{});props=p.get("pageprops",{})
   if not p or "disambiguation" in props or not props.get("wikibase_item"):continue
   for cat in pairs[w]:
    rec={"category":cat,"wiki_title":title,"page_id":p["pageid"],"revision_id":p.get("lastrevid"),
         "qid":props["wikibase_item"],"url":"https://he.wikipedia.org/?curid="+str(p["pageid"]),
         "relation":"title_or_redirect_lookup"}
    lst=raw.setdefault(w,[])
    if not any(x["category"]==cat and x["qid"]==rec["qid"] for x in lst):lst.append(rec)
  state.extend(batch)
  dump(rawpath,{w:raw[w] for w in sorted(raw,key=key)});dump(statepath,state)
  print("titles",min(i+40,len(titles)),"/",len(titles),flush=True)
 # Collect one direct category per project category not already present, capped.
 for cat,options in CATS.items():
  marker="category:"+cat
  if marker in state:continue
  for category in options[:1]:
   d=query("https://he.wikipedia.org/w/api.php",action="query",generator="categorymembers",
           gcmtitle="קטגוריה:"+category,gcmnamespace=0,gcmtype="page",gcmlimit=150,
           prop="pageprops|info",ppprop="disambiguation|wikibase_item")
   for p in d.get("query",{}).get("pages",[]):
    w=p["title"].strip();props=p.get("pageprops",{})
    if not re.fullmatch(r"[א-ת]{2,16}",w) or "disambiguation" in props or not props.get("wikibase_item"):continue
    rec={"category":cat,"wiki_category":category,"page_id":p["pageid"],"revision_id":p.get("lastrevid"),
         "qid":props["wikibase_item"],"url":"https://he.wikipedia.org/?curid="+str(p["pageid"]),
         "relation":"direct_wikipedia_category_member"}
    lst=raw.setdefault(w,[])
    if not any(x["category"]==cat and x["qid"]==rec["qid"] for x in lst):lst.append(rec)
  state.append(marker)
  dump(rawpath,{w:raw[w] for w in sorted(raw,key=key)});dump(statepath,state)
  print(marker,len(raw),flush=True)
if __name__=="__main__":main()
