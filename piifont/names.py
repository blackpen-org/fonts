"""Person names.

Every word gets a marker in front and an end mark behind. A dictionary turns the
marker into a word class; short rules over neighbouring classes then decide which
words are names. Letters are declared as ligatures while this runs, so a rule can
skip them and see only markers, spaces and punctuation.
"""

import json
from collections import defaultdict
from pathlib import Path

from . import model as learned
from . import plain
from .gsub import IGNORE_LIGATURES
from .ids import DIGIT_NAMES
from .places import Places
from .text import fold

DATA = Path(__file__).resolve().parents[1] / "data"

# Word classes. "2" marks a name that is also an everyday word ("Baran", "Pekár").
GIVEN, GIVEN2 = "w.given", "w.given2"
SURNAME, SURNAME2 = "w.surname", "w.surname2"
BOTH, BOTH2 = "w.both", "w.both2"
FEMALE = "w.female"  # unknown word that ends like a woman's surname
COMMON, UNKNOWN, INITIAL = "w.common", "w.unknown", "w.initial"
TOWN, TITLE, BLOCK, COMPANY, LOWER = "w.town", "w.title", "w.block", "w.company", "w.lower"
PARTY, BORN_WORD, INTRO, SIGNED = "w.party", "w.born", "w.intro", "w.signed"
LEGAL = "w.legal"  # the "s." or "a." that starts "s.r.o.", "a.s."
GROUP = "w.group"  # nations, religions and other words that name no one person: a name only beside a first name
OFFICE = "w.office"  # "Krajský", "České", "Nemecka": the same, and no name before a lower-case word
NEVER = "w.never"  # "Nikto", "Neuvedené": no part of a name
PEOPLE = "w.people"  # "Slovák", "Babka": a surname, but a hurtful or silly one to mark without a first name before it
FOLK = "w.folk"  # "Róm", "Rus": the same, on no list of surnames, so not even "pán Róm" is one; "Peter Rus" is
FOUND = "w.found"
CLASSES = [GIVEN, GIVEN2, SURNAME, SURNAME2, BOTH, BOTH2, FEMALE, COMMON, UNKNOWN, INITIAL, TOWN, TITLE, BLOCK, COMPANY, LEGAL, PARTY, BORN_WORD, INTRO, SIGNED, LOWER, GROUP, OFFICE, NEVER, PEOPLE, FOLK, FOUND]

NOMINATIVE = {k: f"{k}.n" for k in (GIVEN, GIVEN2, BOTH, BOTH2)}

ROMAN = "ii iii iv vi vii viii ix xi xii xiii xiv xv xvi".split()  # "Karel IV"
MASKS = ["x" * n for n in range(2, 13)]  # courts print XX for what they removed


class Names:
    def __init__(self, letters, language, mode="model"):
        """`mode` is "rules", "model" for rules corrected by trees, or "probe" to stop at the tokens."""
        self.language, self.mode = language, mode
        self.fold = {g: fold(c) if len(fold(c)) == 1 and fold(c).isascii() else None for g, c in letters.items()}
        self.upper = {g for g, c in letters.items() if c.isupper()}
        self.accented = {f"{g}.raw" for g, c in letters.items() if c in "áÁ"}
        self.letters = sorted(letters)
        lexicon = json.loads((DATA / f"lexicon.{language.code}.json").read_text())
        self.entries = self.classify(lexicon)
        self.phrases = lexicon["town_phrases"]
        self.nominative = [w for w in lexicon["nominative"] if self.entries.get(w) in (GIVEN, GIVEN2, BOTH, BOTH2)]
        self.leads = sorted({w[:2] for w in self.entries})
        self.lead_glyphs = [f"lead.{c}" for c in sorted({w[0] for w in self.leads})] + [f"lead.{p}" for p in self.leads]
        self.invisible = [f"{g}.raw" for g in self.letters] + ["end"]
        self.glyphs = [*(f"{d}.house" for d in DIGIT_NAMES), *self.invisible, "end.female", "end.a", "w.count", "w.and", *NOMINATIVE.values(), "w.new", *CLASSES, *self.lead_glyphs]
        self.places = Places(language.code)
        self.glyphs += self.places.glyphs
        self.marks = []
        self.model = learned.Model() if mode == "model" else None
        if mode != "rules":
            self.marks = [*learned.glyphs(self.model), *(f"{c}.yes" for c in CLASSES)]
            self.glyphs += self.marks
            self.marks += [*CLASSES]

    def classify(self, lexicon):
        given, surnames, ambiguous = (set(lexicon[k]) for k in ("given", "surnames", "ambiguous"))
        words = self.language
        ambiguous |= set(words.everyday)
        given |= set(words.nicknames) | set(plain.CLEAR[words.code].split())
        ambiguous -= set(plain.CLEAR[words.code].split())
        entries = dict.fromkeys([*lexicon["common"], *words.everyday], COMMON) | dict.fromkeys(lexicon["towns"], TOWN)
        for word in given | surnames:
            if word in given and word in surnames:
                kind = BOTH2 if word in ambiguous else BOTH
            elif word in given:
                kind = GIVEN2 if word in ambiguous else GIVEN
            else:
                kind = SURNAME2 if word in ambiguous else SURNAME
            entries[word] = kind
        groups, offices = plain.groups(words.code), plain.offices(words.code)
        never = plain.never(words.code) | plain.insults(words.code)
        entries |= dict.fromkeys(never - given - surnames, NEVER)
        entries |= dict.fromkeys(offices - given, OFFICE)
        entries |= dict.fromkeys(set(lexicon["ordinary"]) - given, GROUP)
        entries |= dict.fromkeys(groups - surnames - given - offices, FOLK)
        entries |= dict.fromkeys(((groups | never | plain.roles(words.code)) & surnames) - given, PEOPLE)
        entries |= dict.fromkeys(plain.roles(words.code) - surnames - given, PARTY)
        for group, kind in ((words.blocks, BLOCK), (words.companies + ROMAN, COMPANY), (words.titles, TITLE),
                            (words.brands + MASKS, COMMON), (plain.CITIES[words.code].split(), TOWN), (words.parties, PARTY), (words.intros, INTRO)):
            entries |= dict.fromkeys((w for w in group if len(w) > 1), kind)
        return entries

    def add(self, g, drawn):
        by_letter = defaultdict(set)
        for glyph, letter in self.fold.items():
            if letter:
                by_letter[letter].add(f"{glyph}.raw")
        raw = {f"{x}.raw" for x in self.letters}
        raw_upper = {f"{x}.raw" for x in self.upper}

        # Word markers and ends.
        g.single({x: f"{x}.raw" for x in self.letters})
        capital = g.multiple({x: ["w.new", x] for x in raw_upper}, run=False)
        lower = g.multiple({x: [LOWER, x] for x in raw - raw_upper}, run=False)
        g.chain([([raw], [raw], [], []), ([], [raw_upper], [], [(0, capital)]), ([], [raw], [], [(0, lower)])])
        close = g.multiple({x: [x, "end"] for x in raw}, run=False)
        g.chain([([], [raw], [raw], []), ([], [raw], [], [(0, close)])])

        def turn(old, new):
            return g.single({old: new}, run=False)

        # "Hradec Králové": towns whose words are also surnames.
        town = turn("w.new", TOWN)
        g.chain([([], [{"w.new"}], [*(by_letter[c] for c in one), {"end"}, {"space", "uni00A0", "hyphen"}, {"w.new"},
                                    *(by_letter[c] for c in two), {"end"}], [(0, turn("w.new", BLOCK))])
                 for one, two in (p.split() for p in self.phrases)])
        g.chain([([{BLOCK}, *(by_letter[c] for c in one), {"end"}, {"space", "uni00A0", "hyphen"}], [{"w.new"}],
                  [*(by_letter[c] for c in two), {"end"}], [(0, town)])
                 for one, two in (p.split() for p in self.phrases)])
        # Dictionary: first letter, second letter, then the whole word.
        firsts = sorted({p[0] for p in self.leads})
        g.chain([([], [{"w.new"}], [raw, {"end"}], [(0, turn("w.new", INITIAL))])]
                + [([], [{"w.new"}], [by_letter[c]], [(0, turn("w.new", f"lead.{c}"))]) for c in firsts])
        g.chain([([], [{f"lead.{p[0]}"}], [by_letter[p[0]], by_letter[p[1]]], [(0, turn(f"lead.{p[0]}", f"lead.{p}"))])
                 for p in self.leads])
        code = {c: i + 1 for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}
        classes = {x: code[c] for c, glyphs in by_letter.items() for x in glyphs} | {"end": 27}
        classes |= {x: 28 for x in raw if x not in classes}
        groups = defaultdict(list)
        for kind in CLASSES:
            to = None
            for word in sorted(w for w, k in self.entries.items() if k == kind):
                to = g.single({f"lead.{p}": kind for p in self.leads}, run=False) if to is None else to
                groups[f"lead.{word[:2]}"].append(([*(code[c] for c in word), 27], to))
        g.words(groups, classes)
        g.single({x: UNKNOWN for x in [*self.lead_glyphs, "w.new"]})
        rules = []
        for words, kind in (
                (self.language.titles, TITLE), (self.language.blocks, BLOCK), (self.language.companies, COMPANY),
                (sorted({*self.language.parties, *plain.roles(self.language.code)}), PARTY), (self.language.born, BORN_WORD), (self.language.intros, INTRO)):
            for word in words:
                rules.append(([], [{LOWER}], [*(by_letter[c] for c in word), {"end"}], [(0, turn(LOWER, kind))]))
        gap = {" ": [{"space", "uni00A0"}], ".": [{"period"}]}

        def spell(text):
            """Letters with the marks around each word: "z. s" is z, end, period, space, marker, s."""
            out, inside = [], False
            for c in text + ".":
                if c in gap:
                    out += [{"end"}] * inside + gap[c]
                else:
                    out += ([{LOWER}] if not inside and out else []) + [by_letter[c]]
                inside = c not in gap
            return out

        for word in self.language.legal:
            rules.insert(0, ([], [{LOWER}], spell(word), [(0, turn(LOWER, LEGAL))]))
        for one, two in (p.split() for p in self.language.firm_names):  # "Obchodné meno: Slovenský podnik"
            rules.insert(0, ([*(by_letter[c] for c in one), {"end"}, {"space", "uni00A0"}], [{LOWER}], [*(by_letter[c] for c in two), {"end"}], [(0, turn(LOWER, COMPANY))]))
        for word in ("v. r", "v.r"):  # "in his own hand": the words before it are a signature
            rules.insert(0, ([], [{LOWER}], spell(word), [(0, turn(LOWER, SIGNED))]))
        # An accent decides: "nám" is no square unless a period follows, Czech "že" is not the preposition "ze".
        rules.insert(0, ([], [{LOWER}], [{"n.raw"}, {"aacute.raw"}, {"m.raw"}, {"end"}, {"space", "uni00A0"}], []))
        rules.insert(0, ([], [{LOWER}], [{"zcaron.raw"}, {"e.raw"}, {"end"}], []))
        g.chain(rules)
        female = turn("end", "end.female")
        g.chain([([raw, *(by_letter[c] for c in e)], [{"end"}], [], [(0, female)]) for e in self.language.female])
        g.chain([([], [{UNKNOWN}], [{"end.female"}], [(0, turn(UNKNOWN, FEMALE))])], flag=IGNORE_LIGATURES)
        g.single({"end.female": "end"})

        if self.mode != "probe":
            self.house_numbers(g)
            self.people_with_numbers(g, by_letter, classes, code)
            # "Pán Slovák" is a surname, "obvinený Slovák" is not.
            mister = g.single({PEOPLE: GROUP}, run=False)
            g.chain([([{TITLE}, *(by_letter[c] for c in "pan" + e), {"end"}, {"space", "uni00A0"}], [{PEOPLE}], [], [(0, mister)])
                     for e in ("", "a", "i", "u", "e", "ovi", "om", "em", "ou")])
            conjunction = g.single({LOWER: "w.and"}, run=False)
            g.chain([([], [{LOWER}], [*(by_letter[c] for c in word), {"end"}], [(0, conjunction)]) for word in ("a", "i", "aj", "nebo", "alebo", "ani")])
            self.decide(g)
            g.single({"w.and": LOWER, **{f"{d}.house": d for d in DIGIT_NAMES}})
        if self.mode != "rules":
            learned.tokens(g, self, drawn, raw, raw_upper, by_letter)
            if self.mode == "probe":
                return
            learned.score(g, self.model, FOUND)
            learned.clean(g, self.model)

        # "J. Novák", "J.Novák", "J. K. Novák": the initials belong to the name.
        for _ in range(2):  # but "LL.M. Peter" is a degree
            g.chain([([set(CLASSES) - {INITIAL, TITLE, FOUND}, {"period"}], [{INITIAL}], [{"period"}], [])] + [([], [{INITIAL}], [*b, {FOUND}], [(0, turn(INITIAL, FOUND))]) for b in ([{"period"}, {"space", "uni00A0"}], [{"period"}])], flag=IGNORE_LIGATURES)
        g.chain([([{FOUND}, {"space", "uni00A0"}], [{INITIAL}], [{"period"}, *b, {INITIAL}], []) for b in ([], [{"space", "uni00A0"}])]  # "Múzeu J. P. Getty"
                + [([{FOUND}, {"space", "uni00A0"}], [{INITIAL}], [{"period"}], [(0, turn(INITIAL, FOUND))])], flag=IGNORE_LIGATURES)  # "Peter N."
        # Spread the decision over the letters and the space between two names.
        base = {f"{x}.raw": f"{x}.nm" for x in self.letters}
        paint = g.single(base, run=False)
        painted = {f"{x}.nm" for x in self.letters}
        g.chain([([{FOUND} | painted], [raw], [], [(0, paint)])])
        joint = {x: f"{x}.nm" for x in ("space", "uni00A0", "hyphen")}
        g.chain([([painted, {"end"}], [set(joint)], [{FOUND}], [(0, g.single(joint, run=False))])])
        dot = g.single({x: f"{x}.nm" for x in ("space", "uni00A0", "period")}, run=False)
        g.chain([([{FOUND}, painted, {"end"}], [{"period"}, *b], [{FOUND}], [(i, dot) for i in range(1 + len(b))])
                 for b in ([{"space", "uni00A0"}], [])])
        self.places.add(g, self, drawn, raw, by_letter)
        g.multiple({x: [] for x in ["end", *CLASSES]})
        g.single({f"{x}.raw": x for x in self.letters})

    def house_numbers(self, g):
        """Tag the first digit of a short number that is not part of a date, a price or a count."""
        digits, space = set(DIGIT_NAMES), {"space", "uni00A0"}
        by_letter = defaultdict(set)
        for glyph, letter in self.fold.items():
            if letter:
                by_letter[letter].add(f"{glyph}.raw")
        count = g.single({LOWER: "w.count"}, run=False)
        g.chain([([digits, space], [{LOWER}], [*(by_letter[c] for c in word), {"end"}], [(0, count)])
                 for word in self.language.counted])
        house = g.single({d: f"{d}.house" for d in digits}, run=False)
        house_digits, raw = [f"{d}.house" for d in DIGIT_NAMES], {f"{x}.raw" for x in self.letters}
        rules = [([digits], [digits], [], []), ([], [digits] * 5, [], [])]
        for n in (4, 3, 2, 1):
            rules.append(([], [digits] * n, [{"period"}, digits], []))
            rules.append(([], [digits] * n, [{"period"}, space, digits], []))
            # "3. mája", or the next person in a list: "2. Zuzana Malá"
            rules.append(([], [digits] * n, [{"period"}, space, {LOWER, TITLE, GIVEN, GIVEN2, BOTH, BOTH2}], []))
            rules.append(([], [digits] * n, [space, {"w.count"}], []))  # "24 rokov"
            rules.append(([], [digits] * n, [{"comma"}, digits, digits, digits], [(0, house)]))  # "Hlavná 7,040 01 Košice"
            rules.append(([], [digits] * n, [{"comma"}, digits], []))  # "45,20"
            rules.append(([], [digits] * n, [], [(0, house)]))
        g.chain(rules)
        g.single({"w.count": LOWER})
        # "Hlavní 3 důvody", "Krátka 5 dňová dovolenka": an ordinary word, a number and the thing that is counted.
        more = g.single({LOWER: "w.count"}, run=False)
        g.chain([([digits | set(house_digits), space], [{LOWER}], [*(by_letter[c] for c in word)], []) for word in self.language.after_house]
                + [([digits | set(house_digits), space], [{LOWER}], [raw] * 4, [(0, more)])])
        kinds = {OFFICE, COMMON, TOWN, PEOPLE, FOLK, GROUP, SURNAME2, NEVER}
        plain_digit = g.single({f"{d}.house": d for d in digits}, run=False)
        g.chain([([kinds, space], [set(house_digits)], [*[digits] * n, space, {"w.count"}], [(0, plain_digit)]) for n in range(4)], flag=IGNORE_LIGATURES)
        g.single({"w.count": LOWER})

    def people_with_numbers(self, g, by_letter, classes, code):
        """"Peter Horváth 24" is a person, "Petra Bezruča 24" a street, whose name stands in the genitive.

        So a first name in the nominative, or a woman's surname in it, makes the number no house number.
        """
        space, given, first = {"space", "uni00A0"}, set(NOMINATIVE), set(NOMINATIVE.values())
        name = given | {SURNAME, SURNAME2, FEMALE, UNKNOWN, GROUP, PEOPLE, FOLK}
        groups = defaultdict(list)
        turn = g.single(NOMINATIVE, run=False)
        for word in self.nominative:
            groups[self.entries[word]].append(([*(code[c] for c in word), 27], turn))
        g.words(groups, classes)
        ending = g.single({"end": "end.a"}, run=False)
        g.chain([([self.accented], [{"end"}], [], [(0, ending)]), ([*(by_letter[c] for c in "ova")], [{"end"}], [], [(0, ending)])])
        plain_digit = g.single({f"{d}.house": d for d in DIGIT_NAMES}, run=False)
        house = {f"{d}.house" for d in DIGIT_NAMES}
        shown = [({"end.a"},), ()]
        # "Starosta obce Ján Novák" is a person, "škola Jána Kollára" is not.
        g.chain([([], [{BLOCK}], [space, first, space, name], [(0, g.single({BLOCK: LOWER}, run=False))])], flag=IGNORE_LIGATURES)
        g.chain([([one, *a, space, two, *b, space], [house], [], [(0, plain_digit)])
                 for one, two in ((first, name | first), (name, first)) for a in shown for b in shown]
                + [([given, *a, space, name, {"end.a"}, space], [house], [], [(0, plain_digit)]) for a in shown], flag=IGNORE_LIGATURES)
        g.single({"end.a": "end", **{v: k for k, v in NOMINATIVE.items()}})

    def decide(self, g):
        space = {"space", "uni00A0"}
        given = {GIVEN, GIVEN2, BOTH, BOTH2}
        unknown = {UNKNOWN}
        surname = {SURNAME, SURNAME2, BOTH, BOTH2, FEMALE, GROUP, PEOPLE, FOLK, OFFICE}
        clean = {GIVEN, SURNAME, BOTH}
        everyday = {GIVEN2, SURNAME2, BOTH2}
        listed = {f"{c}.yes" for c in CLASSES} if self.model else {FOUND}
        name = given | surname | unknown
        # The trees still need the class of a word the rules found.
        found = g.single({c: f"{c}.yes" if self.model else FOUND for c in CLASSES}, run=False)

        def rule(match, before=(), after=()):
            hits = [i for i, s in enumerate(match) if s not in (space, {"hyphen"}, {"period"})]
            return ([*before], match, [*after], [(i, found) for i in hits])

        closed = g.single({c: NEVER for c in name if c != NEVER}, run=False)
        double = [{"hyphen"}, surname | unknown]
        number = [space, {f"{d}.house" for d in DIGIT_NAMES}]
        digits = set(DIGIT_NAMES) | {f"{d}.house" for d in DIGIT_NAMES}
        capital = name | {COMMON, TOWN}
        # "Peter Dravník, s.r.o.", "Müller & Dikoš", and streets or publishers: "M. R. Štefánika", "C. H. Beck".
        firm = [(before, match, after, []) for match in ([name, space, name], [name]) for before, after in (
            ([], [{"comma"}, space, {LEGAL}]), ([], [space, {LEGAL}]), ([], [space, {"ampersand"}]),
            ([{"ampersand"}, space], []),
            ([{INITIAL}, {"period"}, space, {INITIAL}, {"period"}, space], []),
            ([{INITIAL}, {"period"}, {INITIAL}, {"period"}], []),
        )]
        rules = [
            *(([{INITIAL, TITLE}, *gap], [{OFFICE}], [space, {LOWER, TITLE, PARTY, COMPANY, BLOCK}], []) for gap in ([space], [{"period"}, space], [{"colon"}, space])),
            ([{TITLE}, space], [{PEOPLE, FOLK}], [], []),  # "obvinený Cigán"
            # "Námestie Andreja Hlinku": final, the trees have no say.
            ([{BLOCK}, space], [given, space, name], [], [(0, closed), (2, closed)]),
            ([{BLOCK}, space], [name], [], []),
            ([{BLOCK}, {"period"}, space], [given, space, name], [], [(0, closed), (2, closed)]),
            ([{BLOCK}, {"period"}, space], [name], [], []),
            ([{BLOCK}, space, {INITIAL}, {"period"}, space], [name], [], []),  # "Námestie A. Hlinku"
            ([{BLOCK}, {"period"}, space, {INITIAL}, {"period"}, space], [name], [], []),
            # "JUDr. Andrea Lipnická, s.r.o." is a person with a practice.
            *(rule([name, space, surname | unknown], before=[{TITLE}, {"period"}, space], after=after)
              for after in ([{"comma"}, space, {LEGAL}], [space, {LEGAL}])),
            # Streets: "Jána Švermu 560/127", "Kukučínova 24".
            ([], [name, space, name], number, []),
            ([], [name], number, []),
            ([], [name], [space, {BLOCK}], []),
            *firm,
            # given given surname, given surname-surname, given surname
            rule([given, space, given, space, surname, *double]),
            rule([given, space, given, space, surname | unknown]),
            rule([{GIVEN, BOTH}, space, surname | unknown, space, {SURNAME, SURNAME2, BOTH, BOTH2, FEMALE}]),
            rule([given, space, surname, *double]),
            rule([given, space, surname]),
            rule([{GIVEN, BOTH}, space, unknown, *double]),
            rule([{GIVEN, BOTH}, space, unknown | {TOWN}]),
            # surname given, as in lists and signatures
            rule([{SURNAME, BOTH, FEMALE}, space, given]),
            # ... but in "MHA Zuzana Brezinová" the first word is no surname
            ([], [unknown | {SURNAME2, GROUP}], [space, {GIVEN, BOTH}, space, surname | unknown], []),
            rule([unknown | {SURNAME2, GROUP}, space, {GIVEN}]),
            rule([name, space, name | {COMMON, TOWN}], after=[{"comma"}, space, {BORN_WORD}]),
            rule([{COMMON}, space, name], after=[{"comma"}, space, {BORN_WORD}]),
            *(rule([name, space, name | {COMMON, TOWN}], after=after)
              for after in ([space, {SIGNED}], [{"comma"}, space, {SIGNED}])),
            *(rule(match, before=before) for match in ([name, space, name], [name])
              for before in ([{INTRO}, space], [{INTRO}, {"comma"}, space], [{INTRO}, space, {LOWER}, space])),
            rule([{GIVEN, BOTH}, space, {COMMON}], before=[{PARTY}, space]),
            rule([{SURNAME2, BOTH2, GROUP}], before=[{PARTY}, space]),  # "kolega Hruška"
            rule([{GIVEN, BOTH}, space, {COMMON}], before=[{PARTY}, {"colon"}, space]),
            rule([{GIVEN, BOTH}, space, {COMMON, NEVER}], before=[{TITLE}, {"period"}, space]),  # "JUDr. Peter Nízky"
            rule([{GIVEN, BOTH}, space, {COMMON, NEVER}], before=[{TITLE}, {"colon"}, space]),  # "Jméno: Jindřich Škoda"
            rule([unknown], after=[{"comma"}, space, {GIVEN}, {"comma"}]),
            # legal citations: "Horváth, M., Nováková, S."
            rule([surname | unknown], after=[{"comma"}, space, {INITIAL}, {"period", "comma"}]),
            rule([surname | unknown], after=[space, {INITIAL}, {"period", "comma"}]),
            # a first name the register does not know
            rule([unknown, space, {SURNAME, BOTH, FEMALE}, *double]),
            rule([unknown, space, {SURNAME, BOTH, FEMALE}]),
        ]
        rules.append(([{COMPANY}, space], [name], [], []))
        star = {"asterisk"}
        for gap in ([space], [{"period"}, space], [{"period"}], [{"colon"}, space], [{"colon"}, star, star, space]):
            whole = [name, space, surname | unknown | {TOWN}]
            rules.append(rule([name, *double, space, surname | unknown], before=[{TITLE}, *gap]))
            rules.append(rule([*whole, space, surname | unknown], before=[{TITLE}, *gap]))
            rules.append(rule([*whole, *double], before=[{TITLE}, *gap]))
            rules.append(rule(whole, before=[{TITLE}, *gap]))
            rules.append(rule([name], before=[{TITLE}, *gap]))
        rules += [
            rule([surname], before=[{INITIAL}, {"period"}, space]),
            rule([clean | {FEMALE}, *double]),
            # One word on its own: not a town after a postcode, nor half of a longer title.
            ([digits, space], [clean], [], []),
            ([digits], [clean], [], []),
            ([digits, {"comma"}, space], [{GIVEN}], [], []),  # "Kukučínova 24, Martin"
            ([], [clean], [{"comma"}, space, digits, digits, digits, space, digits, digits], []),  # postcode
            ([{TOWN}, space], [clean], [], []),
            ([{TOWN}, space, {"hyphen"}, space], [clean], [], []),
            ([{TOWN}, {"hyphen"}], [clean], [], []),  # "Ostrava-Poruba"
            ([], [{SURNAME, BOTH}], [space, capital], []),
            rule([clean]),
            # "Baran" at the start of a sentence may be a ram; after a lower-case word it is somebody.
            ([], [everyday], [space, capital | digits], []),
            ([], [everyday], [{"hyphen"}, digits], []),
            # "Prítomní: Novák, Kováč, Baran": a list that has begun with a certain name.
            rule([everyday], before=[listed, {"comma"}, space]),
            rule([everyday], before=[listed, space, {"w.and"}, space]),
            rule([everyday], after=[{"comma"}, space, {SURNAME, FEMALE}]),
        ]
        g.chain(rules, flag=IGNORE_LIGATURES)
