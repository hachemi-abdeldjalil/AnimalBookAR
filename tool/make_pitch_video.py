#!/usr/bin/env python3
"""Yalla Book animated pitch video in Arabic (investors, partners, contributors).

Each scene is an animated HTML page (real app screens in a phone, the app's 3D stickers, Arabic
titles in Tajawal) rendered frame by frame by tool/render_frames.mjs, read aloud by Google
Gemini text-to-speech (key in the macOS Keychain as "gemini-api-key"; without it, the macOS
voice), and joined with ffmpeg transitions. Output: video/yalla-book-pitch-ar.mp4

    python3 tool/make_pitch_video.py [--voice=Charon] [--only=3]   (--only renders one scene, for checking)
Save the key once:  security add-generic-password -U -a "$USER" -s gemini-api-key -w
"""
import base64
import html
import json
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GS = "/opt/homebrew/bin/gs"
OUT = ROOT / "video"
SRC = ROOT / "store" / "src"
APP = ROOT / "app"
FONTS = APP / "assets" / "fonts"
ICON = APP / "assets" / "brand" / "app_icon.png"
CLIP = ROOT / "tool" / "test-output" / "pitch-map.mp4"
ARG = {a.split("=", 1)[0][2:]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
VOICE = ARG.get("voice", "Charon")  # a Gemini prebuilt voice
ONLY = ARG.get("only")
SITE = "hachemi-abdeldjalil.github.io/AnimalBookAR"
EMAIL = "hachemi.abdeldjalil.pro@gmail.com"
W, H, FPS, T = 1920, 1080, 30, 0.6  # T: length of the transition between scenes
E = html.escape


def stickers(book, ids):
    folder = {"animals": "assets/thumbs", "cars": "assets/ar/books/cars/thumbs",
              "algeria": "assets/ar/books/algeria/thumbs", "letters_ar": "assets/ar/books/letters_ar/thumbs",
              "colors": "assets/ar/books/colors/thumbs", "shapes": "assets/ar/books/shapes/thumbs",
              "numbers": "assets/ar/books/numbers/thumbs"}[book]
    return [APP / folder / f"{i}_sticker.png" for i in ids]


# (narration, title, kind, screen, colours, stickers, transition into the next scene)
SCENES = [
    ("يلا كتاب. كتبٌ تنبض بالحياة.", "يلا كتاب", "logo", None, ("#FF8C5A", "#E2471A"),
     stickers("animals", ["horse", "lion", "elephant", "parrot"]) + stickers("cars", ["firetruck"]), "circleopen"),
    ("أطفالنا يقضون وقتًا طويلًا أمام الشاشات، لكنّ المحتوى التعليمي بلغتنا وثقافتنا ما زال قليلًا.",
     "الشاشة تأخذ وقت أطفالنا", "page", None, ("#4B5563", "#1F2937"), [], "smoothright"),
    ("مع يلا كتاب، يوجّه الطفل الهاتف نحو صفحة من الكتاب، فيظهر الحصان حيًّا بالأبعاد الثلاثة.",
     "الصفحة تصبح حيّة", "phone", "ar-horse.png", ("#FF8C5A", "#E2471A"),
     stickers("animals", ["horse", "fox", "cow"]), "zoomin"),
    ("يلمس الطفل كل جزء ليتعلّم اسمه، بالعربية والفرنسية والإنجليزية.",
     "ثلاث لغات في كل صفحة", "phone", "ar-firetruck.png", ("#3A86FF", "#1F5FCC"),
     stickers("cars", ["firetruck", "ambulance", "bus"]), "slideright"),
    ("سبعة كتب في تطبيق واحد: الحيوانات، السيارات، الحروف العربية، الألوان، الأشكال، الأرقام، وكنوز الجزائر.",
     "٧ كتب و٩٢ مجسّمًا ثلاثي الأبعاد", "phone", "app-library-ar.png", ("#7B61FF", "#4B33D6"),
     stickers("letters_ar", ["ar_01", "ar_02"]) + stickers("shapes", ["shape_circle"]) + stickers("numbers", ["num_3"]),
     "radial"),
    ("مستويات ومهمّات ونجوم وألعاب تجعل التعلّم مغامرة. بلا إعلانات، وصورة الكاميرا لا تغادر الهاتف أبدًا.",
     "التعلّم مغامرة", "clip", "app-zoo-map.png", ("#22B07D", "#0F8A5F"),
     stickers("animals", ["flamingo", "elephant", "giraffe"]), "smoothright"),
    ("وهويّتنا حاضرة: الفنك، مقام الشهيد، القصبة، وتيمقاد.", "كنوز الجزائر", "phone", "ar-fennec.png",
     ("#E9A23B", "#C47A12"), stickers("algeria", ["dz_memorial", "dz_casbah", "dz_timgad", "dz_flag"]), "circleopen"),
    ("التطبيق مجاني، والدخل يأتي من الكتب المطبوعة وعلب البطاقات، وهي جاهزة للمطبعة الآن.",
     "نموذج العمل", "products", None, ("#FF6B9A", "#D9437A"), [], "slideright"),
    ("اليوم: التطبيق جاهز وفي مرحلة الاختبار على متجر غوغل بلاي، والكتب والبطاقات جاهزة للطباعة.",
     "أين وصلنا", "status", None, ("#00A6A6", "#007A7A"), [], "smoothright"),
    ("نبحث عن شركاء: مستثمرين، ودور نشر، ومدارس، ومساهمين، لنوصل يلا كتاب إلى كل طفل.",
     "انضمّوا إلينا", "ask", None, ("#FF8C5A", "#E2471A"), [], "fadeblack"),
    ("يلا كتاب. لنصنع معًا كتبًا تنبض بالحياة.", "يلا كتاب", "end", None, ("#2B2D42", "#14151F"),
     stickers("animals", ["horse", "lion"]) + stickers("algeria", ["dz_fennec"]), None),
]

CSS = f"""
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
@font-face {{ font-family: T; src: url('{(FONTS / 'Tajawal-Medium.ttf').as_uri()}'); font-weight: 500; }}
@font-face {{ font-family: P; src: url('{(FONTS / 'Poppins-ExtraBold.ttf').as_uri()}'); font-weight: 800; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: {W}px; height: {H}px; overflow: hidden; position: relative; font-family: T; color: #fff; direction: rtl;
  background: linear-gradient(150deg, var(--a), var(--b)); }}
.blob {{ position: absolute; border-radius: 50%; filter: blur(40px); opacity: .35; background: #fff; }}
.b1 {{ width: 700px; height: 700px; right: -150px; top: -250px; animation: drift 9s ease-in-out infinite alternate; }}
.b2 {{ width: 500px; height: 500px; left: -120px; bottom: -220px; opacity: .2; animation: drift 11s ease-in-out infinite alternate-reverse; }}
@keyframes drift {{ to {{ transform: translate(-160px, 120px) scale(1.15); }} }}
.dots {{ position: absolute; inset: -60px; background-image: radial-gradient(rgba(255,255,255,.12) 3px, transparent 3px);
  background-size: 46px 46px; animation: dots 20s linear infinite; }}
@keyframes dots {{ to {{ transform: translate(46px, 46px); }} }}
@keyframes up {{ from {{ opacity: 0; transform: translateY(50px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes pop {{ 0% {{ opacity: 0; transform: scale(.2) rotate(-25deg); }} 70% {{ opacity: 1; transform: scale(1.12) rotate(4deg); }}
  100% {{ opacity: 1; transform: scale(1) rotate(0); }} }}
@keyframes bob {{ from {{ transform: translateY(-14px) rotate(-4deg); }} to {{ transform: translateY(14px) rotate(4deg); }} }}
@keyframes phoneIn {{ from {{ opacity: 0; transform: translateX(-600px) rotate(-18deg); }} 70% {{ opacity: 1; transform: translateX(30px) rotate(3deg); }}
  to {{ opacity: 1; transform: none; }} }}
@keyframes float {{ from {{ transform: translateY(-10px) rotate(-1.5deg); }} to {{ transform: translateY(12px) rotate(1.5deg); }} }}
@keyframes ripple {{ 0% {{ transform: scale(.3); opacity: .9; }} 100% {{ transform: scale(2.4); opacity: 0; }} }}
@keyframes slideIn {{ from {{ opacity: 0; transform: translateX(-120px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}
@keyframes twinkle {{ 0%,100% {{ opacity: .2; transform: scale(.6); }} 50% {{ opacity: 1; transform: scale(1.2); }} }}
@keyframes grey {{ from {{ filter: saturate(1); }} to {{ filter: saturate(.15) brightness(.8); }} }}
@keyframes flyIn {{ from {{ opacity: 0; transform: translateY(500px) rotate(30deg) scale(.6); }} to {{ opacity: 1; }} }}
.text {{ position: absolute; right: 150px; top: 0; bottom: 0; width: 900px; display: flex; flex-direction: column; justify-content: center; }}
.kicker {{ font-size: 30px; font-weight: 800; opacity: .9; display: flex; align-items: center; gap: 14px; animation: up .6s .1s both; }}
.kicker img {{ width: 54px; height: 54px; border-radius: 14px; }}
h1 {{ font-size: 92px; font-weight: 800; line-height: 1.12; margin-top: 18px; text-shadow: 0 6px 24px rgba(0,0,0,.2); }}
h1 .w {{ display: inline-block; animation: up .55s both; }}
.cap {{ font-size: 42px; font-weight: 500; line-height: 1.55; margin-top: 30px; background: rgba(0,0,0,.2);
  border-radius: 26px; padding: 24px 32px; animation: up .7s .7s both; }}
.pw {{ position: absolute; left: 250px; top: 110px; width: 420px; height: 860px; animation: phoneIn 1.1s cubic-bezier(.2,.8,.3,1) both; }}
.phone {{ width: 100%; height: 100%; background: #111; border-radius: 64px; padding: 16px; box-shadow: 0 40px 90px rgba(0,0,0,.4);
  animation: float 3.2s 1.1s ease-in-out infinite alternate; }}
.phone img, .phone video {{ width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 50px; display: block; }}
.st {{ position: absolute; width: 190px; animation: pop .7s both; }}
.st img {{ width: 100%; filter: drop-shadow(0 14px 18px rgba(0,0,0,.35)); animation: bob 2.4s ease-in-out infinite alternate; }}
.tap {{ position: absolute; width: 110px; height: 110px; border-radius: 50%; border: 8px solid #fff;
  animation: ripple 1.3s ease-out infinite; opacity: 0; }}
.center {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }}
.rays {{ position: absolute; left: 50%; top: 50%; width: 2200px; height: 2200px; margin: -1100px 0 0 -1100px; opacity: .14;
  background: repeating-conic-gradient(#fff 0 8deg, transparent 8deg 20deg); animation: spin 30s linear infinite; }}
.logo {{ width: 260px; height: 260px; border-radius: 64px; box-shadow: 0 30px 80px rgba(0,0,0,.35); animation: pop .9s .1s both; }}
.center h1 {{ font-size: 150px; margin-top: 26px; }}
.center .en {{ font-family: P; font-size: 46px; direction: ltr; animation: up .6s .8s both; }}
.center .cap {{ background: none; font-size: 52px; margin-top: 4px; animation-delay: 1s; }}
.spark {{ position: absolute; width: 40px; height: 40px; background: #FFE27A;
  clip-path: polygon(50% 0, 62% 38%, 100% 50%, 62% 62%, 50% 100%, 38% 62%, 0 50%, 38% 38%); animation: twinkle 1.6s ease-in-out infinite; }}
.page {{ position: absolute; left: 230px; top: 140px; width: 560px; height: 792px; border-radius: 8px;
  box-shadow: 0 30px 80px rgba(0,0,0,.45); animation: phoneIn 1s both, grey 2.5s 1s both; }}
.covers img {{ position: absolute; width: 330px; border-radius: 10px; box-shadow: 0 24px 60px rgba(0,0,0,.4); }}
.list {{ position: absolute; left: 170px; top: 200px; width: 740px; background: #fff; color: #1f2340; border-radius: 34px;
  padding: 30px 40px; box-shadow: 0 30px 80px rgba(0,0,0,.3); animation: up .6s both; }}
.list div {{ font-size: 40px; font-weight: 800; padding: 16px 0; display: flex; gap: 18px; align-items: center;
  border-bottom: 2px solid #eee; animation: slideIn .5s both; }}
.list div:last-child {{ border: 0; }}
.list b {{ flex: none; width: 58px; height: 58px; border-radius: 50%; background: var(--b); color: #fff; display: flex;
  align-items: center; justify-content: center; font-size: 34px; animation: pop .5s both; animation-delay: inherit; }}
.contact {{ font-family: P; direction: ltr; font-size: 32px; margin-top: 14px; animation: up .6s 1.2s both; }}
.qr {{ width: 190px; background: #fff; padding: 12px; border-radius: 18px; margin-top: 22px; animation: pop .7s 1.5s both; }}
.k-end .logo {{ width: 170px; height: 170px; border-radius: 44px; }}
.k-end h1 {{ font-size: 110px; margin-top: 14px; }}
"""


def words(title, start=0.25):
    return "".join(f'<span class="w" style="animation-delay:{start + i * 0.09:.2f}s">{E(w)}</span> '
                   for i, w in enumerate(title.split()))


def sticker_html(paths, spots, start=0.9):
    return "".join(f'<div class="st" style="left:{x}px;top:{y}px;width:{w}px;animation-delay:{start + i * 0.18:.2f}s">'
                   f'<img src="{p.as_uri()}" style="animation-delay:-{i * 0.7:.1f}s"></div>'
                   for i, (p, (x, y, w)) in enumerate(zip(paths, spots)))


def scene_html(i, narration, title, kind, screen, colours, sts, tmp):
    text = (f'<div class="text"><div class="kicker"><img src="{ICON.as_uri()}">يلا كتاب | Yalla Book</div>'
            f'<h1>{words(title)}</h1><div class="cap">{E(narration)}</div></div>')
    spots_phone = [(80, 150, 200), (640, 120, 170), (70, 700, 190), (660, 690, 170)]
    if kind in ("logo", "end"):
        sparks = "".join(f'<div class="spark" style="left:{x}px;top:{y}px;animation-delay:-{k * 0.4:.1f}s"></div>'
                         for k, (x, y) in enumerate([(380, 220), (1500, 180), (300, 820), (1560, 800), (1700, 480)]))
        extra = ""
        if kind == "end":
            extra = f'<div class="contact">{E(EMAIL)}<br>{E(SITE)}</div><img class="qr" src="{qr(tmp).as_uri()}">'
        spots = [(150, 360, 260), (1480, 300, 230), (260, 690, 230), (1430, 700, 250), (820, 40, 180)]
        body = (f'<div class="rays"></div>{sparks}{sticker_html(sts, spots, 0.6)}'
                f'<div class="center k-{kind}"><img class="logo" src="{ICON.as_uri()}"><h1>{words(title, 0.45)}</h1>'
                f'<div class="en">Yalla Book</div><div class="cap">كتبٌ تنبض بالحياة</div>{extra}</div>')
    elif kind in ("phone", "clip"):
        media = (f'<video src="{CLIP.as_uri()}" muted playsinline></video>' if kind == "clip" and CLIP.exists()
                 else f'<img src="{(SRC / screen).as_uri()}">')
        taps = ""
        if kind == "phone" and screen.startswith("ar-"):
            taps = "".join(f'<div class="tap" style="left:{x}px;top:{y}px;animation-delay:{d}s"></div>'
                           for x, y, d in [(395, 330, 1.6), (470, 410, 2.4), (360, 450, 3.2)])
        body = f'<div class="pw"><div class="phone">{media}</div></div>{taps}{sticker_html(sts, spots_phone)}{text}'
    elif kind == "page":
        body = f'<img class="page" src="{page_image(tmp).as_uri()}">{text}'
    elif kind == "products":
        spots = [(120, 230, -10, 0.3), (370, 170, 0, 0.6), (620, 230, 10, 0.9)]
        imgs = "".join(f'<img src="{p.as_uri()}" style="left:{x}px;top:{y}px;transform:rotate({r}deg);'
                       f'animation:flyIn .8s {d}s cubic-bezier(.2,.8,.3,1) both">'
                       for p, (x, y, r, d) in zip(covers(tmp), spots))
        body = f'<div class="covers">{imgs}</div>{text}'
    else:
        rows = (["التطبيق جاهز: ٧ كتب و٩٢ مجسّمًا", "في الاختبار على Google Play", "كتب مطبوعة جاهزة للمطبعة",
                 "علب بطاقات جاهزة للطباعة", "موقع وكتب PDF مجانية"] if kind == "status" else
                ["مستثمرون", "دور نشر ومطابع", "مدارس وروضات", "مساهمون ومطوّرون"])
        marks = ["✓"] * 5 if kind == "status" else ["١", "٢", "٣", "٤"]
        body = ('<div class="list">' + "".join(
            f'<div style="animation-delay:{0.7 + k * 0.45:.2f}s"><b>{m}</b>{E(r)}</div>'
            for k, (m, r) in enumerate(zip(marks, rows))) + "</div>" + text)
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body style="--a:{colours[0]};--b:{colours[1]}"><div class="blob b1"></div><div class="blob b2"></div>'
            f'<div class="dots"></div>{body}</body></html>')


def qr(tmp):
    p = tmp / "qr.png"
    if not p.exists():
        import segno
        segno.make("https://" + SITE + "/", error="m").save(str(p), scale=10, border=1, dark="#1f2340")
    return p


def page_image(tmp):
    out = tmp / "page-horse.jpg"
    subprocess.run(["sips", "-s", "format", "jpeg", str(ROOT / "book/pages/horse.png"), "--out", str(out)],
                   check=True, capture_output=True)
    return out


def covers(tmp):
    """Front covers of three print-shop books (book/printshop, from tool/make_printshop.py)."""
    from PIL import Image
    out = []
    for b in ("animals", "algeria", "letters_ar"):
        png = tmp / f"cover-{b}.png"
        subprocess.run([GS, "-q", "-o", str(png), "-sDEVICE=png16m", "-r100", "-dFirstPage=1", "-dLastPage=1",
                        str(ROOT / "book/printshop" / b / f"{b}-cover-CMYK.pdf")], check=True)
        px = 100 / 25.4
        im = Image.open(png).convert("RGB").crop((round(9 * px), round(9 * px), round(219 * px), round(306 * px)))
        out.append(tmp / f"cover-{b}.jpg")
        im.save(out[-1], quality=90)
    return out


# ---- voice ----------------------------------------------------------------------------------------------------

def gemini_key():
    r = subprocess.run(["security", "find-generic-password", "-s", "gemini-api-key", "-w"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def gemini_tts_model(key):
    if "model" in ARG:  # --model=gemini-2.5-flash-preview-tts (each model has its own free daily quota)
        return "models/" + ARG["model"]
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                 headers={"x-goog-api-key": key})
    names = [m["name"] for m in json.load(urllib.request.urlopen(req, timeout=60)).get("models", [])]
    tts = [n for n in names if "tts" in n]
    if not tts:
        raise SystemExit("No text-to-speech model is available for this Gemini key.")
    # the newest non-lite Flash voice: Pro has no free quota, Lite sounds flatter
    flash = sorted((n for n in tts if "flash" in n and "lite" not in n), reverse=True)
    return flash[0] if flash else tts[0]


def gemini_tts(key, model, text, out_wav):
    prompt = text  # the text alone: style instructions get read aloud by some models
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    for attempt in range(6):  # the free tier allows a few requests a minute
        try:
            res = json.load(urllib.request.urlopen(req, timeout=180))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            time.sleep(20 * (attempt + 1))
    part = res["candidates"][0]["content"]["parts"][0]["inlineData"]
    audio, mime = base64.b64decode(part["data"]), part.get("mimeType", "")
    if "wav" in mime:  # newer models send a whole WAV file, older ones raw 16-bit PCM ("audio/L16;rate=24000")
        out_wav.write_bytes(audio)
        return
    rate = int(mime.split("rate=")[-1].split(";")[0]) if "rate=" in mime else 24000
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(audio)


def speak(i, text, tmp, key, model):
    who = VOICE if key else "Majed"
    cache = OUT / "voice" / f"{who}-{ARG.get('model', 'auto')}-{i:02d}.wav"  # keep generated audio between runs
    meta = cache.with_suffix(".txt")
    if cache.exists() and meta.exists() and meta.read_text() == text:
        return cache
    cache.parent.mkdir(parents=True, exist_ok=True)
    if key:
        gemini_tts(key, model, text, cache)
    else:
        aiff = tmp / f"s{i}.aiff"
        subprocess.run(["say", "-v", "Majed", "-r", "165", "-o", str(aiff), text], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff), str(cache)], check=True)
    meta.write_text(text)
    return cache


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                check=True, capture_output=True, text=True).stdout)


def main():
    OUT.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    key = gemini_key()
    model = gemini_tts_model(key) if key else None
    print("voice:", f"Gemini {model.split('/')[-1]} / {VOICE}" if key else "macOS Majed (no Gemini key in the Keychain)")
    picks = [int(ONLY) - 1] if ONLY else list(range(len(SCENES)))
    clips, durs, audios = [], [], []
    for i in picks:
        narration, title, kind, screen, colours, sts, _ = SCENES[i]
        wav = speak(i, narration, tmp, key, model)
        d = round(duration(wav) + 1.3 + (T if i < len(SCENES) - 1 else 0), 2)
        page = tmp / f"s{i}.html"
        page.write_text(scene_html(i, narration, title, kind, screen, colours, sts, tmp))
        frames = tmp / f"f{i}"
        subprocess.run(["node", str(ROOT / "tool/render_frames.mjs"), str(page), str(d), str(frames), str(FPS)],
                       check=True, capture_output=True)
        clip = tmp / f"c{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "%05d.jpg"),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(clip)], check=True)
        clips.append(clip)
        durs.append(d)
        audios.append(wav)
        print(f"scene {i + 1}/{len(SCENES)}: {d:.1f}s  {title}")
    # video: the scenes chained with transitions; audio: each scene's voice placed where its scene starts
    n = len(clips)
    inputs = [x for c in clips for x in ("-i", str(c))] + [x for a in audios for x in ("-i", str(a))]
    graph, last, offset = [], "0:v", 0.0
    for k in range(1, n):
        offset += durs[k - 1] - T
        graph.append(f"[{last}][{k}:v]xfade=transition={SCENES[picks[k - 1]][6] or 'fade'}:duration={T}:offset={offset:.3f}[v{k}]")
        last = f"v{k}"
    starts = [sum(durs[:k]) - k * T for k in range(n)]
    for k in range(n):
        graph.append(f"[{n + k}:a]aresample=48000,adelay={int(starts[k] * 1000)}:all=1[a{k}]")
    graph.append("".join(f"[a{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0[aout]")
    out = OUT / ("yalla-book-pitch-ar.mp4" if not ONLY else f"scene-{ONLY}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(graph),
                    "-map", f"[{last}]" if n > 1 else "0:v", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
                   check=True)
    print(f"wrote {out.relative_to(ROOT)} ({duration(out):.0f}s)")


if __name__ == "__main__":
    main()
