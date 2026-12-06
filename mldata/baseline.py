"""A rule-based extractor to compare the model against.

Split the line on runs of two or more spaces, throw away chunks that are
numbers, amounts or known header words, then call the first remaining chunk
the description and the last one the reference. It is what most people try
first, and it works on clean exports.
"""
from __future__ import annotations

import re

NOISE = re.compile(r"^(R\$)?[\d.,]+$|^(centro de custo|cc|item)$", re.IGNORECASE)


def extract(text: str) -> dict[str, str]:
    chunks = [c.strip() for c in re.split(r"\s{2,}", text) if c.strip()]
    words = []
    for chunk in chunks:
        kept = " ".join(tok for tok in chunk.split() if not NOISE.match(tok))
        if kept and not NOISE.match(kept):
            words.append(kept)
    if not words:
        return {"description": "", "reference": ""}
    if len(words) == 1:
        return {"description": words[0], "reference": ""}
    return {"description": " ".join(words[:-1]), "reference": words[-1]}
