"""Which dataset rows are real documents, and which of those are held out."""

import re
from zlib import crc32

REAL = {"nsud": "supreme court", "crz": "contracts", "justice": "court decisions", "ov": "legal notices",
        "cs": "Czech court"}


def kind(row):
    """"contracts" and so on for a real document, "synthetic" for the rest."""
    source = re.match(r"(?:labeller[_-])?([a-z]+)", row["info"]["source"])[1]
    return REAL.get(source, "synthetic")


def part(row):
    """A number from 0 to 99 for the document. The two labelled versions of one document share it."""
    document = re.sub(r"^(labeller-pool|v\d+)-", "", row["info"]["uid"])
    return crc32(document.encode()) % 100


def held_out(row):
    """Three in ten documents."""
    return part(row) % 10 < 3
