"""Gloss-driven Hebrew WordNet candidate expansion.

Gloss matches are retrieval hints only. A candidate still needs independent
category evidence and every explicit spelling constraint before answer use.
"""
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

FINAL = str.maketrans("ךםןףץ", "כמנפצ")
NIQQUD = re.compile("[\\u0591-\\u05C7]")
HEBREW_WORD = re.compile(r"^[א-ת]+$")
CATEGORY_ANCHORS = {
    "domain_animals": ("בעל חיים", "בעלי חיים", "חיה", "חיות", "יונק", "עוף", "דג", "חרק", "זוחל"),
    "domain_plants": ("צמח", "צמחים", "פרח", "עץ", "שיח"),
    "domain_food_fruit": ("פרי מאכל", "פירות מאכל", "פרי", "פירות"),
}


def normalize(text):
    text = unicodedata.normalize("NFKC", text or "")
    text = NIQQUD.sub("", text).translate(FINAL).lower()
    return " ".join(re.findall(r"[א-ת]+", text))


def _contains_phrase(text, phrase):
    return f" {phrase} " in f" {text} "


def candidates_for_category(path, category):
    """Return OMW Hebrew lemmas whose Hebrew gloss mentions category anchors."""
    anchors = tuple(normalize(anchor) for anchor in CATEGORY_ANCHORS.get(category, ()))
    if not anchors:
        return []
    synsets = defaultdict(lambda: {"lemmas": [], "definitions": []})
    with Path(path).open(encoding="utf8") as stream:
        for line in stream:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 3:
                continue
            synset, field = cols[0], cols[1]
            if field == "heb:lemma":
                lemma = NIQQUD.sub("", unicodedata.normalize("NFKC", cols[2])).strip()
                if HEBREW_WORD.fullmatch(lemma):
                    synsets[synset]["lemmas"].append(lemma)
            elif field == "heb:def" and len(cols) >= 4:
                synsets[synset]["definitions"].append(normalize(cols[3]))
    found = {}
    for synset, record in synsets.items():
        definitions = record["definitions"]
        matched = sorted({anchor for anchor in anchors
                          if any(_contains_phrase(gloss, anchor) for gloss in definitions)})
        if not matched:
            continue
        for display in record["lemmas"]:
            normalized = normalize(display).replace(" ", "")
            found.setdefault(normalized, {
                "word": display,
                "normalized": normalized,
                "source": "omw_hebrew_wordnet",
                "synset": synset,
                "matched_gloss_terms": matched,
                "verification": "retrieval_hint_only",
            })
    return [found[key] for key in sorted(found)]
