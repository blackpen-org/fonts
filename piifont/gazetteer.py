"""Make data/places.<sk|cz>.json: python -m piifont.gazetteer <sk|cz> <dataset checkout> <train data.jsonl>

Towns and streets come only from the state address registers (see demo/SOURCES.txt). The training texts say one
thing: whether a word is also written in lower case, so that "Most" and "Písek" need a hint beside them.

"sure" towns are marked wherever they stand, "weak" ones only next to a postcode, a street, "v" or "mesto".
"either" are towns that are also streets: a house number decides.
"streets" are marked before a house number.
"""

import json
import os
import re
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from . import plain as words
from .languages import LANGUAGES
from .lexicon import ROOT, count
from .text import fold

FOREIGN = {"sk": "vieden viedni viedne budapest budapesti londyn londyne berlin berline pariz parizi varsava varsave krakov krakove mnichov mnichove".split(),
           "cz": "viden vidni vidne budapest budapesti londyn londyne berlin berline pariz parizi varsava varsave krakov krakove mnichov mnichove".split()}
# Nominative, genitive, locative, instrumental, accusative.
ADJECTIVES = {
    "sk": {"a": "a ej ej ou u", "y": "y eho om ym y", "e": "e eho om ym e", "i": "i ieho om im i", "plural": "e ych ych ymi e"},
    "cz": {"a": "a e e ou ou", "y": "y eho em ym y", "e": "e eho em ym e", "i": "i iho im im i", "plural": "e ych ych ymi e"},
}
# "Karlovy Vary", "Havlíčkův Brod": the endings of a name that says whose.
POSSESSIVES = {
    "sk": {"ovy": "ovy ovych ovych ovymi ovy", "ove": "ove oveho ovom ovym ove", "ov": "ov ovho ovom ovym ov"},
    "cz": {"ovy": "ovy ovych ovych ovymi ovy", "ův": "uv ova ove ovym uv", "ova": "ova ovy ove ovou ovu", "ovo": "ovo ova ove ovym ovo"},
}
ALSO_WORDS = {"most", "mostu", "moste", "mostem", "mostom", "pisek", "pisku", "piskem", "tabor", "taboru", "tabore", "taborem", "babi", "barca", "sapa", "mystic", "diel", "diely", "ulica", "ulici", "lehota", "lehote", "lehoty", "lehotu"}  # a bridge, sand, a camp
SMALL_WORDS = {"nad", "pod", "pri", "na", "v", "u", "ve", "za", "a", "o", "do", "mezi", "medzi", "od", "ku", "k"}


def clean(name):
    """Only what the font can spell: letters, single spaces, hyphens and full stops."""
    s = re.sub(r"\s*-\s*", "-", " ".join(fold(name).replace("\u00a0", " ").split()))
    return s if re.fullmatch(r"[a-z]+(?:(?:\. ?| |-)[a-z]+)*", s) and len(s.replace("-", " ").replace(".", ". ").split()) <= 5 else None


def noun(word, code):
    """[(is it plural, five folded cases)] of a town's name, by its ending."""
    w, sk = fold(word), code == "sk"
    last, stem = word[-1], w[:-1]
    out = []

    def add(plural, base, endings):
        out.append((plural, [w, *(base[i] + e if isinstance(base, tuple) else base + e for i, e in enumerate(endings.split(",")))]))

    if w.endswith(("slav", "clav", "stav")) and not sk:  # "v Mladé Boleslavi", "v Břeclavi"
        add(False, w, "i,i,i,")
    if w.endswith("dza"):  # "v Prievidzi"
        add(False, stem, "e,i,ou,u")
    if sk and last == "y":  # "v Malackách"
        add(True, stem, ",ach,ami,y")
    if w.endswith("lazne") and not sk:
        add(True, stem, "i,ich,emi,e")
    if w == "dvur":
        add(False, "dvor", "a,e,em,")
        out[-1][1][4] = w
    if sk and last == "r":  # "v Žiari"
        add(False, w, "a,i,om,")
    if w.endswith("ves"):
        add(False, w[:-3], "vsi,vsi,vsou,ves" if sk else "vsi,vsi,vsi,ves")
    elif last in "áéý" or last == "í" and sk:
        out.append((False, [stem + e for e in ADJECTIVES[code][fold(last)].split()]))
    elif w.endswith("ovce") and sk:
        add(True, w[:-2], "iec,ciach,cami,ce")
    elif w.endswith("ce"):
        add(True, stem, ",iach,ami,e" if sk else ",ich,emi,e")
        if not sk:
            add(False, stem, "e,i,i,i")  # "v Olešnici"
    elif w.endswith("any"):
        add(True, stem, ",och,mi,y" if sk else ",ech,y,y")
    elif last == "y":
        add(True, stem, "ov,och,ami,y" if sk else "u,ech,y,y")
        if stem.endswith("k") and sk:
            add(True, stem[:-1], "ok,koch,kami,ky")
    elif last == "a":
        soft = w[-2] in "cj" or word[-2] in "šžčďťňľř"
        change = {"k": "c", "h": "z", "g": "z", "r": "r"}
        there = w[:-2] + change[w[-2]] + "e" if not sk and w[-2] in change else stem + ("i" if soft else "e")
        out.append((False, [w, stem + ("e" if soft else "y"), there, stem + "ou", stem + "u"]))
    elif last == "o":
        hard = w[-2] in "kgh"
        add(False, stem, f"a,{'u' if hard else 'e'},{'om' if sk else 'em'},o")
    elif w.endswith("ie") and sk:
        add(False, w[:-2], "ia,i,im,ie")
    elif last in "eěií":
        add(False, stem, f"{last if last in 'ií' else 'e'},i,{'im'},{fold(last)}")
    elif w.endswith("ec"):
        add(False, w[:-2] + "c", "a,i,om,ec" if sk else "e,i,em,ec")
        out[-1][1][4] = w
    elif w[-2:] in ("ok", "ek") and len(w) > 4:
        out.append((False, [w, *(w[:-2] + "k" + e for e in (("a", "u", "om") if sk else ("u", "u", "em"))), w]))
    elif word[-1] in "ňřžščjcďťľm" and not sk:
        base = w[:-2] + w[-1] if w.endswith("en") else w  # "Plzeň", "v Plzni"
        out.append((False, [w, base + "e", base + "i", base + "i", w]))
        if last == "m":
            out.append((False, [w, w + "i", w + "i", w + "i", w]))
    else:
        soft = word[-1] in "ňžščjcďťľ"
        out.append((False, [w, w + "a", w + ("i" if soft else "e"), w + ("om" if sk else "em"), w]))
        out.append((False, [w, w + "u", w + "u", w + ("om" if sk else "em"), w]))
    return out


def adjective(word, code, noun_after=True):
    """The five folded cases of an adjective in a town's name, or nothing. {False: singular, True: plural}."""
    w = fold(word)
    if len(w) < 4:
        return {}
    for end, cases in POSSESSIVES[code].items():  # "Karlovy Vary", "Havlíčkův Brod", "Jindřichova Lhota"
        if word.lower().endswith(end):
            return {"y" in end: [w[: -len(end)] + c for c in cases.split()]}
    last = word[-1]
    short = code == "sk" and re.search(r"(?:[áéíóúýô]|i[aeu])[^aeiouyáéíóúýô]+[ae]$", word.lower())  # "Čierna", "Partizánske"
    if last in "áéýí" or last in "aeyi" and noun_after or short:
        table, end = ADJECTIVES[code], fold(last)
        out = {False: [w[:-1] + c for c in table[end].split()]}
        if end in "ei":
            out[True] = [w[:-1] + c for c in (table["plural"] if end == "e" else "i ich ich imi i").split()]
        return out
    return {}


def inflected(name, code):
    """The cases of a town, spelled as the font sees them, the plain name first."""
    parts = re.split(r"([ -])", name)
    words = parts[::2]
    core = next((i for i, w in enumerate(words) if not w[:1].isupper()), len(words))  # "Žiar" of "Žiar nad Hronom"
    joined = all(p == " " for p in parts[1 : 2 * core - 1 : 2])
    forms = []
    if core > 1 and joined:  # "Spišská Nová Ves", "Kysucké Nové Mesto nad ..."
        tail, before = "".join(parts[2 * core - 1 :]), [adjective(w, code) for w in words[: core - 1]]
        last = noun(words[core - 1], code) + [(k, five) for k, five in adjective(words[core - 1], code, False).items()]
        for plural, five in last:
            if all(plural in a for a in before):
                forms += [" ".join([*(a[plural][i] for a in before), five[i]]) + tail for i in range(5)]
        if not before[0]:  # "Hradec Králové"
            forms += [f + "".join(parts[1:]) for _, five in noun(words[0], code) for f in five]
    elif len(words) == 2 and parts[1] == "-" and core == 2 and len(words[1]) > 3:  # "Frýdek-Místek"; also "Bratislava-Ružinov"
        forms = [f + "".join(parts[1:]) for _, five in noun(words[0], code) for f in five]
        forms += [f"{x}-{y}" for _, one in noun(words[0], code) for _, two in noun(words[1], code) for x, y in zip(one, two)]
    else:
        rest = "".join(parts[1:])
        first = noun(words[0], code) + ([(k, five) for k, five in adjective(words[0], code, False).items()] if words[0][-1:] not in "áéýí" else [])
        forms = [f + rest for _, five in first for f in five]
    return list(dict.fromkeys(f for f in map(clean, [name, *forms]) if f))


def main(code, dataset, train):
    language, other = LANGUAGES[code], LANGUAGES["cz" if code == "sk" else "sk"]
    folder = {"sk": "sk", "cz": "cs"}
    register = {c: json.loads((Path(dataset) / "data/lexicons" / folder[c] / "address_register_v1.json").read_text())["municipalities"]
                for c in folder}
    lexicon = json.loads((ROOT / "data" / f"lexicon.{code}.json").read_text())
    lines = Path(train).read_bytes().splitlines()
    size = len(lines) // 64 + 1
    lower, upper, pairs = Counter(), Counter(), Counter()
    with Pool(max(1, (os.cpu_count() or 4) // 2)) as pool:
        for low, up, two in pool.imap_unordered(count, [(language.dataset, lines[i : i + size]) for i in range(0, len(lines), size)]):
            lower.update(low), upper.update(up), pairs.update(two)

    names = {*lexicon["given"], *lexicon["surnames"], *lexicon["ambiguous"]}
    ordinary = {w for f in ("everyday", "brands", "titles", "parties", "blocks", "companies", "intros") for w in getattr(language, f)}
    common = set(lexicon["common"])
    plain = lambda w: w in ordinary or lower[w] >= 5 and lower[w] > 0.05 * upper[w]
    banned = words.groups(code) | words.never(code) | words.insults(code) | words.offices(code)
    sure, weak = set(), set()
    places = [(t["name"], t["points"], True) for t in register[code]]
    places += [(p[0], p[1], False) for t in register[code] for p in t["parts"] + t["districts"]]
    places += [(t["name"], t["points"], True) for t in register[other.code] if t["points"] >= 5000]
    for name, points, town in places:
        base = clean(name)
        if not base or len(base) < 3:
            continue
        for f in inflected(name, code):
            parts = [w for w in re.split(r"[ .-]+", f) if w not in SMALL_WORDS]
            used = upper[f] if len(parts) == 1 else pairs[" ".join(parts[:2])]
            if f != base and points < 300 and not used:
                continue
            if len(parts) == 1:
                if f in banned or f in common and points < 5000 and not upper[f] > 20 * lower[f]:
                    if f not in banned and town:
                        weak.add(f)
                    continue
                known = town and points >= 5000 and f not in lexicon["given"] and lower[f] <= 0.15 * upper[f]
                good = f not in ALSO_WORDS and (known or points >= 20000) or f not in ALSO_WORDS and (len(f) >= 4 and f not in names and not plain(f) and (town or points >= 300 and used >= 20))
            else:
                good = points >= 2000 or not all(w in names or plain(w) for w in parts)
            if good:
                sure.add(f)
            elif town or points >= 1000:
                weak.add(f)
    sure |= set(FOREIGN[code])
    weak -= sure

    towns = Counter()
    for t in register[code]:
        for s in {clean(s[0]) for s in t["streets"]} - {None}:
            towns[s] += 1
    big = {clean(s[0]) for t in register[code] if t["points"] >= 6000 for s in t["streets"]} - {None}
    for name, points, town in sorted(places, key=lambda p: -p[1])[:60]:
        f = clean(name)
        if f and f.isalpha():
            print(f, lower[f], upper[f], 'sure' if f in sure else 'weak', end='; ')
    print()
    feminine = {fold(s[0].split()[0]) for t in register[code] for s in t["streets"] if s[0].split()[0].endswith("á")}
    streets = set()
    for s, n in towns.items():
        if n < 2 and s not in big:
            continue
        streets.add(s)
        first, _, rest = s.partition(" ")
        if first in feminine:  # "na Hlavnej 12", "na Hlavnú 12"
            streets |= {first[:-1] + e + (" " + rest if rest else "") for e in (("ej", "u") if code == "sk" else ("e", "ou"))}
        for long, short in (("namestie", "nam."), ("namesti", "nam."), ("trieda", "tr."), ("trida", "tr."), ("generala", "gen."), ("kapitana", "kpt.")):
            if long in s.split():
                streets.add(s.replace(long, short) if not s.endswith(long) else s[: -len(long)] + short[:-1])
    streets |= {re.sub(r"\. ", ".", s) for s in streets if ". " in s} | {re.sub(r"\.(?=\w)", ". ", s) for s in streets}
    roads = {"namesti", "namestie", "nam", "ulica", "ulice", "ulici", "trieda", "trida", "cesta", "nabrezie", "nabrezi", "aleja", "alej"}
    streets = {s for s in streets if len(s) > 2} - roads - {"na konci", "na hlavni", "na zaciatku", "na zacatku", "rad", "sala"}  # "na konci ulice"
    # "Dubová" is a village and a street in many towns: a street when it is that more often.
    often = {s for s in streets if towns[s] >= 3}
    weak -= often
    streets -= weak
    either = sure & streets
    sure, streets = sure - either, streets - either
    out = {"sure": sorted(sure), "either": sorted(either), "weak": sorted(weak), "streets": sorted(streets)}
    (ROOT / "data" / f"places.{code}.json").write_text(json.dumps(out, indent=0) + "\n")
    print(code, {k: len(v) for k, v in out.items()}, {k: sum(map(len, v)) for k, v in out.items()})
    for w in ("hurbanovo hurbanove bratislave kosiciach nitra martin martine senec levice brno brne plzni pisek tabor most kladno".split()):
        print(w, "sure" if w in sure else "weak" if w in weak else "-", end="; ")
    print()


if __name__ == "__main__":
    main(*sys.argv[1:4])
