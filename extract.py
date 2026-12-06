"""Apply the trained model to a column of messy invoice lines.

    python extract.py lines.xlsx --column A --output cleaned.xlsx
"""
from __future__ import annotations

import argparse

import pandas as pd
import spacy


def extract(nlp, text: str) -> dict[str, str]:
    doc = nlp(str(text))
    found = {"description": [], "reference": []}
    for ent in doc.ents:
        found[ent.label_.lower()].append(ent.text.strip())
    return {key: " ".join(values) for key, values in found.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="Excel or CSV file")
    parser.add_argument("--column", required=True, help="column holding the raw lines")
    parser.add_argument("--output", required=True)
    parser.add_argument("--model", default="model")
    args = parser.parse_args()

    nlp = spacy.load(args.model)
    read = pd.read_csv if args.input.endswith(".csv") else pd.read_excel
    df = read(args.input)
    extracted = df[args.column].apply(lambda t: extract(nlp, t)).apply(pd.Series)
    out = pd.concat([df, extracted], axis=1)
    (out.to_csv if args.output.endswith(".csv") else out.to_excel)(args.output, index=False)
    print(f"{len(out)} lines written to {args.output}")


if __name__ == "__main__":
    main()
