"""Streets, postcodes and towns.

This runs after the names are decided and cannot change them: a letter that belongs to a name is
already painted, so no rule here matches it. Every other word still has its marker. A dictionary from
the state address registers turns the first and the last marker of a place into "open" and "close"; short
rules over the markers, digits and punctuation then decide which places count.
"""

import json
from collections import defaultdict
from itertools import product
from pathlib import Path

from .gsub import IGNORE_LIGATURES
from .ids import DIGIT_NAMES

DATA = Path(__file__).resolve().parents[1] / "data"
KINDS = ("town", "either", "weak", "street")  # "either": a town, or a street when a house number follows
SPOTS = ("one", "open", "mid", "close")
OTHER = ["p.cap", "p.in", "p.city", "p.of", "p.ul", "p.ulx", "p.square", "p.plaza", "p.office", "p.month", "p.no", "p.psc", "p.money", "p.short", "p.flat", "p.for", "p.yes", "p.townyes"]

WORDS = {
    "sk": {
        "p.in": "bytom sidlom sidlo sidla bydlisko bydliskom bydliska bydlisku adresa adrese adresu adresou pobyt pobytom pobytu".split(),
        "p.city": "mesto meste mesta mestom obec obci obce obcou mestecko dedina dedine uzemi uzemie uzemia".split(),
        "p.of": "v vo z zo do pri".split(),
        "p.month": "januara februara marca aprila maja maj juna jula augusta septembra oktobra novembra decembra".split(),
        "p.ul": "ulica ulici ulice ulicu ulicou".split(), "p.ulx": ["ul"],
        "p.office": """sud sudu sude sudom sudy sudmi urad uradu urade uradom prokuratura prokuratury prokurature
            riaditelstvo riaditelstva""".split(),
        "p.plaza": "namestie namesti namestia nam".split(),
        "p.square": "trieda triede triedy tr cesta ceste nabrezie nabrezi sidlisko sidlisku aleja".split(),
        "p.no": "c cp cd cislo".split(), "p.psc": ["psc"], "p.money": "eur sk skk czk kc usd us".split(),  # "I. ÚS 119/2012" is a court file
        "p.short": "gen kpt mjr arm sv dr plk".split(), "p.flat": "byt bytu byte vchod blok".split(), "p.for": ["pre"],
    },
    "cz": {
        "p.in": "bytem sidlem sidlo sidla bydliste bydlistem bydlisti adresa adrese adresu adresou pobyt pobytem pobytu".split(),
        "p.city": "mesto meste mesta mestem obec obci obce mestys mestyse vesnice vesnici uzemi".split(),
        "p.of": "v ve z ze do u".split(),
        "p.month": "ledna unora brezna dubna kvetna maje cervna cervence srpna zari rijna listopadu prosince pluku".split(),
        "p.ul": "ulice ulici ulic".split(), "p.ulx": ["ul"],
        "p.office": """soud soudu soude soudem soudy urad uradu urade uradem zastupitelstvi reditelstvi""".split(),
        "p.plaza": "namesti nam".split(),
        "p.square": "trida tride tridy tr cesta ceste nabrezi nabr sidliste alej".split(),
        "p.no": "c cp cislo".split(), "p.psc": ["psc"], "p.money": "eur sk skk czk kc usd us".split(),  # "I. ÚS 119/2012" is a court file
        "p.short": "gen kpt mjr arm sv dr plk bri".split(), "p.flat": "byt bytu byte vchod blok".split(), "p.for": ["pro"],
    },
}
FIRST = {"sk": (0, 8, 9), "cz": (1, 2, 3, 4, 5, 6, 7)}  # first digit of a postcode


def gaps(code):
    """Words inside an address with the first letter of the lower-case word that may follow. See `link` in build.py.

    The short ones are for a line that starts with one: "soud pro Prahu 1"."""
    found = {(w, c) for words in WORDS[code].values() for w in words if len(w) >= 3 for c in "abcdefghijklmnopqrstuvwxyz"}
    for entries in json.loads((DATA / f"places.{code}.json").read_text()).values():
        for entry in entries:
            words = entry.split()
            found |= {(a, b[0]) for a, b in zip(words[1:], words[2:]) if len(a) >= 5 and a.isalpha() and b[0].isalpha()}
    return found


class Places:
    def __init__(self, code):
        self.code = code
        data = json.loads((DATA / f"places.{code}.json").read_text())
        spelled = lambda words: [w for w in words if w[:2].isalpha()]  # "M. R. Štefánika" starts with an initial: a rule finds it
        self.entries = {"town": spelled(data["sure"]), "either": spelled(data["either"]), "weak": spelled(data["weak"]), "street": spelled(data["streets"])}
        self.leads = sorted({w[:2] for words in self.entries.values() for w in words})
        self.firsts = sorted({p[0] for p in self.leads})
        self.spots = [f"p.{k}.{s}" for k in KINDS for s in SPOTS]
        self.lead_glyphs = [f"p.lead.{c}" for c in self.firsts] + [f"p.lead.{p}" for p in self.leads]
        self.glyphs = [*OTHER, *self.spots, *self.lead_glyphs]

    def add(self, g, names, drawn, raw, by_letter):
        from .names import CLASSES, FOUND, INITIAL, LOWER

        space, comma, period, colon = {"space", "uni00A0"}, {"comma"}, {"period"}, {"colon"}
        house = {f"{d}.house" for d in DIGIT_NAMES}
        digits = set(DIGIT_NAMES) | house
        markers = set(CLASSES) - {FOUND}
        spot = lambda kind, *where: {f"p.{kind}.{s}" for s in where}
        turn = lambda olds, new: g.single({x: new for x in olds}, run=False)
        letters = lambda word: [*(by_letter[c] for c in word), {"end"}]

        names.house_numbers(g)
        words = WORDS[self.code]

        def tag(kinds, sources):
            g.chain([([], [from_], letters(w), [(0, turn(from_, kind))]) for kind in kinds
                     for from_ in [{LOWER} if kind == "p.month" else sources] for w in words[kind]])

        late = ("p.ul", "p.ulx", "p.square", "p.plaza", "p.short")  # these can open a street's name in the dictionary
        tag([k for k in words if k not in late], markers)
        # "č. p. 12", "č.p. 12", "č. d. 12": both letters stand for "number".
        g.chain([([{"p.no"}, by_letter["c"], {"end"}, period, *b], [markers], [by_letter["p"] | by_letter["d"], {"end"}, period], [(0, turn(markers, "p.no"))])
                 for b in ([], [space])])
        # The dictionary: first letter, second letter, then all words of the place at once.
        capital = markers - {LOWER, INITIAL}
        upper = {f"{x}.raw" for x in names.upper}
        g.chain([([], [capital], [by_letter[c] & upper], [(0, turn(capital, f"p.lead.{c}"))]) for c in self.firsts])
        g.chain([([], [{f"p.lead.{p[0]}"}], letters(p)[:2], [(0, turn({f"p.lead.{p[0]}"}, f"p.lead.{p}"))]) for p in self.leads])
        code = {c: i + 1 for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}
        end, other, gap, marker, dash, dot = 27, 28, 29, 30, 31, 32
        classes = {x: code[c] for c, glyphs in by_letter.items() for x in glyphs} | {"end": end, "hyphen": dash, "period": dot}
        classes |= {x: other for x in raw if x not in classes} | {x: gap for x in space}
        classes |= {x: marker for x in [*markers, *OTHER, *self.spots, *self.lead_glyphs]}
        turns = {(k, s): g.single({**{f"p.lead.{p}": f"p.{k}.{s}" for p in self.leads}, **{x: f"p.{k}.{s}" for x in [*markers, *OTHER]}}, run=False)
                 for k in KINDS for s in ("one", "open", "close")}
        groups = defaultdict(list)
        for kind in KINDS:
            for text in self.entries[kind]:
                sequence, last = [], 0
                for i, c in enumerate(text):
                    if c in code:
                        if i and text[i - 1] not in code:
                            sequence.append(marker)
                            last = len(sequence)
                        sequence.append(code[c])
                    else:
                        if text[i - 1] in code:
                            sequence.append(end)
                        sequence.append({" ": gap, "-": dash, ".": dot}[c])
                sequence.append(end)
                actions = [(0, turns[kind, "open"]), (last, turns[kind, "close"])] if last else turns[kind, "one"]
                groups[f"p.lead.{text[:2]}"].append((sequence, actions))
        for entries in groups.values():
            entries.sort(key=lambda e: -len(e[0]))
        g.words(groups, classes)
        g.single({x: "p.cap" for x in self.lead_glyphs})
        tag(late, (markers - {INITIAL}) | {"p.cap"})

        capitals = {"p.cap", "p.square", "p.plaza", "p.townyes", *self.spots}  # words that can belong to an address
        gaps = [[space], [{"hyphen"}], [period, space], [period]]
        after_word = [[space], [colon, space], [comma, space], [colon]]
        # "v Martine", "mesto Písek": now the town is certain.
        hint = {"p.of", "p.city", "p.in"}
        rules = [([hint, *b], [spot("weak", s)], [], [(0, turn(spot("weak", s), f"p.town.{s}"))])
                 for b in ([space], [colon, space]) for s in ("one", "open")]
        # The words between the first and the last.
        anything = [*markers, *OTHER, *(x for k in KINDS for x in spot(k, "one", "open"))]
        closing = {f"p.{k}.close" for k in KINDS}
        for kind in KINDS:
            start = spot(kind, "open", "mid")
            for b in gaps:
                rules.append(([start, *b], [closing], [], [(0, turn(closing, f"p.{kind}.close"))]))
                rules.append(([start, *b], [set(anything)], [], [(0, turn(anything, f"p.{kind}.mid"))]))
        g.chain(rules, flag=IGNORE_LIGATURES)

        yes = turn([*markers, *OTHER, *self.spots], "p.yes")
        town_yes = turn([*markers, *OTHER, *self.spots], "p.townyes")
        paint = g.single({x: f"{x.removesuffix('.house')}.ad" for x in [*digits, *space, "slash", "comma", "period", "hyphen", "endash"]}, run=False)
        painted = {f"{d}.ad" for d in DIGIT_NAMES}
        towns, weak = spot("town", *SPOTS) | spot("either", *SPOTS), spot("weak", *SPOTS)

        # Postcodes: "811 08 Bratislava", "PSČ 170 00".
        lead = {x for v in FIRST[self.code] for x in (DIGIT_NAMES[v], f"{DIGIT_NAMES[v]}.house")}
        rules = []
        for split in ([lead, digits, digits, space, digits, digits], [lead, digits, digits, digits, digits]):
            all_of_it = [(i, paint) for i in range(len(split))]
            if len(split) == 6:  # "Národná 34 011 00 Žilina"
                rules += [([], split, [digits], []), ([digits], split, [], []), ([digits, space], split, [space, towns | weak], all_of_it)]
            rules += [([digits], split, [], []), ([digits, space], split, [], []), ([], split, [digits], []), ([], split, [{"slash"}], []),
                      ([], split, [{"period", "comma"}, digits], [])]
            sure = towns | weak | ({"p.cap"} if len(split) == 6 else set())
            rules += [([], split, [space, sure], all_of_it), ([], split, [comma, space, towns], all_of_it)]
            here = spot("town", "one", "close") | spot("either", "one", "close")  # "Prešov 080 01"
            rules += [([here, *b], split, [], all_of_it) for b in ([space], [comma, space])] if len(split) == 6 else []
            rules += [([{"p.psc"}, *b], split, [], all_of_it) for b in ([space], [colon, space], [colon], [period, space])]
        g.chain(rules, flag=IGNORE_LIGATURES)
        rules = [([painted, space], [{"p.cap", *spot("weak", "one", "open"), *spot("street", "one")}], [], [(0, town_yes)])]
        # The town of a court or an office is not anybody's address: "Okresný súd Žilina", "Krajský súd v Banskej Bystrici".
        for of in ([], [{"p.of"}, space], [{"p.for"}, space]):
            office, first, middle = [{"p.office"}, space, *of], spot("town", "open"), spot("town", "mid")
            rules += [([*office], [spot("either", "one")], [], [(0, turn(spot("either", "one"), "p.cap"))])]
            rules += [([*office, *b], [spot("town", "one", "close")], [], [])
                      for b in ([], [first, space], [first, {"hyphen"}], [first, space, middle, space], [first, space, middle, space, middle, space])]
        rules += [([], [spot("town", "one", "close")], [], [(0, town_yes)])]
        rules += [([{"p.townyes"}, *b], [spot("weak", "mid", "close")], [], [(0, town_yes)]) for b in ([space], [{"hyphen"}])]  # "027 41 Dolná Lehota"
        rules += [([], [spot("weak", "one", "close") | {"p.cap"}], [], [])]
        g.chain(rules, flag=IGNORE_LIGATURES)

        # Streets.
        number = [[space], [space, {"p.no"}, period, space], [space, {"p.no"}, period], [space, {"p.no"}, space]]
        rules = []
        whole = lambda match: [(i, yes) for i, x in enumerate(match) if x & {"p.cap", INITIAL, LOWER}]
        joins = [[space], [period, space], [period]]
        bodies = [[capitals]] + [[capitals | {INITIAL, "p.short"}, *j, capitals] for j in joins]
        bodies += [[capitals | {INITIAL}, *i, capitals | {INITIAL}, *j, capitals] for i, j in product(joins, joins) if i == j]
        roads, abbreviation = {"p.ul", "p.ulx", "p.square", "p.plaza"}, [[period, space], [period]]
        street = spot("street", "one", "close") | spot("either", "one", "close")

        initial = [[{INITIAL}, *j, capitals] for j in joins[1:]]
        for n in number:
            rules += [([], [street | spot("weak", "one", "close")], [*b, *n, house], [(0, yes)]) for b in ([], [period])]
            rules += [([], body, [*n, house], whole(body)) for body in initial]  # "T. G. Masaryka 108"
            # "Račianska ul. 71", "Štefánikova trieda 88", "Námestie slobody 12"
            rules += [([], [capitals, space, roads], [*b, *n, house], [(0, yes), (2, yes)]) for b in ([], [period])]
            for j in joins:
                for body in bodies[:4]:
                    rules += [([], [{"p.square", "p.plaza"}, *j, *body], [*n, house], [(0, yes), *((i + 1 + len(j), x) for i, x in whole(body))])]
                rules += [([], [{"p.plaza"}, *j, {LOWER}], [*n, house], [(0, yes), (len(j) + 1, yes)])]
            for body in bodies:
                rules += [([{"p.in"}, *b], body, [*n, house], whole(body)) for b in after_word]
                rules += [([{"p.townyes"}, comma, space], body, [*n, house], whole(body))]
                rules += [([{"p.ul"}, space], body, [*n, house], whole(body))]
                rules += [([{"p.ulx"}, *b], body, [*n, house], whole(body)) for b in joins]
        rules += [([], [street], [*b, {"p.no"}], [(0, yes)]) for b in ([space], [space, space])]
        for road, b in (({"p.ul"}, [space]), ({"p.ul"}, [colon, space]), *(({"p.ulx"}, j) for j in joins)):
            rules += [([road, *b], [street], [], [(0, yes)]), ([road, *b], [{"p.cap"}, space, {"p.cap"}], [], [(0, yes), (2, yes)]),
                      ([road, *b], [{"p.cap"}], [], [(0, yes)])]
        rules += [([], [street, space, {"p.ul"}], [], [(0, yes), (2, yes)])]
        # "1. mája 34", "17. listopadu 623": a date unless an address word stands before or a comma or a slash behind.
        for day, j in product(([house], [house, digits], [set(DIGIT_NAMES)], [set(DIGIT_NAMES), digits]), joins[1:]):
            match = [*day, *j, {"p.month"}]
            marks = [*((i, paint) for i in range(len(match) - 1)), (len(match) - 1, yes)]
            rules += [([{w}, *b], match, [space, house], marks) for w in ("p.in", "p.ulx", "p.plaza") for b in after_word + joins[1:]]
            rules += [([], match, [space, house, *[digits] * n, {"slash"}], marks) for n in range(4)]
            rules += [([], match, [space, house, *[digits] * n, comma], marks) for n in range(3)]
        # "Lipová 45/52" is a street even if there is a village of that name.
        for size in range(1, 5):
            rules += [([], [{"p.townyes"}], [space, house, *[digits] * (size - 1), {"slash"}, digits], [(0, yes)])]
        # "Xxx 12/3A, 811 08" and "Xxx 12, Košice": what follows proves it.
        for size, slash, letter in product(range(1, 5), range(6), (False, True)):  # five: "23/C"
            if slash == 5 and not letter:
                continue
            tail = [house, *[digits] * (size - 1), *([{"slash"}] + [digits] * (slash % 5) if slash else []), *([{LOWER, INITIAL}] if letter else [])]
            for n in number[:2]:
                rules += [([], [capitals], [*n, *tail, comma, space, painted | {"p.townyes"} | towns | weak], [(0, yes)]),
                          ([], [capitals], [*n, *tail, comma, painted], [(0, yes)]), ([], [capitals], [*n, *tail, space, painted], [(0, yes)])]
        g.chain(rules, flag=IGNORE_LIGATURES)
        g.chain([([], [spot("either", "one", "close")], [], [(0, town_yes)])], flag=IGNORE_LIGATURES)
        # The first words of a place, from its last one back, with initials and "Gen."
        chosen = {"p.yes", "p.townyes"}
        inside = {f"p.{k}.{s}" for k in KINDS for s in ("open", "mid")}
        for _ in range(4):
            g.chain([([], [inside], [*b, chosen], [(0, yes)]) for b in gaps]
                    + [([], [{INITIAL, "p.short"}], [*b, {"p.yes"}], [(0, yes)]) for b in ([period, space], [period])], flag=IGNORE_LIGATURES)
        # House numbers: after a street always, after a town only before a comma or a postcode ("Vydrník 2, 059 14").
        next_no = [*joins, [period, space, {"p.no"}], [period, {"p.no"}]]
        g.chain([([{of}, space], [{"p.no"}], [*b, house if b in joins else period], [(0, yes)]) for of in ("p.yes", "p.townyes") for b in next_no]
                + [([{"p.yes"}, *b], [{"p.no"}], [period], [(0, yes)]) for b in joins[1:]], flag=IGNORE_LIGATURES)
        rules = [([{"p.yes"}, *b], [house], [], [(0, paint)]) for b in ([space], [period, space], [period])]
        rules += [([{"p.yes"}, *b, {"p.no"}, colon, space], [house], [], [(0, paint)]) for b in ([space], [space, space])]  # "Ulica: Jesenná Číslo: 14"
        rules += [([{"p.city"}, *b, {"p.townyes"}, space], [house], [], [(0, paint)]) for b in ([space], [colon, space])]  # "v obci Zuberec 214"
        for size in range(1, 5):
            rules += [([{"p.townyes"}, space], [house, *[digits] * (size - 1)], [*b, painted], [(0, paint)]) for b in ([comma, space], [space])]
        rules += [([{"p.townyes"}, space], [house, *[digits] * n], [comma], [(0, paint)]) for n in (0, 1, 2)]
        rules += [([{"p.townyes"}, space], [{f"{DIGIT_NAMES[v]}.house" for v in range(3, 10)}, *[digits] * 3], [comma], [(0, paint)])]
        # "094 03 Žalobín 208"
        rules += [([painted, space, {"p.townyes"}, space], [house], [], [(0, paint)])]
        g.chain(rules, flag=IGNORE_LIGATURES)
        slash = {"slash.ad", "hyphen.ad", "endash.ad"}
        g.chain([([painted | slash], [digits], [], [(0, paint)]),
                 ([painted], [{"slash"}], [digits | {INITIAL, LOWER}], [(0, paint)]),
                 ([painted], [{"hyphen", "endash"}], [digits], [(0, paint)]),  # "Hlavná 7-9"
                 ([painted | slash], [{INITIAL, LOWER}], [raw, {"end"}], [(0, yes)])])
        # "Praha 5": the only town whose number is a district. Not "Praha 2026".
        if self.code == "cz":
            prague = [{"p.townyes"}, *(by_letter[c] for c in "pra"), by_letter["h"] | by_letter["z"], by_letter["a"] | by_letter["y"] | by_letter["e"] | by_letter["u"], {"end"}, space]
            g.chain([([], [set(DIGIT_NAMES) | house] * 3, [], []),
                     (prague, [house, digits], [], [(0, paint), (1, paint)]), (prague, [house], [], [(0, paint)])])
        # An ambiguous town after a street: "Kukučínova 24, Martin".
        # So does a postcode after it, and a part of a town after the town: "Nitra - Chrenová".
        rules = [([painted, comma, space], [spot("weak", "one", "open", "close")], [], [(0, town_yes)])]
        rules += [([{"p.townyes"}, *b], [{*spot("weak", "one", "close"), *street}], [], [(0, town_yes)])
                  for b in ([space, {"hyphen", "endash"}, space], [{"hyphen"}], [{"endash"}])]
        rules += [([painted, space, {"hyphen", "endash"}, space], [capitals], [], [(0, town_yes)]),  # "Praha 5 - Smíchov", "851 01 - Petržalka"
                  ([painted, {"hyphen"}], [capitals], [], [(0, town_yes)])]
        rules += [([painted, comma, space], [{"p.flat"}], [space, last], [(0, yes)]) for last in (house, {"p.no"})]  # "Hlavná 12, byt 4"
        rules += [([{sep}], [lead, *[digits] * 4], [{sep}, towns | weak | {"p.townyes", "p.cap"}], [(i, paint) for i in range(5)]) for sep in ("semicolon", "comma")]
        five = [lead, digits, digits, space, digits, digits]
        rules += [([], five, [digits], []), ([painted | {"p.yes"}, comma, space], five, [], [(i, paint) for i in range(6)])]
        g.chain(rules, flag=IGNORE_LIGATURES)

        rules = [([{"p.yes"}, space], [{"p.no"}], [*b, house], [(0, yes)]) for b in joins]
        rules += [([{"p.townyes"}, space], [spot("weak", "close")], [], [(0, town_yes)])]
        g.chain(rules, flag=IGNORE_LIGATURES)
        g.chain([([{"p.yes"}, *b], [house], [], [(0, paint)]) for b in ([space], [period, space], [period])]
                + [([painted], [digits], [], [(0, paint)])], flag=IGNORE_LIGATURES)

        # Paint the letters and what stands between the parts of one address.
        lettered = {f"{x}.ad" for x in names.letters}
        g.chain([([chosen | lettered], [raw], [], [(0, g.single({f"{x}.raw": f"{x}.ad" for x in names.letters}, run=False))])])
        rules = []
        for left in ([lettered, {"end"}], [painted]):
            rules += [(left, [space | {"hyphen"}], [chosen | painted], [(0, paint)]), (left, [period, space], [{"p.yes"} | painted], [(0, paint), (1, paint)]),
                      (left, [period], [{"p.yes"} | painted], [(0, paint)]),
                      (left, [space, {"hyphen", "endash"}, space], [{"p.townyes", "p.yes"}], [(0, paint), (1, paint), (2, paint)])]
        # "Sv. Jur", "Nové Mesto n. Váhom", but not "do Prahy. Opava je".
        rules += [([chosen, *[lettered] * n, {"end"}], [period, *b], [{"p.townyes"}], [(i, paint) for i in range(1 + len(b))])
                  for n in (1, 2) for b in ([], [space])]
        rules += [([painted | slash, chosen, lettered, {"end"}], [comma, space], [chosen], [(0, paint), (1, paint)])]  # "2/A, Košice"
        rules += [([painted], [comma, space], [chosen | painted], [(0, paint), (1, paint)]), ([painted], [comma], [painted], [(0, paint)]),
                  ([lettered, {"end"}], [comma, space], [painted], [(0, paint), (1, paint)])]
        g.chain(rules)
        g.multiple({x: [] for x in [*OTHER, *self.spots]})
        g.single({f"{d}.house": d for d in DIGIT_NAMES})
