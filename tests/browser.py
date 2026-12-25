"""Type, edit and paste in a real browser and compare the pixels.

  python tests/browser.py <chromium executable> [sk|cz] [font suffix] [file with more lines]

Chrome keeps already shaped text while you type. A font whose rules look far ahead can
then show something else for typed text than for pasted text.
"""

import base64
import io
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TEXTS = {
    "sk": ["Volám sa Peter Horváth a bývam v Žiline.", "Zmluvu podpísala Ing. Jana Kováčová, nar. 12. 3. 1985, r. č. 855312/9992.",
           "Zavolajte na 0905 123 456 alebo napíšte na jana@firma.sk.", "Účet SK31 1200 0000 1987 4263 7541, IČO: 12345678",
           "Peter Horváth, Jana Kováčová a Ján Novák", "Auto BA123AB patrí Márii Novákovej",
           "Bytom Hlavná 12/A, 947 01 Hurbanovo, predtým Martin.", "Ulica 1. mája 34, Nitra a potom v Košiciach"],
    "cz": ["Jmenuji se Jan Novák a bydlím v Brně.", "Smlouvu podepsala Ing. Petra Dvořáková, nar. 12. 3. 1985, r. č. 855312/9992.",
           "Zavolejte na 777 123 456 nebo napište na jana@firma.cz.", "Účet 19-2000145399/0800, IČO: 12345678",
           "Petr Svoboda, Jana Nováková a Jan Novák", "Auto 1AB 2345 patří Marii Novákové",
           "Bytem Lipová 45/52, 110 00 Praha, dříve Most.", "Pernštejnské náměstí č. 1, Prostějov a pak v Brně"],
}
PAGE = """<!doctype html><meta charset=utf-8><style>
@font-face{font-family:F;src:url(data:font/woff2;base64,%s)}
*{margin:0}body{background:#fff}
textarea,div{display:block;font:24px F;width:1500px;height:44px;border:0;outline:0;padding:4px;resize:none;caret-color:transparent;white-space:pre;overflow:hidden}
</style><textarea id=a spellcheck=false></textarea><div id=b contenteditable spellcheck=false></div>"""


def shot(page, where):
    return Image.open(io.BytesIO(page.locator(where).screenshot())).convert("RGB")


def main():
    path, code, suffix = sys.argv[1], (sys.argv[2:3] or ["sk"])[0], (sys.argv[3:4] or [""])[0]
    font = base64.b64encode((ROOT / f"build/zataino-sans-{code}{suffix}.woff2").read_bytes()).decode()
    texts = TEXTS[code] + (Path(sys.argv[4]).read_text().splitlines() if len(sys.argv) > 4 else [])
    wrong = checks = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=path)
        page = browser.new_page(viewport={"width": 1520, "height": 120})
        page.set_content(PAGE % font)
        page.evaluate("document.fonts.load('24px F')")
        for where, put in (("#a", "(e,t)=>{e.value=t}"), ("#b", "(e,t)=>{e.textContent=t}")):
            box = page.locator(where)
            for text in texts:
                middle = text.index(" ") + 1
                ways = {
                    "typed": [("type", text)],
                    "typed, then a word put in and removed": [("type", text), ("Home", 1), ("ArrowRight", middle), ("type", "Eva "), ("Backspace", 4)],
                    "last letters deleted and typed again": [("type", text), ("Backspace", 6), ("type", text[-6:])],
                    "start typed last": [("type", text[middle:]), ("Home", 1), ("type", text[:middle])],
                }
                for way, steps in ways.items():
                    box.evaluate(put, "")
                    box.focus()
                    for what, value in steps:
                        if what == "type":
                            page.keyboard.type(value)
                        else:
                            for _ in range(value):
                                page.keyboard.press("Meta+ArrowLeft" if what == "Home" else what)
                    page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                    got = page.evaluate("s=>{const e=document.querySelector(s);return e.value??e.textContent}", where)
                    typed = shot(page, where)
                    page.evaluate("s=>{const e=document.querySelector(s);const c=e.cloneNode();c.id='c';c.value=e.value;if(!e.value)c.textContent=e.textContent;e.style.display='none';e.after(c)}", where)
                    fresh = shot(page, "#c")
                    page.evaluate("s=>{document.querySelector('#c').remove();document.querySelector(s).style.display=''}", where)
                    checks += 1
                    if got.replace("\u00a0", " ") != text:
                        print("the keys gave another text:", way, repr(got))
                    # A lone pixel at the end of a bar may be rounded another way; a stale mark differs by 90 levels and more.
                    box_ = ImageChops.difference(typed, fresh).point(lambda v: 255 * (v > 40)).getbbox()
                    if box_:
                        wrong += 1
                        print("DIFFERENT", where, way, repr(text), box_)
                        typed.save(ROOT / "build/typed.png"), fresh.save(ROOT / "build/fresh.png")
        print(f"{code}{suffix}: {checks} checks, {wrong} different")
        browser.close()


if __name__ == "__main__":
    main()
