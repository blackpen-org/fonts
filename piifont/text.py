"""Folding: lower case, no accents."""

import re
import unicodedata

WORD = re.compile(r"[^\W\d_]+")


def fold(word):
    out = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in out if not unicodedata.combining(c))
