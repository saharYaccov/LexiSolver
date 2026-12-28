"""Small causal character Transformer, trained from scratch on project clauses."""
import csv
import json
import math
import random
import re
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F
OPS = ("length_eq", "length_ge", "length_le", "starts_with", "ends_with", "contains", "not_contains")
from .paths import ROOT, REPORTS, sources, checksum

TRANSFORMER_PATH = ROOT / "MODLE file" / "transformer_parser.pt"
PAD, UNK, BOS, EOS = range(4)


class CharacterCodec:
    def __init__(self, chars, max_len=64):
        self.chars = list(chars)
        self.lookup = {c: i + 4 for i, c in enumerate(self.chars)}
        self.max_len = max_len

    @staticmethod
    def normalize(text):
        # Normalize variable values and common Hebrew surface variants.
        # These mappings are linguistic preprocessing and are documented.
        text = re.sub(r"\d+", "7", text)
        # Do not collapse a length comparison into the lexical "include" operator.
        # In Hebrew, "תכלול מספר אותיות השווה ל..." means an exact length.
        text = re.sub(
            r"(?:תכלול|יכלול)\s+(?:את\s+)?(?:מספר|כמות)\s+(?:ה)?אותיות\s+(?:ה)?שווה\s+ל",
            "אורך בדיוק", text)
        text = re.sub(
            r"מספר\s+(?:ה)?אותיות.*?(?:ה)?שווה\s+ל",
            "אורך בדיוק", text)
        text = re.sub(r"(?<![א-ת])[א-ת](?![א-ת])", "ז", text)
        mappings = [
            (r"לא\s+(?:תכילנה|תכיל|יכילו|יכיל|תכלול|יכללו|תופיע|יופיע)|אינ(?:ה|ו|ם|ן)\s+(?:מכילה|מכיל|כוללת|כולל)", "אסור להכיל"),
            (r"לכל הפחות|לא פחות(?: מ)?|לפחות|מינימום|מינימלי(?:ת)?", "מינימום"),
            (r"לכל היותר|לא יותר(?: מ)?|לא יעלה(?: על)?|מקסימום|מקסימלי(?:ת)?|עד", "מקסימום"),
            (r"בדיוק|שווה", "בדיוק"),
            (r"הראשונ(?:ה|ות|ים)?|הפותח(?:ת|ות|ים)?|הפתיח(?:ה|ת)?|מתחיל(?:ה|ות|ים)?|תתחיל(?:נה)?|ייפתחו|תיפתח|פותח(?:ת|ות|ים)?|התחלה|פתיחה", "התחלה"),
            (r"האחרונ(?:ה|ות|ים)?|המסיימ(?:ת|ות|ים)?|מסתיי(?:ם|מת|מות|מים)|תסתיי(?:ם|םנה)|ייגמרו|תיגמר|הנגמרות|סיום|נגמר", "סיום"),
            (r"מכיל(?:ה|ות|ים)?|תכיל(?:נה)?|להכיל|יכיל(?:ו)?|יכלול|יכללו|לכלול|לכלול|לכלול|תכלול|לכלול|כולל(?:ת|ות|ים)?|יכללו|תופיע|יופיע|להופיע|מופיעה", "להכיל"),
        ]
        for pattern, replacement in mappings:
            text = re.sub(r"(?<![א-ת])(?:" + pattern + r")(?![א-ת])", replacement, text)
        return " ".join(text.split())

    def encode(self, text):
        tokens = self.normalize(text)[:self.max_len - 2]
        ids = [BOS] + [self.lookup.get(c, UNK) for c in tokens] + [EOS]
        return ids + [PAD] * (self.max_len - len(ids))

    def labels(self, text):
        return ["<BOS>"] + list(self.normalize(text)[:self.max_len - 2]) + ["<EOS>"]


class CausalTransformer(nn.Module):
    def __init__(self, vocab_size, width=64, heads=4, layers=2, ff=128, dropout=0.1, max_len=128):
        super().__init__()
        if width % heads or width % 2:
            raise ValueError("width must be even and divisible by heads")
        self.embedding = nn.Embedding(vocab_size, width, padding_idx=PAD)
        pos = torch.arange(max_len).float().unsqueeze(1)
        div = torch.exp(torch.arange(0, width, 2).float() * (-math.log(10000.0) / width))
        pe = torch.zeros(max_len, width)
        pe[:, 0::2], pe[:, 1::2] = torch.sin(pos * div), torch.cos(pos * div)
        self.register_buffer("position", pe)
        self.blocks = nn.ModuleList([
            nn.TransformerEncoderLayer(width, heads, ff, dropout, activation="gelu", batch_first=True)
            for _ in range(layers)
        ])
        self.norm = nn.LayerNorm(width)
        self.lm_head = nn.Linear(width, vocab_size)
        self.op_head = nn.Linear(width * 3, len(OPS))

    def hidden(self, ids, attention=False):
        n = ids.shape[1]
        mask = torch.triu(torch.ones(n, n, dtype=torch.bool, device=ids.device), diagonal=1)
        x = self.embedding(ids) + self.position[:n]
        weights = []
        for block in self.blocks:
            if attention:
                attn, w = block.self_attn(x, x, x, attn_mask=mask,
                                         key_padding_mask=ids.eq(PAD), need_weights=True,
                                         average_attn_weights=False)
                x = block.norm1(x + block.dropout1(attn))
                x = block.norm2(x + block._ff_block(x))
                weights.append(w)
            else:
                x = block(x, src_mask=mask, src_key_padding_mask=ids.eq(PAD), is_causal=True)
        return self.norm(x), weights

    def classify(self, ids):
        h, _ = self.hidden(ids)
        last = ids.ne(PAD).sum(dim=1).sub(1).clamp_min(0)
        valid = ids.ne(PAD).unsqueeze(-1)
        mean = (h * valid).sum(1) / valid.sum(1).clamp_min(1)
        maximum = h.masked_fill(~valid, -1e4).amax(1)
        end = h[torch.arange(ids.shape[0], device=ids.device), last]
        return self.op_head(torch.cat((mean, maximum, end), dim=-1))

    def language_logits(self, ids):
        h, _ = self.hidden(ids)
        return self.lm_head(h)


class TransformerOperatorModel:
    def __init__(self, network, codec, device="cpu"):
        self.network = network.to(device).eval()
        self.codec = codec
        self.device = device

    @classmethod
    def load(cls, path=TRANSFORMER_PATH, device="cpu"):
        checkpoint = torch.load(path, map_location=device, weights_only=True)
        if tuple(checkpoint["classes"]) != OPS:
            raise ValueError("Incompatible Transformer classes")
        config = checkpoint["config"]
        codec = CharacterCodec(checkpoint["chars"], config["max_len"])
        network = CausalTransformer(len(codec.chars) + 4, **config)
        network.load_state_dict(checkpoint["state_dict"])
        return cls(network, codec, device)

    @torch.inference_mode()
    def predict(self, text):
        ids = torch.tensor([self.codec.encode(text)], device=self.device)
        probs = self.network.classify(ids).softmax(-1)[0]
        i = int(probs.argmax())
        return OPS[i], float(probs[i])

    @torch.inference_mode()
    def attention(self, text):
        ids = torch.tensor([self.codec.encode(text)], device=self.device)
        n = int(ids.ne(PAD).sum())
        _, weights = self.network.hidden(ids[:, :n], attention=True)
        return self.codec.labels(text), [w[0].cpu().numpy() for w in weights]


def read_clauses():
    with sources()["clause_examples"].open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    splits = {s: [(r["text"], OPS.index(r["operator"])) for r in rows
                  if r["split"] == s and r["operator"] in OPS]
              for s in ("train", "validation", "test")}
    if any(not x for x in splits.values()):
        raise ValueError("Missing train, validation or test clauses")
    templates = {s: {r["template"] for r in rows if r["split"] == s} for s in splits}
    if any(templates[a] & templates[b] for a, b in
           (("train", "validation"), ("train", "test"), ("validation", "test"))):
        raise ValueError("Template leakage across splits")
    return splits, templates

