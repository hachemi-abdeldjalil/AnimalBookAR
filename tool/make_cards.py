#!/usr/bin/env python3
"""Yalla Book card packs: one A6 card per book page, for a print shop.

The front of each card is the very page the app recognises, scaled to A6 (A6 has the
same shape as A4, and the camera works at any size), so the packs need no app change.

For each book, in book/cards/<book>/:
  <book>-cards-CMYK.pdf   one card per page, front then back: a "how to play" card,
                          one card per item, a credits card. A6 trim + 3 mm bleed + crop marks.
  <book>-box-CMYK.pdf     tuck box for the deck on A3: page 1 artwork, page 2 dieline
                          (cut = solid, fold = dashed)
  <book>-home-test.pdf    A4, 4 card fronts per sheet (then the backs, mirrored for
                          double-sided printing), to test with the app before paying a printer
  <book>-preview.jpg      a few fronts and backs, and the flat box
and book/cards/CARD-SPECS.md for the print shop.

    python3 tool/make_cards.py [--only=animals]
Run tool/make_pages.py --book=<id> --print300 first.
"""
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_print as mp  # noqa: E402
import make_printshop as ps  # noqa: E402

ROOT = mp.ROOT
AR = mp.AR
OUT = ROOT / "book" / "cards"
ONLY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), "")
E = html.escape

CW, CH, BLEED, SLUG = 105, 148, 3, 6          # A6 card, mm
PW, PH = CW + 2 * SLUG, CH + 2 * SLUG          # PDF page per card
CARD_MM = 0.45                                 # one 350 g laminated card
BOX_W, BOX_H = CW + 3, CH + 3                  # inside of the box: a little play around the deck
TUCK, GLUE = 16, 12                            # tuck flap and glue flap
A3W, A3H, BOX_SLUG = 420, 297, 10

ICON = (ROOT / "app" / "assets" / "brand" / "app_icon.png").as_uri()

CSS = f"""
@page {{ size: {PW}mm {PH}mm; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: "Avenir Next", "Helvetica Neue", Arial, sans-serif; color: #2b2118; }}
.ar {{ font-family: "Geeza Pro", "Al Bayan", sans-serif; direction: rtl; }}
.sheet {{ width: {PW}mm; height: {PH}mm; position: relative; overflow: hidden; background: #fff; page-break-after: always; }}
.bleed {{ position: absolute; left: {SLUG - BLEED}mm; top: {SLUG - BLEED}mm; width: {CW + 2 * BLEED}mm;
  height: {CH + 2 * BLEED}mm; overflow: hidden; }}
.trim {{ position: absolute; left: {BLEED}mm; top: {BLEED}mm; width: {CW}mm; height: {CH}mm; }}
.mark {{ position: absolute; background: #000; }}
.slug {{ position: absolute; left: 0; right: 0; bottom: 1.2mm; text-align: center; font-size: 4.5pt; }}
.dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,.13) 1.3px, transparent 1.3px);
  background-size: 5mm 5mm; }}
/* card back */
.back {{ background: linear-gradient(160deg, var(--light), var(--c) 55%, var(--dark)); color: #fff; }}
.back .trim {{ display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 14mm 6mm 22mm; text-align: center; }}
.back .brand {{ position: absolute; top: 6mm; left: 0; right: 0; justify-content: center; display: flex; align-items: center; gap: 2mm; font-weight: 800; font-size: 8pt; letter-spacing: 1.5px; }}
.back .brand img {{ width: 8mm; height: 8mm; border-radius: 2mm; }}
.back .disc {{ width: 62mm; height: 62mm; border-radius: 50%; background: rgba(255,255,255,.94);
  display: flex; align-items: center; justify-content: center; }}
.back .disc img {{ width: 46mm; height: 46mm; object-fit: contain; }}
.back .en {{ margin-top: 6mm; font-size: 21pt; font-weight: 900; line-height: 1.05; }}
.back .fr {{ font-size: 12pt; font-weight: 700; margin-top: 1mm; opacity: .95; }}
.back .arn {{ font-size: 15pt; font-weight: 700; margin-top: .5mm; }}
.back .scan {{ position: absolute; left: 6mm; right: 6mm; bottom: 7mm; background: rgba(255,255,255,.95); color: var(--dark);
  border-radius: 3mm; padding: 1.8mm 2mm; font-size: 7pt; font-weight: 700; line-height: 1.3; }}
.back .num {{ position: absolute; top: 5mm; right: 5mm; background: #fff; color: var(--dark); border-radius: 2mm;
  padding: .6mm 1.6mm; font-size: 7.5pt; font-weight: 900; }}
/* info cards (how to play, credits) */
.info {{ background: #fffaf0; }}
.info .trim {{ padding: 8mm 7mm; font-size: 8.4pt; line-height: 1.4; }}
.info h2 {{ font-size: 17pt; font-weight: 900; color: var(--c); line-height: 1.1; }}
.info h2 small {{ display: block; font-size: 8pt; color: #7a6a5c; font-weight: 700; margin-top: .8mm; }}
.info .step {{ display: flex; gap: 3mm; align-items: center; margin-top: 4mm; background: #fff; border: .4mm solid var(--soft);
  border-radius: 2.5mm; padding: 3mm 2.5mm; }}
.info .step b.n {{ flex: none; width: 7mm; height: 7mm; border-radius: 50%; background: var(--c); color: #fff;
  display: flex; align-items: center; justify-content: center; font-size: 9pt; }}
.info .step .t {{ font-weight: 800; font-size: 9.5pt; }}
.info .games {{ margin-top: 5mm; }}
.info .games div {{ margin-top: 2mm; }}
.info .credits p {{ font-size: 6.4pt; line-height: 1.25; margin-top: .6mm; }}
.info .logo {{ position: absolute; right: 6mm; top: 6mm; width: 10mm; height: 10mm; border-radius: 2.5mm; }}
"""


def sheet(cls, inner, slug, style=""):
    return (f'<section class="sheet"><div class="bleed {cls}" style="{style}"><div class="trim">{inner}</div></div>'
            f'{ps.marks(SLUG, CW, CH, BLEED)}<div class="slug">{E(slug)}</div></section>')


def card_back(book, it, n, total):
    return f"""<div class="dots"></div><div class="num">{n} / {total}</div>
<div class="brand"><img src="{ICON}">YALLA BOOK</div>
<div class="disc"><img src="{mp.sticker(book, it)}"></div>
<div class="en">{E(it['en'])}</div><div class="fr">{E(it['fr'])}</div><div class="arn ar">{E(it['ar'])}</div>
<div class="scan">Scan the other side with the free Yalla Book app!<br>Scanne l'autre face avec l'appli ·
<span class="ar">امسح الوجه الآخر بالتطبيق</span></div>"""


def plain_back(book, title_en, title_fr, title_ar):
    return f"""<div class="dots"></div>
<div class="brand"><img src="{ICON}">YALLA BOOK</div>
<div class="disc"><img src="{ICON}" style="border-radius:9mm"></div>
<div class="en">{E(title_en)}</div><div class="fr">{E(title_fr)}</div><div class="arn ar">{E(title_ar)}</div>
<div class="scan">{E(ps.SITE.replace('https://', ''))}</div>"""


def howto_card(book, items):
    first = items[0]
    return f"""<img class="logo" src="{ICON}">
<h2>How to play<small>Comment jouer · <span class="ar">كيف تلعب</span></small></h2>
<div class="step"><b class="n">1</b><div><div class="t">Get the free app</div>Yalla Book on Google Play ·
Appli gratuite · <span class="ar">تطبيق مجاني</span></div></div>
<div class="step"><b class="n">2</b><div><div class="t">Open “{E(book['en'])}”</div>Ouvre « {E(book['fr'])} » ·
<span class="ar">افتح «{E(book['ar'])}»</span></div></div>
<div class="step"><b class="n">3</b><div><div class="t">Point at a card</div>The picture side, flat, in good light.
Vise une carte. · <span class="ar">وجّه الكاميرا نحو بطاقة.</span></div></div>
<div class="games"><b>Games with the cards · Jeux · <span class="ar">ألعاب</span></b>
<div>🔎 <b>Find it:</b> spread the cards, the app says a name, find the card and scan it.</div>
<div>🧠 <b>Memory:</b> the app's memory game, then find each card on the table.</div>
<div>⭐ <b>Collect:</b> scan every card to fill the map and win the stars.</div></div>
<p style="margin-top:2.5mm">Start with card 1: {E(first['en'])}. · Commence par la carte 1.</p>"""


def credits_card(book, items, credits):
    lines = []
    for it in items:
        c = credits.get(f"{it.get('photo', it['id'])}_photo")
        if c:
            lines.append(f"<p><b>{E(it['en'])}</b>: {E(c['artist'])}, {E(c['license'])}, Wikimedia Commons</p>")
    body = ("".join(lines) if lines else "<p>All pictures and 3D models were made for Yalla Book.</p>")
    return f"""<img class="logo" src="{ICON}">
<h2>Credits<small>Crédits · <span class="ar">الحقوق</span></small></h2>
<div class="credits">{body}</div>
<p style="margin-top:2mm;font-size:6pt">Photos under Creative Commons licences (CC BY / CC BY-SA). 3D models, drawings and
layout: Yalla Book. © {ps.YEAR} Synapexa · {E(ps.CONTACT)} · {E(ps.SITE)}</p>"""


# ---- the tuck box -------------------------------------------------------------------------------------------

def box_geometry(n_cards):
    d = round(n_cards * CARD_MM + 3, 1)  # depth: the deck plus a little room
    w, h = BOX_W, BOX_H
    xs = [0, GLUE, GLUE + w, GLUE + w + d, GLUE + 2 * w + d, GLUE + 2 * w + 2 * d]  # glue | back | side | front | side
    top = d + TUCK                      # lid + tuck flap above the body
    flat_w, flat_h = xs[-1], top + h + d + TUCK
    ox = (A3W - flat_w) / 2
    oy = (A3H - flat_h) / 2
    return d, w, h, xs, top, flat_w, flat_h, ox, oy


def box_svg(n_cards, art=False):
    """Dieline (cut solid, fold dashed). Reverse tuck end: top lid on the back panel, bottom lid on the front."""
    d, w, h, xs, top, fw, fh, ox, oy = box_geometry(n_cards)
    X = lambda v: ox + v  # noqa: E731
    Y = lambda v: oy + v  # noqa: E731
    cut, fold = [], []
    yb0, yb1 = top, top + h  # body top and bottom
    # glue flap (tapered)
    cut.append(f"M{X(xs[1])},{Y(yb0)} L{X(0)},{Y(yb0 + 6)} L{X(0)},{Y(yb1 - 6)} L{X(xs[1])},{Y(yb1)}")
    # top: lid + tuck on the back panel
    cut.append(f"M{X(xs[1])},{Y(yb0)} L{X(xs[1])},{Y(d)} Q{X(xs[1])},{Y(0)} {X(xs[1] + 8)},{Y(0)} "
               f"L{X(xs[2] - 8)},{Y(0)} Q{X(xs[2])},{Y(0)} {X(xs[2])},{Y(d)} L{X(xs[2])},{Y(yb0)}")
    fold.append(f"M{X(xs[1])},{Y(d)} L{X(xs[2])},{Y(d)}")
    # top dust flaps on the two sides
    for a, b in ((xs[2], xs[3]), (xs[4], xs[5])):
        cut.append(f"M{X(a)},{Y(yb0)} L{X(a + 1)},{Y(yb0 - d + 2)} L{X(b - 1)},{Y(yb0 - d + 2)} L{X(b)},{Y(yb0)}")
    cut.append(f"M{X(xs[3])},{Y(yb0)} L{X(xs[4])},{Y(yb0)}")  # top edge of the front panel
    # bottom: lid + tuck on the front panel
    cut.append(f"M{X(xs[3])},{Y(yb1)} L{X(xs[3])},{Y(yb1 + d)} Q{X(xs[3])},{Y(fh)} {X(xs[3] + 8)},{Y(fh)} "
               f"L{X(xs[4] - 8)},{Y(fh)} Q{X(xs[4])},{Y(fh)} {X(xs[4])},{Y(yb1 + d)} L{X(xs[4])},{Y(yb1)}")
    fold.append(f"M{X(xs[3])},{Y(yb1 + d)} L{X(xs[4])},{Y(yb1 + d)}")
    for a, b in ((xs[2], xs[3]), (xs[4], xs[5])):
        cut.append(f"M{X(a)},{Y(yb1)} L{X(a + 1)},{Y(yb1 + d - 2)} L{X(b - 1)},{Y(yb1 + d - 2)} L{X(b)},{Y(yb1)}")
    cut.append(f"M{X(xs[1])},{Y(yb1)} L{X(xs[2])},{Y(yb1)}")  # bottom edge of the back panel
    cut.append(f"M{X(xs[5])},{Y(yb0)} L{X(xs[5])},{Y(yb1)}")  # right edge
    # folds between panels and where lids/flaps meet the body
    for x in xs[1:5]:
        fold.append(f"M{X(x)},{Y(yb0)} L{X(x)},{Y(yb1)}")
    fold.append(f"M{X(xs[1])},{Y(yb0)} L{X(xs[2])},{Y(yb0)}")
    fold.append(f"M{X(xs[3])},{Y(yb1)} L{X(xs[4])},{Y(yb1)}")
    for a, b in ((xs[2], xs[3]), (xs[4], xs[5])):
        fold.append(f"M{X(a)},{Y(yb0)} L{X(b)},{Y(yb0)}")
        fold.append(f"M{X(a)},{Y(yb1)} L{X(b)},{Y(yb1)}")
    colour = "#ec008c"
    paths = "".join(f'<path d="{p}" fill="none" stroke="{colour}" stroke-width="0.3"/>' for p in cut)
    paths += "".join(f'<path d="{p}" fill="none" stroke="{colour}" stroke-width="0.3" stroke-dasharray="2 1.5"/>'
                     for p in fold)
    return (f'<svg width="{A3W}mm" height="{A3H}mm" viewBox="0 0 {A3W} {A3H}" '
            f'style="position:absolute;left:0;top:0">{paths}</svg>')


def box_art(book, items, n_cards, qr):
    d, w, h, xs, top, fw, fh, ox, oy = box_geometry(n_cards)
    en, fr, ar, icon = mp.THEME[book["kind"]]
    b = 3  # bleed around every printed area

    def panel(x, y, pw, phh, inner, extra=""):
        return (f'<div class="panel" style="left:{ox + x - b}mm;top:{oy + y - b}mm;width:{pw + 2 * b}mm;'
                f'height:{phh + 2 * b}mm;{extra}"><div style="position:absolute;left:{b}mm;top:{b}mm;width:{pw}mm;'
                f'height:{phh}mm">{inner}</div></div>')

    stickers = "".join(f'<img src="{mp.sticker(book, it)}">' for it in items[:6])
    front = f"""<div class="dots"></div>
<div class="bb"><img src="{ICON}">YALLA BOOK</div>
<div class="bt">{E(book['en'])}</div><div class="bs">{E(book['fr'])} · <span class="ar">{E(book['ar'])}</span></div>
<div class="bstick">{stickers}</div>
<div class="bcount">{n_cards} cards · cartes · <span class="ar">بطاقة</span></div>
<div class="bfree">Free 3D app · Appli 3D gratuite</div>"""
    back = f"""<div class="dots"></div>
<div class="bk"><b>{E(en)}</b><br>{n_cards} AR cards: point the free Yalla Book app at a card and it comes alive in 3D.
<br><br><b>{E(fr)}</b><br>{n_cards} cartes : vise une carte avec l'appli gratuite, elle prend vie en 3D.
<br><br><span class="ar"><b>{E(ar)}</b><br>وجّه تطبيق «يلا كتاب» المجاني نحو بطاقة فتظهر حيّة بالأبعاد الثلاثة.</span></div>
<div class="bq"><img src="{qr.as_uri()}"><div>Free app · {E(ps.SITE.replace('https://', ''))}<br>Age 3+ · © {ps.YEAR} Synapexa</div></div>
<div class="bbar"></div>"""
    side = (f'<div class="sd"><img src="{ICON}"><span>YALLA BOOK · {E(book["en"])}</span></div>')
    lid = f'<div class="ld"><img src="{ICON}"></div>'
    html_ = "".join([
        panel(xs[1], top, w, h, back, "background:var(--gr)"),
        panel(xs[3], top, w, h, front, "background:var(--gr)"),
        panel(xs[2], top, d, h, side, "background:var(--dark)"),
        panel(xs[4], top, d, h, side, "background:var(--dark)"),
        panel(xs[1], 0, w, top, lid, "background:var(--c)"),
        panel(xs[3], top + h, w, d + TUCK, lid, "background:var(--c)"),
        panel(0, top, GLUE, h, "", "background:var(--soft)"),
        panel(xs[2], top - d, d, d, "", "background:var(--c)"),
        panel(xs[4], top - d, d, d, "", "background:var(--c)"),
        panel(xs[2], top + h, d, d, "", "background:var(--c)"),
        panel(xs[4], top + h, d, d, "", "background:var(--c)"),
    ])
    return html_


BOX_CSS = f"""
@page {{ size: {A3W}mm {A3H}mm; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: "Avenir Next", "Helvetica Neue", Arial, sans-serif; }}
.ar {{ font-family: "Geeza Pro", "Al Bayan", sans-serif; direction: rtl; }}
.page {{ width: {A3W}mm; height: {A3H}mm; position: relative; overflow: hidden; background: #fff; page-break-after: always; }}
.panel {{ position: absolute; overflow: hidden; color: #fff; --gr: linear-gradient(160deg, var(--light), var(--c) 55%, var(--dark)); }}
.dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,.13) 1.3px, transparent 1.3px);
  background-size: 5mm 5mm; }}
.bb {{ position: absolute; top: 9mm; left: 0; right: 0; display: flex; justify-content: center; align-items: center; gap: 2mm;
  font-weight: 800; font-size: 9pt; letter-spacing: 2px; }}
.bb img {{ width: 9mm; height: 9mm; border-radius: 2.2mm; }}
.bt {{ position: absolute; top: 22mm; left: 5mm; right: 5mm; text-align: center; font-size: 25pt; font-weight: 900; line-height: 1; }}
.bs {{ position: absolute; top: 37mm; left: 5mm; right: 5mm; text-align: center; font-size: 11pt; font-weight: 700; }}
.bstick {{ position: absolute; top: 50mm; left: 7mm; right: 7mm; display: grid; grid-template-columns: repeat(3, 1fr); gap: 2mm; }}
.bstick img {{ width: 100%; height: 26mm; object-fit: contain; background: rgba(255,255,255,.93); border-radius: 3mm; padding: 1.5mm; }}
.bcount {{ position: absolute; bottom: 20mm; left: 0; right: 0; text-align: center; font-size: 13pt; font-weight: 900; }}
.bfree {{ position: absolute; bottom: 9mm; left: 14mm; right: 14mm; text-align: center; background: #fff; color: var(--dark);
  border-radius: 10mm; padding: 1.6mm; font-size: 9pt; font-weight: 800; }}
.bk {{ position: absolute; top: 9mm; left: 7mm; right: 7mm; background: rgba(255,255,255,.95); color: #2b2118; border-radius: 3mm;
  padding: 4mm; font-size: 8.5pt; line-height: 1.35; }}
.bq {{ position: absolute; bottom: 9mm; left: 7mm; right: 40mm; display: flex; gap: 2.5mm; align-items: center; font-size: 7pt; }}
.bq img {{ width: 20mm; background: #fff; border-radius: 1.5mm; padding: 1mm; }}
.bbar {{ position: absolute; bottom: 9mm; right: 7mm; width: 30mm; height: 18mm; background: #fff; border-radius: 1mm; }}
.sd {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }}
.sd span {{ position: absolute; transform: rotate(-90deg); white-space: nowrap; font-weight: 900; font-size: 7pt; letter-spacing: 1px; }}
.sd img {{ position: absolute; top: 4mm; width: 70%; border-radius: 1.5mm; }}
.ld {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }}
.ld img {{ width: 11mm; height: 11mm; border-radius: 2.5mm; }}
.title {{ position: absolute; left: 10mm; top: 4mm; font-size: 7pt; color: #000; }}
"""


# ---- home test sheets -----------------------------------------------------------------------------------------

def home_test(fronts, backs, style, out, tmp):
    """A4, 2 x 2 cards a little smaller than A6 (home printers don't print to the edge), with cut lines.
    Backs come after the fronts, mirrored left/right so they line up when printed double-sided (long edge)."""
    cw, ch = 96, 135.4  # A6 scaled by 0.914, same shape
    gx, gy = (210 - 2 * cw) / 3, (297 - 2 * ch) / 3

    def page(imgs, mirror):
        cells = []
        for i, src in enumerate(imgs):
            r, c = divmod(i, 2)
            if mirror:
                c = 1 - c
            cells.append(f'<img src="{src}" style="position:absolute;left:{gx + c * (cw + gx)}mm;top:{gy + r * (ch + gy)}mm;'
                         f'width:{cw}mm;height:{ch}mm;outline:.2mm dashed #999">')
        return f'<section class="hp">{"".join(cells)}</section>'

    pages = []
    for k in range(0, len(fronts), 4):
        pages.append(page(fronts[k:k + 4], False))
        pages.append(page(backs[k:k + 4], True))
    css = ("@page { size: A4; margin: 0; } * { margin: 0; padding: 0; } "
           ".hp { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; }")
    f = tmp / (out.stem + ".html")
    f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(pages)}</body></html>')
    subprocess.run([mp.CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                    f"--print-to-pdf={out}", "--no-pdf-header-footer", f.as_uri()], check=True, capture_output=True, timeout=600)


def card_png(sheets_html, style, tmp, name):
    """Render one card (trim only) to a PNG, for the home test sheets and the preview."""
    f = tmp / f"{name}.html"
    f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
                 f'<body style="{style}">{sheets_html}</body></html>')
    png = tmp / f"{name}.png"
    px_w, px_h = round(PW / 25.4 * 96), round(PH / 25.4 * 96)
    subprocess.run([mp.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    f"--window-size={px_w},{px_h}", "--force-device-scale-factor=3.125", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=120)
    with Image.open(png) as im:
        s = im.width / PW
        im.convert("RGB").crop((round(SLUG * s), round(SLUG * s), round((SLUG + CW) * s), round((SLUG + CH) * s))).save(
            tmp / f"{name}.jpg", quality=92)
    return tmp / f"{name}.jpg"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    books = json.loads((AR / "books.json").read_text())
    credits = json.loads((ROOT / "tool" / "credits.json").read_text())
    tmp = Path(tempfile.mkdtemp())
    qr = ps.qr_png(tmp / "qr.png")
    summary = []
    for book in books:
        if ONLY and ONLY != book["id"]:
            continue
        items = json.loads((AR / book["data"]).read_text())
        hi = (ROOT / "book" / "pages300") if book["id"] == "animals" else (ROOT / "book" / book["id"] / "pages300")
        c = book["color"]
        style = f"--c:{c};--light:{mp.shade(c, 0.25)};--dark:{mp.shade(c, -0.3)};--soft:{mp.shade(c, 0.75)}"
        name = book["en"]
        d = OUT / book["id"]
        d.mkdir(exist_ok=True)
        total = len(items) + 2
        cards = []  # (front html, back html, label)
        cards.append((sheet("info", howto_card(book, items), f"{name} · how to play · front"),
                      sheet("back", plain_back(book, name, book["fr"], book["ar"]), f"{name} · how to play · back"),
                      "howto"))
        for n, it in enumerate(items, 1):
            png = hi / f"{it['id']}.png"
            jpg = tmp / f"{book['id']}-{it['id']}.jpg"
            with Image.open(png) as im:
                im.convert("RGB").save(jpg, quality=93, optimize=True, dpi=(300, 300))
            front = sheet("", f'<img src="{jpg.as_uri()}" style="width:100%;height:100%;display:block">',
                          f"{name} · card {n + 1}/{total} · {it['en']} · front", f"background:{ps.edge_colour(png)}")
            cards.append((front, sheet("back", card_back(book, it, n + 1, total), f"{name} · card {n + 1}/{total} · back"),
                          it["id"]))
        cards.append((sheet("info", credits_card(book, items, credits), f"{name} · credits · front"),
                      sheet("back", plain_back(book, "Credits", "Crédits", "الحقوق"), f"{name} · credits · back"),
                      "credits"))
        # print file: front, back, front, back...
        rgb = tmp / f"{book['id']}-cards-RGB.pdf"
        doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
               f'<body style="{style}">{"".join(f + b for f, b, _ in cards)}</body></html>')
        (tmp / f"{book['id']}-cards.html").write_text(doc)
        subprocess.run([mp.CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                        f"--print-to-pdf={rgb}", "--no-pdf-header-footer", (tmp / f"{book['id']}-cards.html").as_uri()],
                       check=True, capture_output=True, timeout=600)
        ps.to_cmyk(rgb, d / f"{book['id']}-cards-CMYK.pdf", (SLUG, CW, CH, BLEED))
        # box: artwork, then the dieline on its own page
        n_cards = total
        boxdoc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{BOX_CSS}</style></head><body style="{style}">'
                  f'<section class="page">{box_art(book, items, n_cards, qr)}'
                  f'<div class="title">Yalla Book · {E(name)} · box artwork (3 mm bleed) · {n_cards} cards</div></section>'
                  f'<section class="page">{box_svg(n_cards)}<div class="title">Yalla Book · {E(name)} · dieline: '
                  f'cut = solid, fold = dashed · {BOX_W} x {BOX_H} x {box_geometry(n_cards)[0]} mm</div></section>'
                  f'</body></html>')
        bh = tmp / f"{book['id']}-box.html"
        bh.write_text(boxdoc)
        brgb = tmp / f"{book['id']}-box-RGB.pdf"
        subprocess.run([mp.CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                        f"--print-to-pdf={brgb}", "--no-pdf-header-footer", bh.as_uri()], check=True, capture_output=True,
                       timeout=300)
        ps.to_cmyk(brgb, d / f"{book['id']}-box-CMYK.pdf", None)
        # home test sheets and preview, from single-card renders
        fronts, backs = [], []
        for k, (f_html, b_html, label) in enumerate(cards):
            fronts.append(card_png(f_html, style, tmp, f"{book['id']}-f{k}").as_uri())
            backs.append(card_png(b_html, style, tmp, f"{book['id']}-b{k}").as_uri())
        home_test(fronts, backs, style, d / f"{book['id']}-home-test.pdf", tmp)
        preview(book, fronts, backs, brgb, d / f"{book['id']}-preview.jpg", tmp)
        summary.append((book["id"], name, total, box_geometry(n_cards)[0]))
        print(f"wrote book/cards/{book['id']}/  ({total} cards, box depth {box_geometry(n_cards)[0]} mm)")
    if not ONLY:
        write_specs(summary)


def preview(book, fronts, backs, box_pdf, out, tmp):
    picks = [0, 1, 2, len(fronts) - 1]
    ims = []
    for k in picks:
        for src in (fronts[k], backs[k]):
            im = Image.open(src.replace("file://", "")).convert("RGB")
            ims.append(im.resize((210, 296)))
    subprocess.run([ps.GS, "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=png16m", "-r40", "-dFirstPage=1", "-dLastPage=1",
                    f"-sOutputFile={tmp / 'box.png'}", str(box_pdf)], check=True)
    box = Image.open(tmp / "box.png").convert("RGB")
    box = box.resize((8 * 216 - 6, int(box.height * (8 * 216 - 6) / box.width)))
    canvas = Image.new("RGB", (8 * 216 - 6, 296 + 8 + box.height), "#444")
    for i, im in enumerate(ims):
        canvas.paste(im, (i * 216, 0))
    canvas.paste(box, (0, 304))
    canvas.save(out, quality=86)


def write_specs(summary):
    rows = "\n".join(f"| {name} | `{bid}/` | {n} | {BOX_W} × {BOX_H} × {dd} mm |" for bid, name, n, dd in summary)
    (OUT / "CARD-SPECS.md").write_text(f"""# Yalla Book card packs: print specifications · Cahier des charges

Seven packs of double-sided A6 cards, each in its own tuck box.
Sept jeux de cartes A6 recto-verso, chacun dans sa boîte.

| Pack | Folder · Dossier | Cards · Cartes | Box inside · Boîte (L × H × P) |
|---|---|---|---|
{rows}

## Cards · Cartes

| | |
|---|---|
| File · Fichier | `<pack>-cards-CMYK.pdf`: one card per page, **front then back** (page 1 = card 1 front, page 2 = card 1 back…) · une carte par page, recto puis verso |
| Size · Format | A6, 105 × 148 mm, portrait |
| Bleed · Fond perdu | 3 mm, crop marks, TrimBox/BleedBox set |
| Colour · Couleur | CMYK, 4/4 |
| Images | 300 dpi |
| Paper · Papier | 350 g/m² (or more) coated card · carte couchée 350 g/m² minimum |
| Finish · Finition | **matte lamination** both sides (gloss reflects and disturbs the camera) · **pelliculage mat** recto-verso |
| Corners · Coins | rounded, 3–4 mm radius · coins arrondis |

## Box · Boîte

`<pack>-box-CMYK.pdf` on A3: page 1 = artwork with 3 mm bleed, page 2 = dieline (magenta: solid = cut, dashed = fold).
Reverse tuck end box, glued on the side flap. 300–350 g/m² board, matte lamination.
Boîte à rabats inversés, 300–350 g, page 2 = forme de découpe (trait plein = coupe, pointillé = pli).
Please check the dieline with your own die-cutting before production; adjust the depth if your card is thicker
than {CARD_MM} mm. · Vérifier la forme avec votre outil de découpe ; adapter la profondeur selon l'épaisseur réelle.

## Important for the app · Important pour l'application

The picture side of each card is recognised by the Yalla Book app. Print as supplied:
**no scaling, no cropping inside the trim, no colour changes**. Matte finish only.
Le recto est reconnu par l'application : imprimer tel quel, **sans redimensionner ni recadrer**, finition **mate**.

## Test first · Tester d'abord

`<pack>-home-test.pdf`: print on A4 at home (double-sided, long edge, "actual size"), cut along the dashed
lines and scan the cards with the app before ordering.

Contact: {ps.CONTACT}
""")
    print("wrote book/cards/CARD-SPECS.md")


if __name__ == "__main__":
    main()
