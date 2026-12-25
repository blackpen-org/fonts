"""Compile the fonts: python -m piifont.build [sk] [cz] [--names model|rules|none|probe]"""

import argparse
import json
import shutil
from dataclasses import fields
from pathlib import Path

from fontTools import subset
from fontTools.colorLib.builder import ColorPaletteType, buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot

from .gsub import Gsub
from .ids import Ids, NAME, working_glyphs
from .languages import LANGUAGES
from .text import fold

ROOT = Path(__file__).resolve().parents[1]
FAMILY = "Zataino Sans"
FILE = "zataino-sans"
VERSION = "0.1"
CHARS = [*range(0x20, 0x7F), *range(0xA0, 0x180), 0x2010, 0x2011, 0x2013, 0x2014, 0x2018, 0x2019, 0x201A,
         0x201C, 0x201D, 0x201E, 0x2022, 0x2026, 0x20AC, 0x2116]
# Solid, because see-through bars show a line wherever two of them meet.
LIGHT = [(0.75, 0.875, 0.82, 1), (0.98, 0.875, 0.625, 1), (0.77, 0.85, 0.96, 1)]  # identifiers, names, places
DARK = [(0.15, 0.33, 0.27, 1), (0.42, 0.31, 0.08, 1), (0.15, 0.28, 0.47, 1)]  # for light text: font-palette: dark


def base_font():
    font = TTFont(ROOT / "base" / "Inter-Regular.ttf")
    options = subset.Options()
    options.layout_features = []
    options.hinting = False
    options.glyph_names = True
    options.notdef_outline = True
    options.drop_tables += ["GSUB", "GPOS", "GDEF", "kern", "FFTM"]
    sub = subset.Subsetter(options)
    sub.populate(unicodes=CHARS)
    sub.subset(font)
    # Give the glyphs the names the rules use, whatever the base font calls them.
    wanted = {}
    for code, glyph in font.getBestCmap().items():
        wanted.setdefault(glyph, NAME.get(chr(code), chr(code) if chr(code).isascii() and chr(code).isalpha() else glyph))
    wanted[font.getBestCmap()[0x20]] = "space"
    return font, wanted


def rename(font, names):
    """Rename glyphs and give U+00A0 a glyph of its own."""
    order = font.getGlyphOrder()
    glyf, hmtx = font["glyf"], font["hmtx"]
    outlines = {names.get(g, g): glyf[g] for g in order}
    widths = {names.get(g, g): hmtx[g] for g in order}
    for glyph in outlines.values():
        if glyph.isComposite():
            for c in glyph.components:
                c.glyphName = names.get(c.glyphName, c.glyphName)
    cmap = {code: names.get(g, g) for code, g in font.getBestCmap().items()}
    if "uni00A0" not in outlines:
        outlines["uni00A0"], widths["uni00A0"] = TTGlyphPen(None).glyph(), widths["space"]
        cmap[0xA0] = "uni00A0"
    return outlines, widths, cmap


KINDS = {"id": "ids", "nm": "names", "ad": "places"}
OVERLAP = 80  # font units
SEAM = 40
END = 80  # width of the rounded end of a bar; more would cover a bracket before the name
TOP, BOTTOM = 1800, -470


def link(gsub, drawn, letters, language, places):
    """Match neighbouring glyphs and change nothing.

    While you type, Chrome shapes only the end of the line again and keeps the rest,
    unless a rule has looked across the boundary. Most of our rules match only once a
    number or a name is complete, too late to say so. This one matches from the start.

    Linking everything would make Chrome shape a whole paragraph again for each of its
    lines. So one place stays open: between two ordinary lower-case words, the first
    of five letters or more, unless a phrase such as "dátum narodenia" or an address
    ("náměstí č. 1", "Nad starými vinicami") spans them.
    """
    everything, spaces = set(drawn), {"space", "uni00A0"}
    lower = {g for g, c in letters.items() if c.islower()}
    by_letter = {}
    for g, c in letters.items():
        by_letter.setdefault(fold(c), set()).add(g)
    rules = [([everything], [everything - lower], [], []), ([everything - spaces], [lower], [], [])]
    rules += [([everything - lower, *[lower] * n, spaces], [lower], [], []) for n in range(5)]
    rules += [([everything - lower - spaces, *[lower] * n, spaces], [lower], [], []) for n in range(5, 25)]
    phrases = {w for f in fields(language) if isinstance(getattr(language, f.name), (list, tuple))
               for w in getattr(language, f.name) if isinstance(w, str)}
    for phrase in sorted(phrases):
        for i, c in enumerate(phrase):
            before = phrase[:i].split()[-1:]
            if c == " " and before and len(before[0]) >= 2 and before[0].isalpha():
                rules.append(([*(by_letter[x] for x in before[0]), spaces], [lower], [], []))
    gsub.chain(rules)
    classes = {c: i for i, c in enumerate([" ", *sorted({fold(letters[g]) for g in lower})], 1)}
    groups = {}
    for word, following in sorted(places):
        sequence = [classes[c] for c in word[1:] + " " + following]
        for g in sorted(by_letter[word[0]] & lower):
            groups.setdefault(g, []).append((sequence, []))
    if groups:
        gsub.words(groups, {g: classes[fold(letters[g])] for g in lower} | {g: classes[" "] for g in spaces})


def ends(gsub, drawn):
    """Put a rounded end before the first and after the last glyph of each mark."""
    for kind, name in KINDS.items():
        marked = {f"{g}.{kind}" for g in drawn}
        left = gsub.multiple({g: [f"left.{name}", g] for g in marked}, run=False)
        right = gsub.multiple({g: [g, f"right.{name}"] for g in marked}, run=False)
        gsub.chain([([marked], [marked], [], []), ([], [marked], [], [(0, left)])])
        gsub.chain([([], [marked], [marked], []), ([], [marked], [], [(0, right)])])


def bar(left, right, bottom, top):
    pen = TTGlyphPen(None)
    pen.moveTo((left, bottom))
    pen.lineTo((left, top))
    pen.lineTo((right, top))
    pen.lineTo((right, bottom))
    pen.closePath()
    return pen.glyph()


def rounded(direction):
    """A bar's end, drawn outside the text: -1 left of the origin, 1 right of it."""
    x, pen = direction * END, TTGlyphPen(None)
    points = [(0, BOTTOM), (0, TOP)]
    pen.moveTo(points[0])
    pen.lineTo(points[1])
    pen.qCurveTo((x, TOP), (x, TOP - END))
    pen.lineTo((x, BOTTOM + END))
    pen.qCurveTo((x, BOTTOM), points[0])
    pen.closePath()
    return pen.glyph()


WIDTHS = {"id": 128, "nm": 192, "ad": 256}  # font units in the detector; an unmarked glyph is 64 wide


def detector(source, order, drawn, target):
    """The same rules with no outlines: the width of a letter says whether it is marked.

    A web page cannot ask which glyphs a font chose, but it can measure them.
    """
    font, drawn = TTFont(source), set(drawn)
    del font["COLR"], font["CPAL"]
    empty = TTGlyphPen(None).glyph()
    for glyph, name in zip(font.getGlyphOrder(), order):
        letter, _, kind = name.rpartition(".")
        width = WIDTHS[kind] if letter in drawn and kind in WIDTHS else 64 if name in drawn else 0
        # Browsers refuse a font without any outline, so the missing-character glyph keeps one.
        font["glyf"][glyph], font["hmtx"][glyph] = bar(0, 64, 0, 64) if name == ".notdef" else empty, (width, 0)
    font.flavor = "woff2"
    font.save(target)


def build(code="sk", names="model", out=ROOT / "build", demo=True):
    """`names`: "model" is the font, rules corrected by trees; "probe" only cuts the text into words, for training."""
    language = LANGUAGES[code]
    file, family = f"{FILE}-{code}", f"{FAMILY} {code.upper()}"
    if names != "model":
        ending = "ids" if names == "none" else names
        file, family = f"{file}-{ending}", f"{family} {ending.capitalize()}"
    font, wanted = base_font()
    outlines, widths, cmap = rename(font, wanted)
    drawn = [g for g in outlines if g != ".notdef"]
    letters = {g: chr(c) for c, g in cmap.items() if chr(c).isalpha()}
    empty = TTGlyphPen(None).glyph()
    advance = widths["a"][0]

    def add(name, glyph, width):
        assert name not in outlines, f"two glyphs named {name}"
        outlines[name], widths[name] = glyph, (width, 0)

    for width in sorted({widths[g][0] for g in drawn}):
        # A little too wide, so that no light line shows between two bars. The next bar covers it.
        add(f"bar.{width}", bar(0, width + SEAM, BOTTOM, TOP), width)
        # Opaque cover bars overlap a little, or browsers show hairlines between them.
        add(f"cover.{width}", bar(-OVERLAP, width + OVERLAP, BOTTOM, TOP), width)
        widths[f"cover.{width}"] = (width, -OVERLAP)
    for side, direction in (("left", -1), ("right", 1)):
        for kind in (*KINDS.values(), "cover"):
            add(f"{side}.{kind}", rounded(direction), 0)
            widths[f"{side}.{kind}"] = (0, min(0, direction * END))
    for g in drawn:
        for kind in KINDS:
            pen = TTGlyphPen(outlines)
            pen.addComponent(g, (1, 0, 0, 1, 0, 0))
            blank = outlines[g].numberOfContours == 0
            add(f"{g}.{kind}", empty if blank else pen.glyph(), widths[g][0])
            widths[f"{g}.{kind}"] = widths[g]
    working = working_glyphs(letters)
    ligatures, marks = [], []
    if names != "none":
        from .names import Names
        from .places import gaps

        namer = Names(letters, language, names)
        working += namer.glyphs
        ligatures, marks = namer.invisible, namer.marks
    for g in working:
        add(g, empty, advance)

    order = [".notdef", *[g for g in outlines if g != ".notdef"]]
    gsub = Gsub(order)
    link(gsub, drawn, letters, language, gaps(code) if names != "none" else set())
    Ids(gsub, letters, language).add()
    if names != "none":
        namer.add(gsub, drawn)
    if names != "probe":
        ends(gsub, drawn)
    covers = {f"{g}.{k}": f"cover.{widths[g][0]}" for g in drawn for k in KINDS}
    covers |= {f"{side}.{k}": f"{side}.cover" for side in ("left", "right") for k in KINDS.values()}
    gsub.single(covers, feature="ss01")

    font.setGlyphOrder(order)
    font["glyf"].glyphs = outlines
    font["glyf"].glyphOrder = order
    font["hmtx"].metrics = widths
    for table in font["cmap"].tables:
        table.cmap = {c: g for c, g in cmap.items() if table.format != 4 or c <= 0xFFFF}
    font["cmap"].tables = [t for t in font["cmap"].tables if t.isUnicode()]
    font["GSUB"] = gsub.table()
    gdef = font["GDEF"] = newTable("GDEF")
    gdef.table = ot.GDEF()
    gdef.table.Version = 0x00010000
    gdef.table.GlyphClassDef = ot.GlyphClassDef()
    gdef.table.GlyphClassDef.classDefs = {g: 1 for g in order[1:]} | {g: 2 for g in ligatures} | {g: 3 for g in marks}
    gdef.table.AttachList = gdef.table.LigCaretList = gdef.table.MarkAttachClassDef = None
    font["COLR"] = buildCOLR(
        {f"{g}.{k}": [(f"bar.{widths[g][0]}", i)] + ([(g, 0xFFFF)] if outlines[g].numberOfContours else [])
         for g in drawn for i, k in enumerate(KINDS)}
        | {f"{side}.{k}": [(f"{side}.cover", i)] for side in ("left", "right") for i, k in enumerate(KINDS.values())},
        version=0)
    font["CPAL"] = buildCPAL([LIGHT, DARK], paletteTypes=[ColorPaletteType.USABLE_WITH_LIGHT_BACKGROUND,
                                                             ColorPaletteType.USABLE_WITH_DARK_BACKGROUND])
    font["post"].formatType = 3.0
    notice = font["name"].getDebugName(0)
    font["name"].names = []
    for i, value in {
        0: f"{notice} Modified by Blackpen.", 1: family, 2: "Regular",
        3: f"{VERSION};{file}", 4: family, 5: f"Version {VERSION}", 6: f"{family.replace(' ', '')}-Regular",
        10: "Based on Inter. The Inter Project Authors did not make or approve this version.",
        13: "SIL Open Font License, Version 1.1", 14: "https://openfontlicense.org",
    }.items():
        font["name"].setName(value, i, 3, 1, 0x409)
    font["OS/2"].achVendID = "NONE"  # not the vendor of the outlines
    font.recalcBBoxes = True

    out.mkdir(exist_ok=True)
    font.save(out / f"{file}.ttf")
    (out / f"{file}.glyphs.json").write_text(json.dumps(order))
    web = TTFont(out / f"{file}.ttf")
    web.flavor = "woff2"
    web.save(out / f"{file}.woff2")
    if names == "model" and demo:
        shutil.copy(out / f"{file}.woff2", ROOT / "demo")
        detector(out / f"{file}.ttf", order, drawn, out / f"{file}-detector.woff2")
    return {
        "glyphs": len(order), **gsub.report,
        "ttf": (out / f"{file}.ttf").stat().st_size, "woff2": (out / f"{file}.woff2").stat().st_size,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("languages", nargs="*", default=list(LANGUAGES))
    parser.add_argument("--names", choices=("model", "rules", "none", "probe"), default="model")
    args = parser.parse_args()
    for code in args.languages:
        print(code, build(code, args.names))
