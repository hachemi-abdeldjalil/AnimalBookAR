#!/usr/bin/env python3
"""Yalla Book pitch video in Arabic (for investors, partners and contributors).

Each scene is a 1920x1080 picture made from HTML in headless Chrome (real app screens in a
phone frame, Arabic captions with the app's Tajawal font), read aloud by a macOS voice;
ffmpeg adds a slow zoom, fades and, when tool/test-output/pitch-map.mp4 exists, plays that
screen recording inside the phone. Output: video/yalla-book-pitch-ar.mp4

    python3 tool/make_pitch_video.py [--voice=Majed] [--rate=165]
"""
import html
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
GS = "/opt/homebrew/bin/gs"
OUT = ROOT / "video"
SRC = ROOT / "store" / "src"
FONTS = ROOT / "app" / "assets" / "fonts"
ICON = ROOT / "app" / "assets" / "brand" / "app_icon.png"
CLIP = ROOT / "tool" / "test-output" / "pitch-map.mp4"
VOICE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--voice=")), "Majed")
RATE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--rate=")), "165")
SITE = "hachemi-abdeldjalil.github.io/AnimalBookAR"
EMAIL = "hachemi.abdeldjalil.pro@gmail.com"
W, H, FPS = 1920, 1080, 30
PHONE = (250, 110, 420, 860)  # x, y, w, h of the phone frame; the screen is inset by 16 px
E = html.escape

# (narration, title, visual, colours)
SCENES = [
    ("يلا كتاب. كتبٌ تنبض بالحياة.",
     "يلا كتاب", ("logo",), ("#FF8C5A", "#E2471A")),
    ("أطفالنا يقضون وقتًا طويلًا أمام الشاشات، لكنّ المحتوى التعليمي بلغتنا وثقافتنا ما زال قليلًا.",
     "الشاشة تأخذ وقت أطفالنا", ("page", "page-horse.png"), ("#4B5563", "#1F2937")),
    ("مع يلا كتاب، يوجّه الطفل الهاتف نحو صفحة من الكتاب، فيظهر الحصان حيًّا بالأبعاد الثلاثة.",
     "الصفحة تصبح حيّة", ("phone", "ar-horse.png"), ("#FF8C5A", "#E2471A")),
    ("يلمس الطفل كل جزء ليتعلّم اسمه، بالعربية والفرنسية والإنجليزية.",
     "ثلاث لغات في كل صفحة", ("phone", "ar-firetruck.png"), ("#3A86FF", "#1F5FCC")),
    ("سبعة كتب في تطبيق واحد: الحيوانات، السيارات، الحروف العربية، الألوان، الأشكال، الأرقام، وكنوز الجزائر.",
     "٧ كتب و٩٢ مجسّمًا ثلاثي الأبعاد", ("phone", "app-library-ar.png"), ("#7B61FF", "#4B33D6")),
    ("مستويات ومهمّات ونجوم وألعاب تجعل التعلّم مغامرة. بلا إعلانات، وصورة الكاميرا لا تغادر الهاتف أبدًا.",
     "التعلّم مغامرة", ("clip", "app-zoo-map.png"), ("#22B07D", "#0F8A5F")),
    ("وهويّتنا حاضرة: الفنك، مقام الشهيد، القصبة، وتيمقاد.",
     "كنوز الجزائر", ("phone", "ar-fennec.png"), ("#E9A23B", "#C47A12")),
    ("التطبيق مجاني، والدخل يأتي من الكتب المطبوعة وعلب البطاقات، وهي جاهزة للمطبعة الآن.",
     "نموذج العمل", ("products",), ("#FF6B9A", "#D9437A")),
    ("اليوم: التطبيق جاهز وفي مرحلة الاختبار على متجر غوغل بلاي، والكتب والبطاقات جاهزة للطباعة.",
     "أين وصلنا", ("status",), ("#00A6A6", "#007A7A")),
    ("نبحث عن شركاء: مستثمرين، ودور نشر، ومدارس، ومساهمين، لنوصل يلا كتاب إلى كل طفل.",
     "انضمّوا إلينا", ("ask",), ("#FF8C5A", "#E2471A")),
    ("يلا كتاب. لنصنع معًا كتبًا تنبض بالحياة.",
     "يلا كتاب", ("end",), ("#2B2D42", "#14151F")),
]

CSS = f"""
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-Medium.ttf').as_uri()}'); font-weight: 500; }}
@font-face {{ font-family: P; src: url('{(FONTS / 'Poppins-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: {W}px; height: {H}px; overflow: hidden; position: relative; font-family: T; color: #fff; direction: rtl; }}
.bg {{ position: absolute; inset: 0; }}
.dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,.10) 3px, transparent 3px);
  background-size: 46px 46px; }}
.text {{ position: absolute; right: 150px; top: 0; bottom: 0; width: 900px; display: flex; flex-direction: column;
  justify-content: center; }}
.kicker {{ font-size: 30px; font-weight: 800; opacity: .85; letter-spacing: 1px; display: flex; align-items: center; gap: 14px; }}
.kicker img {{ width: 54px; height: 54px; border-radius: 14px; }}
h1 {{ font-size: 92px; font-weight: 800; line-height: 1.1; margin-top: 18px; text-shadow: 0 6px 24px rgba(0,0,0,.2); }}
.cap {{ font-size: 44px; font-weight: 500; line-height: 1.55; margin-top: 30px; background: rgba(0,0,0,.18);
  border-radius: 26px; padding: 24px 32px; }}
.phone {{ position: absolute; left: {PHONE[0]}px; top: {PHONE[1]}px; width: {PHONE[2]}px; height: {PHONE[3]}px;
  background: #111; border-radius: 64px; padding: 16px; box-shadow: 0 40px 90px rgba(0,0,0,.4); }}
.phone img {{ width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 50px; display: block; }}
.center {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; }}
.center .logo {{ width: 260px; height: 260px; border-radius: 64px; box-shadow: 0 30px 80px rgba(0,0,0,.35); }}
.center h1 {{ font-size: 150px; margin-top: 30px; }}
.center .en {{ font-family: P; font-size: 46px; direction: ltr; opacity: .95; }}
.center .cap {{ background: none; font-size: 52px; margin-top: 6px; }}
.page {{ position: absolute; left: 230px; top: 140px; width: 560px; height: 792px; transform: rotate(-4deg);
  box-shadow: 0 30px 80px rgba(0,0,0,.45); border-radius: 8px; filter: saturate(.35) brightness(.9); }}
.covers {{ position: absolute; left: 120px; top: 170px; width: 820px; height: 760px; }}
.covers img {{ position: absolute; width: 330px; border-radius: 10px; box-shadow: 0 24px 60px rgba(0,0,0,.4); }}
.list {{ position: absolute; left: 170px; top: 210px; width: 720px; background: #fff; color: #1f2340; border-radius: 34px;
  padding: 34px 40px; box-shadow: 0 30px 80px rgba(0,0,0,.3); }}
.list div {{ font-size: 40px; font-weight: 800; padding: 16px 0; display: flex; gap: 18px; align-items: center;
  border-bottom: 2px solid #eee; }}
.list div:last-child {{ border: 0; }}
.list b {{ flex: none; width: 58px; height: 58px; border-radius: 50%; background: var(--c); color: #fff; display: flex;
  align-items: center; justify-content: center; font-size: 34px; }}
.contact {{ font-family: P; direction: ltr; font-size: 34px; margin-top: 26px; opacity: .95; }}
.end .logo {{ width: 170px; height: 170px; border-radius: 44px; }}
.end h1 {{ font-size: 110px; margin-top: 16px; }}
.end .contact {{ margin-top: 14px; }}
.qr {{ width: 200px; background: #fff; padding: 12px; border-radius: 18px; margin-top: 30px; }}
"""


def bg(colours):
    return (f'<div class="bg" style="background: radial-gradient(circle at 80% 15%, rgba(255,255,255,.18), transparent 45%),'
            f' linear-gradient(150deg, {colours[0]}, {colours[1]})"></div><div class="dots"></div>')


def text_block(title, narration):
    return (f'<div class="text"><div class="kicker"><img src="{ICON.as_uri()}">يلا كتاب | Yalla Book</div>'
            f'<h1>{E(title)}</h1><div class="cap">{E(narration)}</div></div>')


def scene_html(narration, title, visual, colours, tmp):
    kind = visual[0]
    if kind in ("logo", "end"):
        extra = ""
        if kind == "end":
            extra = (f'<div class="contact">{E(EMAIL)}<br>{E(SITE)}</div>'
                     f'<img class="qr" src="{qr(tmp).as_uri()}">')
        body = (f'<div class="center {kind}"><img class="logo" src="{ICON.as_uri()}"><h1>{E(title)}</h1>'
                f'<div class="en">Yalla Book</div><div class="cap">كتبٌ تنبض بالحياة</div>{extra}</div>')
    else:
        left = ""
        if kind in ("phone", "clip"):
            left = f'<div class="phone"><img src="{(SRC / visual[1]).as_uri()}"></div>'
        elif kind == "page":
            left = f'<img class="page" src="{page_image(tmp).as_uri()}">'
        elif kind == "products":
            imgs = covers(tmp)
            spots = [(0, 60, -8), (250, 0, 0), (500, 60, 8)]
            left = '<div class="covers">' + "".join(
                f'<img src="{p.as_uri()}" style="left:{x}px;top:{y}px;transform:rotate({r}deg)">'
                for p, (x, y, r) in zip(imgs, spots)) + "</div>"
        elif kind == "status":
            rows = ["التطبيق جاهز: ٧ كتب و٩٢ مجسّمًا", "في الاختبار على Google Play", "كتب مطبوعة جاهزة للمطبعة",
                    "علب بطاقات جاهزة للطباعة", "موقع وكتب PDF مجانية"]
            left = '<div class="list">' + "".join(f"<div><b>✓</b>{E(r)}</div>" for r in rows) + "</div>"
        elif kind == "ask":
            rows = [("١", "مستثمرون"), ("٢", "دور نشر ومطابع"), ("٣", "مدارس وروضات"), ("٤", "مساهمون ومطوّرون")]
            left = '<div class="list">' + "".join(f"<div><b>{n}</b>{E(r)}</div>" for n, r in rows) + "</div>"
        body = left + text_block(title, narration)
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body style="--c:{colours[1]}">{bg(colours)}{body}</body></html>')


def qr(tmp):
    p = tmp / "qr.png"
    if not p.exists():
        import segno
        segno.make("https://" + SITE + "/", error="m").save(str(p), scale=10, border=1, dark="#1f2340")
    return p


def page_image(tmp):
    """The plain printed horse page, for the "before" scene."""
    src = ROOT / "book" / "pages" / "horse.png"
    out = tmp / "page-horse.jpg"
    subprocess.run(["sips", "-s", "format", "jpeg", str(src), "--out", str(out)], check=True, capture_output=True)
    return out


def covers(tmp):
    """Front covers of three print-shop books (book/printshop, built by tool/make_printshop.py)."""
    from PIL import Image
    out = []
    for b in ("animals", "algeria", "letters_ar"):
        pdf = ROOT / "book" / "printshop" / b / f"{b}-cover-CMYK.pdf"
        png = tmp / f"cover-{b}.png"
        subprocess.run([GS, "-q", "-o", str(png), "-sDEVICE=png16m", "-r100", "-dFirstPage=1", "-dLastPage=1", str(pdf)],
                       check=True)
        im = Image.open(png).convert("RGB")
        px = 100 / 25.4
        im = im.crop((round(9 * px), round(9 * px), round(219 * px), round(306 * px)))
        jpg = tmp / f"cover-{b}.jpg"
        im.save(jpg, quality=90)
        out.append(jpg)
    return out


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                check=True, capture_output=True, text=True).stdout)


def main():
    OUT.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    parts = []
    for i, (narration, title, visual, colours) in enumerate(SCENES):
        f = tmp / f"s{i}.html"
        f.write_text(scene_html(narration, title, visual, colours, tmp))
        png = tmp / f"s{i}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={W},{H}", "--force-device-scale-factor=1", f"--screenshot={png}", f.as_uri()],
                       check=True, capture_output=True, timeout=120)
        aiff = tmp / f"s{i}.aiff"
        subprocess.run(["say", "-v", VOICE, "-r", RATE, "-o", str(aiff), narration], check=True)
        d = round(duration(aiff) + 1.2, 2)  # breathing room after each sentence
        n = int(d * FPS)
        fade = f"fade=t=in:st=0:d=0.4,fade=t=out:st={d - 0.4:.2f}:d=0.4"
        zoom = (f"scale={W * 2}:{H * 2},zoompan=z='min(1+0.0004*on,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={n}:s={W}x{H}:fps={FPS}")
        part = tmp / f"p{i}.mp4"
        if visual[0] == "clip" and CLIP.exists():
            # the recording plays in the phone's screen; a transparent frame on top rounds its corners
            frame = tmp / "frame.png"
            if not frame.exists():
                ff = tmp / "frame.html"
                ff.write_text(f'<!doctype html><html><head><style>{CSS} body{{background:transparent}} '
                              f'.phone{{background:transparent;border:16px solid #111;padding:0;box-shadow:none}}</style>'
                              f'</head><body><div class="phone"></div></body></html>')
                subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={W},{H}",
                                "--default-background-color=00000000", "--force-device-scale-factor=1",
                                f"--screenshot={frame}", ff.as_uri()], check=True, capture_output=True, timeout=120)
            x, y, w, h = PHONE
            sw, sh = w - 32, h - 32
            vf = (f"[0:v]scale={W}:{H},setsar=1[b];[1:v]scale={sw}:-2,crop={sw}:{sh}:0:0,setsar=1[c];"
                  f"[b][c]overlay={x + 16}:{y + 16}:shortest=1[bc];[bc][2:v]overlay=0:0,{fade},format=yuv420p[v]")
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(d), "-i", str(png),
                   "-stream_loop", "-1", "-t", str(d), "-i", str(CLIP), "-loop", "1", "-t", str(d), "-i", str(frame),
                   "-i", str(aiff), "-filter_complex", vf, "-map", "[v]", "-map", "3:a"]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-i", str(aiff),
                   "-filter_complex", f"[0:v]{zoom},{fade},format=yuv420p[v]", "-map", "[v]", "-map", "1:a"]
        cmd += ["-af", f"apad,atrim=0:{d},afade=t=in:d=0.2", "-t", str(d), "-r", str(FPS), "-c:v", "libx264", "-preset",
                "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", str(part)]
        subprocess.run(cmd, check=True)
        parts.append(part)
        print(f"scene {i + 1}/{len(SCENES)}: {d:.1f}s  {title}")
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = OUT / "yalla-book-pitch-ar.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    print(f"wrote {out.relative_to(ROOT)} ({duration(out):.0f}s)")


if __name__ == "__main__":
    main()
