"""Mission 5: standalone 8-layer causal Transformer training."""
import json
import random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from lexical_csp.transformer import (CausalTransformer, CharacterCodec, PAD, OPS, read_clauses)
from lexical_csp.paths import ROOT, sources, checksum



def train_transformer(config, path, report_path, epochs=60, lm_epochs=8, seed=42, threads=2, device="cpu"):
    """Train only on train; select by validation CE; evaluate test after selection."""
    if epochs < 1 or lm_epochs < 0 or threads < 1:
        raise ValueError("Invalid training settings")
    if config["width"] % config["heads"] or config["width"] % 2:
        raise ValueError("Width must be even and divisible by heads")
    if Path(path).exists() or Path(report_path).exists():
        raise FileExistsError("Choose a new output directory to preserve existing training results.")
    random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(threads)
    splits, templates = read_clauses()
    chars = sorted(set("".join(CharacterCodec.normalize(t) for t, _ in splits["train"])))
    codec = CharacterCodec(chars, config["max_len"])
    data = {}
    for split, rows in splits.items():
        data[split] = (torch.tensor([codec.encode(t) for t, _ in rows], device=device),
                       torch.tensor([y for _, y in rows], device=device))
    network = CausalTransformer(len(chars) + 4, **config).to(device)
    optimizer = torch.optim.AdamW(network.parameters(), lr=0.001)
    generator = torch.Generator().manual_seed(seed)
    batch_size = 64
    unique = list(dict.fromkeys((codec.normalize(t), y) for t, y in splits["train"]))
    x_train = torch.tensor([codec.encode(t) for t, _ in unique], device=device)
    y_train = torch.tensor([y for _, y in unique], device=device)
    history = {"lm_train_nll": [], "lm_validation_nll": [], "train_loss": [], "validation_loss": [],
               "train_accuracy": [], "validation_accuracy": []}

    def language_nll(xs):
        network.eval()
        total, tokens = 0.0, 0
        with torch.inference_mode():
            for x in xs.split(batch_size):
                target = x[:, 1:]
                logits = network.language_logits(x[:, :-1])
                total += float(F.cross_entropy(logits.reshape(-1, logits.shape[-1]),
                                               target.reshape(-1), ignore_index=PAD, reduction="sum"))
                tokens += int(target.ne(PAD).sum())
        return total / tokens

    # Add-one unigram baseline, fitted on training target characters only.
    target_counts = torch.bincount(x_train[:, 1:].reshape(-1).cpu(), minlength=len(chars) + 4).double()
    target_counts[PAD] = 0
    unigram = (target_counts + 1) / (target_counts + 1).sum()
    val_targets = data["validation"][0][:, 1:].cpu()
    unigram_val_nll = float(-unigram.log()[val_targets[val_targets.ne(PAD)]].mean())

    print(f"Parameters: {sum(p.numel() for p in network.parameters()):,}; train clauses: {len(unique)}", flush=True)
    # Next-character prediction using causal attention on training clauses only.
    for epoch in range(lm_epochs):
        network.train()
        total, tokens = 0.0, 0
        for indices in torch.randperm(len(x_train), generator=generator).split(batch_size):
            x = x_train[indices]
            target = x[:, 1:]
            logits = network.language_logits(x[:, :-1])
            loss = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), target.reshape(-1),
                                   ignore_index=PAD, reduction="sum")
            count = int(target.ne(PAD).sum())
            optimizer.zero_grad()
            (loss / count).backward()
            nn.utils.clip_grad_norm_(network.parameters(), 1.0)
            optimizer.step()
            total += float(loss.detach())
            tokens += count
        print(f"LM {epoch+1}/{lm_epochs} loss={total/tokens:.4f}", flush=True)
        history["lm_train_nll"].append(total / tokens)
        history["lm_validation_nll"].append(language_nll(data["validation"][0]))

    optimizer = torch.optim.AdamW(network.parameters(), lr=0.0007)

    def evaluate(split):
        network.eval()
        xs, ys = data[split]
        total, correct = 0.0, 0
        matrix = torch.zeros(len(OPS), len(OPS), dtype=torch.long)
        with torch.inference_mode():
            for x, y in zip(xs.split(batch_size), ys.split(batch_size)):
                logits = network.classify(x)
                total += float(F.cross_entropy(logits, y, reduction="sum"))
                pred = logits.argmax(-1)
                correct += int(pred.eq(y).sum())
                for a, b in zip(y.cpu().tolist(), pred.cpu().tolist()):
                    matrix[a, b] += 1
        return total / len(ys), correct / len(ys), matrix.tolist()

    best_loss, best_state, best_epoch = float("inf"), None, 0
    for epoch in range(epochs):
        network.train()
        for indices in torch.randperm(len(x_train), generator=generator).split(batch_size):
            loss = F.cross_entropy(network.classify(x_train[indices]), y_train[indices])
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(network.parameters(), 1.0)
            optimizer.step()
        train_loss, train_acc, _ = evaluate("train")
        val_loss, val_acc, _ = evaluate("validation")
        for key, value in (("train_loss", train_loss), ("validation_loss", val_loss),
                           ("train_accuracy", train_acc), ("validation_accuracy", val_acc)):
            history[key].append(value)
        print(f"Classify {epoch+1}/{epochs} val_loss={val_loss:.4f} val_acc={val_acc:.3f}", flush=True)
        if val_loss < best_loss:
            best_loss, best_epoch = val_loss, epoch + 1
            best_state = {k: v.detach().cpu().clone() for k, v in network.state_dict().items()}
    network.load_state_dict(best_state)
    metrics = {}
    for split in ("validation", "test"):
        loss, acc, matrix = evaluate(split)
        metrics[split] = {"n": len(splits[split]), "loss": loss, "accuracy": acc,
                          "confusion_matrix": matrix}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": best_state, "config": config, "chars": chars,
                "classes": list(OPS)}, path)
    report = {"architecture": config, "parameters": sum(p.numel() for p in network.parameters()),
              "seed": seed, "threads": threads, "device": device, "lm_epochs": lm_epochs,
              "epochs": epochs, "best_epoch": best_epoch, "classes": list(OPS),
              "unigram_validation_nll": unigram_val_nll, "unique_normalized_train": len(unique),
              "normalized_split_overlap": {a + "_" + b: len(
                  {CharacterCodec.normalize(t) for t, _ in splits[a]} &
                  {CharacterCodec.normalize(t) for t, _ in splits[b]})
                  for a, b in (("train", "validation"), ("train", "test"), ("validation", "test"))},
              "split_sizes": {s: len(v) for s, v in splits.items()},
              "template_counts": {s: len(v) for s, v in templates.items()},
              "metrics": metrics, "history": history,
              "source_sha256": checksum(sources()["clause_examples"]),
              "limitations": "Synthetic project clauses; template-disjoint split, not independent natural-language gold. "
                             "Normalization uses hand-written Hebrew variants. Test data were previously inspected. "
                             "Use a fresh independent test set for a final estimate."}
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
