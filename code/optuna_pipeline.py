"""Hebrew constraint classifier augmentation and Optuna training."""
import csv
import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path

import optuna
import torch
from tqdm.auto import tqdm
from torch.nn import functional as F
from torch.utils.data import TensorDataset, DataLoader, WeightedRandomSampler
from lexical_csp.transformer import CausalTransformer, CharacterCodec, OPS, PAD

HF_REPO = "roni5604/hebrew-words"
TEMPLATES = {
 "length_eq": [
    'האורך הנדרש למילה "{w}" הוא בדיוק {n} אותיות',
    'מספר האותיות במילה "{w}" חייב להיות שווה ל {n}',
    'למילה "{w}" צריכות להיות בדיוק {n} אותיות',
    'במילה "{w}" נדרשות בדיוק {n} אותיות'],
 "length_ge": [
    'אורך המילה "{w}" צריך להיות לפחות {n} אותיות',
    'מספר האותיות במילה "{w}" חייב להיות לפחות {n}',
    'במילה "{w}" נדרשות לכל הפחות {n} אותיות',
    'למילה "{w}" יהיו לפחות {n} אותיות'],
 "length_le": [
    'אורך המילה "{w}" צריך להיות לכל היותר {n} אותיות',
    'מספר האותיות במילה "{w}" לא יעלה על {n}',
    'במילה "{w}" מותרות לכל היותר {n} אותיות',
    'למילה "{w}" יהיו עד {n} אותיות'],
 "starts_with": [
    'המילה "{w}" חייבת להתחיל באות {c}',
    'האות הראשונה במילה "{w}" היא {c}',
    'את המילה "{w}" פותחים באות {c}',
    'האות הפותחת את המילה "{w}" היא {c}'],
 "ends_with": [
    'המילה "{w}" חייבת להסתיים באות {c}',
    'האות האחרונה במילה "{w}" היא {c}',
    'האות המסיימת את המילה "{w}" היא {c}',
    'בסוף המילה "{w}" נדרשת האות {c}'],
 "contains": [
    'המילה "{w}" צריכה להכיל את האות {c}',
    'האות {c} מופיעה במילה "{w}"',
    'במילה "{w}" חייבת להופיע האות {c}',
    'נדרש שהמילה "{w}" תכלול את האות {c}'],
 "not_contains": [
    'המילה "{w}" אסורה להכיל את האות {c}',
    'האות {c} אינה מופיעה במילה "{w}"',
    'במילה "{w}" אסור שתופיע האות {c}',
    'המילה "{w}" אינה יכולה לכלול את האות {c}'],
}

def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def get_hf_words(data_dir):
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    dest = data_dir / "hf_hebrew_words.csv"
    if not dest.exists():
        import shutil
        from huggingface_hub import hf_hub_download
        cached = hf_hub_download(HF_REPO, "data/words.csv", repo_type="dataset")
        shutil.copyfile(cached, dest)
    with dest.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or "word" not in rows[0]:
        raise ValueError("HF CSV must contain a word column")
    return dest

def read_original(data_dir):
    data_dir = Path(data_dir)
    question_clauses = data_dir / "csp_question_constraints_v2.csv"
    source = question_clauses if question_clauses.is_file() else data_dir / "clauses.csv"
    with source.open(encoding="utf-8-sig", newline="") as f:
        raw = list(csv.DictReader(f))
    if source == question_clauses:
        rows = [{**r, "text": r.get("model_text") or r["text"]} for r in raw]
    else:
        rows = raw
    return {s: [(r["text"], OPS.index(r["operator"])) for r in rows
                if r["split"] == s and r["operator"] in OPS]
            for s in ("train", "validation", "test")}

def prepare(data_dir, per_class=400, seed=42):
    data_dir = Path(data_dir)
    raw = get_hf_words(data_dir)
    with raw.open(encoding="utf-8-sig", newline="") as f:
        words = sorted({r["word"].strip() for r in csv.DictReader(f)
                        if 3 <= len(r["word"].strip()) <= 10
                        and all("א" <= c <= "ת" for c in r["word"].strip())})
    rng = random.Random(seed)
    rng.shuffle(words)
    original = read_original(data_dir)
    # Keep the original validation/test untouched and prevent exact normalized duplicates.
    norm = CharacterCodec.normalize
    heldout = {norm(t) for s in ("validation", "test") for t, _ in original[s]}
    train = list(dict.fromkeys(original["train"]))
    seen = {norm(t) for t, _ in train} | heldout
    generated = []
    alphabet = "אבגדהוזחטיכלמנסעפצקרשת"
    for op in OPS:
        accepted = 0
        for w in words:
            if accepted >= per_class: break
            if op.startswith("length_"):
                n = len(w)
                c = ""
            elif op == "starts_with":
                c, n = w[0], len(w)
            elif op == "ends_with":
                c, n = w[-1], len(w)
            elif op == "contains":
                c, n = rng.choice(w), len(w)
            else:
                absent = [a for a in alphabet if a not in w]
                if not absent: continue
                c, n = rng.choice(absent), len(w)
            variants = list(TEMPLATES[op])
            rng.shuffle(variants)
            for template in variants:
                text = template.format(w=w, n=n, c=c)
                if (data_dir / "csp_question_constraints_v2.csv").is_file():
                    text = f"<c_start> {text} <c_stop>"
                key = norm(text)
                if key in seen: continue
                seen.add(key)
                generated.append({"text": text, "operator": op, "word": w,
                                  "source": HF_REPO, "template": template})
                accepted += 1
                break
    if not generated:
        raise ValueError("No usable HF examples")
    with (data_dir / "hf_generated_train.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "operator", "word", "source", "template"])
        writer.writeheader()
        writer.writerows(generated)
    counts = Counter(r["operator"] for r in generated)
    write_json(data_dir / "hf_augmentation_manifest.json", {
        "dataset": HF_REPO, "license": "CC0-1.0 (dataset card)", "raw_sha256": digest(raw),
        "original_sha256": digest(data_dir / "clauses.csv"), "seed": seed,
        "requested_per_class": per_class, "generated_counts": dict(counts),
        "method": "Synthetic Hebrew templates with HF words as contexts; training only. "
                  "Original validation and test unchanged. No semantic category labels inferred."})
    return generated, counts

def get_splits(data_dir):
    data_dir = Path(data_dir)
    splits = read_original(data_dir)
    with (data_dir / "hf_generated_train.csv").open(encoding="utf-8", newline="") as f:
        extra = [(r["text"], OPS.index(r["operator"])) for r in csv.DictReader(f)]
    splits["train"] = list(dict.fromkeys(splits["train"] + extra))
    return splits

def metrics(logits, labels):
    pred = logits.argmax(1)
    matrix = torch.bincount(labels.cpu() * len(OPS) + pred.cpu(),
                            minlength=len(OPS)**2).reshape(len(OPS), len(OPS))
    m = matrix.float()
    f1 = (2 * m.diag() / (m.sum(0) + m.sum(1)).clamp_min(1)).mean().item()
    return {"accuracy": float(m.diag().sum() / m.sum()), "macro_f1": f1,
            "loss": float(F.cross_entropy(logits, labels)), "confusion_matrix": matrix.tolist()}

ARCH = {
    "8l_6h": dict(width=96, heads=6, layers=8, ff=192),
    "12l_10h": dict(width=160, heads=10, layers=12, ff=320),
    "18l_16h": dict(width=256, heads=16, layers=18, ff=512),
}

def tune_model(data_dir, out_dir, model_name="12l_10h", trials=4, epochs=8,
               seed=42, threads=6, device="cpu", timeout=None, target_score=None, patience=3,
               sampler_name="tpe"):
    if trials < 1 or epochs < 1: raise ValueError("trials and epochs must be positive")
    if (target_score is not None and not 0 < target_score <= 1) or patience < 1:
        raise ValueError("target_score must be None or in (0, 1], and patience must be positive")
    if sampler_name not in {"tpe", "random"}:
        raise ValueError("sampler_name must be 'tpe' or 'random'")
    data_dir, out_dir = Path(data_dir), Path(out_dir)
    if out_dir.exists(): raise FileExistsError(f"Choose a new output directory: {out_dir}")
    out_dir.mkdir(parents=True)
    torch.set_num_threads(threads)
    splits = get_splits(data_dir)
    # Vocabulary is fitted on training text only.
    chars = sorted(set("".join(CharacterCodec.normalize(t) for t, _ in splits["train"])))
    codec = CharacterCodec(chars, 64)
    tensors = {s: TensorDataset(torch.tensor([codec.encode(t) for t, _ in rows]),
                                torch.tensor([y for _, y in rows], dtype=torch.long))
               for s, rows in splits.items()}
    y = tensors["train"].tensors[1]
    counts = torch.bincount(y, minlength=len(OPS)).float()
    if (counts == 0).any(): raise ValueError("Every class needs training examples")
    inv = counts.sum() / (len(OPS) * counts)
    best = {"score": -1.0, "objective": float("-inf"), "validation_loss": float("inf")}
    started = time.monotonic()

    def evaluate(net, split, batch_size):
        net.eval()
        outputs, targets = [], []
        with torch.inference_mode():
            for x, target in DataLoader(tensors[split], batch_size=batch_size):
                outputs.append(net.classify(x.to(device)).cpu())
                targets.append(target)
        return metrics(torch.cat(outputs), torch.cat(targets))

    def objective(trial):
        random.seed(seed)
        torch.manual_seed(seed)
        lr = trial.suggest_float("lr", 0.00005, 0.001, log=True)
        wd = trial.suggest_float("weight_decay", 0.000001, 0.01, log=True)
        dropout = trial.suggest_float("dropout", 0.05, 0.3)
        batch = trial.suggest_categorical("batch_size", [32, 64])
        balance = trial.suggest_categorical("balance", ["none", "weighted_loss", "sampler"])
        config = dict(**ARCH[model_name], dropout=dropout, max_len=64)
        net = CausalTransformer(len(chars)+4, **config).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
        gen = torch.Generator().manual_seed(seed)
        sampler = (WeightedRandomSampler(inv[y].double(), len(y), replacement=True, generator=gen)
                   if balance == "sampler" else None)
        loader = DataLoader(tensors["train"], batch_size=batch, sampler=sampler,
                            shuffle=sampler is None, generator=gen)
        weight = inv.to(device) if balance == "weighted_loss" else None
        top, state, hist, stale, best_epoch = float("-inf"), None, [], 0, 0
        for epoch in range(1, epochs+1):
            net.train()
            for x, target in tqdm(loader, desc=f"trial {trial.number} epoch {epoch}/{epochs}", leave=False):
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(net.classify(x.to(device)), target.to(device), weight=weight)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
            val = evaluate(net, "validation", batch)
            score = val["macro_f1"]
            objective_score = score - 0.001 * val["loss"]
            hist.append({"epoch": epoch, "val_macro_f1": score, "val_loss": val["loss"],
                         "objective_score": objective_score})
            if objective_score > top:
                top, best_epoch, stale = objective_score, epoch, 0
                state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
                better_global = (score > best["score"] or
                                 (score == best["score"] and val["loss"] < best["validation_loss"]))
                if better_global:
                    best.update(score=score, objective=objective_score, validation_loss=val["loss"],
                                state=state, config=config, history=list(hist),
                                epoch=best_epoch, trial=trial.number, params=dict(trial.params))
                    # Save immediately so an interrupted search retains its best weights.
                    checkpoint = {"state_dict": state, "config": config, "chars": chars,
                                  "classes": list(OPS)}
                    tmp = out_dir / "transformer_parser.pt.tmp"
                    torch.save(checkpoint, tmp)
                    tmp.replace(out_dir / "transformer_parser.pt")
                    meta = {"validation_macro_f1": top, "trial": trial.number,
                            "epoch": best_epoch, "params": dict(trial.params),
                            "architecture": config}
                    tmp_meta = out_dir / "best_so_far.json.tmp"
                    write_json(tmp_meta, meta)
                    tmp_meta.replace(out_dir / "best_so_far.json")
            else:
                stale += 1
            trial.report(top, epoch)
            if target_score is not None and score >= target_score:
                break
            if trial.should_prune(): raise optuna.TrialPruned()
            if stale >= patience: break
        trial.set_user_attr("best_epoch", best_epoch)
        if target_score is not None and best["score"] >= target_score:
            trial.study.stop()
        return top

    sampler = (optuna.samplers.TPESampler(seed=seed) if sampler_name == "tpe"
               else optuna.samplers.RandomSampler(seed=seed))
    study = optuna.create_study(direction="maximize",
        sampler=sampler,
        pruner=optuna.pruners.MedianPruner(n_startup_trials=2, n_warmup_steps=2),
        storage="sqlite:///" + str((out_dir / "study.sqlite3").resolve()))
    study.optimize(objective, n_trials=trials, timeout=timeout, show_progress_bar=True)
    if "state" not in best: raise RuntimeError("No completed trial")
    net = CausalTransformer(len(chars)+4, **best["config"]).to(device)
    net.load_state_dict(best["state"])
    # The test set is evaluated once after the search has selected its checkpoint.
    final_metrics = {s: evaluate(net, s, 64) for s in ("validation", "test")}
    # The best checkpoint has already been saved atomically during the search.
    report = {"model_name": model_name, "architecture": best["config"],
        "parameters": sum(p.numel() for p in net.parameters()), "seed": seed,
        "threads": threads, "device": device, "best_epoch": best["epoch"],
        "best_trial": best["trial"], "best_params": best["params"],
        "selection_metric": "validation macro F1 with validation cross-entropy as a 0.001 tie-break", "classes": list(OPS),
        "best_validation_loss": best["validation_loss"], "best_objective_score": best["objective"],
        "target_score": target_score, "patience": patience, "timeout_seconds": timeout,
        "best_validation_macro_f1": best["score"],
        "train_class_counts": {op: int(counts[i]) for i, op in enumerate(OPS)},
        "metrics": final_metrics, "history": best["history"],
        "original_sha256": digest(data_dir / ("csp_question_constraints_v2.csv" if (data_dir / "csp_question_constraints_v2.csv").is_file() else "clauses.csv")),
        "question_dataset_sha256": digest(data_dir / "csp_question_dataset_v2.jsonl") if (data_dir / "csp_question_dataset_v2.jsonl").is_file() else None,
        "augmentation_sha256": digest(data_dir / "hf_generated_train.csv"),
        "elapsed_seconds": time.monotonic() - started,
        "training": "supervised from scratch; no next-character pretraining"}
    write_json(out_dir / "training.json", report)
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Tune the Hebrew clause classifier with Optuna.")
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--out-dir", type=Path, required=True, help="New output directory for this run.")
    parser.add_argument("--model", choices=sorted(ARCH), default="12l_10h")
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument("--device", choices=("cpu", "mps"), default="cpu")
    parser.add_argument("--timeout", type=int, default=None)
    parser.add_argument("--sampler", choices=("tpe", "random"), default="tpe")
    args = parser.parse_args()
    report = tune_model(args.data_dir, args.out_dir, model_name=args.model, trials=args.trials,
                        epochs=args.epochs, seed=args.seed, threads=args.threads, device=args.device,
                        timeout=args.timeout, sampler_name=args.sampler)
    print(json.dumps({k: report[k] for k in ("best_params", "best_validation_macro_f1", "metrics")},
                     ensure_ascii=False, indent=2))
