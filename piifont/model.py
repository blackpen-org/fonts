"""A trained model inside the font.

The rules in names.py decide by hand which word classes in a row are a name. The
boosted decision trees here correct them. They see no letters: only each word's
class, the gap before it and its ending, for four words on both sides.

In the font every word becomes four invisible glyphs: gap, ending, sum, class. One
tree is one lookup: each path from its root to a leaf is a contextual rule that adds
the leaf's weight to the sum. The sum starts high for a word the rules call a name and
low for the rest; above zero at the end, the word is part of a name.
"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
IGNORE_LETTERS = 0x0006  # bases and ligatures: rules see only marks, which these glyphs are

GAPS = ["g.start", "g.space", "g.comma", "g.period", "g.colon", "g.hyphen", "g.dash", "g.other"]
ENDINGS = {"e.ova": ["ova", "ovej", "ovu", "ovou", "ove"], "e.sky": ["sky", "ska", "cky", "cka", "skeho", "skej", "skou", "skemu"],
           "e.ic": ["ic", "ica", "icom", "icovi", "icem"], "e.ak": ["ak", "ik", "ek", "ok", "uk", "aka", "ika", "akom", "ikom"],
           "e.ny": ["ny", "na", "ne", "nej", "neho", "nych"], "e.ost": ["ost", "osti", "nie", "nia", "cia", "cie", "ani", "eni"]}
SHAPES = [*ENDINGS, "e.caps", "e.other"]
TOKENS = ["w.number", "w.long", "w.identifier", "w.pad"]
# The trees decide only on words beside another capitalised word. On a word alone they learn the
# habits of their sources: "Rohlík" became a name and "Horváth prišiel" lost one.
CAPITAL = ["w.given", "w.given2", "w.surname", "w.surname2", "w.both", "w.both2", "w.female", "w.unknown", "w.initial",
           "w.town", "w.title", "w.block", "w.party", "w.born", "w.intro", "w.found", "w.group", "w.people", "w.folk"]
JUDGED = ["w.given", "w.given2", "w.surname", "w.surname2", "w.both", "w.both2", "w.female", "w.common", "w.unknown"]
JUDGED_ALONE = ["w.female"]  # "Blenthapová"
ALIKE = {"w.group": "w.surname2", "w.people": "w.surname2", "w.folk": "w.surname2", "w.office": "w.common", "w.never": "w.common"}  # what a tree sees in classes it was not trained on
WINDOW = 4
LIMIT = 400  # a sum stays between -LIMIT and LIMIT
FEATURES = [(k, part) for k in range(-WINDOW, WINDOW + 1) for part in ("gap", "ending", "class")]


class Model:
    """Trees as nested lists: [feature, [values that go left], left, right], or an integer leaf."""

    def __init__(self):
        data = json.loads((DATA / "model.json").read_text())
        self.start, self.trees = data["start"], data["trees"]
        self.low, self.high = -LIMIT, LIMIT
        self.sums = [f"s.t{n}" for n in range(self.high - self.low + 1)]


def paths(tree, seen=None):
    seen = seen or {}
    if isinstance(tree, int):
        yield seen, tree
        return
    feature, left_values, left, right = tree
    name = FEATURES[feature]
    here = seen.get(name)
    left_set, everything = set(left_values), here if here is not None else set(values(name[1]))
    if everything & left_set:
        yield from paths(left, {**seen, name: everything & left_set})
    if everything - left_set:
        yield from paths(right, {**seen, name: everything - left_set})


def values(part):
    from .names import CLASSES

    return {"gap": GAPS, "ending": SHAPES, "class": [*CLASSES, *TOKENS]}[part]


def glyphs(model):
    return [*GAPS, *SHAPES, *TOKENS, "s.0", "s.1", *(model.sums if model else []), "s.yes", *(f"end.{e[2:]}" for e in ENDINGS)]


def tokens(g, names, drawn, raw, raw_upper, by_letter):
    """Turn every word, number and marked identifier into gap, ending, sum, class."""
    from .ids import DIGIT_NAMES
    from .names import CLASSES

    def turn(old, new):
        return g.single({old: new}, run=False)

    space, digits = {"space", "uni00A0"}, set(DIGIT_NAMES)
    marked = {f"{x}.id" for x in drawn}
    number = g.multiple({d: ["w.number", d] for d in digits}, run=False)
    long = g.multiple({d: ["w.long", d] for d in digits}, run=False)
    identifier = g.multiple({x: ["w.identifier", x] for x in marked}, run=False)
    g.chain([([digits], [digits], [], []), ([], [digits], [digits] * 4, [(0, long)]), ([], [digits], [], [(0, number)]),
             ([marked], [marked], [], []), ([], [marked], [], [(0, identifier)])])
    found = {f"{c}.yes": c for c in CLASSES}  # what the rules call a name
    words = {*CLASSES, *TOKENS, *found}
    # Endings, carried from the last letter to the word's marker.
    kinds = [(e, k) for k, es in ENDINGS.items() for e in es]
    kinds.sort(key=lambda x: -len(x[0]))
    ends = {k: turn("end", f"end.{k[2:]}") for k in ENDINGS}
    g.chain([([raw, *(by_letter[c] for c in e)], [{"end"}], [], [(0, ends[k])]) for e, k in kinds])
    shape = {k: g.multiple({w: [k, "s.1", found[w]] if w in found else [k, "s.0", w] for w in words}, run=False) for k in SHAPES}
    capitals = words - {"w.lower", *TOKENS}
    g.chain([([], [capitals], [raw_upper, raw_upper], [(0, shape["e.caps"])])], )
    done = set(SHAPES)
    rules = [([{"s.0", "s.1"}], [words], [], [])]
    rules += [([], [words - set(TOKENS)], [{f"end.{k[2:]}"}], [(0, shape[k])]) for k in ENDINGS]
    rules.append(([], [words], [], [(0, shape["e.other"])]))
    g.chain(rules, flag=0x0004)
    g.single({f"end.{k[2:]}": "end" for k in ENDINGS})
    # The gap before each word.
    gap = {k: g.multiple({e: [k, e] for e in done}, run=False) for k in GAPS}
    before = {"end"} | digits | marked
    anything = set(drawn) | raw | marked | {"end"}
    g.chain([(b, [done], [], [(0, gap[k])]) for b, k in (
        ([before, space], "g.space"), ([before, {"comma"}, space], "g.comma"), ([before, {"comma"}], "g.comma"),
        ([before, {"period"}, space], "g.period"), ([before, {"period"}], "g.period"),
        ([before, {"colon"}, space], "g.colon"), ([before, {"colon"}], "g.colon"), ([before, {"hyphen"}], "g.hyphen"),
        ([space, {"hyphen", "endash", "emdash"}, space], "g.dash"), ([anything], "g.other"), ([], "g.start"))])
    # Empty words before the first and after the last, so that a window is never cut short.
    pad = ["g.start", "e.other", "s.0", "w.pad"]
    everything = anything | set(GAPS)
    first = g.multiple({x: [*pad * WINDOW, x] for x in everything}, run=False)
    last = g.multiple({x: [x, *pad * WINDOW] for x in everything}, run=False)
    seen = everything | words | done | {"s.0", "s.1"}
    g.chain([([seen], [everything], [], []), ([], [everything], [], [(0, first)])])
    tail = anything | words | done | {"s.0", "s.1"}
    g.chain([([], [tail], [tail | set(GAPS)], []), ([], [anything], [], [(0, last)])])


def score(g, model, found_class):
    """Run the trees. Leaves FOUND where a word is part of a name."""
    from .names import CLASSES, FOUND

    words = {*CLASSES, *TOKENS}
    alike = lambda kinds: kinds - {*ALIKE} | {new for new, old in ALIKE.items() if old in kinds}
    sums = model.sums
    everything = {"gap": set(GAPS), "ending": set(SHAPES), "sum": {*sums, "s.0", "s.1"}, "class": words}
    order = ["gap", "ending", "sum", "class"]
    place = {(k, part): k * 4 + order.index(part) - 2 for k in range(-WINDOW, WINDOW + 1) for part in order}
    at = {v: k for k, v in place.items()}
    # The words the trees may decide on. For the rest the rules have the last word; no tree touches s.0.
    begin = g.single({s: sums[at - model.low] for s, at in zip(("s.0", "s.1"), model.start)}, run=False)
    waiting, spaced, shapes, near = {"s.0", "s.1"}, {"g.space"}, set(SHAPES), set(CAPITAL)
    given = {"w.given", "w.given2", "w.both", "w.both2"}
    g.chain([([], [{"s.1"}], [given, spaced, shapes, {"s.0"}, {"w.initial"}], []),  # "Marián B.": the rules are sure
             ([near, spaced, shapes], [waiting], [set(JUDGED)], [(0, begin)]),
             ([], [waiting], [set(JUDGED), spaced, shapes, waiting, near], [(0, begin)]),
             ([], [{"s.0"}], [set(JUDGED_ALONE)], [(0, begin)])], flag=IGNORE_LETTERS)
    g.single({"s.1": "s.yes"})
    adders = {}

    def add(weight):
        if weight not in adders:
            adders[weight] = g.single({s: sums[min(max(i + weight, 0), len(sums) - 1)] for i, s in enumerate(sums)}, run=False)
        return adders[weight]

    for tree in model.trees:
        rules = []
        for needs, weight in paths(tree):
            where = {place[name]: alike(chosen) if name[1] == "class" else chosen for name, chosen in needs.items() if chosen != everything[name[1]]}
            low, high = min(0, *where, 0), max(0, *where, 0)
            sets = {i: where.get(i, everything[at[i][1]]) for i in range(low, high + 1)}
            rules.append(([sets[i] for i in range(low, 0)], [set(sums)], [sets[i] for i in range(1, high + 1)],
                          [(0, add(weight))] if weight else []))
        g.chain(rules, flag=IGNORE_LETTERS)
    g.single({s: "s.yes" for i, s in enumerate(sums) if i + model.low > 0})
    lookup = g.single({c: FOUND for c in CLASSES if c != "w.lower"}, run=False)
    g.chain([([{"s.yes"}], [set(CLASSES) - {"w.lower"}], [], [(0, lookup)])])


def clean(g, model):
    g.multiple({x: [] for x in [*GAPS, *SHAPES, *TOKENS, "s.0", "s.1", *model.sums, "s.yes"]})
