"""Flag assistant-proposed candidates with explicit type or direct topic evidence."""
import argparse,json
from pathlib import Path
from urllib.parse import quote
from collect_wiki_v2 import dump,key
EXCLUDE=set()
TOPICS={
 "domain_food_fruit":{"פירות","פירות מאכל","פירות טרופיים","פירות נשירים","הדרים"},
 "domain_food_cakes":{"עוגות"},
 "domain_food_spices":{"תבלינים"}
}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--wiki",type=Path,required=True)
 ap.add_argument("--seeds",type=Path,required=True);a=ap.parse_args()
 data=json.loads(a.wiki.read_text());seeds=json.loads(a.seeds.read_text())
 topicfile=a.wiki.parent/"topic_categories.json"
 topics=json.loads(topicfile.read_text()) if topicfile.exists() else {}
 allowed={(cat,w) for cat,ws in seeds.items() for w in ws.split()}
 accepted=typed=topic=total=0
 for w,rs in data.items():
  for r in rs:
   cat=r["category"];total+=1
   typed+=r["verification"]=="type_path"
   matches=sorted(set(topics.get(str(r["page_id"]),[])) & TOPICS.get(cat,set()))
   # A redirect alone is insufficient for the topic fallback.
   if r.get("wiki_title",w)!=w:matches=[]
   if matches and r["verification"]!="type_path":
    r["verification"]="wiki_topic"
    r["wiki_topic_categories"]=matches
    r["topic_source_urls"]=["https://he.wikipedia.org/wiki/"+quote("קטגוריה:"+t.replace(" ","_")) for t in matches]
   r["candidate_review"]="assistant_proposed" if (cat,w) in allowed else "unreviewed"
   r["accepted_for_use"]=r["verification"] in ("type_path","wiki_topic") and (cat,w) in allowed and (cat,w) not in EXCLUDE
   accepted+=r["accepted_for_use"]
   topic+=r["accepted_for_use"] and r["verification"]=="wiki_topic"
 dump(a.wiki,{w:data[w] for w in sorted(data,key=key)})
 summary={"word_category_pairs":total,"type_path_pairs":typed,"type_path_coverage":typed/total,
          "accepted_pairs":accepted,"accepted_topic_only_pairs":topic,
          "warning":"Accepted = assistant-proposed category plus type path or direct whitelisted Wikipedia topic. Topic membership is weaker than a type path. No independent human validation. Coverage is not accuracy."}
 dump(a.wiki.parent/"review_summary.json",summary)
 print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
