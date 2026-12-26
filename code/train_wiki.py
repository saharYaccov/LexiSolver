"""Fine-tune the project operator parser on provenance-backed word contexts."""
import argparse,hashlib,json,random,sys,time,copy
from pathlib import Path
import torch
from torch.utils.data import DataLoader,TensorDataset
from torch.nn import functional as F

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--project",type=Path,required=True);ap.add_argument("--wiki",type=Path,required=True)
 ap.add_argument("--out",type=Path,required=True);ap.add_argument("--epochs",type=int,default=4)
 ap.add_argument("--threads",type=int,default=8);ap.add_argument("--per-class",type=int,default=200)
 a=ap.parse_args()
 sys.path.insert(0,str(a.project/"code"))
 from lexical_csp.transformer import TransformerOperatorModel,CharacterCodec,OPS
 from optuna_pipeline import get_splits,TEMPLATES,metrics
 if a.out.exists():raise FileExistsError(a.out)
 a.out.mkdir(parents=True)
 torch.set_num_threads(a.threads);torch.manual_seed(42);rng=random.Random(42)
 wiki=json.loads(a.wiki.read_text(encoding="utf8"))
 # Split by word, not by generated sentence. Held-out words never enter augmentation.
 pools={"train":[],"validation":[],"test":[]}
 for word,rs in wiki.items():
  if not any(r.get("accepted_for_use",False) for r in rs):continue
  h=int(hashlib.sha256(word.encode()).hexdigest()[:8],16)%100
  pools["train" if h<80 else "validation" if h<90 else "test"].append(word)
 def synthetic(words,cap):
  words=list(words);rng.shuffle(words);out=[]
  for op in OPS:
   for w in words[:cap]:
    n=len(w);c=w[0] if op=="starts_with" else w[-1] if op=="ends_with" else rng.choice(w)
    if op=="not_contains":
     absent=[x for x in "אבגדהוזחטיכלמנסעפצקרשת" if x not in w]
     if not absent:continue
     c=rng.choice(absent)
    out.append((rng.choice(TEMPLATES[op]).format(w=w,n=n,c=c),OPS.index(op)))
  return out
 splits=get_splits(a.project/"data")
 held={CharacterCodec.normalize(t) for s in ("validation","test") for t,_ in splits[s]}
 base=list(dict.fromkeys(splits["train"]))
 seen={CharacterCodec.normalize(t) for t,_ in base}|held
 extra=[]
 for t,y in synthetic(pools["train"],a.per_class):
  k=CharacterCodec.normalize(t)
  if k not in seen:extra.append((t,y));seen.add(k)
 if not extra:raise ValueError("No type-supported training words")
 ck=a.project/"code/runs/optuna_earlystop_v1/12l_10h/transformer_parser.pt"
 model=TransformerOperatorModel.load(ck)
 net=model.network;codec=model.codec
 def tensor(rows):
  return TensorDataset(torch.tensor([codec.encode(t) for t,_ in rows]),torch.tensor([y for _,y in rows]))
 train=tensor(base+extra)
 def evaluate(rows):
  net.eval();logits=[];ys=[]
  with torch.inference_mode():
   for x,y in DataLoader(tensor(rows),batch_size=64):
    logits.append(net.classify(x));ys.append(y)
  return metrics(torch.cat(logits),torch.cat(ys))
 def save(path):
  torch.save({"state_dict":net.state_dict(),"config":torch.load(ck,map_location="cpu",weights_only=True)["config"],
              "chars":codec.chars,"classes":list(OPS)},path)
 start=time.monotonic()
 baseline_val=evaluate(splits["validation"])
 best=(baseline_val["macro_f1"],-baseline_val["loss"])
 save(a.out/"selected.pt")
 history=[];selected_epoch=0;stale=0;candidate_best=(-1.0,float("-inf"));candidate_epoch=0
 opt=torch.optim.AdamW(net.parameters(),lr=0.00002,weight_decay=0.006)
 loader=DataLoader(train,batch_size=32,shuffle=True,generator=torch.Generator().manual_seed(42))
 for epoch in range(1,a.epochs+1):
  net.train()
  for x,y in loader:
   opt.zero_grad(set_to_none=True);loss=F.cross_entropy(net.classify(x),y)
   loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1);opt.step()
  val=evaluate(splits["validation"]);score=(val["macro_f1"],-val["loss"])
  history.append({"epoch":epoch,"validation":val})
  if score>candidate_best:
   candidate_best=score;candidate_epoch=epoch;save(a.out/"candidate.pt")
  print(epoch,val["macro_f1"],val["loss"],flush=True)
  if score>best:
   best=score;selected_epoch=epoch;stale=0;save(a.out/"selected.pt")
  else:stale+=1
  if stale>=3:break
 # Evaluate test only after selection. Retain selected baseline if fine-tuning regresses.
 selected=TransformerOperatorModel.load(a.out/"selected.pt")
 def evaluate_model(m,rows):
  m.network.eval();ls=[];ys=[]
  with torch.inference_mode():
   for x,y in DataLoader(tensor(rows),batch_size=64):
    ls.append(m.network.classify(x));ys.append(y)
  return metrics(torch.cat(ls),torch.cat(ys))
 baseline=TransformerOperatorModel.load(ck)
 candidate=TransformerOperatorModel.load(a.out/"candidate.pt")
 wiki_test=synthetic(pools["test"],a.per_class) if pools["test"] else []
 report={"seed":42,"wiki_word_counts":{k:len(v) for k,v in pools.items()},
         "candidate_epoch":candidate_epoch,"candidate_validation":list(candidate_best),"base_train":len(base),"wiki_train_examples":len(extra),"selected_epoch":selected_epoch,
         "selection":"original validation macro F1 then lower loss; epoch 0 is baseline",
         "baseline_validation":baseline_val,"history":history,
         "baseline_test":evaluate_model(baseline,splits["test"]),
         "selected_test":evaluate_model(selected,splits["test"]),
         "candidate_test":evaluate_model(candidate,splits["test"]),
         "wiki_word_test":None,
         "seconds":time.monotonic()-start}
 if wiki_test:
  report["wiki_word_test"]={"baseline":evaluate_model(baseline,wiki_test),
                            "selected":evaluate_model(selected,wiki_test)}
 (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
