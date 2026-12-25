"""Behaviour of the built font. Run the three builds in the README first."""

import random

import pytest

from piifont.detect import Detector


@pytest.fixture(scope="session")
def font():
    return Detector()


def marked(font, text):
    """Names and numbers; addresses have their own tests."""
    return [text[a:b] for a, b, kind in font.spans(text) if kind != "ad"]


def addresses(font, text):
    return [text[a:b] for a, b, kind in font.spans(text) if kind == "ad"]


@pytest.mark.parametrize("text, expected", [
    ("mail jan.novak@example.sk.", ["jan.novak@example.sk"]),
    ("tel. 0905 123 456, 02/5443 1234", ["0905 123 456", "02/5443 1234"]),
    ("+421 905 123 456 a +421 2 5443 1234", ["+421 905 123 456", "+421 2 5443 1234"]),
    ("SK31 1200 0000 1987 4263 7541", ["SK31 1200 0000 1987 4263 7541"]),
    ("SK3112000000198742637541.", ["SK3112000000198742637541"]),
    ("číslo 850101/1002", ["850101/1002"]),
    ("číslo 600101/0060", ["600101/0060"]),
    ("r. č.: 440101/123", ["440101/123"]),
    ("IČO: 00603481, IČO 00 603 481", ["00603481", "00 603 481"]),
    ("DIČ 2020372596, IČ DPH SK2020372596", ["2020372596", "SK2020372596"]),
    ("auto BA 123CD", ["BA 123CD"]),
    ("ECLI:SK:OSBA1:2015:1112223334.1.", ["ECLI:SK:OSBA1:2015:1112223334.1"]),
    ("850101/1002 600101/0060", ["850101/1002", "600101/0060"]),  # not one phone number
    ("a@b@c.sk", ["b@c.sk"]),
    ("IČO:\u00a000603481", ["00603481"]),
    ("r. č.\u00a0440101/123", ["440101/123"]),
    ("rodné číslo: 855312/1234", ["855312/1234"]),  # wrong check digit, but labelled
    ("nar. 12. 3. 1985, narodená dňa 1.1.1990", ["12. 3. 1985", "1.1.1990"]),
    ("dátum narodenia: 7. júna 1961", ["7. júna 1961"]),
])
def test_identifiers(font, text, expected):
    assert marked(font, text) == expected


@pytest.mark.parametrize("text, expected", [
    ("IČO: 12345678", ["12345678"]),  # labelled: the check digit does not matter
    ("DIČ: 1234567890, účet 123456/0200", ["1234567890", "123456/0200"]),
    ("na účet 19-2000145399/0800.", ["19-2000145399/0800"]),
    ("platba 19-2000145399/0800", ["19-2000145399/0800"]),  # valid mod 11 and a known bank
    ("volajte +44 20 7946 0958 alebo +1 (202) 555-0143", ["+44 20 7946 0958", "+1 (202) 555-0143"]),
    ("+421 (0) 905 123 456, 00421905123456", ["+421 (0) 905 123 456", "00421905123456"]),
    ("tel.: 777 123 456 alebo mobil 905123456", ["777 123 456", "905123456"]),
    ("občiansky preukaz EA 123456, pas č. 1", ["EA 123456"]),
    ("narodená: 1985-03-12", ["1985-03-12"]),
])
def test_labelled_and_foreign(font, text, expected):
    assert marked(font, text) == expected


@pytest.fixture(scope="session")
def czech():
    return Detector("zataino-sans-cz")


@pytest.mark.parametrize("text, expected", [
    ("Jmenuji se Jan Novák, narozen 12. března 1985.", ["Jan Novák", "12. března 1985"]),
    ("Dobrý den, tady Petra Dvořáková, tel. 602 123 456.", ["Petra Dvořáková", "602 123 456"]),
    ("Zavolejte na 777 123 456 nebo +420 602 111 222.", ["777 123 456", "+420 602 111 222"]),
    ("cena 777 123 456 Kč, částka 602 123 456,50", []),
    ("rodné číslo 850101/1002, IČO 00603481", ["850101/1002", "00603481"]),
    ("DIČ: CZ00603481, plátce CZ8501011002", ["CZ00603481", "CZ8501011002"]),
    ("účet 19-2000145399/0800", ["19-2000145399/0800"]),
    ("spis 123456/2010 a 25 Co 114/2010", []),
    ("auto 1AB 2345", ["1AB 2345"]),
    ("CZ65 0800 0000 1920 0014 5399", ["CZ65 0800 0000 1920 0014 5399"]),
    ("s Janem Novákem, bez Petry Novotné", ["Janem Novákem", "Petry Novotné"]),
    ("s Pavlem Němcem a Karlem Dvořáčkem", ["Pavlem Němcem", "Karlem Dvořáčkem"]),
    ("k rukám Jiřího Krejčího", ["Jiřího Krejčího"]),
    ("Vojen Hübler, v. r.", ["Vojen Hübler"]),
    ("Krajský soud v Hradci Králové", []),
    ("Ulice Karla Čapka 12, Jan Novák s.r.o.", []),
    ("Prosím přeložit do pátku, děkuji. Dobrý den!", []),
])
def test_czech(czech, text, expected):
    assert marked(czech, text) == expected


@pytest.mark.parametrize("text", [
    "číslo 850101/1003",  # not divisible by 11
    "číslo 851301/1000",  # month 13
    "440101/123",  # nine digits need the keyword
    "č. 00603482", "00603481", "xBA123CD", "faktúra 23932/1556/2026", "dňa 12.3.2015", "suma 1 250,50 eur",
    "Zvonár 12.3.1985", "nar. 12.3.19855", "nar. 45", "r. č. 851301/1000",
    "e-mail bez domény: jan@x", "SK6957293630",
])
def test_not_identifiers(font, text):
    assert marked(font, text) == []


@pytest.mark.parametrize("text, expected", [
    ("Zmluvu podpísal Peter Horváth s Jánom Novákom.", ["Peter Horváth", "Jánom Novákom"]),
    ("Pani Zuzana Kováčová-Malá", ["Zuzana Kováčová-Malá"]),
    ("Horváthová Mária", ["Horváthová Mária"]),
    ("JÁN NOVÁK", ["JÁN NOVÁK"]),
    ("prišla Zuzana Kovacova", ["Zuzana Kovacova"]),
    ("Ing. Peter Blenthap", ["Peter Blenthap"]),
    ("Björk Hudáková", ["Björk Hudáková"]),
    ("John Horváth", ["John Horváth"]),
    ("(Horváth, M., Nováková, S.)", ["Horváth", "Nováková"]),
    ("zastúpený JUDr. Andrea Lipnická, s.r.o.", ["Andrea Lipnická"]),
    ("dlžníka: Edon Vashi, nar. 14.02.1971", ["Edon Vashi", "14.02.1971"]),
    ("dlžníka: Milan Slovák", ["Milan Slovák"]),
    ("sudca Štěpán Krumlík", ["Štěpán Krumlík"]),
    ("podpísal Peter Horváth 3. mája 2020", ["Peter Horváth"]),
    ("1. Peter Horváth 2. Zuzana Malá", ["Peter Horváth", "Zuzana Malá"]),
    ("firma Peter Horváth", ["Peter Horváth"]),
    ("prišla Blenthapová-Malá", ["Blenthapová-Malá"]),
])
def test_names(font, text, expected):
    assert marked(font, text) == expected


@pytest.mark.parametrize("text", [
    "Baran a pekár videli huba", "ul. Štefánikova 12", "bytom Kukučínova 24, Martin", "Banská Bystrica",
    "Liptovský Mikuláš", "Spoločnosť Novák", "Okresný súd Žilina", "zmluva o dielo", "peter horváth",
    "Námestie Andreja Hlinku", "Námestie A. Hlinku", "Univerzita Mateja Bela", "Müller & Dikoš",
    "Peter Dravník, s.r.o.", "Slovak Telekom", "Okresný súd Martin", "v Martine", "nar. XX. XX. XXXX, bytom XXX XX", "Ahoj",
    "Cenová ponuka", "Bytová jednotka",
])
def test_not_names(font, text):
    assert marked(font, text) == []


def test_id_only_build_marks_the_same_identifiers(font):
    ids = Detector("zataino-sans-sk-ids")
    text = "Peter Horváth, r. č. 850101/1002, IČO: 00603481, tel. 0905 123 456, jan.williams@x.sk"
    assert ids.spans(text) == [s for s in font.spans(text) if s[2] == "id"]


@pytest.mark.parametrize("text, expected", [
    ("Volám sa John Smith.", ["John Smith"]),
    ("S pozdravom, John Smith", ["John Smith"]),
    ("Mama Eva a otec Jozef.", ["Eva", "Jozef"]),
    ("Martin býva v meste Martin.", ["Martin"]),
    ("Kúpna Zmluva, nar.", []),
    ("na ulici M. R. Štefánika", []),
])
def test_everyday_sentences(font, text, expected):
    assert marked(font, text) == expected


# What an outside reading of build 4 found.
@pytest.mark.parametrize("text, expected", [
    ("Stretnutie 02.10.2026 10:00 v zasadačke, 02/12/2024 15:30.", []),
    ("Telefón 24.12.2026 14:30 neprijatý hovor", []),
    ("Tržby stúpli o +1 250 000 000 korún", []),
    ("Predám iPhone SE 128 GB, kartu SD 128GB a notebook HP 250 GB", []),
    ("Cestujem z Martina do Popradu.", []),
    ("Milý Tomáš, ďakujem.", ["Tomáš"]),
    ("Zavolal Novák.", ["Novák"]),
    ("Doktor povedal, že každý Slovák má Maslo.", []),
    ("ján.novák@firma.sk a lukáš.kováč@firma.sk", ["ján.novák@firma.sk", "lukáš.kováč@firma.sk"]),
    ("Narodil som sa 12. 3. 1985 v Nitre.", ["12. 3. 1985"]),
    ("Dátum narodenia: 12.3.85", ["12.3.85"]),
    ("Faktúra č. 0220240015, variabilný symbol: 0520240012, faktúra č. 2020372596", []),
    ("moje číslo 0905 123 456", ["0905 123 456"]),
    ("0905 123 456 0911 222 333", ["0905 123 456", "0911 222 333"]),
    ("+48 600 700 800 10-16 h, +43 1 234 56 78, +36 1 234 5678", ["+48 600 700 800", "+43 1 234 56 78", "+36 1 234 5678"]),
    ("Tel. (02) 5441 2233", ["(02) 5441 2233"]),
    ("OP č. EA123456, občiansky preukaz číslo EA 123 456", ["EA123456", "EA 123 456"]),
    ("IČO - 12345678, rodné číslo je 850101-1003", ["12345678", "850101-1003"]),
    ("Pošlite to na SK12 1234 1234 1234 1234 1234.", ["SK12 1234 1234 1234 1234 1234"]),  # an IBAN by its shape
    ("DE89 3704 0044 0532 0130 00, AT611904300234573201", ["DE89 3704 0044 0532 0130 00", "AT611904300234573201"]),
    ("Uhraďte účet 12/2024, č. 19/0100", []),
    ("Karel IV. bol cisár.", ["Karel"]),
    ("Ahoj Zuzka, volal Jožo.", ["Zuzka", "Jožo"]),
])
def test_review(font, text, expected):
    assert marked(font, text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Rozpočet činí 720 000 000 korun, 730 123 456 EUR.", []),
    ("Zavolej mi na 777123456, prosím.", ["777123456"]),
    ("Můj telefon je 603456789, volejte 224 123 456.", ["603456789", "224 123 456"]),
    ("Tel. 777 123 456 10-16 hod", ["777 123 456"]),
    ("Cestuji z Brna do Prahy. Opava je v Česku.", []),
    ("Koupil jsem Rohlík a Máslo. Hezký den!", []),
    ("Přišel Novák.", ["Novák"]),
    ("Narodil jsem se 12. 3. 1985 v Brně.", ["12. 3. 1985"]),
    ("SPZ 1AB2345, číslo pasu: 12345678", ["1AB2345", "12345678"]),
])
def test_czech_review(czech, text, expected):
    assert marked(czech, text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Musíme ísť do mesta Hurbanovo.", ["Hurbanovo"]),
    ("Bývam v Hurbanove a robím v Komárne.", ["Hurbanove", "Komárne"]),
    ("Hlavná 12, 947 01 Hurbanovo", ["Hlavná 12, 947 01 Hurbanovo"]),
    ("bytom Kukučínova 24, Martin", ["Kukučínova 24, Martin"]),
    ("Býva v Martine.", ["Martine"]),
    ("Martin býva v meste Martin.", ["Martin"]),
    ("Martin prišiel domov.", []),  # a first name
    ("ul. Štefánikova 12", ["Štefánikova 12"]),
    ("Ulica Maxima Gorkého 5", ["Ulica Maxima Gorkého 5"]),
    ("Námestie slobody 12, 811 06 Bratislava", ["Námestie slobody 12, 811 06 Bratislava"]),
    ("Prievozská 2/A, Bratislava 821 09, IČO", ["Prievozská 2/A, Bratislava 821 09"]),
    ("bytom 1. mája 34, Nitra", ["1. mája 34, Nitra"]),
    ("Liptovský Mikuláš a Banská Bystrica", ["Liptovský Mikuláš", "Banská Bystrica"]),
    ("Okresný súd Žilina, Krajský súd v Banskej Bystrici", []),  # the town of a court
    ("Na ulici. Poukázal na to.", []),
    ("Faktúra 12, Zákon č. 40/1964, Príloha 3", []),
    ("dňa 1. mája 2024 a 17. novembra 1989", []),
    ("I. ÚS 119/2012, tr. zákona č. 140/1961", []),
    ("Suma 811 08 eur, spolu 12 500 Sk", []),
])
def test_addresses(font, text, expected):
    assert addresses(font, text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Cestuji z Brna do Prahy. Opava je v Česku.", ["Brna", "Prahy", "Opava"]),
    ("Pernštejnské náměstí č. 1", ["Pernštejnské náměstí č. 1"]),
    ("Lipová 45/52, 110 00 Praha", ["Lipová 45/52, 110 00 Praha"]),
    ("Narozen v Brně.", ["Brně"]),
    ("Most přes řeku. Písek na hřiště.", []),
    ("Krajský soud v Hradci Králové", []),
])
def test_czech_addresses(czech, text, expected):
    assert addresses(czech, text) == expected


def test_text_is_never_changed(font):
    """One glyph per character, normal glyphs or highlighted ones, at the same width."""
    alphabet = "aáčďžZŽŠKSOJ 0123456789 /.-:+@,\u00a0ěřß€„“()*"
    words = ["Ján", "Nováková", "Ing.", "SK31", "0905", "IČO:", "RČ", "ECLI:SK:", "x@y.sk", "ul.", "850101/1002"]
    pick = random.Random(7)
    for _ in range(3000):
        text = " ".join(pick.choice(words) if pick.random() < 0.5 else "".join(pick.choices(alphabet, k=pick.randint(1, 9)))
                        for _ in range(pick.randint(1, 8)))
        off = font.glyphs(text, {"rlig": False})
        on = [g for g in font.glyphs(text) if not g[0].startswith(("left.", "right."))]
        assert [c for _, c in on] == [c for _, c in off]
        assert [n.removesuffix(".id").removesuffix(".nm").removesuffix(".ad") for n, _ in on] == [n for n, _ in off], text


def test_redaction_covers_everything_highlighted(font):
    text = "Peter Horváth, 850101/1002, jan@x.sk"
    on = font.glyphs(text)
    covered = font.glyphs(text, {"ss01": True})
    assert len(on) == len(covered) == len(text) + 6  # three marks, two rounded ends each
    for (name, _), (cover, _) in zip(on, covered):
        assert cover.startswith("cover.") == name.endswith((".id", ".nm"))
        assert cover.endswith(".cover") == name.startswith(("left.", "right."))


@pytest.mark.parametrize("code", ["sk", "cz"])
def test_detector_measures_what_the_font_marks(code):
    import io

    import uharfbuzz as hb
    from fontTools.ttLib import TTFont

    from piifont.detect import BUILD

    web = TTFont(BUILD / f"zataino-sans-{code}-detector.woff2")
    web.flavor, raw = None, io.BytesIO()
    web.save(raw)
    text = "Volal Peter Horváth, tel. 0905 123 456, jan@priklad.sk, a potom odišiel."
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.direction, buffer.script, buffer.language = "ltr", "latn", "sk"
    hb.shape(hb.Font(hb.Face(raw.getvalue())), buffer)
    width = [0] * len(text)
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        width[info.cluster] += position.x_advance
    expected = [64] * len(text)
    for start, end, kind in Detector(f"zataino-sans-{code}").spans(text):
        expected[start:end] = [{"id": 128, "nm": 192, "ad": 256}[kind]] * (end - start)
    assert width == expected


# From the review before 0.1: what must not be called a person, and values that were covered only in part.
GROUP_WORDS = {
    "sk": "Žid Židia Židov Židom Žida Róm Rómovia Cigán Cigánom Cigánka Moslim Kresťan Kresťania Katolík Černoch Maďari Nemec "
          "Rusi Ukrajinci Vietnamec Poliaci Čechov Slovák Komunista Fašisti Ateista Homosexuál Lesba Migranti".split(),
    "cz": "Žid Židé Židů Židům Žida Rom Romové Romů Cikán Cikánům Cikánka Muslimové Křesťan Křesťané Katolík Černoch Maďaři Němci "
          "Rusové Ukrajinec Vietnamci Poláci Čechů Slovák Komunisté Fašista Ateista Homosexuál Lesba Migranti".split(),
}
FRAMES = {"sk": ["{} prišiel do mesta.", "Včera {} odišiel.", "Napísal o tom {}.", "Diskusia: {}", "Pre {} je to urážka.", "{} a pes"],
          "cz": ["{} přišel do města.", "Včera {} odešel.", "Napsal o tom {}.", "Diskuse: {}", "Pro {} je to urážka.", "{} a pes"]}


@pytest.mark.parametrize("code", ["sk", "cz"])
@pytest.mark.parametrize("suffix", ["", "-rules"])
def test_groups_of_people_are_no_person(code, suffix):
    font = Detector(f"zataino-sans-{code}{suffix}")
    wrong = [line for word in GROUP_WORDS[code] for line in (f.format(word) for f in FRAMES[code]) if font.spans(line)]
    assert not wrong


@pytest.mark.parametrize("code, text, expected", [
    ("cz", "Zákazník Vojtěch Němec podepsal.", ["Vojtěch Němec"]),
    ("sk", "Zavolaj Petrovi Slovákovi.", ["Petrovi Slovákovi"]),
    ("cz", "Kopii přebírá Lukáš Medvěd.", ["Lukáš Medvěd"]), ("cz", "Jana Malá, roz. Veselá", ["Jana Malá", "Veselá"]),
    ("cz", "Láska prochází žaludkem.", []), ("cz", "Vláda ve středu schválila rozpočet.", []),
    ("cz", "Kapusta je zdravá.", []), ("cz", "Pevná vůle je důležitá.", []), ("cz", "Dostal jsem dopis.", []),
    ("cz", "Popelka ztratila střevíček.", []), ("sk", "Studená vojna sa skončila.", []),
    ("cz", "Pane Bože, pomoz mi!", []), ("cz", "Jmenuji se Nikdo.", []), ("sk", "Meno: Neuvedené", []),
    ("sk", "Obchodné meno: Slovenský podnik", []), ("cz", "Přítomni: Novák, Kovář, Svoboda, Horáková",
                                                    ["Novák", "Kovář", "Svoboda", "Horáková"]),
])
def test_ordinary_words(code, text, expected):
    assert marked(Detector(f"zataino-sans-{code}"), text) == expected


@pytest.mark.parametrize("code, text, expected", [
    ("sk", "Peter Dravník 24 rokov", ["Peter Dravník"]), ("sk", "Jana Malá 19", ["Jana Malá"]),
    ("sk", "Eva Dravníková 1985", ["Eva Dravníková"]), ("cz", "1. Petr Dravník 45,20", ["Petr Dravník"]),
    ("cz", "Marie Dravníková 35 let", ["Marie Dravníková"]), ("cz", "Volal Jan Dravník 5 krát.", ["Jan Dravník"]),
    ("sk", "J. Novák a M.Nováková", ["J. Novák", "M.Nováková"]),
    ("sk", "Petra Bezruča 24", []), ("cz", "Boženy Němcové 12", []),
])
def test_a_number_after_a_name(code, text, expected):
    assert marked(Detector(f"zataino-sans-{code}"), text) == expected


@pytest.mark.parametrize("code, text", [
    ("cz", "Praha 5"), ("cz", "Lipová 12, Praha 5"), ("cz", "Lipová 12, 150 00 Praha 5 - Smíchov"), ("cz", "Ostrava-Poruba"),
    ("sk", "Dolná Lehota 112, 027 41 Dolná Lehota"), ("sk", "Horná Streda 5, 916 24 Horná Streda"),
    ("sk", "Hlavná 7-9, Senica"), ("sk", "Hlavná 12, byt 4, 040 01 Košice"), ("sk", "Zuberec č. d. 214"),
    ("cz", "Karlových Varech"), ("cz", "Mladé Boleslavi"), ("cz", "Frýdku-Místku"), ("cz", "Břeclavi"), ("cz", "Havlíčkově Brodě"),
    ("sk", "Prievidzi"), ("sk", "Malackách"), ("sk", "Partizánskom"), ("sk", "Spišskej Novej Vsi"), ("sk", "Žiari nad Hronom"),
])
def test_whole_addresses(code, text):
    assert addresses(Detector(f"zataino-sans-{code}"), text) == [text]


@pytest.mark.parametrize("code, text, expected", [
    ("sk", "Býva v obci Zuberec 214.", ["Zuberec 214"]), ("cz", "Bydlí v Praze 4.", ["Praze 4"]),
    ("cz", "V roce 2026 byla Praha 2026 plná.", ["Praha"]), ("cz", "Obvodní soud pro Prahu 1 rozhodl.", []),
    ("sk", "Ulica: Jesenná  Číslo: 14  Mesto: Košice", ["Jesenná", "14", "Košice"]),
    ("cz", "Hlavní 1;60200;Brno", ["Hlavní 1", "60200", "Brno"]), ("sk", "Dunajská 5 korún stála.", []),
])
def test_addresses_in_a_line(code, text, expected):
    assert addresses(Detector(f"zataino-sans-{code}"), text) == expected


@pytest.mark.parametrize("code, text, expected", [
    ("sk", "RČ 855312 / 9992", ["855312 / 9992"]), ("cz", "Číslo účtu: 2000145399 / 0800", ["2000145399 / 0800"]),
    ("sk", "IBAN: SK31-1200-0000-1987-4263-7541", ["SK31-1200-0000-1987-4263-7541"]), ("cz", "602.123.456", ["602.123.456"]),
    ("cz", "Prodali jsme 602 123 456 kusů.", []), ("cz", "Pevná linka 224 123 456", ["224 123 456"]),
])
def test_spaced_numbers(code, text, expected):
    assert marked(Detector(f"zataino-sans-{code}"), text) == expected


# From the two blind rounds of the 0.1 review.
SENSITIVE = {
    "sk": "Debil Idiot Kokot Buzerant Schizofrenik Alkoholik Astmatik Rómka Moslimka Lesba Vozičkár".split(),
    "cz": "Debil Idiot Kretén Magor Buzerant Schizofrenik Epileptik Mrzák Romka Muslimka Lesba Rákosník Hluchý".split(),
}


@pytest.mark.parametrize("code", ["sk", "cz"])
@pytest.mark.parametrize("suffix", ["", "-rules"])
def test_insults_and_illness_are_no_person(code, suffix):
    font = Detector(f"zataino-sans-{code}{suffix}")
    frames = ["Ten {} zase prišiel.", "Pacient {} čaká.", "Obžalovaný {} mlčal.", "Je to {}.", "{} zaparkoval."]
    assert not [line for word in SENSITIVE[code] for line in (f.format(word) for f in frames) if marked(font, line)]
    assert not [word for word in SENSITIVE[code] if marked(font, f"{word} Eva") != ["Eva"]]


@pytest.mark.parametrize("code, text, expected", [
    ("sk", "Peter Rus", ["Peter Rus"]), ("sk", "Eva Česká", ["Eva Česká"]), ("sk", "Pán Slovák prišiel.", ["Slovák"]),
    ("sk", "Obvinený Róm mlčal.", []), ("sk", "Peter nám pomohol.", ["Peter"]), ("sk", "Novák nám dal kľúče.", ["Novák"]),
    ("sk", "Starosta obce Ján Novák", ["Ján Novák"]), ("sk", "Riaditeľ školy Peter Novák", ["Peter Novák"]),
    ("sk", "Základná škola Jána Kollára", []), ("sk", "Žiačka Laura", ["Laura"]), ("sk", "Martina spí.", ["Martina"]),
    ("sk", "Manželia Novákovci", ["Novákovci"]), ("sk", "Marián B. priznal vinu.", ["Marián B"]), ("sk", "Sláva Ukrajine!", []),
    ("sk", "Trpí na Crohnovu chorobu.", []), ("sk", "Telefón: 0917 / 333 222", ["0917 / 333 222"]), ("sk", "421905123456", ["421905123456"]),
    ("sk", "19-8742637541/0900", ["19-8742637541/0900"]), ("sk", "Karta 4111 1111 1111 1111", ["4111 1111 1111 1111"]),
    ("cz", "Myslím, že Petr už spí.", ["Petr"]), ("cz", "Honza přišel domů.", ["Honza"]), ("cz", "Řekni Petrovi.", ["Petrovi"]),
    ("cz", "Byl jsem s Janou v kině.", ["Janou"]), ("cz", "Paní učitelka Krejčí", ["Krejčí"]), ("cz", "Soused Vlk", ["Vlk"]),
    ("cz", "Americká vláda jednala s Čínou.", []), ("cz", "Kuře na paprice", []), ("cz", "Jméno a příjmení: Jindřich Škoda", ["Jindřich Škoda"]),
    ("cz", "SPZ 5E63312", ["5E63312"]), ("cz", "Petr se narodil 12. 3. 1980.", ["Petr", "12. 3. 1980"]), ("cz", "Jan Novák (*15.2.1941)", ["Jan Novák", "15.2.1941"]),
])
def test_everyday_sentences(code, text, expected):
    assert marked(Detector(f"zataino-sans-{code}"), text) == expected


@pytest.mark.parametrize("code, text", [
    ("cz", "Hlavní 3 důvody, proč nekouřit"), ("cz", "Dolní 2 řádky smažte"), ("cz", "Na konci ulice zahněte doleva"),
    ("cz", "Hovězí polévka"), ("cz", "Telecí na smetaně"), ("sk", "Krátka 5 dňová dovolenka"), ("sk", "Sála 3, rad 12"),
])
def test_no_address(code, text):
    assert addresses(Detector(f"zataino-sans-{code}"), text) == []
