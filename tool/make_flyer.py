#!/usr/bin/env python3
"""Yalla Book feature flyer in Arabic: two A4 pages (front: what it is, how it works, the 7 books;
back: every feature), printed to PDF by headless Chrome. Output: book/flyer/yalla-book-flyer-ar.pdf

    python3 tool/make_flyer.py
"""
import html
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = ROOT / "book" / "flyer"
FONTS = APP / "assets" / "fonts"
ICON = (APP / "assets/brand/app_icon.png").as_uri()
SITE = "hachemi-abdeldjalil.github.io/AnimalBookAR"
EMAIL = "hachemi.abdeldjalil.pro@gmail.com"
E = html.escape


def st(book, i):
    folder = "assets/thumbs" if book == "animals" else f"assets/ar/books/{book}/thumbs"
    return (APP / folder / f"{i}_sticker.png").as_uri()


BOOKS = [  # (name, count, sticker, colour)
    ("الحيوانات", "١٤ حيوانًا", st("animals", "horse"), "#E8702A"),
    ("السيارات والشاحنات", "٩ مركبات", st("cars", "firetruck"), "#2F6FD0"),
    ("الحروف العربية", "٢٨ حرفًا", st("letters_ar", "ar_01"), "#1E9E7A"),
    ("الألوان", "١٠ ألوان", st("colors", "color_red"), "#D9437A"),
    ("الأشكال", "١٠ أشكال", st("shapes", "shape_star"), "#7B4FD6"),
    ("الأرقام", "من ١ إلى ١٠", st("numbers", "num_3"), "#1F7FD9"),
    ("كنوز الجزائر", "١١ كنزًا", st("algeria", "dz_fennec"), "#C47A12"),
]

FEATURES = [  # (title, text, sticker)
    ("واقع معزّز ثلاثي الأبعاد", "٩٢ مجسّمًا يظهر حيًّا فوق صفحة الكتاب المطبوع، بمجرد توجيه الكاميرا.", st("animals", "lion")),
    ("ثلاث لغات", "كل اسم بالعربية والفرنسية والإنجليزية، ويُقرأ بصوت عالٍ.", st("letters_ar", "ar_02")),
    ("اكتشف الأجزاء", "يلمس الطفل نقاط المجسّم ليتعلّم أسماء الأجزاء: الرأس، الذيل، السلّم، العجلات…", st("animals", "elephant")),
    ("ثلاثة مستويات", "تعرّف على الصفحات، ثم اكتشف التفاصيل، ثم اختبر معلوماتك.", st("numbers", "num_3")),
    ("ألعاب تعليمية", "الذاكرة، اختبار الأصوات، ابحث عن الصفحة، صنّف الحيوانات، امزج الألوان، وأطعم الحيوان.", st("colors", "color_green")),
    ("خريطة مغامرة", "لكل كتاب خريطته: مهمّات ونجوم وأوسمة تشجّع الطفل على التقدّم.", st("animals", "giraffe")),
    ("تفاعل كامل", "أدِر المجسّم بإصبع، كبّره بإصبعين، ثبّته على الشاشة، والتقط صورة تذكارية.", st("cars", "car")),
    ("ملفّ لكل طفل", "عدّة أطفال في جهاز واحد، ولكلّ طفل تقدّمه ونجومه وصفحته الخاصة.", st("animals", "parrot")),
    ("فضاء الأولياء", "محمي بسؤال للكبار: متابعة التقدّم لكل كتاب، وحساب اختياري للمزامنة بين الأجهزة.", st("animals", "cow")),
    ("أمان وخصوصية", "بلا إعلانات ولا تتبّع، وصورة الكاميرا لا تغادر الهاتف أبدًا.", st("algeria", "dz_flag")),
    ("هويّتنا وثقافتنا", "كتاب كامل عن الجزائر: الفنك، مقام الشهيد، القصبة، الكسكس وغيرها.", st("algeria", "dz_memorial")),
    ("كتب مجانية للطباعة", "صفحات الكتب متوفّرة مجانًا بصيغة PDF للطباعة في المنزل.", st("shapes", "shape_heart")),
]

CSS = f"""
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-Bold.ttf').as_uri()}'); font-weight: 700; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-Medium.ttf').as_uri()}'); font-weight: 500; }}
@font-face {{ font-family: P; src: url('{(FONTS / 'Poppins-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@page {{ size: A4; margin: 0; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: T; color: #2b2118; direction: rtl; }}
.page {{ width: 210mm; height: 297mm; position: relative; overflow: hidden; background: #fff8ef; page-break-after: always; }}
.hero {{ position: relative; height: 128mm; color: #fff; overflow: hidden;
  background: radial-gradient(circle at 85% 10%, rgba(255,255,255,.22), transparent 45%), linear-gradient(150deg, #FF8C5A, #E2471A); }}
.hero .dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,.13) 1.2mm, transparent 1.2mm);
  background-size: 9mm 9mm; }}
.brand {{ position: absolute; right: 14mm; top: 14mm; display: flex; align-items: center; gap: 4mm; }}
.brand img {{ width: 20mm; height: 20mm; border-radius: 5mm; box-shadow: 0 2mm 5mm rgba(0,0,0,.25); }}
.brand .n {{ font-size: 30pt; font-weight: 800; line-height: 1; }}
.brand .e {{ font-family: P; font-size: 11pt; direction: ltr; text-align: right; opacity: .95; }}
.hero h1 {{ position: absolute; right: 14mm; top: 44mm; width: 108mm; font-size: 33pt; font-weight: 800; line-height: 1.2; }}
.hero .sub {{ position: absolute; right: 14mm; top: 82mm; width: 104mm; font-size: 13pt; font-weight: 500; line-height: 1.6; opacity: .97; }}
.hero .pill {{ position: absolute; right: 14mm; bottom: 9mm; background: #fff; color: #C2410C; border-radius: 10mm;
  padding: 2mm 5mm; font-size: 11pt; font-weight: 800; }}
.phone {{ position: absolute; left: 22mm; top: 12mm; width: 52mm; height: 106mm; background: #111; border-radius: 8mm; padding: 2mm;
  box-shadow: 0 4mm 10mm rgba(0,0,0,.35); transform: rotate(-5deg); }}
.phone img {{ width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 6.4mm; display: block; }}
.fl {{ position: absolute; filter: drop-shadow(0 2mm 2.5mm rgba(0,0,0,.3)); }}
h2 {{ font-size: 19pt; font-weight: 800; color: #E2471A; margin: 0 0 4mm; display: flex; align-items: center; gap: 3mm; }}
h2::before {{ content: ""; width: 3mm; height: 8mm; border-radius: 2mm; background: #E2471A; }}
.sec {{ padding: 8mm 14mm 0; }}
.steps {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; }}
.step {{ background: #fff; border-radius: 5mm; padding: 4mm; box-shadow: 0 1mm 3mm rgba(0,0,0,.07); border: .4mm solid #f3e2cc; }}
.step b {{ display: inline-flex; width: 9mm; height: 9mm; border-radius: 50%; background: #E2471A; color: #fff; align-items: center;
  justify-content: center; font-size: 13pt; font-weight: 800; }}
.step .t {{ font-size: 13pt; font-weight: 800; margin-top: 2mm; }}
.step .d {{ font-size: 10pt; color: #6b5a4c; line-height: 1.5; margin-top: 1mm; }}
.books {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; }}
.book {{ border-radius: 5mm; padding: 3mm; color: #fff; display: flex; align-items: center; gap: 2.5mm; min-height: 22mm; }}
.book img {{ width: 15mm; height: 15mm; object-fit: contain; background: rgba(255,255,255,.92); border-radius: 3mm; padding: 1mm; flex: none; }}
.book .t {{ font-size: 11pt; font-weight: 800; line-height: 1.2; }}
.book .c {{ font-size: 9.5pt; font-weight: 500; opacity: .95; }}
.book.total {{ background: #2b2d42; }}
.book.total .big {{ font-size: 22pt; font-weight: 800; line-height: 1; }}
.feat {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4.2mm; }}
.f {{ background: #fff; border-radius: 5mm; padding: 4.6mm 4.5mm; display: flex; gap: 3mm; align-items: center;
  border: .4mm solid #f3e2cc; box-shadow: 0 1mm 3mm rgba(0,0,0,.06); }}
.f img {{ width: 18mm; height: 18mm; object-fit: contain; flex: none; }}
.f .t {{ font-size: 13.5pt; font-weight: 800; color: #1f2340; }}
.f .d {{ font-size: 10.4pt; color: #5c4a3a; line-height: 1.5; margin-top: .6mm; }}
.vals {{ position: absolute; left: 14mm; right: 14mm; bottom: 10mm; display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; }}
.val {{ background: linear-gradient(150deg, #FF8C5A, #E2471A); color: #fff; border-radius: 6mm; padding: 5mm 4mm; text-align: center; }}
.val .t {{ font-size: 16pt; font-weight: 800; }}
.val .d {{ font-size: 10pt; font-weight: 500; opacity: .95; margin-top: 1mm; line-height: 1.4; }}
.top {{ height: 30mm; position: relative; color: #fff; background: linear-gradient(150deg, #FF8C5A, #E2471A); display: flex;
  align-items: center; padding: 0 14mm; gap: 4mm; }}
.top img {{ width: 15mm; height: 15mm; border-radius: 4mm; }}
.top .t {{ font-size: 22pt; font-weight: 800; }}
.top .s {{ font-size: 11pt; font-weight: 500; opacity: .95; margin-top: 1mm; }}
.foot {{ position: absolute; left: 0; right: 0; bottom: 0; height: 36mm; background: #2b2d42; color: #fff; display: flex;
  align-items: center; padding: 0 14mm; gap: 6mm; }}
.foot .qr {{ width: 26mm; background: #fff; border-radius: 3mm; padding: 1.5mm; flex: none; }}
.foot .t {{ font-size: 16pt; font-weight: 800; }}
.foot .s {{ font-size: 10.5pt; opacity: .9; line-height: 1.6; }}
.foot .l {{ font-family: P; direction: ltr; text-align: right; font-size: 9.5pt; }}
.foot .badge {{ margin-right: auto; background: #fff; color: #2b2d42; border-radius: 4mm; padding: 2.5mm 4mm; font-size: 11pt;
  font-weight: 800; text-align: center; line-height: 1.3; }}
.foot .badge small {{ display: block; font-family: P; font-size: 8pt; font-weight: 800; color: #E2471A; }}
"""


def qr(tmp):
    import segno
    p = tmp / "qr.png"
    segno.make("https://" + SITE + "/", error="m").save(str(p), scale=10, border=1, dark="#1f2340")
    return p.as_uri()


def front():
    floats = [(st("animals", "lion"), 6, 70, 26), (st("animals", "parrot"), 78, 8, 22), (st("animals", "elephant"), 76, 92, 26),
              (st("cars", "firetruck"), 2, 18, 22), (st("algeria", "dz_fennec"), 66, 52, 20)]
    fl = "".join(f'<img class="fl" src="{u}" style="left:{x}mm;top:{y}mm;width:{w}mm">' for u, x, y, w in floats)
    steps = [("اطبع الكتاب", "صفحات الكتب مجانية بصيغة PDF، أو اطلب الكتاب المطبوع."),
             ("افتح التطبيق", "اختر الكتاب من المكتبة داخل تطبيق يلا كتاب."),
             ("وجّه الكاميرا", "نحو الصفحة… فيظهر المجسّم حيًّا ويُقال اسمه.")]
    books = "".join(f'<div class="book" style="background:{c}"><img src="{u}"><div><div class="t">{E(n)}</div>'
                    f'<div class="c">{E(k)}</div></div></div>' for n, k, u, c in BOOKS)
    books += '<div class="book total"><div><div class="big">٩٢</div><div class="c">مجسّمًا ثلاثي الأبعاد في ٧ كتب</div></div></div>'
    return f"""<section class="page">
<div class="hero"><div class="dots"></div>
  <div class="brand"><img src="{ICON}"><div><div class="n">يلا كتاب</div><div class="e">Yalla Book</div></div></div>
  <h1>كتبٌ تنبض بالحياة بالأبعاد الثلاثة</h1>
  <div class="sub">وجّه الهاتف نحو صفحة من الكتاب، فيخرج منها الحصان والأسد وشاحنة الإطفاء ومقام الشهيد… ليتعلّم الطفل وهو يلعب.</div>
  <div class="pill">للأطفال من ٣ سنوات · العربية · Français · English</div>
  <div class="phone"><img src="{(ROOT / 'store/src/ar-horse.png').as_uri()}"></div>{fl}
</div>
<div class="sec"><h2>كيف يعمل؟</h2><div class="steps">{"".join(
    f'<div class="step"><b>{"١٢٣"[i]}</b><div class="t">{E(t)}</div><div class="d">{E(d)}</div></div>' for i, (t, d) in enumerate(steps))}</div></div>
<div class="sec"><h2>سبعة كتب في تطبيق واحد</h2><div class="books">{books}</div></div>
<div class="vals">
  <div class="val"><div class="t">تطبيق مجاني</div><div class="d">كل الكتب والألعاب داخل التطبيق</div></div>
  <div class="val"><div class="t">بلا إعلانات</div><div class="d">آمن للأطفال، ولا تتبّع</div></div>
  <div class="val"><div class="t">ثلاث لغات</div><div class="d">العربية والفرنسية والإنجليزية</div></div>
</div>
</section>"""


def back(tmp):
    feats = "".join(f'<div class="f"><img src="{u}"><div><div class="t">{E(t)}</div><div class="d">{E(d)}</div></div></div>'
                    for t, d, u in FEATURES)
    return f"""<section class="page">
<div class="top"><img src="{ICON}"><div><div class="t">كل ميزات يلا كتاب</div>
  <div class="s">تعلّم ممتع وآمن، بلغتنا وثقافتنا</div></div></div>
<div class="sec" style="padding-top:7mm"><div class="feat">{feats}</div></div>
<div class="foot"><img class="qr" src="{qr(tmp)}"><div><div class="t">اكتشف يلا كتاب</div>
  <div class="s">الكتب المجانية والمعلومات على موقعنا</div><div class="l">{E(SITE)}<br>{E(EMAIL)}</div></div>
  <div class="badge"><small>GOOGLE PLAY</small>قريبًا على<br>متجر غوغل بلاي</div></div>
</section>"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    f = tmp / "flyer.html"
    f.write_text(f'<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head>'
                 f'<body>{front()}{back(tmp)}</body></html>')
    out = OUT / "yalla-book-flyer-ar.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", f"--print-to-pdf={out}",
                    "--no-pdf-header-footer", f.as_uri()], check=True, capture_output=True, timeout=120)
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
