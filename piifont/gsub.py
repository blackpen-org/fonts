"""A small GSUB assembler: rules go in as Python data, lookups come out.

Lookups run in the order they are created. `run=False` makes a lookup that only
other rules call.
"""

from fontTools.otlLib.builder import buildCoverage
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot

IGNORE_LIGATURES = 0x0004
# "Required ligatures": unlike `calt` it survives letter-spacing and VS Code's default settings.
MAIN = "rlig"


class Gsub:
    def __init__(self, glyph_order):
        self.gid = {g: i for i, g in enumerate(glyph_order)}
        self.lookups = []
        self.features = {MAIN: []}
        self._coverage = {}
        self._single = {}

    def _cov(self, glyphs):
        key = frozenset([glyphs] if isinstance(glyphs, str) else glyphs)
        if not key:
            raise ValueError("empty glyph class")
        if key not in self._coverage:
            self._coverage[key] = buildCoverage(key, self.gid)
        return self._coverage[key]

    def _add(self, subtables, kind, flag=0, run=True, feature=MAIN):
        lookup = ot.Lookup()
        lookup.LookupType, lookup.LookupFlag = 7, flag
        lookup.SubTable = []
        for sub in subtables:
            ext = ot.ExtensionSubst()
            ext.Format, ext.ExtensionLookupType, ext.ExtSubTable = 1, kind, sub
            lookup.SubTable.append(ext)
        lookup.SubTableCount = len(lookup.SubTable)
        self.lookups.append(lookup)
        index = len(self.lookups) - 1
        if run:
            self.features.setdefault(feature, []).append(index)
        return index

    def single(self, mapping, run=True, feature=MAIN):
        """Replace each glyph with another."""
        key = (frozenset(mapping.items()), run, feature)
        if not run and key in self._single:
            return self._single[key]
        sub = ot.SingleSubst()
        sub.mapping = dict(mapping)
        self._single[key] = index = self._add([sub], 1, run=run, feature=feature)
        return index

    def multiple(self, mapping, run=True):
        """Replace each glyph with several, or with none."""
        sub = ot.MultipleSubst()
        sub.mapping = {k: list(v) for k, v in mapping.items()}
        return self._add([sub], 2, run=run)

    def chain(self, rules, flag=0):
        """Contextual rules, first match wins.

        Each rule is (before, match, after, actions). The first three are lists of
        glyph sets in reading order; actions is [(position in match, lookup)]. No
        actions means "stop here, change nothing".
        """
        subs = []
        for before, match, after, actions in rules:
            s = ot.ChainContextSubst()
            s.Format = 3
            s.BacktrackCoverage = [self._cov(g) for g in reversed(before)]
            s.InputCoverage = [self._cov(g) for g in match]
            s.LookAheadCoverage = [self._cov(g) for g in after]
            s.BacktrackGlyphCount = len(before)
            s.InputGlyphCount = len(match)
            s.LookAheadGlyphCount = len(after)
            s.SubstLookupRecord = []
            for position, lookup in actions:
                r = ot.SubstLookupRecord()
                r.SequenceIndex, r.LookupListIndex = position, lookup
                s.SubstLookupRecord.append(r)
            s.SubstCount = len(s.SubstLookupRecord)
            subs.append(s)
        return self._add(subs, 6, flag=flag)

    def reverse(self, mapping, before=(), after=()):
        """Replace glyphs from the end of the line to the start."""
        s = ot.ReverseChainSingleSubst()
        s.Format = 1
        s.Coverage = self._cov(mapping)
        s.BacktrackCoverage = [self._cov(g) for g in reversed(before)]
        s.LookAheadCoverage = [self._cov(g) for g in after]
        s.BacktrackGlyphCount, s.LookAheadGlyphCount = len(before), len(after)
        s.Substitute = [mapping[g] for g in s.Coverage.glyphs]
        s.GlyphCount = len(s.Substitute)
        return self._add([s], 8)

    def words(self, groups, classes):
        """A dictionary. `groups` is {marker: [(class sequence, lookup)]}: a marker
        followed by exactly those glyph classes is replaced by the lookup. In place of one
        lookup there can be several: [(position, lookup)]."""
        subs = []
        for marker, entries in groups.items():
            for start in range(0, len(entries), 1200):
                s = ot.ContextSubst()
                s.Format = 2
                s.Coverage = self._cov(marker)
                s.ClassDef = ot.ClassDef()
                s.ClassDef.classDefs = classes
                rule_set = ot.SubClassSet()
                rule_set.SubClassRule = []
                for sequence, lookup in entries[start : start + 1200]:
                    rule = ot.SubClassRule()
                    rule.Class = list(sequence)
                    rule.GlyphCount = len(sequence) + 1
                    rule.SubstLookupRecord = []
                    for position, index in [(0, lookup)] if isinstance(lookup, int) else lookup:
                        rec = ot.SubstLookupRecord()
                        rec.SequenceIndex, rec.LookupListIndex = position, index
                        rule.SubstLookupRecord.append(rec)
                    rule.SubstCount = len(rule.SubstLookupRecord)
                    rule_set.SubClassRule.append(rule)
                rule_set.SubClassRuleCount = len(rule_set.SubClassRule)
                own = classes.get(marker, 0)
                s.SubClassSet, s.SubClassSetCount = [None] * own + [rule_set], own + 1
                subs.append(s)
        return self._add(subs, 5)

    def table(self):
        table = newTable("GSUB")
        t = table.table = ot.GSUB()
        t.Version = 0x00010000
        t.LookupList = ot.LookupList()
        t.LookupList.Lookup, t.LookupList.LookupCount = self.lookups, len(self.lookups)
        t.FeatureList = ot.FeatureList()
        t.FeatureList.FeatureRecord = []
        for tag in sorted(self.features):
            rec = ot.FeatureRecord()
            rec.FeatureTag, rec.Feature = tag, ot.Feature()
            rec.Feature.FeatureParams = None
            rec.Feature.LookupListIndex = self.features[tag]
            rec.Feature.LookupCount = len(self.features[tag])
            t.FeatureList.FeatureRecord.append(rec)
        t.FeatureList.FeatureCount = len(t.FeatureList.FeatureRecord)
        t.ScriptList = ot.ScriptList()
        t.ScriptList.ScriptRecord = []
        for tag in ("DFLT", "latn"):
            script = ot.ScriptRecord()
            script.ScriptTag, script.Script = tag, ot.Script()
            script.Script.LangSysRecord, script.Script.LangSysCount = [], 0
            lang = script.Script.DefaultLangSys = ot.LangSys()
            lang.LookupOrder, lang.ReqFeatureIndex = None, 0xFFFF
            lang.FeatureIndex = list(range(len(self.features)))
            lang.FeatureCount = len(self.features)
            t.ScriptList.ScriptRecord.append(script)
        t.ScriptList.ScriptCount = 2
        self.report = {"lookups": len(self.lookups), "subtables": sum(x.SubTableCount for x in self.lookups)}
        return table
