#!/usr/bin/env python3
"""Print-shop files for every Yalla Book: what a printer needs to make a real,
stapled (saddle-stitched) A4 booklet you can sell.

For each book, in book/printshop/<book>/:
  <book>-cover-CMYK.pdf      4 pages: front cover, inside front (how to use),
                             inside back (credits, imprint), back cover (text, QR code, barcode box)
  <book>-interior-CMYK.pdf   contents page, the AR pages, "draw it" pages to reach a multiple of 4
  <book>-preview.jpg         the front and back cover side by side, for checking
and book/printshop/PRINT-SPECS.md for the print shop.

Every page: A4 trim (210 x 297 mm) + 3 mm bleed + crop marks in a 9 mm slug,
TrimBox and BleedBox set, colours converted to CMYK (Ghostscript), pictures at 300 dpi.
The AR pages are the exact pages the app recognises, rendered at 300 dpi, so the camera
targets still match. Run tool/make_pages.py --book=<id> --print300 first.

    python3 tool/make_printshop.py [--only=cars]
"""
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import segno
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_print as mp  # noqa: E402  (cover, how-to and back-cover designs)

ROOT = mp.ROOT
AR = mp.AR
OUT = ROOT / "book" / "printshop"
CHROME = mp.CHROME
GS = "/opt/homebrew/bin/gs" if Path("/opt/homebrew/bin/gs").exists() else "gs"
ONLY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), "")
SITE = "https://hachemi-abdeldjalil.github.io/AnimalBookAR/"
CONTACT = "hachemi.abdeldjalil.pro@gmail.com"
YEAR = 2026

# geometry, in mm
TRIM_W, TRIM_H, BLEED, SLUG = 210, 297, 3, 9
PAGE_W, PAGE_H = TRIM_W + 2 * SLUG, TRIM_H + 2 * SLUG
PT = 72 / 25.4

E = html.escape

CSS = mp.CSS.replace("@page { size: A4; margin: 0; }", f"@page {{ size: {PAGE_W}mm {PAGE_H}mm; margin: 0; }}") + f"""
.sheet {{ width: {PAGE_W}mm; height: {PAGE_H}mm; position: relative; overflow: hidden; background: #fff;
  page-break-after: always; }}
.bleed {{ position: absolute; left: {SLUG - BLEED}mm; top: {SLUG - BLEED}mm; width: {TRIM_W + 2 * BLEED}mm;
  height: {TRIM_H + 2 * BLEED}mm; overflow: hidden; padding: 0 !important; }}
.trim {{ position: absolute; left: {BLEED}mm; top: {BLEED}mm; width: {TRIM_W}mm; height: {TRIM_H}mm; }}
.howto > .trim {{ padding: 18mm 16mm; }}
.back > .trim {{ padding: 16mm 12mm; }}
.mark {{ position: absolute; background: #000; }}
.slug {{ position: absolute; left: 0; right: 0; bottom: 2.2mm; text-align: center; font-size: 6pt; color: #000; }}
.cover .brand {{ display: flex; align-items: center; justify-content: center; gap: 3mm; }}
.cover .brand img {{ width: 11mm; height: 11mm; border-radius: 2.6mm; }}
.cover .appbadge {{ position: absolute; right: 12mm; top: 100mm; width: 30mm; height: 30mm; border-radius: 50%;
  background: #fff; color: var(--dark); text-align: center; font-weight: 900; font-size: 10pt; line-height: 1.05;
  display: flex; flex-direction: column; align-items: center; justify-content: center; transform: rotate(10deg);
  box-shadow: 0 2mm 4mm rgba(0,0,0,.2); }}
.cover .appbadge b {{ font-size: 17pt; }}
.cover .age {{ position: absolute; left: 10mm; top: 10mm; background: #fff; color: var(--dark); font-weight: 900;
  font-size: 13pt; border-radius: 3mm; padding: 1.5mm 3mm; }}
/* contents */
.contents {{ background: #fffaf0; }}
.contents > .trim {{ padding: 16mm 14mm; color: #2b2118; }}
.contents h2 {{ font-size: 28pt; font-weight: 900; color: var(--c); }}
.contents .sub {{ font-size: 12pt; color: #7a6a5c; margin-top: 1mm; }}
.toc {{ margin-top: 8mm; display: grid; grid-template-columns: 1fr 1fr; gap: 2.5mm 6mm; }}
.toc.many {{ grid-template-columns: 1fr 1fr 1fr; gap: 1.6mm 4mm; }}
.toc div {{ display: flex; align-items: center; gap: 3mm; background: #fff; border-radius: 3mm; padding: 1.6mm 3mm;
  border: .5mm solid var(--soft); font-size: 11pt; font-weight: 700; }}
.toc.many div {{ font-size: 9pt; padding: 1mm 2mm; }}
.toc img {{ width: 11mm; height: 11mm; object-fit: contain; }}
.toc.many img {{ width: 8mm; height: 8mm; }}
.toc.few {{ grid-template-columns: 1fr; gap: 3.5mm; margin-top: 10mm; }}
.toc.few div {{ font-size: 15pt; padding: 2.5mm 5mm; border-width: .7mm; }}
.toc.few img {{ width: 16mm; height: 16mm; }}
.toc .n {{ color: var(--c); font-weight: 900; min-width: 6mm; }}
.toc .ar {{ margin-left: auto; font-weight: 700; color: #5c4a3a; }}
/* draw page */
.draw {{ background: #fffaf0; }}
.draw > .trim {{ padding: 16mm 14mm; color: #2b2118; text-align: center; }}
.draw h2 {{ font-size: 26pt; font-weight: 900; color: var(--c); }}
.draw .sub {{ font-size: 13pt; color: #7a6a5c; margin-top: 1mm; }}
.draw .frame {{ margin: 8mm auto 0; height: 205mm; border: 1.6mm dashed var(--soft); border-radius: 8mm; background: #fff;
  position: relative; }}
.draw .frame img {{ position: absolute; right: 5mm; bottom: 5mm; width: 32mm; opacity: .9; }}
.draw .name {{ margin-top: 6mm; font-size: 13pt; color: #7a6a5c; text-align: left; }}
/* inside back cover */
.imprint {{ background: #fffaf0; }}
.imprint > .trim {{ padding: 18mm 16mm; color: #2b2118; font-size: 11.5pt; line-height: 1.5; }}
.imprint h2 {{ font-size: 24pt; font-weight: 900; color: var(--c); margin-bottom: 4mm; }}
.imprint h4 {{ font-size: 13pt; margin-top: 7mm; color: var(--dark); }}
.imprint .credits {{ columns: 2; column-gap: 8mm; font-size: 9pt; margin-top: 2mm; }}
.imprint .credits p {{ break-inside: avoid; margin-bottom: 1mm; }}
/* back cover (print version) */
.back .blurb {{ margin-top: 6mm; background: rgba(255,255,255,.95); color: #2b2118; border-radius: 5mm; padding: 5mm 6mm;
  font-size: 11.5pt; line-height: 1.45; }}
.back .blurb p + p {{ margin-top: 2mm; }}
.back .grid {{ grid-template-columns: repeat(4, 1fr); gap: 4mm; margin-top: 7mm; }}
.back .grid.many {{ grid-template-columns: repeat(6, 1fr); gap: 3mm; }}
.back .cell img {{ height: 30mm; }}
.back .grid.many .cell img {{ height: 20mm; }}
.back .cell div {{ font-size: 9.5pt; }}
.back .grid.many .cell div {{ font-size: 8pt; }}
.back .bottom {{ position: absolute; left: 12mm; right: 12mm; bottom: 12mm; display: flex; align-items: flex-end; gap: 5mm; }}
.back .qr {{ background: #fff; border-radius: 3mm; padding: 2mm; width: 30mm; }}
.back .qr img {{ width: 100%; display: block; }}
.back .qrtext {{ flex: 1; font-size: 10pt; line-height: 1.35; }}
.back .qrtext b {{ font-size: 13pt; }}
.back .barcode {{ width: 46mm; height: 28mm; background: #fff; border-radius: 1.5mm; }}
"""


def marks(slug=SLUG, trim_w=TRIM_W, trim_h=TRIM_H, bleed=BLEED):
    """Crop marks at the four trim corners, in the slug, kept clear of the bleed."""
    t, gap, L = 0.25, bleed + 0.5, slug - bleed - 1.0  # line thickness, clearance from trim, length
    x0, y0, x1, y1 = slug, slug, slug + trim_w, slug + trim_h
    out = []
    for x, y, sx, sy in [(x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)]:
        # horizontal mark (along the trim line y), outside the bleed
        hx = x + sx * gap if sx > 0 else x - gap - L
        out.append(f'<div class="mark" style="left:{hx}mm;top:{y - t / 2}mm;width:{L}mm;height:{t}mm"></div>')
        vy = y + sy * gap if sy > 0 else y - gap - L
        out.append(f'<div class="mark" style="left:{x - t / 2}mm;top:{vy}mm;width:{t}mm;height:{L}mm"></div>')
    return "".join(out)


def sheet(kind_class, inner, slug, style=""):
    return (f'<section class="sheet"><div class="bleed {kind_class}" style="{style}"><div class="trim">{inner}</div></div>'
            f'{marks()}<div class="slug">{E(slug)}</div></section>')


def inner_of(section_html):
    """The content of one of make_print's <section class="sheet X"> pages, without the section tag."""
    start = section_html.index(">", section_html.index("<section")) + 1
    end = section_html.rindex("</section>")
    return section_html[start:end]


def edge_colour(png):
    with Image.open(png) as im:
        r, g, b = im.convert("RGB").getpixel((2, 2))
    return f"#{r:02x}{g:02x}{b:02x}"


def qr_png(path):
    segno.make(SITE, error="m").save(str(path), scale=12, border=1, dark="#1f2340")
    return path


def front_cover(book, items):
    inner = inner_of(mp.cover(book, items))
    icon = (ROOT / "app" / "assets" / "brand" / "app_icon.png").as_uri()
    inner = inner.replace('<div class="brand">', f'<div class="brand"><img src="{icon}">', 1)
    extra = ('<div class="age">3+</div>'
             '<div class="appbadge"><b>FREE</b>3D app<br><span class="ar">تطبيق مجاني</span></div>')
    return inner + extra


def contents(book, items):
    many = len(items) > 16
    few = len(items) <= 12
    cells = "".join(
        f'<div><span class="n">{it["page"]}</span><img src="{mp.sticker(book, it)}"><span>{E(it["en"])}</span>'
        f'<span class="ar">{E(it["ar"])}</span></div>' for it in items)
    return (f'<h2>In this book</h2><div class="sub">{E(book["fr"])} : dans ce livre · '
            f'<span class="ar">في هذا الكتاب</span></div><div class="toc{" many" if many else ""}{" few" if few else ""}">{cells}</div>')


def draw_page(book, it):
    return (f'<h2>Draw your favourite!</h2><div class="sub">Dessine ton préféré ! · '
            f'<span class="ar">ارسم ما تحبّه أكثر!</span></div>'
            f'<div class="frame"><img src="{mp.sticker(book, it)}"></div>'
            f'<div class="name">Name · Prénom · <span class="ar">الاسم</span> : ______________________</div>')


def imprint(book, items, credits):
    lines = []
    for it in items:
        c = credits.get(f"{it.get('photo', it['id'])}_photo")
        if c:
            lines.append(f"<p><b>{E(it['en'])}</b>: photo {E(c['artist'])}, {E(c['license'])}, Wikimedia Commons</p>")
    photo_block = (f'<h4>Photo credits</h4><div class="credits">{"".join(lines)}</div>' if lines else
                   '<h4>Pictures</h4><p>All pictures and 3D models in this book were made for Yalla Book.</p>')
    return f"""<h2>Yalla Book: {E(book['en'])}</h2>
<p>{E(book['fr'])} · <span class="ar">{E(book['ar'])}</span></p>
<h4>The free app</h4>
<p>Get the free Yalla Book app, point the phone at a page and it comes alive in 3D. No ads.
Free PDFs and the app: {E(SITE)}</p>
<h4>For grown-ups · Pour les parents · <span class="ar">للأولياء</span></h4>
<p>Use the app with your child. Keep pages flat and clean, with good light, and don't cut them out.
Utilisez l'appli avec votre enfant, pages à plat et bien éclairées.
<span class="ar">استعمل التطبيق مع طفلك، مع إضاءة جيدة وصفحات مستوية.</span></p>
{photo_block}
<p style="margin-top:3mm">Photos under Creative Commons licences (CC BY / CC BY-SA, details on each page and in the app,
Parents → Credits). 3D models, drawings and layout: Yalla Book.</p>
<h4>Imprint · Mentions</h4>
<p>© {YEAR} Synapexa · Yalla Book. All rights reserved except the Creative Commons photos above.<br>
Contact: {E(CONTACT)} · {E(SITE)}<br>
Printed in · Imprimé en : ____________________</p>"""


def cols(n):
    """Columns for the back-cover grid: the fewest empty cells, then 4 (or 6 for long books)."""
    if n > 12:
        return 6
    return min((3, 4, 5), key=lambda c: ((-n) % c, abs(c - 4)))


def back_cover(book, items, qr):
    en, fr, ar, _ = mp.THEME[book["kind"]]
    picks = items[:12] if len(items) <= 12 else items[:18]
    cells = "".join(f'<div class="cell"><img src="{mp.sticker(book, it)}"><div>{E(it["en"])}</div></div>' for it in picks)
    return f"""<div class="dots"></div>
<h3>{E(book['en'])} · {E(book['fr'])} · <span class="ar">{E(book['ar'])}</span></h3>
<div class="blurb">
  <p><b>{E(en)}</b> Point the free Yalla Book app at a page and it comes alive in 3D: turn it, zoom, hear its name
  and play the games. In English, French and Arabic.</p>
  <p><b>{E(fr)}</b> Vise une page avec l'appli gratuite Yalla Book : elle prend vie en 3D. En français, anglais et arabe.</p>
  <p class="ar"><b>{E(ar)}</b> وجّه تطبيق «يلا كتاب» المجاني نحو صفحة فتظهر حيّة بالأبعاد الثلاثة، بالعربية والفرنسية والإنجليزية.</p>
</div>
<div class="grid{" many" if len(picks) > 12 else ""}" style="grid-template-columns:repeat({cols(len(picks))},1fr)">{cells}</div>
<div class="bottom">
  <div class="qr"><img src="{qr.as_uri()}"></div>
  <div class="qrtext"><b>Free app · Appli gratuite</b><br><span class="ar">تطبيق مجاني</span><br>{E(SITE.replace('https://', ''))}</div>
  <div class="barcode"></div>
</div>"""


def render_pdf(sheets, style, out_rgb, tmp):
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
           f'<body style="{style}">{"".join(sheets)}</body></html>')
    f = tmp / (out_rgb.stem + ".html")
    f.write_text(doc)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                    f"--print-to-pdf={out_rgb}", "--no-pdf-header-footer", f.as_uri()],
                   check=True, capture_output=True, timeout=600)


def to_cmyk(src, dst, geometry=(SLUG, TRIM_W, TRIM_H, BLEED)):
    """CMYK for the press, with TrimBox/BleedBox on every page; pictures keep their resolution."""
    subprocess.run([GS, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6",
                    "-sColorConversionStrategy=CMYK", "-sProcessColorModel=DeviceCMYK", "-dPDFSETTINGS=/prepress",
                    "-dDownsampleColorImages=false", "-dDownsampleGrayImages=false", "-dAutoFilterColorImages=false",
                    "-dColorImageFilter=/DCTEncode", "-dJPEGQ=92", "-dAutoRotatePages=/None",
                    f"-sOutputFile={dst}", str(src)], check=True, timeout=900)
    if geometry:
        set_boxes(dst, *geometry)


def set_boxes(pdf, slug=SLUG, trim_w=TRIM_W, trim_h=TRIM_H, bleed=BLEED):
    """TrimBox (the finished page) and BleedBox (3 mm more) on every page, so prepress software knows where to cut."""
    s, b = slug * PT, (slug - bleed) * PT
    r = PdfReader(str(pdf))
    w = PdfWriter(clone_from=r)
    for page in w.pages:
        page.trimbox = RectangleObject([s, s, (slug + trim_w) * PT, (slug + trim_h) * PT])
        page.bleedbox = RectangleObject([b, b, (slug + trim_w + bleed) * PT, (slug + trim_h + bleed) * PT])
    with open(pdf, "wb") as f:
        w.write(f)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    books = json.loads((AR / "books.json").read_text())
    credits = json.loads((ROOT / "tool" / "credits.json").read_text())
    tmp = Path(tempfile.mkdtemp())
    qr = qr_png(tmp / "qr.png")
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

        # interior: contents, the AR pages, then "draw it" pages to a multiple of 4
        inner = [sheet("contents", contents(book, items), f"Yalla Book · {name} · interior 1")]
        for it in items:
            png = hi / f"{it['id']}.png"
            jpg = tmp / f"{book['id']}-{it['id']}.jpg"
            with Image.open(png) as im:
                im.convert("RGB").save(jpg, quality=93, optimize=True, dpi=(300, 300))
            inner.append(sheet("", f'<img src="{jpg.as_uri()}" style="width:100%;height:100%;display:block">',
                               f"Yalla Book · {name} · interior {len(inner) + 1} · page {it['page']}",
                               f"background:{edge_colour(png)}"))
        k = 0
        while len(inner) % 4:
            inner.append(sheet("draw", draw_page(book, items[k % len(items)]), f"Yalla Book · {name} · interior {len(inner) + 1}"))
            k += 1
        # cover: outside front, inside front, inside back, outside back
        cover = [
            sheet("cover", front_cover(book, items), f"Yalla Book · {name} · cover 1 (front)"),
            sheet("howto", inner_of(mp.howto(book, items)), f"Yalla Book · {name} · cover 2 (inside front)"),
            sheet("imprint", imprint(book, items, credits), f"Yalla Book · {name} · cover 3 (inside back)"),
            sheet("back", back_cover(book, items, qr), f"Yalla Book · {name} · cover 4 (back)"),
        ]
        for part, sheets in (("interior", inner), ("cover", cover)):
            rgb = tmp / f"{book['id']}-{part}-RGB.pdf"
            render_pdf(sheets, style, rgb, tmp)
            to_cmyk(rgb, d / f"{book['id']}-{part}-CMYK.pdf")
            if part == "cover":  # preview: front and back covers, trimmed, side by side
                png = tmp / f"{book['id']}-cover.png"
                subprocess.run([GS, "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=png16m", "-r60",
                                f"-sOutputFile={tmp / (book['id'] + '-c%d.png')}", str(rgb)], check=True)
                ims = [Image.open(tmp / f"{book['id']}-c{i}.png").convert("RGB") for i in (4, 1)]
                px = 60 / 25.4
                box = (round(SLUG * px), round(SLUG * px), round((SLUG + TRIM_W) * px), round((SLUG + TRIM_H) * px))
                ims = [im.crop(box) for im in ims]
                prev = Image.new("RGB", (ims[0].width * 2 + 6, ims[0].height), "#444")
                prev.paste(ims[0], (0, 0))
                prev.paste(ims[1], (ims[0].width + 6, 0))
                prev.save(d / f"{book['id']}-preview.jpg", quality=88)
        total = len(inner) + 4
        summary.append((book["id"], name, len(items), len(inner), total))
        print(f"wrote book/printshop/{book['id']}/  ({len(inner)} interior + 4 cover = {total} pages)")
    if not ONLY:
        write_specs(summary)


def write_specs(summary):
    rows = "\n".join(f"| {name} | `{bid}/` | {n} | {inner} + 4 | {total} |" for bid, name, n, inner, total in summary)
    (OUT / "PRINT-SPECS.md").write_text(f"""# Yalla Book: print specifications · Cahier des charges d'impression

Seven children's books, each a stapled A4 booklet (saddle-stitched).
Sept livres pour enfants, chacun en cahier A4 agrafé (piqûre à cheval).

| Book · Livre | Folder · Dossier | AR pages | Interior + cover · Intérieur + couverture | Total pages |
|---|---|---|---|---|
{rows}

## Files · Fichiers

Each folder has two print-ready PDFs:
- `<book>-cover-CMYK.pdf`: 4 pages, in this order: 1 front cover, 2 inside front, 3 inside back, 4 back cover.
- `<book>-interior-CMYK.pdf`: the interior pages in reading order (a multiple of 4).
- `<book>-preview.jpg`: back and front cover side by side, for checking only.

Chaque dossier contient : couverture 4 pages (1re, 2e, 3e, 4e de couverture) et intérieur (multiple de 4),
plus un aperçu JPG.

## Technical · Technique

| | |
|---|---|
| Trim size · Format fini | A4, 210 × 297 mm, portrait |
| Bleed · Fond perdu | 3 mm on every side (PDF page 228 × 315 mm, TrimBox and BleedBox set) |
| Crop marks · Traits de coupe | yes, outside the bleed |
| Colour · Couleur | CMYK (converted from RGB with Ghostscript), 4/4 |
| Images | 300 dpi |
| Binding · Reliure | saddle stitch, 2 staples · piqûre à cheval, 2 agrafes |
| Suggested paper · Papier conseillé | cover 250–300 g/m² gloss or silk, interior 150–170 g/m² silk (matte/silk reduces glare for the camera) · couverture 250–300 g couché brillant/satiné, intérieur 150–170 g couché satiné |
| Finish · Finition | cover: matte or soft-touch lamination recommended · pelliculage mat conseillé |

## Important for the app · Important pour l'application

The pages are also pictures the Yalla Book app recognises with the camera.
Please print them as supplied: **no scaling, no cropping inside the trim, no colour "enhancement"**.
A slight colour difference is fine.

Les pages sont reconnues par l'application via la caméra : imprimer tel quel,
**sans mise à l'échelle, sans recadrage, sans retouche des couleurs**.

## Barcode · Code-barres

The back cover has an empty white box (46 × 28 mm, bottom right) for an EAN/ISBN barcode if you sell
the books in shops. Leave it white if there is no barcode.
La 4e de couverture comporte un cadre blanc (46 × 28 mm) pour un code-barres EAN/ISBN.

Contact: {CONTACT}
""")
    print("wrote book/printshop/PRINT-SPECS.md")


if __name__ == "__main__":
    main()
