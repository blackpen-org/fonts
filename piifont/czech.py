"""Czech cases of names, after https://prirucka.ujc.cas.cz. Folding hides most vowel changes.

Where a name has two usual forms the function gives the one before a surname
("Petru Novákovi"); surnames get the longer one.
"""

SOFT = "šžčřcjďťň"


def fleeting(name):
    """Marek - Markem, Němec - Němcem, Pavel - Pavlem."""
    for end in ("ek", "ec", "eň", "el"):
        if name.lower().endswith(end) and len(name) > 4 and name.lower()[-3] not in "aeiouyáéíóúůý":
            if end == "el" and name.lower() not in ("pavel", "karel", "havel"):
                return name
            return name[:-2] + name[-1]
    if name.lower().endswith("ěk"):
        return name[:-2] + name[-1]
    return name


def male(name, case):
    low = name.lower()
    if low.endswith(("ý", "í", "y", "i")) and len(name) > 2:  # Novotný, Krejčí, Jiří
        return name + {"gen": "ho", "acc": "ho", "dat": "mu", "loc": "m", "ins": "m", "voc": ""}[case] \
            if low[-1] in "íi" else name[:-1] + {"gen": "ého", "acc": "ého", "dat": "ému", "loc": "ém", "ins": "ým", "voc": "ý"}[case]
    if low.endswith("a"):  # Svoboda, Honza
        return name[:-1] + {"gen": "y", "acc": "u", "dat": "ovi", "loc": "ovi", "ins": "ou", "voc": "o"}[case]
    if low.endswith("o"):
        return name[:-1] + {"gen": "a", "acc": "a", "dat": "ovi", "loc": "ovi", "ins": "em", "voc": "o"}[case]
    if low.endswith(("e", "ě", "é", "ů", "u")):
        return name
    stem = fleeting(name)
    if low[-1] in SOFT:
        return stem + {"gen": "e", "acc": "e", "dat": "i", "loc": "i", "ins": "em", "voc": "i"}[case]
    return stem + {"gen": "a", "acc": "a", "dat": "u", "loc": "u", "ins": "em",
                   "voc": "u" if low[-1] in "kgh" else "e"}[case]


def male_surname(name, case):
    form = male(name, case)
    if case in ("dat", "loc") and form[-1:] in "ui" and name.lower()[-1] not in "ýíyi":
        return form[:-1] + "ovi"
    return form


def female(name, case):
    low = name.lower()
    if low.endswith("ie"):
        return name[:-1] + {"gen": "e", "acc": "i", "dat": "i", "loc": "i", "ins": "í", "voc": "e"}[case]
    if low.endswith("a"):
        stem = name[:-1]
        soft = {"k": "c", "g": "z", "h": "z"}.get(stem[-1:].lower())
        dative = "še" if low.endswith("cha") else (stem[:-1] + soft + "e" if soft else stem + "e")
        dative = stem[:-2] + "še" if low.endswith("cha") else dative
        return {"gen": stem + "y", "acc": stem + "u", "dat": dative, "loc": dative, "ins": stem + "ou", "voc": stem + "o"}[case]
    if low.endswith("e"):
        return name[:-1] + {"gen": "e", "acc": "i", "dat": "i", "loc": "i", "ins": "í", "voc": "e"}[case]
    if low[-1] in "aeiouyáéíóúůý":
        return name
    return name + {"gen": "y", "acc": "", "dat": "ě", "loc": "ě", "ins": "ou", "voc": ""}[case]


def female_surname(name, case):
    if name.lower().endswith("á"):  # Nováková, Černá
        return name[:-1] + {"gen": "é", "acc": "ou", "dat": "é", "loc": "é", "ins": "ou", "voc": "á"}[case]
    return name


DECLINE = {"given_m": male, "given_f": female, "surnames_m": male_surname, "surnames_f": female_surname}
