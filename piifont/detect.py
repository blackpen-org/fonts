"""Ask the font what it highlights, through HarfBuzz as a browser does."""

import json
from pathlib import Path

import uharfbuzz as hb

BUILD = Path(__file__).resolve().parents[1] / "build"


class Detector:
    def __init__(self, file="zataino-sans-sk", folder=BUILD):
        self.names = json.loads((folder / f"{file}.glyphs.json").read_text())
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(folder / f"{file}.ttf"))))

    def glyphs(self, line, features=None):
        buf = hb.Buffer()
        buf.add_str(line)
        buf.direction, buf.script, buf.language = "ltr", "latn", "sk"  # a browser shapes Latin text in runs of its own
        hb.shape(self.font, buf, features or {})
        return [(self.names[i.codepoint], i.cluster) for i in buf.glyph_infos]

    def spans(self, text):
        """[(start, end, "id", "nm" or "ad")], one line at a time like a text box."""
        out, at = [], 0
        for line in text.split("\n"):
            for name, cluster in self.glyphs(line):
                kind = name.rsplit(".", 1)[-1]
                if kind not in ("id", "nm", "ad"):
                    continue
                pos = at + cluster
                if out and out[-1][1] == pos and out[-1][2] == kind:
                    out[-1][1] = pos + 1
                else:
                    out.append([pos, pos + 1, kind])
            at += len(line) + 1
        return [tuple(s) for s in out]
