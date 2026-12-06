# ML.Data

Pulls the item description and the reference out of invoice lines that an accounting system exported as one messy cell.

```text
 2004 2    Locação de andaime para pintura    27 101.031        da fachada      1114,11 1114,11  VILA NOVA - JAN/2022
```

| description | reference |
|---|---|
| Locação de andaime para pintura da fachada | VILA NOVA - JAN/2022 |

I built the first version at Alvarez & Marsal, on a financial dispute where thousands of these lines had to be read. That model was trained on client data, so this repository rebuilds it on synthetic lines ([`mldata/synth.py`](mldata/synth.py)) that copy the problems the real exports had: codes and amounts between the words, descriptions wrapped around the numeric columns, references glued to the description or placed before it, lines in upper case, and OCR errors such as `0` for `o`.

## Results

Trained on 800 synthetic lines and tested on two sets of 300. The second set only uses descriptions and branch names the model never saw in training.

| Test set | Precision | Recall | F1 | Both fields exactly right, model | Both fields exactly right, rules |
|---|---|---|---|---|---|
| Same phrases as training | 1.00 | 1.00 | 1.00 | 100% | 43.3% |
| Unseen phrases | 0.95 | 0.95 | 0.95 | 91.3% | 45.7% |

The rules column is the baseline in [`mldata/baseline.py`](mldata/baseline.py): split on runs of spaces, drop the numbers, take the first chunk as the description and the last as the reference. It is what most people write first, and it breaks whenever the reference is glued to the description or comes first. [`metrics.json`](metrics.json) holds the full output of the last run; the seed is fixed, so `python train.py` reproduces it.

Synthetic lines are tidier than real ones, so read these numbers as a test of the method, not as production accuracy.

Where the model still slips: on upper-case lines where the reference follows the description with a single space, it sometimes puts the boundary a few words early.

```text
ASSINATURA MENSAL DE INTERNET DA | BASE OPERACIONAL NF 78669 ACME-OPS-2022
```

## Run it

```bash
pip install -r requirements.txt
python train.py                                   # trains, evaluates, writes model/ and metrics.json
python extract.py lines.xlsx --column A --output cleaned.xlsx
pytest
```

`extract.py` reads Excel or CSV and adds a `description` and a `reference` column next to the original one.

## How it works

- A blank Portuguese spaCy pipeline with one NER component and two labels, `DESCRIPTION` and `REFERENCE`.
- A description split around the numeric columns comes out as two `DESCRIPTION` spans; `extract.py` joins them.
- The generator keeps the last four descriptions and three branch names out of training, which is what the "unseen phrases" set tests.
