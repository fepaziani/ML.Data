"""Train the invoice-line NER model on synthetic data and report held-out scores.

    python train.py --train 800 --eval 200 --epochs 20
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import spacy
from spacy.training import Example
from spacy.util import fix_random_seed, minibatch

from mldata import baseline
from mldata.synth import (TRAIN_BRANCHES, TRAIN_DESCRIPTIONS, UNSEEN_BRANCHES,
                          UNSEEN_DESCRIPTIONS, make_dataset)

LABELS = ("DESCRIPTION", "REFERENCE")


def to_examples(nlp, lines):
    return [Example.from_dict(nlp.make_doc(l.text), {"entities": l.entities}) for l in lines]


def exact_match(pred: dict[str, str], line) -> bool:
    """Both fields right, compared as text. This is what matters downstream."""
    want_desc = " ".join(line.spans("DESCRIPTION"))
    want_ref = " ".join(line.spans("REFERENCE"))
    return pred["description"] == want_desc and pred["reference"] == want_ref


def model_extract(nlp, text: str) -> dict[str, str]:
    found = {"description": [], "reference": []}
    for ent in nlp(text).ents:
        found[ent.label_.lower()].append(ent.text)
    return {k: " ".join(v) for k, v in found.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=int, default=800)
    parser.add_argument("--eval", type=int, default=200)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--out", default="model")
    args = parser.parse_args()

    fix_random_seed(0)
    nlp = spacy.blank("pt")
    ner = nlp.add_pipe("ner")
    for label in LABELS:
        ner.add_label(label)

    train = to_examples(nlp, make_dataset(args.train, 1, TRAIN_DESCRIPTIONS, TRAIN_BRANCHES))
    raw_tests = {
        "same_phrases": make_dataset(args.eval, 2, TRAIN_DESCRIPTIONS, TRAIN_BRANCHES),
        "unseen_phrases": make_dataset(args.eval, 3, UNSEEN_DESCRIPTIONS, UNSEEN_BRANCHES),
    }
    test_sets = {name: to_examples(nlp, lines) for name, lines in raw_tests.items()}

    optimizer = nlp.initialize(lambda: train)
    rng = random.Random(0)
    for epoch in range(args.epochs):
        rng.shuffle(train)
        losses: dict[str, float] = {}
        for batch in minibatch(train, size=16):
            nlp.update(batch, sgd=optimizer, drop=0.2, losses=losses)
        print(f"epoch {epoch + 1:>2}  loss {losses['ner']:.1f}")

    report = {"train_lines": args.train, "lines_per_test_set": args.eval}
    for name, examples in test_sets.items():
        scores = nlp.evaluate(examples)
        report[name] = {
            "precision": round(scores["ents_p"], 3),
            "recall": round(scores["ents_r"], 3),
            "f1": round(scores["ents_f"], 3),
            "per_label": {k: {m: round(v, 3) for m, v in d.items()}
                          for k, d in scores["ents_per_type"].items()},
            "both_fields_exact_model": round(
                sum(exact_match(model_extract(nlp, l.text), l) for l in raw_tests[name]) / len(raw_tests[name]), 3),
            "both_fields_exact_rules": round(
                sum(exact_match(baseline.extract(l.text), l) for l in raw_tests[name]) / len(raw_tests[name]), 3),
        }
    Path(args.out).mkdir(exist_ok=True)
    nlp.to_disk(args.out)
    Path("metrics.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
