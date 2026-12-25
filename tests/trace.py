"""Print every step a font takes on a text: python tests/trace.py "tel. 0905 123 456" [font file]"""

import sys

import uharfbuzz as hb

from piifont.detect import Detector

text, *rest = sys.argv[1:]
font = Detector(*rest)
buf, seen = hb.Buffer(), None
buf.add_str(text)
buf.guess_segment_properties()


def show(message):
    global seen
    names = [font.names[i.codepoint] for i in buf.glyph_infos]
    if message.startswith("end lookup") and names != seen:
        print(message.split()[2], *names)
        seen = names
    return True


buf.set_message_func(show)
hb.shape(font.font, buf, {})
