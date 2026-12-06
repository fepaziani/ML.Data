"""Synthetic invoice lines that look like the exports this model was built for.

Accounting systems often dump an invoice into a single cell: year code,
quantity, cost centre, account, amounts and free text, separated by runs of
spaces. The useful parts are the item description and a reference (branch,
period, licence plate, serial number). Everything here is made up.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

DESCRIPTIONS = [
    "Pagamento referente à conta de energia da filial",
    "Revisão de 10.000 km da caminhonete",
    "Contratação de serviço de controle de pragas para a sede",
    "Compra de material de limpeza para conservação do prédio",
    "Contratação de empresa para reparo especializado de equipamentos e instrumentos",
    "Manutenção preventiva no detector de gás",
    "Aluguel de gerador para o evento de integração",
    "Compra de materiais diversos para manutenção",
    "Pagamento da conta de água do escritório regional",
    "Serviço de recreação para o evento da equipe de manutenção",
    "Troca de pneus do caminhão de apoio",
    "Calibração de instrumentos de medição",
    "Compra de uniformes e EPIs para a equipe de campo",
    "Locação de andaime para pintura da fachada",
    "Assinatura mensal de internet da base operacional",
]

BRANCHES = ["SANTA LUZIA", "BOA VISTA", "SÃO JOSÉ", "VILA NOVA", "PORTO ALEGRE",
            "CAMPO VERDE", "RIO CLARO", "SERRA AZUL", "LAGOA SECA", "MATA FRIA"]
MONTHS = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
SITES = ["Subestação Rio Verde", "Subestação Campo Norte", "Base Oeste", "Pátio Central", "Usina Sul"]


def _plate(rng: random.Random) -> str:
    letters = "ABCDEFGHJKLMNPRSTUVWXYZ"
    return (
        "".join(rng.choice(letters) for _ in range(3))
        + str(rng.randint(0, 9))
        + rng.choice(letters)
        + f"{rng.randint(0, 99):02d}"
    )


def _reference(rng: random.Random, branches: list[str]) -> str:
    kind = rng.randrange(5)
    year = rng.randint(2021, 2025)
    if kind == 0:
        return f"{rng.choice(branches)} - {rng.choice(MONTHS)}/{year}"
    if kind == 1:
        return f"placa {_plate(rng)}"
    if kind == 2:
        return f"{rng.choice(SITES)} ({rng.choice(MONTHS)}/{year})"
    if kind == 3:
        return f"NF {rng.randint(100, 99999)} ACME-OPS-{year}"
    return f"série SN{rng.randint(1000000, 9999999)} - {rng.choice(SITES)}"


def _amount(rng: random.Random) -> str:
    value = rng.uniform(20, 15000)
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return rng.choice([text, "R$" + text, text.replace(".", "")])


def _gap(rng: random.Random) -> str:
    return " " * rng.choice([1, 2, 4, 8, 12, 20, 30])


OCR_SWAPS = {"o": "0", "O": "0", "l": "1", "i": "1", "e": "c", "ç": "c", "ã": "a", "é": "e", "S": "5"}


def _ocr_noise(text: str, rng: random.Random, rate: float) -> str:
    """Character swaps typical of text read from bad scans."""
    return "".join(OCR_SWAPS[c] if c in OCR_SWAPS and rng.random() < rate else c for c in text)


@dataclass
class Line:
    text: str
    entities: list[tuple[int, int, str]] = field(default_factory=list)

    def spans(self, label: str) -> list[str]:
        return [self.text[s:e] for s, e, lab in self.entities if lab == label]


def make_line(rng: random.Random, descriptions: list[str] | None = None,
              branches: list[str] | None = None) -> Line:
    """Build one messy line and record where the description and reference sit."""
    description = rng.choice(descriptions or DESCRIPTIONS)
    reference = _reference(rng, branches or BRANCHES)
    upper = rng.random() < 0.3
    noise_rate = rng.choice([0.0, 0.0, 0.03, 0.08])
    if upper:
        description, reference = description.upper(), reference.upper()
    description = _ocr_noise(description, rng, noise_rate)
    reference = _ocr_noise(reference, rng, noise_rate)
    noise_head = [rng.choice(["2003", "2004", "2005"]), str(rng.randint(1, 3))]
    if rng.random() < 0.2:
        noise_head.insert(0, rng.choice(["Centro de Custo", "CC", "Item"]))
    noise_tail = [
        rng.choice(["0027", "27", "0031"]),
        rng.choice(["301049", "3.01.049", "301030", "101.031", "301019"]),
    ]
    amount = _amount(rng)
    noise_tail += [amount, amount]

    parts: list[tuple[str, str | None]] = [(tok, None) for tok in noise_head]
    words = description.split()
    if len(words) > 6 and rng.random() < 0.25:
        # Some exports wrap long descriptions around the numeric columns.
        cut = rng.randint(3, len(words) - 2)
        parts.append((" ".join(words[:cut]), "DESCRIPTION"))
        parts += [(tok, None) for tok in noise_tail[:2]]
        parts.append((" ".join(words[cut:]), "DESCRIPTION"))
        parts += [(tok, None) for tok in noise_tail[2:]]
    else:
        parts.append((description, "DESCRIPTION"))
        parts += [(tok, None) for tok in noise_tail]
    glued = False
    if rng.random() < 0.15:
        parts.insert(0, (reference, "REFERENCE"))
    elif rng.random() < 0.3:
        # Reference typed right after the description, with no column between them.
        last_desc = max(i for i, (_, lab) in enumerate(parts) if lab == "DESCRIPTION")
        parts.insert(last_desc + 1, (reference, "REFERENCE"))
        glued = True
    else:
        parts.append((reference, "REFERENCE"))

    text, entities = "", []
    for i, (chunk, label) in enumerate(parts):
        if i:
            text += " " if glued and label == "REFERENCE" else _gap(rng)
        start = len(text)
        text += chunk
        if label:
            entities.append((start, len(text), label))
    if rng.random() < 0.3:
        text = " " * rng.randint(1, 4) + text
        entities = [(s + len(text) - len(text.lstrip()), e + len(text) - len(text.lstrip()), lab)
                    for s, e, lab in entities]
    return Line(text=text, entities=entities)


def make_dataset(n: int, seed: int, descriptions: list[str] | None = None,
                 branches: list[str] | None = None) -> list[Line]:
    rng = random.Random(seed)
    return [make_line(rng, descriptions, branches) for _ in range(n)]


# The last descriptions and branches are kept out of training, so the
# "unseen" test set measures whether the model learned the layout of a line
# rather than memorising the phrases.
TRAIN_DESCRIPTIONS, UNSEEN_DESCRIPTIONS = DESCRIPTIONS[:-4], DESCRIPTIONS[-4:]
TRAIN_BRANCHES, UNSEEN_BRANCHES = BRANCHES[:-3], BRANCHES[-3:]
