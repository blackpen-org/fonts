# Zataino Sans

![Someone types a Slovak sentence with a made-up name and phone number, and the font marks both in yellow.](docs/media/zataino-sans.gif)

Zataino Sans is a font that finds personal data. It marks names, addresses, contact details and ID numbers in Slovak and Czech text while you type.
The font file does this without JavaScript, a server or a separate model.

This is a research example. We do not plan to maintain it.

> [!WARNING]
> **This is not anonymisation.** The font changes only how the text looks. The text stays underneath, and people can copy it, even under a
> black bar. The font also misses some personal data.

## Download

Both fonts, with their licence and credits, are in the [latest release](../../releases/latest). You can also take one file:

- Slovak: [zataino-sans-sk.woff2](demo/zataino-sans-sk.woff2)
- Czech: [zataino-sans-cz.woff2](demo/zataino-sans-cz.woff2)

These are web fonts. We tested them in Chromium and in Safari's engine on a Mac.

## What it marks

| Group | Data |
|---|---|
| Names | first name and surname, such as Zuzana Javorová |
| Addresses | street with a house number, postcode, town, such as Lipová 45, 949 01 Nitra |
| Contact details | phone number, email |
| Personal identifiers | birth number, date of birth, identity card, passport |
| Bank details | IBAN, bank account, payment card |
| Company numbers | IČO, DIČ, VAT number |
| Other | licence plate, court decision number (ECLI) |

## How well it works

| Version 0.1 | Slovak | Czech |
|---|---|---|
| Names, precision | 92% | 82% |
| Names, recall | 93% | 93% |
| All personal data, recall | 37% | 47% |
| Font file | 602 kB | 861 kB |

We measured precision and recall on PIIVO, our benchmark. PIIVO is a work in progress and is not public yet, so the results can change. It has 56 types of personal data, and the font looks for 15 of them.

## How it works

A font draws each character as a shape, called a glyph. A rule in the font can replace one glyph with another, depending on the glyphs around it.
The Slovak font has 7,880 such rules. They work in four steps:

1. A dictionary gives each word a class, such as first name, surname, town or ordinary word.
2. Rules read the classes and decide what is a name, an address or a number.
3. Sixty small decision trees, also written as rules, correct the decisions about names.
4. The font replaces the marked letters and digits with copies that have a coloured background.

## Try it

```bash
python3 -m http.server --directory demo
```

Then open http://localhost:8000.

To use the font on your own page, add this CSS:

```css
@font-face { font-family: "Zataino Sans SK"; src: url("zataino-sans-sk.woff2"); }
@font-palette-values --yellow {
  font-family: "Zataino Sans SK";
  override-colors: 0 #ffd83d, 1 #ffd83d, 2 #ffd83d;
}

.mark  { font-family: "Zataino Sans SK"; font-palette: --yellow; }
.cover { font-family: "Zataino Sans SK"; font-feature-settings: "ss01"; } /* black bars */
```

Without the palette, names, addresses and numbers each have their own colour.

## Build and test

```bash
uv sync
uv run python -m piifont.build               # both fonts, into build/ and demo/
uv run python -m piifont.build --names none  # numbers and contacts only
uv run python -m piifont.build --names rules # without the decision trees
uv run pytest                                # needs all three builds
```

The scripts that made the word lists and trained the trees need our private texts, so you cannot run them. Their results are in `data/`.

## Licence and credits

- **Fonts:** [SIL Open Font License 1.1](demo/LICENSE-Inter.txt). Zataino Sans is based on [Inter](https://github.com/rsms/inter).
- **Name and address lists**, in `data/` and inside the fonts: from public registers, CC BY 4.0 or CC0. If you share the fonts or the lists, keep the
  [credits](demo/SOURCES.txt).
- **Code:** [MIT](LICENSE).
