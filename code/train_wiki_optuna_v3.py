"""Optuna search for the project operator Transformer with Wikipedia augmentation."""
import argparse
import hashlib
import json
import random
import shutil
import sys
import time
from pathlib import Path

import optuna
import torch
from tqdm.auto import tqdm
from torch.nn import functional as F
from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=6)
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--patience", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if min(args.trials, args.epochs, args.patience, args.timeout, args.threads) < 1:
        raise ValueError("All limits must be positive")
    project = args.project.resolve()
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError(f"Choose a new output directory: {out}")
    sys.path.insert(0, str(project / "code"))
    from lexical_csp.transformer import CausalTransformer, CharacterCodec, OPS, TransformerOperatorModel
    from optuna_pipeline import get_splits, TEMPLATES, metrics

    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    original = get_splits(project / "data")
    wiki_path = project / "wiki_word/wiki_word.json"
    wiki = json.loads(wiki_path.read_text(encoding="utf8"))
    pools = {"train": [], "validation": [], "test": []}
    for word, records in wiki.items():
        if not any(r.get("accepted_for_use", False) for r in records):
            continue
        bucket = int(hashlib.sha256(word.encode()).hexdigest()[:8], 16) % 100
        pools["train" if bucket < 80 else "validation" if bucket < 90 else "test"].append(word)
    if any(not words for words in pools.values()):
        raise ValueError("Need Wikipedia words in all three splits")

    # Word-disjoint augmentation. Use separate seeded generators for each split.
    def generate(words, seed):
        rng = random.Random(seed)
        rows = []
        for op in OPS:
            for word in words:
                if op == "starts_with":
                    char = word[0]
                elif op == "ends_with":
                    char = word[-1]
                elif op == "not_contains":
                    absent = [c for c in "אבגדהוזחטיכלמנסעפצקרשת" if c not in word]
                    if not absent:
                        continue
                    char = rng.choice(absent)
                else:
                    char = rng.choice(word)
                text = rng.choice(TEMPLATES[op]).format(w=word, n=len(word), c=char)
                rows.append((text, OPS.index(op)))
        return rows

    generated = {s: generate(words, args.seed + i) for i, (s, words) in enumerate(pools.items())}
    # Exclude exact normalized text duplicates across splits, including original held-out text.
    norm = CharacterCodec.normalize
    held = {norm(t) for s in ("validation", "test") for t, _ in original[s]}
    base = list(dict.fromkeys(original["train"]))
    seen = {norm(t) for t, _ in base} | held
    for text, label in generated["train"]:
        if norm(text) not in seen:
            base.append((text, label))
            seen.add(norm(text))
    # Word groups are disjoint; keep generated evaluation text out of training.
    for split in ("validation", "test"):
        generated[split] = [(t, y) for t, y in generated[split] if norm(t) not in seen]
    if any(not generated[s] for s in ("validation", "test")):
        raise ValueError("No held-out generated examples")

    base_ck = project / "code/runs/optuna_earlystop_v1/12l_10h/transformer_parser.pt"
    prior_ck = project / "code/runs/wiki_finetune_v2/selected.pt"
    initial = torch.load(base_ck, map_location="cpu", weights_only=True)
    codec = CharacterCodec(initial["chars"], initial["config"]["max_len"])

    def tensor(rows):
        return TensorDataset(torch.tensor([codec.encode(t) for t, _ in rows], dtype=torch.long),
                             torch.tensor([y for _, y in rows], dtype=torch.long))

    train = tensor(base)
    validation = {"original": tensor(original["validation"]), "wiki": tensor(generated["validation"])}
    counts = torch.bincount(train.tensors[1], minlength=len(OPS)).float()
    if (counts == 0).any():
        raise ValueError("Missing training class")
    weights = counts.sum() / (len(OPS) * counts)
    out.mkdir(parents=True)
    start = time.monotonic()
    deadline = start + args.timeout
    write_json(out / "settings.json", {
        "seed": args.seed, "trials": args.trials, "epochs": args.epochs,
        "patience": args.patience, "timeout_seconds": args.timeout, "threads": args.threads,
        "wiki_words": {s: len(v) for s, v in pools.items()}, "train_examples": len(base),
        "wiki_sha256": hashlib.sha256(wiki_path.read_bytes()).hexdigest(),
        "base_sha256": hashlib.sha256(base_ck.read_bytes()).hexdigest(),
        "original_sha256": hashlib.sha256((project / "data/clauses.csv").read_bytes()).hexdigest(),
        "hf_sha256": hashlib.sha256((project / "data/hf_generated_train.csv").read_bytes()).hexdigest(),
        "selection": "0.5 original validation macro F1 + 0.5 wiki validation macro F1 - 0.001 mean validation loss",
        "initialization": "Each trial starts from the same previous Optuna 12-layer checkpoint",
        "architecture": "Fixed 12 layers / 10 heads; dropout is tuned",
    })

    @torch.inference_mode()
    def evaluate(net, dataset):
        net.eval()
        logits, labels = [], []
        for x, y in DataLoader(dataset, batch_size=64):
            logits.append(net.classify(x))
            labels.append(y)
        return metrics(torch.cat(logits), torch.cat(labels))

    def score(results):
        a, b = results["original"], results["wiki"]
        return (a["macro_f1"] + b["macro_f1"]) / 2 - 0.001 * (a["loss"] + b["loss"]) / 2

    def objective(trial):
        torch.manual_seed(args.seed)
        lr = trial.suggest_float("lr", 1e-6, 3e-4, log=True)
        wd = trial.suggest_float("weight_decay", 1e-6, 1e-1, log=True)
        dropout = trial.suggest_float("dropout", 0.05, 0.30)
        batch = trial.suggest_categorical("batch_size", [16, 32, 64])
        balance = trial.suggest_categorical("balance", ["none", "weighted_loss", "sampler"])
        config = {**initial["config"], "dropout": dropout}
        net = CausalTransformer(len(codec.chars) + 4, **config)
        net.load_state_dict(initial["state_dict"])
        optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
        generator = torch.Generator().manual_seed(args.seed)
        sampler = (WeightedRandomSampler(weights[train.tensors[1]].double(), len(train),
                                         replacement=True, generator=generator)
                   if balance == "sampler" else None)
        loader = DataLoader(train, batch_size=batch, shuffle=sampler is None,
                            sampler=sampler, generator=generator)
        loss_weights = weights if balance == "weighted_loss" else None
        best, stale, history = float("-inf"), 0, []
        trial_file = out / f"trial_{trial.number:03d}.pt"
        for epoch in range(1, args.epochs + 1):
            if time.monotonic() >= deadline:
                raise optuna.TrialPruned("Study time limit")
            net.train()
            for x, y in tqdm(loader, desc=f"trial {trial.number} epoch {epoch}/{args.epochs}", leave=False):
                optimizer.zero_grad(set_to_none=True)
                loss = F.cross_entropy(net.classify(x), y, weight=loss_weights)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                optimizer.step()
            results = {s: evaluate(net, ds) for s, ds in validation.items()}
            value = score(results)
            history.append({"epoch": epoch, "score": value, "validation": results})
            if value > best:
                best, stale = value, 0
                tmp = trial_file.with_suffix(".tmp")
                torch.save({"state_dict": net.state_dict(), "config": config, "chars": codec.chars,
                            "classes": list(OPS)}, tmp)
                tmp.replace(trial_file)
                trial.set_user_attr("best_epoch", epoch)
            else:
                stale += 1
            trial.report(value, epoch)
            print(f"trial={trial.number} epoch={epoch} score={value:.6f}", flush=True)
            if trial.should_prune():
                write_json(out / f"trial_{trial.number:03d}.json", history)
                raise optuna.TrialPruned()
            if stale >= args.patience:
                break
        write_json(out / f"trial_{trial.number:03d}.json", history)
        return best

    def save_best(study, trial):
        completed = study.get_trials(deepcopy=False, states=(optuna.trial.TrialState.COMPLETE,))
        if completed:
            best = study.best_trial
            source = out / f"trial_{best.number:03d}.pt"
            tmp = out / "best.tmp"
            shutil.copyfile(source, tmp)
            tmp.replace(out / "best.pt")
            write_json(out / "best_params.json", {"trial": best.number, "score": best.value,
                       "params": best.params, "best_epoch": best.user_attrs.get("best_epoch")})

    study = optuna.create_study(
        study_name="wiki_operator_search", direction="maximize",
        storage="sqlite:///" + str(out / "study.sqlite3"),
        sampler=optuna.samplers.TPESampler(seed=args.seed),
        pruner=optuna.pruners.MedianPruner(n_startup_trials=2, n_warmup_steps=2))
    study.optimize(objective, n_trials=args.trials, timeout=args.timeout, callbacks=[save_best],
                   show_progress_bar=True)
    completed = study.get_trials(deepcopy=False, states=(optuna.trial.TrialState.COMPLETE,))
    if not completed:
        raise RuntimeError("No completed trial; increase timeout")
    # Test sets are evaluated only after all selection is finished.
    test = {"original": tensor(original["test"]), "wiki": tensor(generated["test"])}
    def test_checkpoint(path):
        net = TransformerOperatorModel.load(path).network
        return {s: evaluate(net, ds) for s, ds in test.items()}
    report = {"best_trial": study.best_trial.number, "best_params": study.best_params,
              "best_score": study.best_value, "best_epoch": study.best_trial.user_attrs["best_epoch"],
              "trials": [{"number": t.number, "state": t.state.name, "value": t.value,
                          "params": t.params} for t in study.trials],
              "test_previous_wiki_model": test_checkpoint(prior_ck),
              "test_optuna": test_checkpoint(out / "best.pt"),
              "elapsed_seconds": time.monotonic() - start,
              "note": "Wiki test uses synthetic templates, not independent natural-language evaluation."}
    write_json(out / "report.json", report)
    print(json.dumps({k: report[k] for k in ("best_trial", "best_params", "best_score")}, indent=2))


if __name__ == "__main__":
    main()
