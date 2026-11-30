#!/usr/bin/env python3
"""Builds the Google Play store art from real app captures in store/src/:

  store/play/screenshot-<n>-<lang>.png   phone screenshots, 1080x1920, caption + phone frame
  store/play/feature-graphic.png         1024x500 feature graphic
  store/play/icon-512.png                512x512 store icon

Each picture is an HTML page rendered by headless Chrome (so Arabic text is
shaped properly), using the app's own fonts (Poppins, Tajawal).

    python3 tool/make_store_art.py
"""
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "store" / "src"
OUT = ROOT / "store" / "play"
FONTS = ROOT / "app" / "assets" / "fonts"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# (picture, background colours, caption per language)
SHOTS = [
    ("ar-horse.png", ("#FF8C5A", "#E2471A"), {
        "en": ("Point at the book.", "The page comes alive in 3D!"),
        "fr": ("Vise le livre.", "La page prend vie en 3D !"),
        "ar": ("وجّه الهاتف نحو الكتاب", "فتظهر الصفحة حيّة ثلاثية الأبعاد!")}),
    ("app-library.png", ("#7B61FF", "#4B33D6"), {
        "en": ("7 books in one app", "Animals, cars, letters, colours, shapes, numbers, Algeria"),
        "fr": ("7 livres en une appli", "Animaux, voitures, lettres, couleurs, formes, nombres, Algérie"),
        "ar": ("7 كتب في تطبيق واحد", "حيوانات، سيارات، حروف، ألوان، أشكال، أرقام، الجزائر")}),
    ("ar-firetruck.png", ("#3A86FF", "#1F5FCC"), {
        "en": ("Tap to learn every part", "Names in English, French and Arabic"),
        "fr": ("Touche chaque partie", "Les noms en français, anglais et arabe"),
        "ar": ("المس كل جزء لتتعلّمه", "الأسماء بالعربية والفرنسية والإنجليزية")}),
    ("app-zoo-map.png", ("#22B07D", "#0F8A5F"), {
        "en": ("An adventure map", "Missions, levels and stars for every book"),
        "fr": ("Une carte d'aventure", "Missions, niveaux et étoiles pour chaque livre"),
        "ar": ("خريطة مغامرة", "مهمّات ومستويات ونجوم لكل كتاب")}),
    ("ar-feed.png", ("#FF6B9A", "#D9437A"), {
        "en": ("Feed, spin and play", "Every animal has its own sound and food"),
        "fr": ("Nourris, tourne, joue", "Chaque animal a son cri et sa nourriture"),
        "ar": ("أطعم، أدر، والعب", "لكل حيوان صوته وطعامه")}),
    ("ar-fennec.png", ("#E9A23B", "#C47A12"), {
        "en": ("The treasures of Algeria", "The fennec, Maqam Echahid, the Casbah…"),
        "fr": ("Les trésors de l'Algérie", "Le fennec, Maqam Echahid, la Casbah…"),
        "ar": ("كنوز الجزائر", "الفنك، مقام الشهيد، القصبة…")}),
    ("app-algeria-ar.png", ("#00A6A6", "#007A7A"), {
        "en": ("English · Français · العربية", "The whole app in three languages"),
        "fr": ("English · Français · العربية", "Toute l'appli en trois langues"),
        "ar": ("العربية · Français · English", "التطبيق كاملًا بثلاث لغات")}),
    ("ar-alif.png", ("#2B2D42", "#14151F"), {
        "en": ("No ads. Made for kids.", "The camera picture never leaves the phone"),
        "fr": ("Sans pub. Fait pour les enfants.", "L'image de la caméra ne quitte jamais le téléphone"),
        "ar": ("بلا إعلانات، مصنوع للأطفال", "صورة الكاميرا لا تغادر الهاتف أبدًا")}),
]

FONT_CSS = f"""
@font-face {{ font-family: P; src: url('{(FONTS / 'Poppins-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@font-face {{ font-family: P; src: url('{(FONTS / 'Poppins-Medium.ttf').as_uri()}'); font-weight: 500; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-Medium.ttf').as_uri()}'); font-weight: 500; }}
* {{ margin: 0; box-sizing: border-box; }}
"""

SPARKLE = """<svg viewBox="0 0 20 20" style="position:absolute;{pos};width:{s}px;height:{s}px">
<path d="M10 0 L12.5 7.5 L20 10 L12.5 12.5 L10 20 L7.5 12.5 L0 10 L7.5 7.5 Z" fill="#FFE27A" opacity="{o}"/></svg>"""


def render(html, w, h, out):
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html)
        shot = Path(tmp) / "shot.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={w},{h}", "--force-device-scale-factor=1", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=120)
        Image.open(shot).convert("RGB").crop((0, 0, w, h)).save(out)


def screenshot(n, pic, colours, title, sub, lang):
    rtl = lang == "ar"
    font = "T, P" if rtl else "P, T"
    sparkles = "".join(SPARKLE.format(pos=p, s=s, o=o) for p, s, o in [
        ("left:70px;top:90px", 46, 0.9), ("right:80px;top:70px", 60, 0.95), ("right:150px;top:330px", 30, 0.8),
        ("left:120px;top:380px", 26, 0.7)])
    html = f"""<!doctype html><html dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8"><style>{FONT_CSS}
body {{ width:1080px; height:1920px; overflow:hidden; position:relative; font-family:{font};
  background: radial-gradient(circle at 20% 10%, rgba(255,255,255,.18), transparent 45%),
              linear-gradient(160deg, {colours[0]}, {colours[1]}); color:#fff; text-align:center; }}
h1 {{ font-weight:800; font-size:{(82 if len(title) < 22 else 70) + (12 if rtl else 0)}px; line-height:1.15; padding:150px 70px 0; letter-spacing:-.5px;
  text-shadow:0 4px 18px rgba(0,0,0,.18); }}
p {{ font-weight:500; font-size:{46 if rtl else 40}px; line-height:1.35; padding:22px 90px 0; opacity:.95; }}
.phone {{ position:absolute; left:50%; transform:translateX(-50%); top:{560 if len(sub) < 46 else 600}px; width:820px; height:1700px;
  background:#16161f; border-radius:84px; padding:22px; box-shadow:0 40px 90px rgba(0,0,0,.35), 0 0 0 3px rgba(255,255,255,.12); }}
.phone img {{ width:100%; height:100%; object-fit:cover; object-position:top; border-radius:64px; display:block; }}
</style></head><body>{sparkles}<h1>{escape(title)}</h1><p>{escape(sub)}</p>
<div class="phone"><img src="{(SRC / pic).as_uri()}"></div></body></html>"""
    out = OUT / f"screenshot-{n}-{lang}.png"
    render(html, 1080, 1920, out)
    return out


def feature_graphic():
    icon = (ROOT / "app" / "assets" / "brand" / "app_icon.png").as_uri()
    pics = "".join(
        f'<div class="ph" style="right:{r}px;top:{t}px;transform:rotate({a}deg)"><img src="{(SRC / p).as_uri()}"></div>'
        for p, r, t, a in [("ar-firetruck.png", 285, 60, -7), ("ar-horse.png", 30, 40, 6)])
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{FONT_CSS}
body {{ width:1024px; height:500px; overflow:hidden; position:relative; font-family:P, T; color:#fff;
  background: radial-gradient(circle at 15% 20%, rgba(255,255,255,.2), transparent 40%), linear-gradient(135deg, #FF8C5A, #E2471A); }}
.logo {{ position:absolute; left:64px; top:70px; width:120px; height:120px; border-radius:30px; box-shadow:0 12px 30px rgba(0,0,0,.25); }}
h1 {{ position:absolute; left:64px; top:212px; font-size:62px; font-weight:800; letter-spacing:-1px; }}
.ar {{ position:absolute; left:66px; top:300px; font-family:T; font-weight:800; font-size:44px; }}
.sub {{ position:absolute; left:66px; top:370px; font-size:26px; font-weight:500; opacity:.95; width:470px; line-height:1.3; }}
.ph {{ position:absolute; width:250px; height:470px; background:#16161f; border-radius:34px; padding:9px;
  box-shadow:0 20px 50px rgba(0,0,0,.35); }}
.ph img {{ width:100%; height:100%; object-fit:cover; object-position:top; border-radius:26px; }}
</style></head><body><img class="logo" src="{icon}"><h1>Yalla Book</h1><div class="ar">يلا كتاب</div>
<div class="sub">Books that come alive in 3D</div>{pics}</body></html>"""
    render(html, 1024, 500, OUT / "feature-graphic.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in ("en", "fr", "ar"):
        for n, (pic, colours, caps) in enumerate(SHOTS, 1):
            title, sub = caps[lang]
            print("wrote", screenshot(n, pic, colours, title, sub, lang).relative_to(ROOT))
    feature_graphic()
    shutil.copy(ROOT / "tool" / "test-output" / "icon.png", OUT / "icon-512.png")
    print("wrote store/play/feature-graphic.png and icon-512.png")


if __name__ == "__main__":
    main()
