import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import build as B

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
F = "file:///" + os.path.join(ROOT, "assets/fonts").replace("\\", "/") + "/"
FONTS = "".join(
    f"@font-face{{font-family:{fam};font-weight:{w};src:url({F}{file}-{sub}-{w}-normal.woff2);unicode-range:{rng}}}"
    for fam, file, ws in (("CG", "cormorant-garamond", (700,)), ("MR", "manrope", (400, 700)))
    for w in ws
    for sub, rng in (("cyrillic", "U+0400-04FF,U+2116"), ("latin", "U+0000-00FF,U+2000-206F")))
CSS = FONTS + """*{margin:0;box-sizing:border-box}body{width:1000px;height:1500px;overflow:hidden;font-family:MR,sans-serif;color:#efe9ff;background:radial-gradient(900px 900px at 50% 45%,#2b1f55,#1b1430 60%,#120d1f);position:relative}
.fr{position:absolute;inset:20px;border:2px solid #e8c27a66;border-radius:26px}.in{position:absolute;inset:70px 70px 60px}
.eb{font-size:30px;color:#a98cff;font-weight:700}h1{font:700 88px/1.02 CG,serif;color:#e8c27a;margin:10px 0 8px}.sub{font-size:34px;color:#c9bff0}
.g{display:grid;gap:26px;margin-top:44px;text-align:center;font-size:29px;line-height:1.25}.g3{grid-template-columns:repeat(3,1fr)}.g2{grid-template-columns:repeat(2,1fr)}
.c{border:2px solid #3a2f5c;border-radius:16px;background:#1d1634;padding:14px;margin-bottom:12px}.c svg{display:block;margin:auto}.g3 svg{height:350px}.g2 svg{height:360px}
.big svg{display:block;margin:34px auto 20px;height:800px}.lg{display:flex;justify-content:center;gap:34px;font-size:31px}.lg i{display:inline-block;width:34px;height:8px;border-radius:4px;margin-right:10px;vertical-align:middle}
.no{text-align:center;font-size:36px;color:#e8c27a;margin-top:26px}.ft{position:absolute;bottom:0;left:0;font-size:33px;color:#c9bff0}.ft b{color:#f5dca8;margin-right:16px}"""
GOLD = "#e8c27a"
LIFE, HEAD, HEART = "M70 131 C84 140 90 160 82 189", "M68.18 132.82 C83 132.82 98.96 137.95 111.5 152.2", "M125.18 130.54 C108 125 88 123 81.6 107"
PALE = {"zhizni": LIFE, "golovy": HEAD, "serdca": HEART}

COVER_CSS = """body{width:1200px;height:630px}.fr{inset:16px}.in{inset:48px 56px 44px}.eb{font-size:24px}h1{font-size:64px;margin:4px 0 2px}.sub{font-size:26px}
.g{display:flex;justify-content:center;gap:14px;margin-top:22px;font-size:20px;line-height:1.2}.g>div{width:170px}.g2>div{width:180px}.g2{gap:40px}.c{padding:8px;margin-bottom:8px}.g svg,.g2 svg,.g3 svg{height:236px;max-width:100%}.ft{left:auto;right:0;font-size:25px}"""


def hand(paths, pale=()):
    bg = "".join(f'<path d="{PALE[k]}" stroke="#7a68b8" stroke-width="2" opacity=".6"/>' for k in pale)
    fg = "".join(f'<path d="{d}" stroke="{c}" stroke-width="4"/>' for d, c in paths)
    return (f'<svg viewBox="34 40 96 156" fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{B.PALM_HAND}" stroke="#efe9ff" stroke-width="1.7" opacity=".85"/>{bg}{fg}</svg>')


def grid(title, sub, cells, pale, cols=3):
    items = "".join(f'<div><div class="c">{hand([(d, GOLD) for d in ds], pale)}</div>{label}</div>' for label, ds in cells)
    return f'<div class="eb">Хиромантия</div><h1>{title}</h1><div class="sub">{sub}</div><div class="g g{cols}">{items}</div>'


def big(title, sub, on, note):
    names = {"liniya-zhizni": "жизни", "liniya-golovy": "головы", "liniya-serdca": "сердца", "liniya-sudby": "судьбы"}
    d = {k: B.PALM_SVG_PATHS[k].split('"')[1] for k in names}
    svg = hand([(d[k], B.PALM_COLORS[k] + ("" if k in on else "40")) for k in sorted(names, key=lambda k: k in on)])
    legend = "".join(f'<span><i style="background:{B.PALM_COLORS[k]}"></i>{n}</span>' for k, n in names.items()) if len(on) > 1 else ""
    return f'<div class="eb">Хиромантия</div><h1>{title}</h1><div class="sub">{sub}</div><div class="big">{svg}</div><div class="lg">{legend}</div><div class="no">{note}</div>'


SIX = "6 вариантов и что они значат"
FATE = "M97 189.8 C96.5 166 93 142 90 113"
GOLOVA = [
    ("Длинная", ["M68.2 132.8 C88 133 108 138 122 147"]), ("Короткая", ["M68.2 132.8 C76 133 84 134.5 90 137"]),
    ("Прямая", ["M68.2 133 L116 135"]), ("Вниз к запястью", ["M68.2 132.8 C88 134 104 146 110 170"]),
    ("Вместе с линией жизни", ["M70 131 C84 133 98 138 111 148"]), ("Отдельно от линии жизни", ["M69 122 C84 127 98 134 112 145"])]
SUDBA = [
    ("Чёткая", [FATE]), ("Нет линии", []), ("От линии жизни", ["M86.5 169 C91 152 91 132 90 113"]),
    ("От ребра ладони", ["M113 180 C104 162 93 140 90 113"]),
    ("Прерывистая", ["M97 189.8 C96.8 182 96.2 175 95.6 168", "M95 160 C94 151 93 144 92.3 137", "M91.6 129 L90 113"]),
    ("С середины ладони", ["M93.4 146 C92.4 136 91 124 90 113"])]
VILKA = [
    ("Вилка в конце", ["M125.18 130.54 C112 125 98 122 88 120", "M88 120 C82 118 77 116 74 111", "M88 120 C89 117 90 113 90 109"]),
    ("К указательному", ["M125.18 130.54 C112 125 98 123 86 121", "M86 121 C80 119 76 115 74 109", "M86 121 L70 123"]),
    ("Три ветви", ["M125.18 130.54 C112 125 98 122 88 120", "M88 120 C82 117 77 114 74 109", "M88 120 C89 117 90 113 90 109", "M88 120 L70 122"]),
    ("Раздвоение в начале", ["M81.6 107 C88 121 102 124 113 126.5", "M113 126.5 L125.2 125", "M113 126.5 L125.4 132"])]
PINS = {
    "pin-linii-na-ruke": big("Линии на руке и их значение", "Хиромантия для начинающих", list(B.PALM_SVG_PATHS)[:4], "Где искать каждую линию и что она значит"),
    "pin-liniya-zhizni": big("Линия жизни на руке", "Значение в хиромантии", ["liniya-zhizni"], "Что значит длинная, короткая, с разрывом"),
    "pin-liniya-serdca": big("Линия сердца на руке", "Значение в хиромантии", ["liniya-serdca"], "Что она говорит о чувствах"),
    "pin-liniya-golovy": grid("Линия головы", SIX, GOLOVA, ("zhizni",)),
    "pin-liniya-sudby": grid("Линия судьбы", SIX, SUDBA, ("zhizni", "golovy", "serdca")),
    "pin-liniya-braka": grid("Линия брака", "что значат чёрточки под мизинцем", [
        ("Одна чёткая", ["M125.4 119 L116 119"]), ("Несколько", ["M125.3 115.5 L117 115.5", "M125.4 120 L116 120", "M125.5 124.5 L117 124.5"]),
        ("Длинная", ["M125.4 119 L107 119"]), ("Короткая", ["M125.4 119 L121 119"]),
        ("Вверх", ["M125.4 121 C121 120.5 118 118 116 113"]), ("Раздвоенная", ["M125.4 119 L119 119", "M119 119 L113.5 115.5", "M119 119 L113.5 122.5"])], ("golovy", "serdca")),
    "pin-razdvoennaya-liniya-serdca": grid("Раздвоенная линия сердца", "4 варианта вилки и что они значат", VILKA, ("zhizni", "golovy"), 2),
}
COVERS = {
    "tt-liniya-golovy": grid("Линия головы: 6 вариантов", "что она говорит о стиле мышления", GOLOVA, ("zhizni",)),
    "tt-liniya-sudby": grid("Линия судьбы: 6 вариантов", "что значит, если её нет или она прерывается", SUDBA, ("zhizni", "golovy", "serdca")),
    "tt-razdvoennaya-liniya-serdca": grid("Раздвоенная линия сердца", "что значит вилка на конце и в начале линии", VILKA, ("zhizni", "golovy"), 2),
}

if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--allow-file-access-from-files"])
        pg = b.new_page()
        tmp = os.path.join(ROOT, "_src", "_tmp.html")
        jobs = [("pins", k, v, CSS, (1000, 1500)) for k, v in PINS.items()]
        jobs += [("teletype", k, v, CSS + COVER_CSS, (1200, 630)) for k, v in COVERS.items()]
        for folder, name, body, css, (w, h) in jobs:
            pg.set_viewport_size({"width": w, "height": h})
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(f'<meta charset=utf-8><style>{css}</style><div class="fr"></div><div class="in">{body}<div class="ft"><b>MyLineLife</b>mylinelife.ru</div></div>')
            pg.goto("file:///" + tmp.replace("\\", "/"))
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=os.path.join(ROOT, "assets", folder, name + ".jpg"), type="jpeg", quality=90)
        b.close()
        os.remove(tmp)
