"""Identifiers: e-mail, IBAN, phone, IČO, DIČ, IČ DPH, birth number, plate, ECLI.

Working glyphs are named `<glyph>.<state>`; a character that belongs to a match ends as
`<glyph>.id`.
"""

from itertools import product

from .text import fold

DIGIT_NAMES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
NAME = dict(zip("0123456789", DIGIT_NAMES)) | {
    " ": "space", "\u00a0": "uni00A0", ".": "period", ":": "colon", "-": "hyphen", "/": "slash",
    "+": "plus", "*": "asterisk", "@": "at", "(": "parenleft", ")": "parenright", "_": "underscore", "%": "percent",
}
UPPER = [chr(c) for c in range(65, 91)]
LETTERS = UPPER + [chr(c) for c in range(97, 123)]
ALL = range(10)
# Where a digit stands in its run: start, middle, end, alone; or a start that a
# keyword (birth number, IČO, phone) comes before; or a known bank code.
STARTS = ("s", "kr", "ki", "kp", "kd", "ka", "ko")
POSITIONS = ["m", "e", "x", *STARTS, "bk"]
SK_BANKS = """0200 0720 0900 1100 1111 3000 3100 5200 5600 5900 6500 7300 7500 7930 8020 8050 8100 8120 8130 8160
8170 8180 8320 8330 8360 8370 8410 8420 8430 8450""".split()
CZ_BANKS = """0100 0300 0600 0710 0800 2010 2060 2070 2100 2200 2220 2250 2260 2275 2600 2700 3030 3050 3060 3500
4000 4300 5500 5800 6000 6200 6210 6300 6700 6800 7910 7950 7960 7970 7990 8030 8040 8060 8090 8150 8190 8198
8200 8215 8220 8230 8240 8250 8255 8265 8270 8280 8293 8299 8500""".split()
LOCAL = LETTERS + DIGIT_NAMES + ["period", "underscore", "percent", "plus", "hyphen"]
DOMAIN = LETTERS + DIGIT_NAMES + ["period", "hyphen"]
# The first three digits of Czech phone numbers.
CZ_AREAS = [((2,), range(1, 10), ALL), ((3,), (1, 2, 5, 7, 8, 9), ALL), ((4,), (1, 6, 7, 8, 9), ALL),
            ((5,), (1, 3, 4, 5, 6, 7, 8, 9), ALL), ((6,), (0,), range(1, 9)), ((6,), (1,), range(5)),
            ((7,), (0,), (0, *range(2, 10))), ((7,), (1, 2, 3, 7, 9), ALL), ((8,), (0,), (0,)),
            ((8,), (1, 2, 3, 4), ALL)]
CHECK = [f"{p}{s}" for p in "ab" for s in range(11)]
# Length of an IBAN written in digits only, by country.
IBANS = {"SK": 24, "CZ": 24, "AT": 20, "DE": 22, "HU": 28, "PL": 28}
# "128 GB" and "100 KW" end like a Slovak plate.
UNITS = "GB MB TB KB CM MM KM KG KW".split()
GAPS = ["space", "uni00A0", "period", "colon"]
TAGS = [*STARTS[1:], "kb"]  # which keyword a gap comes after
COUNT = [f"n{s}" for s in range(1, 15)]  # digits seen after a plus sign


def working_glyphs(letters):
    out = [f"{d}.{p}" for d in DIGIT_NAMES for p in POSITIONS + ["f", "c", "end"] + CHECK + COUNT]
    out += [f"{g}.dm" for g in DOMAIN] + [f"{g}.ok" for g in DOMAIN] + [f"{g}.lc" for g in sorted({*letters, *LOCAL})]
    out += [f"{d}.bd" for d in DIGIT_NAMES]
    out += [f"{g}.ec" for g in UPPER + DIGIT_NAMES + ["colon", "period"]]
    out += [f"{g}.end" for g in ("space", "uni00A0", "hyphen", "period", "slash", "parenleft", "parenright", "plus")]
    out += [f"{x}.{tag}" for x in GAPS for tag in TAGS]
    return out + ["at.c", "at.ok", "period.tld"]


def digit(values, states):
    return {f"{DIGIT_NAMES[v]}.{s}" for v in values for s in states}


def layout(groups, first=("s",)):
    """Digit-position sets for groups of digit-value sets, e.g. 3 + 3 digits."""
    out = []
    for n, group in enumerate(groups):
        size = len(group)
        for i, values in enumerate(group):
            if size == 1:
                states = ("x",)
            elif i == 0:
                states = first if n == 0 else ("s",)
            else:
                states = ("e",) if i == size - 1 else ("m",)
            out.append(digit(values, states))
        out.append(None)
    return out[:-1]


def with_separators(slots, separators):
    """Fill the None slots of a layout with separator glyph sets."""
    it = iter(separators)
    return [next(it) if s is None else s for s in slots]


def compositions(total, minimum=2, first=None):
    """Ways to split `total` digits into groups of at least `minimum`."""
    if total == 0:
        yield ()
    for size in range(first or minimum, total + 1):
        if total - size == 0 or total - size >= minimum:
            for rest in compositions(total - size, minimum):
                yield (size, *rest)


class Ids:
    def __init__(self, gsub, letters, language):
        self.g, self.language = gsub, language
        self.letters, self.alnum = letters, set(letters)
        self.by_letter = {}
        for glyph, char in letters.items():
            self.by_letter.setdefault(fold(char), set()).add(glyph)
        for d in DIGIT_NAMES:
            self.alnum |= {d, f"{d}.id"} | {f"{d}.{p}" for p in POSITIONS}
        self.space = {"space", "uni00A0"}
        base = [*letters, *NAME.values()]
        to_id = {g: f"{g}.id" for g in base}
        for d in DIGIT_NAMES:
            for state in POSITIONS + CHECK + COUNT:
                to_id[f"{d}.{state}"] = f"{d}.id"
        self.mark = gsub.single(to_id, run=False)

    def text(self, s):
        """Any-case, any-accent glyph sets for a keyword."""
        gaps = {" ": self.space, ".": {"period"}}
        return [gaps[c] | {f"{x}.{t}" for x in gaps[c] for t in TAGS} if c in gaps else self.by_letter[c] for c in s]

    def found(self, length):
        return [(i, self.mark) for i in range(length)]

    def add(self):
        self.emails()
        self.ecli()
        self.digit_positions()
        self.iban()
        self.restore()
        self.digit_positions()
        self.keywords()
        self.mod11()  # before phones, which could join the halves of two birth numbers
        self.restore()
        self.phones()
        self.restore()
        self.digit_positions()
        self.keywords()
        self.accounts()
        self.restore()
        self.digit_positions()
        self.keywords()
        self.ico()
        self.restore()
        self.digit_positions()
        self.plates()
        self.restore()
        self.digit_positions()
        self.keywords(keep=True)
        self.labelled()
        self.restore()
        self.births()
        self.g.single({f"{x}.{tag}": x for x in GAPS for tag in TAGS})

    # -- e-mail -----------------------------------------------------------------
    def emails(self):
        g, local = self.g, sorted({*self.letters, *LOCAL})  # people type "ján.novák@..." too
        candidate = g.single({"at": "at.c"} | {x: f"{x}.dm" for x in DOMAIN}, run=False)
        g.chain([([set(local)], [{"at"}], [set(LETTERS + DIGIT_NAMES)], [(0, candidate)])])
        after_at = {"at.c"} | {f"{x}.dm" for x in DOMAIN}
        g.chain([([after_at], [set(DOMAIN)], [], [(0, candidate)])])
        letter = {f"{x}.dm" for x in LETTERS}
        tld = g.single({"period.dm": "period.tld"} | {f"{x}.dm": f"{x}.ok" for x in LETTERS}, run=False)
        g.chain([([], [{"period.dm"}], [letter, letter], [(0, tld)])])
        good = {"period.tld"} | {f"{x}.ok" for x in DOMAIN}
        g.reverse({"at.c": "at.ok"} | {f"{x}.dm": f"{x}.ok" for x in DOMAIN}, after=[good])
        g.chain([([{"period.tld"} | {f"{x}.ok" for x in LETTERS}], [letter], [], [(0, tld)])])
        # Undo failed domains first: in "a@b@c.sk" the b is a local part.
        g.single({"at.c": "at"} | {f"{x}.dm": x for x in DOMAIN})
        g.reverse({x: f"{x}.lc" for x in local}, after=[{"at.ok"} | {f"{x}.lc" for x in local}])
        done = {"at.ok": "at.id", "period.tld": "period.id"} | {f"{x}.ok": f"{x}.id" for x in DOMAIN}
        g.single(done | {f"{x}.lc": f"{x}.id" for x in local})

    # -- digits -----------------------------------------------------------------
    def digit_positions(self):
        g, plain = self.g, set(DIGIT_NAMES)
        start = g.single({d: f"{d}.s" for d in plain}, run=False)
        middle = g.single({d: f"{d}.m" for d in plain}, run=False)
        g.chain([([self.alnum], [plain], [], [(0, middle)]), ([], [plain], [], [(0, start)])])
        last = g.single(
            {f"{d}.m": f"{d}.e" for d in plain} | {f"{d}.s": f"{d}.x" for d in plain}, run=False
        )
        both = digit(ALL, ("s", "m"))
        g.chain([([], [both], [self.alnum], []), ([], [both], [], [(0, last)])])

    def restore(self):
        states = CHECK + COUNT + ["f", "c", "end"] + POSITIONS
        self.g.single({f"{d}.{s}": d for d in DIGIT_NAMES for s in states})

    def start_check(self, rules):
        """Turn the digits of a shape match into checksum candidates."""
        g = self.g
        first, rest = {}, {}
        for d in DIGIT_NAMES:
            for p in POSITIONS:
                first[f"{d}.{p}"], rest[f"{d}.{p}"] = f"{d}.f", f"{d}.c"
        first, rest = g.single(first, run=False), g.single(rest, run=False)
        out = []
        for before, match, after, wanted in rules:
            actions = []
            if wanted:
                where = [i for i, s in enumerate(match) if any(x.split(".")[0] in DIGIT_NAMES for x in s)]
                actions = [(i, first if i == where[0] else rest) for i in where]
            out.append((before, match, after, actions))
        g.chain(out)

    # -- IBAN ------------------------------------------------------------------------
    def iban(self):
        """The shape is enough: nothing else looks like it, and a typo is still personal.

        Up to build 4 each digit carried the remainder mod 97 here. That works, but costs 970 glyphs."""
        rules = []
        for country, length in IBANS.items():
            head = [{c, c.lower()} for c in country]
            numbers = length - 2
            attached = [digit(ALL, ("m",))] * (numbers - 1) + [digit(ALL, ("e",))]
            groups = [4] * ((numbers - 2) // 4) + [(numbers - 2) % 4] * bool((numbers - 2) % 4)
            grouped = [digit(ALL, ("m",)), digit(ALL, ("e",))]
            for size in groups:
                grouped += [self.space | {"hyphen"}, *layout([[set(ALL)] * size])]
            for body in (attached, grouped):
                rules.append(([self.alnum], head + body, [], []))
                rules.append(([], head + body, [], self.found(2 + len(body))))
        # Payment cards: 4 x 4 digits, or 16 together after the word.
        body = with_separators(layout([[digit_ for digit_ in ({2, 3, 4, 5, 6}, set(ALL), set(ALL), set(ALL))], *[[set(ALL)] * 4] * 3]), [self.space | {"hyphen"}] * 3)
        rules += [([digit(ALL, ("e", "x")), self.space], body, [], []), ([self.alnum], body, [], []), ([], body, [self.space, digit(ALL, ("s", "x"))], []),
                  ([], body, [], self.found(19))]
        for word in ("karta", "karty", "kartu", "karte", "kartou"):
            for gap in ([self.space], [{"colon"}, self.space], [self.space, *self.text("c"), {"period"}, self.space]):
                rules.append(([*self.text(word), *gap], layout([[set(ALL)] * 16]), [], self.found(16)))
        self.g.chain(rules)

    # -- date of birth ----------------------------------------------------------------
    def births(self):
        """A date after "nar.", "narodená" or "dátum narodenia"."""
        g, any_digit = self.g, set(DIGIT_NAMES)
        first = g.single({d: f"{d}.bd" for d in DIGIT_NAMES}, run=False)
        rules, tags = self.tag_gaps([(self.language.born_date, "kb")])
        tagged = {f"{x}.kb" for x in GAPS}
        rules.append(([tagged, *self.text(self.language.born_gap)], [set(GAPS)], [], [(0, tags["kb"])]))  # "narodená dňa"
        g.chain(rules)
        g.chain([([tagged], [any_digit], [], [(0, first)]), ([{"asterisk"}], [any_digit], [], [(0, first)]),
                 ([{"asterisk"}, self.space], [any_digit], [], [(0, first)])])  # "(* 15. 2. 1941)"
        months = [[{"zero"}, any_digit], [{"one"}, {"zero", "one", "two"}], [any_digit]]
        year = [{"one", "two"}, any_digit, any_digit, any_digit]
        started = {f"{d}.bd" for d in DIGIT_NAMES}
        done = g.single({f"{d}.bd": f"{d}.id" for d in DIGIT_NAMES}, run=False)
        rules = []
        for day in ([started, any_digit], [started]):
            dates = [day + dot + month + dot + year for month in months
                     for dot in ([{"period"}, self.space], [{"period"}])]
            if len(day) == 2:  # 1985-03-12
                for month in months[:2]:
                    dates.append([started, *year[1:], {"hyphen"}, *month, {"hyphen"}, any_digit, any_digit])
            dates += [day + sep + month + sep + year for month in months for sep in ([{"slash"}], [{"hyphen"}])]
            dates += [day + [{"period"}, self.space] + self.text(word) + [self.space] + year for word in self.language.months]
            for match in dates:
                marks = [(i, done) for i, s in enumerate(match) if s == started]
                marks += [(i, self.mark) for i, s in enumerate(match) if s != started]
                rules.append(([], match, [any_digit], []))
                rules.append(([], match, [], sorted(marks)))
        for day in ([started, any_digit], [started]):  # 12.3.85
            for month in months:
                for dot in ([{"period"}, self.space], [{"period"}]):
                    match = day + dot + month + dot + [any_digit, any_digit]
                    rules.append(([], match, [any_digit], []))
                    rules.append(([], match, [], [(i, done if s == started else self.mark) for i, s in enumerate(match)]))
        g.chain(rules)
        g.single({f"{d}.bd": d for d in DIGIT_NAMES})

    # -- keywords --------------------------------------------------------------------
    def tag_gaps(self, kinds):
        """Mark the spaces, dots and colons after a keyword with the keyword's kind."""
        gap, rules = set(GAPS), []
        tags = {tag: self.g.single({x: f"{x}.{tag}" for x in GAPS}, run=False) for _, tag in kinds}
        for word, tag in sorted(((w, tag) for words, tag in kinds for w in words), key=lambda x: -len(x[0])):
            before = self.text(word)
            rules.append(([self.alnum, *before], [gap], [], []))
            rules.append((before, [gap], [], [(0, tags[tag])]))
        for _, tag in kinds:
            tagged = {f"{x}.{tag}" for x in GAPS}
            for between in ([], [{"hyphen"}], *(self.text(w) for w in ("je", "c", "cislo"))):  # "OP č. ", "IČO - "
                rules.append(([tagged, *between], [gap], [], [(0, tags[tag])]))
        return rules, tags

    def keywords(self, keep=False):
        """Tag a number's first digit when "RČ", "IČO" or "tel." stands before it."""
        g, words = self.g, self.language
        kinds = [(words.birth_number, "kr"), (words.dic, "kd"), (words.ico, "ki"), (words.phone, "kp"),
                 (words.account, "ka"), (words.document, "ko")]
        g.chain(self.tag_gaps(kinds)[0])
        g.chain([([{f"{x}.{tag}" for x in GAPS}], [digit(ALL, ("s",))], [],
                  [(0, g.single({f"{d}.s": f"{d}.{tag}" for d in DIGIT_NAMES}, run=False))]) for _, tag in kinds])
        if not keep:
            g.single({f"{x}.{tag}": x for x in GAPS for tag in TAGS})

    # -- phone -------------------------------------------------------------------------
    def phones(self):
        """Count digits from a phone's first one, over single separators, and mark them when the count is right."""
        zero, plus, anything = {"zero"}, {"plus"}, set(DIGIT_NAMES)
        some = lambda *values: {DIGIT_NAMES[v] for v in values}
        here = [some(4), some(2), some(0, 1)]
        self.counted([([plus], here), ([plus, self.space], here)], (12, 12))
        self.counted([([], [zero, zero, *here])], (14, 14))
        self.counted([([], [some(4), some(2), some(1), some(9)]), ([], [some(4), some(2), some(0), some(6, 7)])], (12, 12))  # 421905123456
        self.counted([([plus], [some(4), some(8)])], (11, 11))  # Poland; what follows is not the phone's
        self.counted([([plus], [some(4), some(4)])], (12, 12))
        self.counted([([plus], [some(*range(1, 10))])], (9, 14), single=(2, 3, 5))  # +43 1 234 56 78
        if self.language.code == "sk":
            self.counted([([], [zero, *area]) for area in (
                [some(2)], [some(3, 4, 5), some(*range(1, 10))], [some(9), anything], [some(8), zero, zero],
                [some(8), some(5)])], (10, 10), slash=(2, 3, 4))
        else:
            self.czech_mobiles()

    def documents(self):
        """What stands before the number of an invoice, not of a person or a phone: "faktúra č. ", "VS: "."""
        gap, out = self.space, []
        for word in ("c.", "symbol", "symbol:", "vs", "vs:", "faktura", "faktury", "objednavka", "objednavky"):
            spelled = [{"colon"} if c == ":" else self.text(c)[0] for c in word]
            out += [([self.alnum, *spelled, gap], False), ([*spelled, gap], True)]
        return out  # (what stands before, is it a document)

    def counted(self, starts, wanted, slash=(), labelled=False, single=(3, 5)):
        g, plain = self.g, set(DIGIT_NAMES)
        low, high = wanted
        glue = self.space | {"hyphen", "period", "parenleft", "parenright"}
        step = [g.single({d: f"{d}.n{n}" for d in DIGIT_NAMES}, run=False) for n in range(1, high + 1)]
        rules = []
        links = {n: [[glue | ({"slash"} if n in slash or not slash else set())],
                     [{"space", "parenright"}, {"space", "parenleft"}],
                     *([[self.space, {"slash"}, self.space]] if n in slash or not slash else [])] for n in range(1, high)}  # "0917 / 333 222"
        for n in range(1, high):
            seen = {f"{d}.n{n}" for d in DIGIT_NAMES}
            rules.append(([seen], [plain], [], [(0, step[n])]))
            for link in links[n]:  # groups of two or more, but +421 2 ... and +421 (0) 905
                rules.append(([seen, *link], [plain], [] if n in single else [plain], [(0, step[n])]))
        # 02.10.2026 10:00 is a date and a time.
        for day, month in product((1, 2), repeat=2):
            for dot in ([{"period"}], [{"period"}, self.space], [{"hyphen"}], [{"slash"}]):
                date = [plain] * day + dot + [plain] * month + dot + [{"one", "two"}, {"zero", "nine"}, plain, plain]
                rules.append(([], date[:1], date[1:], []))
        for before, match in starts:
            if not labelled:
                rules.append(([self.alnum | digit(ALL, COUNT), *before], [match[0]], match[1:], []))
                if not before:
                    rules += [(place, [match[0]], match[1:], [(0, step[0])] if not document else [])
                              for place, document in self.documents()]
            rules.append((before, [match[0]], match[1:], [(0, step[0])]))
        g.chain(rules)
        any_count, right = digit(ALL, COUNT), digit(ALL, COUNT[low - 1 : high])
        nil = {f"zero.{n}" for n in COUNT}
        last = g.single({x: x.split(".")[0] + ".end" for x in right}, run=False)
        g.chain([([], [any_count], [self.alnum | any_count], []), ([], [any_count], [glue | {"slash"}, any_count - digit(ALL, ("n1",))], []),
                 ([], [any_count], [self.space, {"slash"}, self.space, any_count - digit(ALL, ("n1",))], []),
                 ([], [any_count], [{"space", "parenright"}, {"space", "parenleft"}, any_count], []),
                 ([], [any_count], [{"colon"}, plain | any_count], []),  # a time
                 ([nil, nil, nil, self.space, nil, nil], [nil], [], []),  # 1 250 000 000 is an amount
                 ([], [right], [], [(0, last)])])
        # From the last digit back to the first, which stops it: another phone may stand right before.
        glue = glue | {"slash"}
        done = digit(ALL, ("end",)) | {f"{x}.end" for x in glue}
        first = digit(ALL, ("f",))
        back = {x: x.split(".")[0] + (".f" if x.endswith(".n1") else ".end") for x in any_count}
        g.reverse(back | {x: f"{x}.end" for x in glue}, after=[done])
        g.chain([([], [{"plus"}], [first], self.found(1)), ([], [{"plus"}, self.space], [first], self.found(2)),
                 ([], [{"parenleft"}], [first, digit(ALL, ("end",)), {"parenright.end"}], self.found(1)),
                 ([], [{"parenleft"}], [first, digit(ALL, ("end",)), digit(ALL, ("end",)), {"parenright.end"}], self.found(1))])
        g.single({f"{x}.end": f"{x}.id" for x in (*DIGIT_NAMES, *glue)} | {f"{d}.f": f"{d}.id" for d in DIGIT_NAMES})
        g.single({x: x.split(".")[0] for x in any_count})

    def czech_mobiles(self):
        """777 123 456 or 777123456 standing alone, without "tel." or +420."""
        plain, space = set(DIGIT_NAMES), self.space
        money = [[space, *self.text(w)] for w in ("kc", "korun", "eur", "czk", "usd", "kus", "ks", "obyvatel", "lidi", "let", "metr", "litr", "ton")] + [[space, {"Euro", "dollar"}], [{"Euro", "dollar"}]]
        near = [([plain, space], []), ([plain, {"comma", "period"}], []), ([], [plain]), ([], [space, plain]),
                ([], [{"comma", "period"}, plain]), ([], [{"comma"}, {"hyphen", "endash"}]),
                ([{"hyphen", "slash", "period", "comma"}], []), ([], [{"slash", "hyphen"}]), ([self.alnum], []),
                *(([], after) for after in money), *((before, []) for before, document in self.documents() if document)]
        rules, mark = [], self.g.single({d: f"{d}.id" for d in [*DIGIT_NAMES, *space, "period"]}, run=False)
        start, dot = {"six", "seven"}, space | {"period"}
        for match in ([start, plain, plain, dot, *[plain] * 3, dot, *[plain] * 3], [start, *[plain] * 8]):
            rules += [(before, match[:1], match[1:] + after, []) for before, after in near]
        for head in CZ_AREAS:
            if head[0][0] in (6, 7):
                area = [{DIGIT_NAMES[v] for v in values} for values in head]
                rules.append(([], [*area, dot, *[{"zero"}] * 3, dot, *[{"zero"}] * 3], [], []))
                for match in ([*area, dot, *[plain] * 3, dot, *[plain] * 3], [*area, *[plain] * 6]):
                    rules.append(([], match, [], [(i, mark) for i in range(len(match))]))
        self.g.chain(rules)

    # -- domestic bank account ------------------------------------------------------------
    def accounts(self):
        """19-2000145399/0800: a known bank code and the mod 11 weights, which are powers of two."""
        g, any_digit = self.g, set(ALL)
        known = g.single({f"{d}.s": f"{d}.bk" for d in DIGIT_NAMES}, run=False)
        codes = [layout([[{int(c)} for c in code]]) for code in sorted({*SK_BANKS, *CZ_BANKS})]
        g.chain([([digit(ALL, ("e", "id")), {"slash"}], code, [], [(0, known)]) for code in codes])
        bank = [{"slash"}, digit(ALL, ("bk",))]
        year = [{"slash"}, digit({2}, ("bk",)), digit({0}, ("m",))]  # "1234/2010" is a file number
        shapes = []
        for size in range(10, 5, -1):  # shorter ones exist, but "19/0100" is mostly something else
            digits = layout([[any_digit] * size], first=STARTS)
            if size < 8:
                shapes.append(([], digits, year, False))
            shapes.append(([], digits, bank, True))
        self.sum_of_powers(shapes)
        seen = digit(ALL, [f"a{s}" for s in range(11)])
        tail = [{"slash"}, digit(ALL, ("bk",)), digit(ALL, ("m",)), digit(ALL, ("m",)), digit(ALL, ("e",))]
        rules = []
        for size in range(10, 1, -1):
            match = [seen] * (size - 1) + [digit(ALL, ("a0",))] + tail
            rules.append(([], match, [], self.found(len(match))))
        g.chain(rules)
        done = {f"{d}.id" for d in DIGIT_NAMES}
        # "19-8742637541/0900": the ten digits also pass as a DIČ and are marked already.
        g.chain([([done] * 6, tail, [], self.found(5))])
        self.sum_of_powers([([], layout([[any_digit] * n], first=STARTS), [{"hyphen"}, done], True) for n in range(6, 1, -1)])
        rules = []
        for n in range(6, 1, -1):
            match = [seen] * (n - 1) + [digit(ALL, ("a0",)), {"hyphen"}]
            rules.append(([], match, [done], self.found(len(match))))
        g.chain(rules)

    def sum_of_powers(self, shapes):
        """Read the digits of each shape as a base 2 number mod 11; the state ends as a0 when it divides."""
        g = self.g
        self.start_check(shapes)
        g.single({f"{DIGIT_NAMES[d]}.f": f"{DIGIT_NAMES[d]}.a{d}" for d in ALL})
        rules = []
        for s in range(11):
            step = g.single({f"{DIGIT_NAMES[d]}.c": f"{DIGIT_NAMES[d]}.a{(s * 2 + d) % 11}" for d in ALL}, run=False)
            rules.append(([digit(ALL, (f"a{s}",))], [{f"{d}.c" for d in DIGIT_NAMES}], [], [(0, step)]))
        g.chain(rules)

    # -- mod 11 ------------------------------------------------------------------------
    def ico(self):
        g, any_digit = self.g, set(ALL)
        compact = layout([[any_digit] * 8], first=("ki",))
        grouped = with_separators(
            layout([[any_digit] * 2, [any_digit] * 3, [any_digit] * 3], first=("ki",)), [self.space] * 2
        )
        country = [{"C"}, {"Z"}]
        attached = [digit(ALL, ("m",))] * 7 + [digit(ALL, ("e",))]
        self.start_check([([], compact, [], True), ([], grouped, [], True), ([self.alnum, *country], attached, [], False),
                          (country, attached, [], True)])
        start = {f"{DIGIT_NAMES[d]}.f": f"{DIGIT_NAMES[d]}.a{8 * d % 11}" for d in ALL}
        # `f` is only ever left by a shape match, so this touches nothing else.
        g.single(start)
        plain = {f"{d}.c" for d in DIGIT_NAMES}
        for i, weight in enumerate((7, 6, 5, 4, 3, 2, 0)):
            old, new = "ab"[i % 2], "ba"[i % 2]
            rules = []
            for s in range(11):
                if weight:
                    step = {f"{DIGIT_NAMES[d]}.c": f"{DIGIT_NAMES[d]}.{new}{(s + weight * d) % 11}" for d in ALL}
                else:
                    good = (11 - s) % 10
                    step = {f"{DIGIT_NAMES[d]}.c": f"{DIGIT_NAMES[d]}.{new}{int(d != good)}" for d in ALL}
                step = g.single(step, run=False)
                state = digit(ALL, (f"{old}{s}",))
                rules.append(([state], [plain], [], [(0, step)]))
                rules.append(([state, self.space], [plain], [], [(0, step)]))
            g.chain(rules)
        seen = digit(ALL, CHECK)
        ok = digit(ALL, ("b0",))
        rules = [([], [*country, *[seen] * 7, ok], [], self.found(10)), ([*country], [seen], [], [])]
        for match in ([seen] * 7 + [ok], [seen] * 2 + [self.space] + [seen] * 3 + [self.space] + [seen] * 2 + [ok]):
            rules.append(([], match, [], self.found(len(match))))
        g.chain(rules)

    def mod11(self):
        """Birth numbers, DIČ and IČ DPH: ten digits read as a number mod 11."""
        g, any_digit = self.g, set(ALL)
        starts = STARTS
        between = self.space | {"slash"}
        ten = layout([[any_digit] * 10], first=starts)
        split = with_separators(layout([[any_digit] * 6, [any_digit] * 4], first=starts), [between])
        vats = [[{a}, {b}] + [digit(ALL, ("m",))] * 9 + [digit(ALL, ("e",))] for a, b in ("SK", "CZ")]

        # Nine digits (before 1954) carry no checksum, so they need the keyword. After
        # the keyword ten digits count too when the check fails: a typo is still personal.
        rules = []
        for body, serial in product(list(birth_dates()), (3, 4)):
            digits = body + [any_digit] * serial
            rules.append(([], layout([digits], first=("kr",)), [], self.found(6 + serial)))
            slots = layout([digits[:6], digits[6:]], first=("kr",))
            rules.append(([], with_separators(slots, [between | {"hyphen"}]), [], self.found(7 + serial)))
            rules.append(([], slots[:6] + [self.space, {"slash"}, self.space] + slots[7:], [], self.found(9 + serial)))
        g.chain(rules)

        self.start_check([
            *((before, vat, [], not before) for vat in vats for before in ([self.alnum], [])),
            *((before, ten, [], not document) for before, document in self.documents()),
            ([], ten, [], True), ([], split, [], True),
        ])
        g.single({f"{DIGIT_NAMES[d]}.f": f"{DIGIT_NAMES[d]}.a{d}" for d in ALL})
        plain = {f"{d}.c" for d in DIGIT_NAMES}
        rules = []
        for s in range(11):
            step = {f"{DIGIT_NAMES[d]}.c": f"{DIGIT_NAMES[d]}.a{(s * 10 + d) % 11}" for d in ALL}
            step = g.single(step, run=False)
            state = digit(ALL, (f"a{s}",))
            rules.append(([state], [plain], [], [(0, step)]))
            rules.append(([state, between], [plain], [], [(0, step)]))
        g.chain(rules)

        seen = [f"a{s}" for s in range(11)]
        nonzero = digit(range(1, 10), seen)
        divides = digit(ALL, ("a0",))
        rules = [
            ([], [{"S"}, {"K"}, nonzero] + [digit(ALL, seen)] * 8 + [divides], [], self.found(12)),
            ([{"S"}, {"K"}], [digit(ALL, seen)], [], []),  # a failed IČ DPH is nothing else
        ]
        if self.language.bare_dic:
            rules.append(([], [nonzero] + [digit(ALL, seen)] * 8 + [divides], [], self.found(10)))
        for body in birth_dates():
            date = [digit(v, seen) for v in body]
            serial = [digit(ALL, seen)] * 3
            # Remainder 10 written as a final 0, as issued in 1954-1985. The year is not checked.
            old = serial[:2] + [digit(ALL, ("a10",)), digit({0}, seen)]
            for tail in (serial + [divides], old):
                rules.insert(2, ([], [{"C"}, {"Z"}] + date + tail, [], self.found(12)))
            for sep in ([], [between]):
                for tail in (serial + [divides], old):
                    match = date + sep + tail
                    rules.append(([], match, [], self.found(len(match))))
        failed = [([{"C"}, {"Z"}], [digit(ALL, seen)], [], [])]
        last = next(i for i, x in enumerate(rules[2:], 2) if x[1][0] != {"C"})
        g.chain(rules[:last] + failed + rules[last:])

    def labelled(self):
        """After "IČO", "DIČ", "tel.", "účet" or "OP" the shape is enough: a typo is still personal."""
        any_digit, rules = set(ALL), []
        for tag, groupings in (("ki", [(8,), (2, 3, 3), (3, 3, 2), (2, 2, 2, 2), (2, 6), (4, 4)]),
                               ("kd", [(10,), (4, 3, 3), (3, 3, 4), (2, 2, 2, 2, 2), (4, 2, 2, 2)]),
                               ("ko", [(9,), (3, 3, 3), (8,)])):
            for sizes in groupings:
                groups = [[any_digit] * n for n in sizes]
                match = with_separators(layout(groups, first=(tag,)), [self.space] * (len(sizes) - 1))
                rules.append(([], match, [], self.found(len(match))))
        for size in range(10, 1, -1):
            for prefix in ([], *(layout([[any_digit] * n]) + [{"hyphen"}] for n in range(6, 1, -1))):
                match = prefix + layout([[any_digit] * size]) + [{"slash"}] + layout([[any_digit] * 4])
                match[0] = digit(ALL, ("ka",))
                rules.append(([], match, [], self.found(len(match))))
            match = layout([[any_digit] * size], first=("ka",)) + [self.space, {"slash"}, self.space] + layout([[any_digit] * 4])
            rules.append(([], match, [], self.found(len(match))))
        rules.sort(key=lambda r: -len(r[1]))
        for size in range(2, 6):  # "účet 311/2024"
            file = layout([[any_digit] * size], first=("ka",)) + [{"slash"}] + layout([[{2}, {0}, {1, 2}, any_digit]])
            rules.insert(0, ([], file, [], []))

        def after(tag):
            return [{f"{x}.{tag}" for x in GAPS}]

        for size in (10, 9, 8):
            body = [digit(ALL, ("m",))] * (size - 1) + [digit(ALL, ("e",))]
            rules += [(after("kd"), [{a}, {b}, *body], [], self.found(size + 2)) for a, b in ("SK", "CZ")]
        cap = set(UPPER)
        for size in (6, 7):
            attached = [digit(ALL, ("m",))] * (size - 1) + [digit(ALL, ("e",))]
            for body in (attached, [self.space, *layout([[any_digit] * size])], [self.space, *with_separators(layout([[any_digit] * 3] * 2), [self.space])]):
                rules.append((after("ko"), [cap, cap, *body], [], self.found(2 + len(body))))
        self.g.chain(rules)
        self.restore()
        self.counted([(after("kp"), [{"zero"}])], (9, 10), labelled=True)
        self.counted([(after("kp"), [set(DIGIT_NAMES)])], (9, 9), labelled=True)

    # -- shapes without a checksum ---------------------------------------------------------
    def plates(self):
        cap, sep = set(UPPER), self.space | {"hyphen"}
        shapes = []
        if self.language.code == "sk":  # BA 123CD
            for left, right in product((False, True), repeat=2):
                a = ("s" if left else "m", "m", "e" if right else "m")
                digits = [digit(ALL, (p,)) for p in a]
                shapes.append([cap, cap] + [sep] * left + digits + [sep] * right + [cap, cap])
        else:  # 1A2 3456
            region, third = set("ABCEHJKLMPSTUZ"), cap - set("GOQW") | digit(ALL, ("m", "e"))
            four = layout([[set(ALL)] * 4])
            shapes.append([digit(ALL, ("s", "x")), region, third, self.space, *four])
            shapes.append([digit(ALL, ("s", "x")), region, cap - set("GOQW"), *[digit(ALL, ("m",))] * 3, digit(ALL, ("e",))])
        rules = []
        if self.language.code == "sk":
            rules = [([], [*match[:-2], {a}, {b}], [], []) for match in shapes for a, b in UNITS]
        else:  # "SPZ 5E63312"
            digits = [digit(ALL, ("s", "x")), region, *[digit(ALL, ("m",))] * 4, digit(ALL, ("e",))]
            rules = [([*self.text(word), *gap], digits, [], self.found(7)) for word in ("spz", "rz", "znacka", "znacku") for gap in ([self.space], [{"colon"}, self.space])]
        for match in shapes:
            rules.append(([self.alnum], match, [], []))
            rules.append(([], match, [self.alnum], []))
            rules.append(([], match, [], self.found(len(match))))
        self.g.chain(rules)

    def ecli(self):
        g = self.g
        prefix = [{NAME.get(c, c)} for c in "ECLI:"] + [{"S", "C"}, {"K", "Z"}, {"colon"}]
        g.chain([([self.alnum], prefix, [], []), ([], prefix, [set(UPPER + DIGIT_NAMES)], self.found(8))])
        body = set(UPPER + DIGIT_NAMES)
        glue = {"colon", "period"}
        start = [{f"{x}.id" for x in s} for s in prefix]
        g.chain([(start, [body], [], [(0, self.ecli_mark())])])
        chain = {f"{x}.ec" for x in body | glue}
        g.chain([
            ([chain], [body], [], [(0, self.ecli_mark())]),
            ([chain], [glue], [body], [(0, self.ecli_mark())]),
        ])
        g.single({f"{x}.ec": f"{x}.id" for x in body | glue})

    def ecli_mark(self):
        body = UPPER + DIGIT_NAMES + ["colon", "period"]
        return self.g.single({x: f"{x}.ec" for x in body}, run=False)


def birth_dates():
    """YYMMDD digit sets: month 1-12 with +20, +50 or +70, day 1-31."""
    year = [set(ALL), set(ALL)]
    months = [({0, 2, 5, 7}, set(range(1, 10))), ({1, 3, 6, 8}, {0, 1, 2})]
    days = [({0}, set(range(1, 10))), ({1, 2}, set(ALL)), ({3}, {0, 1})]
    for month, day in product(months, days):
        yield year + [*month, *day]
