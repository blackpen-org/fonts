"""Make data/lexicon.<sk|cz>.json: python -m piifont.lexicon <sk|cz> <dataset checkout> <train data.jsonl>

Names come only from the public Slovak and Czech name registers and towns from the state address
register (see demo/SOURCES.txt). The training texts supply one thing: which ordinary lower-case words are common. A word needs
at least 50 uses (12 in Czech), and anything that touches an e-mail or web address is dropped.
That is not proof against names, so the list was compared with a wider name list by
hand, which gave NOT_COMMON. Do that again when the texts change.
"""

import importlib.util
import json
import os
import re
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from . import czech, plain
from .corpus import held_out, kind
from .languages import LANGUAGES
from .text import WORD, fold

ROOT = Path(__file__).resolve().parents[1]
ADDRESS = re.compile(r"@|://|www\.|\.(?:sk|cz|com|eu|net|org)\b")
COMMON = {"sk": 50, "cz": 12}  # there is far less Czech text, so that font gets the Slovak words too
NOT_COMMON = set("john jean herschel marth hitler tony jim jake javorova mira tito brady norma".split())
SEEN = {"sk": 8, "cz": 3}  # lower-case uses that make a name ambiguous
PAIR = re.compile(r"(?=\b([^\W\d_a-z][^\W\d_]+)[ \u00a0-]([^\W\d_a-z][^\W\d_]+)\b)")
CASES = ("gen", "dat", "acc", "loc", "ins", "voc")


def cases(town):
    """The folded cases of a place name, by its ending. Not all are real words: only those the texts use are kept."""
    endings = {"a": "a y e i u ou ej", "o": "o a u e om", "e": "e a i u om ej iach iam ami och ho m ych ym ymi", "y": "y och om mi ch eho emu em ym ej",
               "i": "i ch m mi"}
    stem, ends = (town[:-1], endings[town[-1]]) if town[-1] in endings else (town, "a e i u om")
    out = {town, *(stem + e for e in ends.split())}
    if town.endswith("ce"):
        out |= {stem + e for e in ("iach", "iam", "ami", "ich", "im", "emi")} | {town[:-2] + "c"}
    if town.endswith("any"):
        out |= {town[:-1] + "och", town[:-2] + "ian"}
    if town.endswith("ec"):  # Pezinok, Kežmarok, Lučenec lose the vowel
        out |= {town[:-2] + "c" + e for e in ("a", "i", "om")}
    if town.endswith("ok"):
        out |= {town[:-2] + "k" + e for e in ("a", "u", "om")}
    return out


def count(job):
    """Uses of each folded word, in lower case and capitalised."""
    language, lines = job
    lower, upper, pairs = Counter(), Counter(), Counter()
    for line in lines:
        row = json.loads(line)
        if row["language"] != language or (kind(row) != "synthetic" and held_out(row)):
            continue
        text = row["text"]
        if any(c in text for c in ("@", "://", "www.", ".sk", ".cz", ".com", ".eu", ".net", ".org")):
            text = " ".join(t for t in text.split() if not ADDRESS.search(t))
        for one, two in PAIR.findall(text):
            pairs[f"{fold(one)} {fold(two)}"] += 1
        for word in WORD.findall(text):
            if len(word) > 1:
                (lower if word.islower() else upper)[word] += 1
    folded = Counter(), Counter()
    for source, target in zip((lower, upper), folded):
        for word, n in source.items():
            target[fold(word)] += n
    return *folded, pairs


def slovak(dataset):
    path = Path(dataset) / "blackpen/generators/morphology.py"
    spec = importlib.util.spec_from_file_location("morphology", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {"given_m": m.decline_male_given, "given_f": m.decline_female_given,
            "surnames_m": m.decline_male_surname, "surnames_f": m.decline_female_surname}


def main(code, dataset, train):
    language = LANGUAGES[code]
    lexicons = Path(dataset) / "data/lexicons" / {"sk": "sk", "cz": "cs"}[code]
    decline = slovak(dataset) if code == "sk" else czech.DECLINE
    register = json.loads((lexicons / "name_register_v1.json").read_text())

    def forms(key):
        out = set()
        for name, _ in register[key]:
            for part in WORD.findall(name):
                if len(part) > 1:
                    out |= {fold(form) for form in (part, *(decline[key](part, c) for c in CASES))}
        return {w for w in out if w.isascii() and w.isalpha() and len(w) > 1}

    given = forms("given_m") | forms("given_f")
    surnames = forms("surnames_m") | forms("surnames_f")

    lines = Path(train).read_bytes().splitlines()
    size = len(lines) // 64 + 1
    lower, upper, pairs = Counter(), Counter(), Counter()
    lower_sk, upper_sk = Counter(), Counter()
    with Pool(max(1, (os.cpu_count() or 4) // 2)) as pool:
        jobs = [lines[i : i + size] for i in range(0, len(lines), size)]
        for low, up, two in pool.imap_unordered(count, [(language.dataset, job) for job in jobs]):
            lower.update(low)
            upper.update(up)
            pairs.update(two)
        if code == "cz":
            for low, up, _ in pool.imap_unordered(count, [("sk", job) for job in jobs]):
                lower_sk.update(low)
                upper_sk.update(up)
    if code == "cz":  # missing in the Czech list; the Slovak one has it, spelled "Medveď"
        surnames |= {fold(f) for f in ("Medvěd", "Medvědová", *(decline[k](n, c) for k, n in (("surnames_m", "Medvěd"), ("surnames_f", "Medvědová")) for c in CASES))}
    names = given | surnames
    # A name is ambiguous when people also write it as a plain word: "baran".
    ambiguous = {w for w in names if lower[w] >= SEEN[code] and lower[w] > 0.15 * upper[w]
                 or lower_sk[w] >= SEEN["sk"] and lower_sk[w] > 0.15 * (upper_sk[w] + upper[w])}
    # Often written as a plain word: a contract that says "Škoda" or "Žiak" with a capital letter means no person.
    ordinary = {w for w in ambiguous - given if lower[w] >= COMMON[code] or lower_sk[w] >= COMMON["sk"]}
    for word in plain.everyday(code):
        ambiguous |= {fold(f) for key in ("surnames_m", "surnames_f") for f in (word, *(decline[key](word, c) for c in CASES))} & names
    vocabulary = {w for counts, least in ((lower, COMMON[code]), (lower_sk, COMMON["sk"])) for w, n in counts.items()
                  if n >= least and w not in names | NOT_COMMON and w.isascii() and w.isalpha()}
    # "Peter Horváth 24" is a person, "Petra Bezruča 24" a street: a street has its first name in the genitive.
    men = {fold(n) for n, _ in register["given_m"]}
    oblique = {fold(decline["given_m"](n, "gen")) for n, _ in register["given_m"]}
    nominative = {n for n in (men | {fold(n) for n, _ in register["given_f"]}) - oblique if n in given}
    from .gazetteer import inflected  # it imports this module

    towns, town_starts, phrases, large = set(), set(), set(), set()
    register = json.loads((lexicons / "address_register_v1.json").read_text())
    for town in register["municipalities"]:
        for place in (town["name"], *(p[0] for p in town["parts"] + town["districts"])):
            parts = [fold(p) for p in WORD.findall(place) if p[0].isupper() and len(p) > 1]
            if len(parts) > 1:
                town_starts.add(parts[0])
            if len(parts) == 2 and " ".join(parts).replace(" ", "").isascii():
                if town["points"] >= 4000 and place == town["name"]:  # with proper cases: "Karlových Varech", "Frýdku-Místku"
                    large |= {f.replace("-", " ") for f in inflected(place, code)}
                phrases |= {f"{a} {b}" for a in cases(parts[0]) for b in cases(parts[1])}
            towns.update(f for p in parts if p.isascii() and p.isalpha() for f in cases(p) if f == p or upper[f] >= 3)
    # "Banská Bystrica", "Horný Vadičov": the first word alone proves nothing.
    ambiguous |= surnames & town_starts
    phrases = {p for p in phrases if pairs[p] >= 3 and names.intersection(p.split())} | {p for p in large if len(p.split()) == 2 and p.replace(" ", "").isalpha()}
    out = {
        "town_phrases": sorted(phrases),
        "towns": sorted(towns - names),
        "given": sorted(given), "surnames": sorted(surnames),
        "ambiguous": sorted(ambiguous), "ordinary": sorted(ordinary), "common": sorted(vocabulary), "nominative": sorted(nominative),
    }
    (ROOT / "data" / f"lexicon.{code}.json").write_text(json.dumps(out, indent=0) + "\n")
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main(*sys.argv[1:4])
