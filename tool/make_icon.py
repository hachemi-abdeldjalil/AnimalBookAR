#!/usr/bin/env python3
"""Draws the Yalla Book app icon (a rocket taking off from an open book, on
the brand orange) and writes the Android launcher icons, the adaptive icon layers,
the splash picture and the iOS app icons.

    python3 tool/make_icon.py
"""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "app" / "android" / "app" / "src" / "main" / "res"
N = 1024


def gradient(size, top, bottom):
    g = Image.new("RGB", (1, 2))
    g.putpixel((0, 0), top)
    g.putpixel((0, 1), bottom)
    return g.resize((size, size), Image.BICUBIC)


def shaded(mask, light, dark, angle=0.0):
    """Fill a mask with a soft left-light / right-dark gradient, like a lit 3D surface."""
    w, h = mask.size
    g = Image.new("RGB", (256, 1))
    for x in range(256):
        t = x / 255
        t = 0.5 - 0.5 * math.cos(t * math.pi)
        g.putpixel((x, 0), tuple(int(light[i] + (dark[i] - light[i]) * t) for i in range(3)))
    g = g.resize((w, h), Image.BICUBIC).convert("RGBA")
    g.putalpha(mask)
    return g


def rocket(size):
    """A chunky cartoon rocket pointing up, lit from the left (transparent layer)."""
    S = 4  # draw big, shrink at the end for smooth edges
    W, H = 420 * S, 760 * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx = W // 2

    def poly_mask(pts):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in pts], fill=255)
        return m

    def ogive(x0, x1, top, bottom, n=40):
        pts = []
        half = (x1 - x0) / 2
        mid = (x0 + x1) / 2
        for i in range(n + 1):  # right side, tip to bottom
            t = i / n
            pts.append((mid + half * math.sin(t * math.pi / 2) ** 0.8, top + (bottom - top) * (1 - math.cos(t * math.pi / 2)) * 0.62 + (bottom - top) * 0.38 * t))
        pts += [(x1, bottom), (x0, bottom)]
        for i in range(n, -1, -1):
            t = i / n
            pts.append((mid - half * math.sin(t * math.pi / 2) ** 0.8, top + (bottom - top) * (1 - math.cos(t * math.pi / 2)) * 0.62 + (bottom - top) * 0.38 * t))
        return pts

    # flame (behind everything)
    fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    for (w, top, bot, col) in [(118, 560, 760, (255, 140, 40, 255)), (80, 560, 715, (255, 200, 60, 255)), (42, 560, 660, (255, 248, 200, 255))]:
        pts = [(210 - w / 2, top), (210 + w / 2, top)]
        for i in range(21):
            a = i / 20 * math.pi
            pts.append((210 + w / 2 * math.cos(a), top + (bot - top) * (0.35 + 0.65 * math.sin(a) ** 3) if 0 < i < 20 else top + 20))
        fd.polygon([(x * S, y * S) for x, y in pts], fill=col)
    im.alpha_composite(fl.filter(ImageFilter.GaussianBlur(3 * S)))

    # fins
    red_l, red_d = (240, 84, 84), (178, 34, 52)
    for side in (-1, 1):
        pts = [(210 + side * 70, 400), (210 + side * 150, 510), (210 + side * 152, 590), (210 + side * 70, 540)]
        im.alpha_composite(shaded(poly_mask(pts), red_l, red_d) if side < 0 else shaded(poly_mask(pts), (220, 64, 70), (150, 26, 44)))
    # nozzle
    im.alpha_composite(shaded(poly_mask([(160, 545), (260, 545), (245, 585), (175, 585)]), (130, 140, 160), (60, 66, 84)))
    # body
    body = ogive(130, 290, 40, 560)
    im.alpha_composite(shaded(poly_mask(body), (255, 255, 255), (196, 204, 222)))
    # nose cone: the body clipped above a curved line
    nose = Image.new("L", (W, H), 0)
    ImageDraw.Draw(nose).ellipse([60 * S, -80 * S, 360 * S, 200 * S], fill=255)
    nose = ImageChops.multiply(nose, poly_mask(body))
    im.alpha_composite(shaded(nose, red_l, red_d))
    # belly band
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle([0, 470 * S, W, 500 * S], fill=255)
    im.alpha_composite(shaded(ImageChops.multiply(band, poly_mask(body)), red_l, red_d))
    # middle fin (seen from the front)
    im.alpha_composite(shaded(poly_mask([(202, 505), (218, 505), (222, 592), (198, 592)]), (200, 60, 66), (150, 26, 44)))
    # window: a ring and blue glass with a shine
    d = ImageDraw.Draw(im)
    d.ellipse([150 * S, 230 * S, 270 * S, 350 * S], fill=(150, 160, 182, 255))
    d.ellipse([160 * S, 240 * S, 260 * S, 340 * S], fill=(245, 247, 252, 255))
    glass = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glass).ellipse([172 * S, 252 * S, 248 * S, 328 * S], fill=255)
    im.alpha_composite(shaded(glass, (110, 200, 255), (30, 96, 200)))
    d.ellipse([186 * S, 264 * S, 210 * S, 288 * S], fill=(255, 255, 255, 220))
    # soft highlight down the left of the body
    hl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(hl).rounded_rectangle([150 * S, 120 * S, 168 * S, 450 * S], radius=9 * S, fill=110)
    im.alpha_composite(Image.merge("RGBA", (Image.new("L", (W, H), 255),) * 3 + (hl.filter(ImageFilter.GaussianBlur(4 * S)),)))
    out = im.resize((int(W / S * size / 1024), int(H / S * size / 1024)), Image.LANCZOS)
    return out


def foreground(size=N):
    """The book and the rocket on a transparent layer (centred in the safe zone)."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size / 1024
    # shadow under the book
    sh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([300 * s, 690 * s, 724 * s, 760 * s], fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 * s)))
    # the open book: two pages and a spine
    for x0, x1, tilt in [(250, 512, 1), (512, 774, -1)]:
        d.polygon([(x0 * s, (600 - 30 * tilt) * s if x0 == 250 else 600 * s), (x1 * s, 600 * s if x0 == 250 else (600 - 30 * -tilt) * s),
                   (x1 * s, 720 * s if x0 == 250 else 700 * s), (x0 * s, 700 * s if x0 == 250 else 720 * s)], fill=(255, 255, 255, 255))
    d.polygon([(250 * s, 570 * s), (512 * s, 600 * s), (512 * s, 720 * s), (250 * s, 690 * s)], fill=(255, 255, 255, 255))
    d.polygon([(774 * s, 570 * s), (512 * s, 600 * s), (512 * s, 720 * s), (774 * s, 690 * s)], fill=(250, 241, 226, 255))
    for i in range(3):  # lines of text
        y = 615 + i * 24
        d.line([(285 * s, (y - 8) * s), (480 * s, (y + 14) * s)], fill=(232, 112, 42, 160), width=int(8 * s))
        d.line([(545 * s, (y + 14) * s), (740 * s, (y - 8) * s)], fill=(47, 111, 208, 140), width=int(8 * s))
    d.line([(512 * s, 600 * s), (512 * s, 720 * s)], fill=(214, 196, 168, 255), width=int(6 * s))
    # puffs of smoke where the rocket left the page
    puff = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pd = ImageDraw.Draw(puff)
    for x, y, r in [(400, 590, 46), (455, 560, 54), (512, 575, 60), (570, 558, 52), (625, 588, 44)]:
        pd.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(255, 255, 255, 235))
    im.alpha_composite(puff.filter(ImageFilter.GaussianBlur(2 * s)))
    # the rocket, tilted a little, taking off
    r = rocket(size).rotate(-14, resample=Image.BICUBIC, expand=True)
    k = 0.76
    r = r.resize((int(r.width * k), int(r.height * k)), Image.LANCZOS)
    im.alpha_composite(r, (int(512 * s - r.width / 2 + 20 * s), int(18 * s)))
    d = ImageDraw.Draw(im)
    # sparkles
    for cx, cy, r in [(270, 250, 30), (790, 200, 38), (300, 470, 20), (760, 430, 22)]:
        d.polygon([(cx * s, (cy - r) * s), ((cx + r * 0.3) * s, (cy - r * 0.3) * s), ((cx + r) * s, cy * s),
                   ((cx + r * 0.3) * s, (cy + r * 0.3) * s), (cx * s, (cy + r) * s), ((cx - r * 0.3) * s, (cy + r * 0.3) * s),
                   ((cx - r) * s, cy * s), ((cx - r * 0.3) * s, (cy - r * 0.3) * s)], fill=(255, 225, 120, 255))
    return im


def main():
    bg = gradient(N, (243, 154, 76), (196, 86, 26)).convert("RGBA")
    fg = foreground()
    full = bg.copy()
    full.alpha_composite(fg)
    # legacy square icons, with rounded corners like most launchers draw them
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, N - 1, N - 1], radius=230, fill=255)
    rounded = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    rounded.paste(full, (0, 0), mask)
    sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for dens, px in sizes.items():
        d = RES / f"mipmap-{dens}"
        d.mkdir(exist_ok=True)
        rounded.resize((px, px), Image.LANCZOS).save(d / "ic_launcher.png")
        # adaptive icon layers are 108 dp with a 72 dp safe zone: shrink the art into it
        a = int(px * 108 / 48)
        layer = Image.new("RGBA", (a, a), (0, 0, 0, 0))
        art = fg.resize((int(a * 0.9), int(a * 0.9)), Image.LANCZOS)
        layer.alpha_composite(art, ((a - art.width) // 2, (a - art.height) // 2))
        layer.save(d / "ic_launcher_foreground.png")
        bg.resize((a, a)).save(d / "ic_launcher_background.png")
    (RES / "mipmap-anydpi-v26").mkdir(exist_ok=True)
    (RES / "mipmap-anydpi-v26" / "ic_launcher.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@mipmap/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '</adaptive-icon>\n')
    # splash: the art in the middle of the brand colour
    for dens, px in sizes.items():
        fg.resize((px * 4, px * 4), Image.LANCZOS).save(RES / f"mipmap-{dens}" / "launch_image.png")
    # iOS: every icon in the asset catalogue, square and opaque (iOS rounds the corners itself)
    ios = ROOT / "app" / "ios" / "Runner" / "Assets.xcassets" / "AppIcon.appiconset"
    opaque = full.convert("RGB")
    for f in ios.glob("*.png"):
        with Image.open(f) as old:
            size = old.size
        opaque.resize(size, Image.LANCZOS).save(f)
    # the logo the app shows on its welcome screen
    brand = ROOT / "app" / "assets" / "brand"
    brand.mkdir(exist_ok=True)
    rounded.resize((256, 256), Image.LANCZOS).save(brand / "app_icon.png")
    (ROOT / "tool" / "test-output").mkdir(exist_ok=True)
    full.resize((512, 512), Image.LANCZOS).save(ROOT / "tool" / "test-output" / "icon.png")
    print("wrote launcher icons, adaptive layers and splash image")


if __name__ == "__main__":
    main()
