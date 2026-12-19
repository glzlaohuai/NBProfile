#!/usr/bin/env python3
"""Build the images and media for the hiimobapps portfolio.

Everything is collected from the app repositories that sit next to this one
(../NotchAny, ../pasteman-site, ../DesktopPet, ...) plus a few App Store images
that are downloaded once into tools/.cache. The results are written to assets/
and committed, so the site itself never depends on those repositories.

Usage:
    python3 tools/build_assets.py                 # everything
    python3 tools/build_assets.py --only icons og # selected groups

Groups: icons, shots, media, pets, brand, og. A missing source is reported and
skipped, leaving the committed file in place.

Requires Pillow (pip install pillow).
"""

import argparse
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT.parent
ASSETS = ROOT / "assets"
CACHE = ROOT / "tools" / ".cache"
MZ = "https://is1-ssl.mzstatic.com/image/thumb/"

# Order matters: it is the order of the dock and of the OG image.
ICONS = {
    "notchany": "NotchAny/NotchAny/Assets.xcassets/AppIcon.appiconset/icon_512x512@2x.png",
    "pasteman": MZ + "Purple221/v4/dd/a0/70/dda07031-1265-9fe9-725e-bfb989c6a9ad/AppIcon-0-0-1x_U007epad-0-1-0-85-220.png/1024x1024bb.png",
    "tokenwise": MZ + "Purple211/v4/cc/11/66/cc1166a3-e9ea-11ce-8676-d9b5e30c9ed7/AppIcon-0-0-85-220-0-5-0-2x.png/1024x1024bb.png",
    "pinfolder": "PinFolder/PinFolder/Assets.xcassets/AppIcon.appiconset/1024.png",
    "mdman": "MDMan/MDMan/Assets.xcassets/AppIcon.appiconset/icon_512@2x.png",
    "fancyweather": "FancyWeather/FancyWeather/Assets.xcassets/AppIcon.appiconset/icon_1024x1024.png",
    "quietroom": "QuietRoom/QuietRoom/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon.png",
    "desktoppet": "DesktopPet/DesktopPetIOS/Assets.xcassets/AppIcon.appiconset/AppIcon.png",
    "nbcleaner": "NBPhoneCleaner/NBPhoneCleaner/Resources/Assets.xcassets/AppIcon.appiconset/icon-1024.png",
    "aiglassaware": "AIGlassAware/AIGlassAware/Assets.xcassets/AppIcon.appiconset/AppIcon.png",
    "crystalbastion": "TowerDefender/app-store/assets/AppIcon-1024.png",
    "pileblocks": "Tetris/ios/data/Assets.xcassets/AppIcon.appiconset/Icon-1024.png",
}
ICON_SIZE = 256

# (output stem, {lang or "*": source}, crop box as fractions or None, output width)
SHOTS = [
    ("pasteman", {
        "en": "pasteman-site/assets/shots/en/center.webp",
        "zh": "pasteman-site/assets/shots/zh-Hans/center.webp",
    }, (250 / 1920, 92 / 1020, 1670 / 1920, 1.0), 1100),
    ("pasteman-mascot", {"*": "pasteman-site/assets/mascot.webp"}, None, 360),
    ("tokenwise", {
        "en": "tokenwise-site/assets/en/overview.webp",
        "zh": "tokenwise-site/assets/zh/overview.webp",
    }, None, 560),
    ("pinfolder", {
        "*": "PinFolder/materials/screenshots/6054310B-AE75-422D-8821-382B430F03EC.png",
    }, (220 / 1536, 168 / 1024, 632 / 1536, 845 / 1024), 600),
    ("mdman", {
        "en": "mdman-site/assets/en/read.webp",
        "zh": "mdman-site/assets/zh/read.webp",
    }, None, 1100),
    ("fancyweather", {
        "en": "FancyWeather/AppStore/Screenshots/store/en-US/01-snow.png",
        "zh": "FancyWeather/AppStore/Screenshots/store/zh-Hans/01-snow.png",
    }, (230 / 2880, 395 / 1800, 2650 / 2880, 1.0), 1400),
    ("quietroom", {
        "en": "quietroom-site/assets/en/home-playing.webp",
        "zh": "quietroom-site/assets/zh/home-playing.webp",
    }, None, 552),
    ("nbcleaner", {
        "*": MZ + "PurpleSource221/v4/e4/4c/ec/e44cec7a-bb4f-2c8c-e701-6f89c3fa6dff/1-clean.png/1290x0w.png",
    }, None, 560),
    ("aiglassaware", {
        "en": "AIGlassAware/Deployment/github-pages/assets/scan-meeting-en.webp",
        "zh": "AIGlassAware/Deployment/github-pages/assets/scan-meeting-zh.webp",
    }, None, 560),
    ("crystalbastion", {
        "en": "TowerDefender/app-store/screenshots/en-US/04-battle-2556x1179.png",
        "zh": "TowerDefender/app-store/screenshots/zh-Hans/04-battle-2556x1179.png",
    }, None, 1400),
    ("pileblocks", {
        "en": "Tetris/resources/appstore/screenshots/en/iphone-6.9-1290x2796-1.jpg",
        "zh": "Tetris/resources/appstore/screenshots/zh/iphone-6.9-1290x2796-1.jpg",
    }, None, 560),
]

# NotchAny: a short loop of dropping a file on the notch, per language.
MEDIA = {
    "notchany-drop": {
        "en": "notchany-site/site/assets/landing/loops/en/drop",
        "zh": "notchany-site/site/assets/landing/loops/zh/drop",
    },
}

# DesktopPet companions for their tile: the cat sits and blinks while the others
# stroll past. Geometry follows DesktopPet/scripts/ExportArtwork.swift: 32 px
# frames drawn at 3x into 96 px cells at x = 108 + col * 104, y = 12 + row * 104.
# Rows: 0 = idle (4 frames), 1 = walk (6 frames).
PETS = {
    "cat-idle": ("DesktopPet/docs/sprite-sheet.png", 0, 4),
    "shiba-walk": ("DesktopPet/docs/sprite-sheet-shiba.png", 1, 6),
    "corgi-walk": ("DesktopPet/docs/sprite-sheet-corgi.png", 1, 6),
}

SF = "/System/Library/Fonts/SFNS.ttf"
CJK = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def log(msg):
    print(msg, flush=True)


def source(path):
    """Return a local Path for a workspace-relative path or an URL (cached)."""
    if path.startswith("http"):
        CACHE.mkdir(parents=True, exist_ok=True)
        suffix = Path(path.split("?")[0]).suffix or ".bin"
        cached = CACHE / (hashlib.sha1(path.encode()).hexdigest()[:16] + suffix)
        if not cached.exists():
            log(f"  download {path[:90]}…")
            req = urllib.request.Request(path, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(cached, "wb") as out:
                shutil.copyfileobj(resp, out)
        return cached
    local = WORKSPACE / path
    return local if local.exists() else None


def save_webp(img, out, quality=84):
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "WEBP", quality=quality, method=6)
    log(f"  wrote {out.relative_to(ROOT)} {img.size[0]}x{img.size[1]} {out.stat().st_size // 1024} KB")


def content_box(img):
    """Crop away transparent padding (macOS icons) but keep opaque squares."""
    alpha = img.getchannel("A")
    box = alpha.point(lambda v: 255 if v > 200 else 0).getbbox()
    return img.crop(box) if box else img


def load_icon(slug):
    src = source(ICONS[slug])
    if not src:
        return None
    img = Image.open(src).convert("RGBA")
    img = content_box(img)
    side = max(img.size)
    if img.size[0] != img.size[1]:  # pad to a square, centred
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(img, ((side - img.size[0]) // 2, (side - img.size[1]) // 2))
        img = sq
    return img


def build_icons():
    log("icons")
    for slug in ICONS:
        img = load_icon(slug)
        if img is None:
            log(f"  skip {slug}: source not found")
            continue
        save_webp(img.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS), ASSETS / "icons" / f"{slug}.webp", 90)


def build_shots():
    log("shots")
    for stem, sources, crop, width in SHOTS:
        for lang, path in sources.items():
            src = source(path)
            if not src:
                log(f"  skip {stem} [{lang}]: {path} not found")
                continue
            img = Image.open(src)
            img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
            if crop:
                w, h = img.size
                img = img.crop((round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h)))
            if img.size[0] > width:
                img = img.resize((width, round(img.size[1] * width / img.size[0])), Image.LANCZOS)
            name = f"{stem}.webp" if lang == "*" else f"{stem}-{lang}.webp"
            save_webp(img, ASSETS / "shots" / name)


def build_media():
    log("media")
    for stem, langs in MEDIA.items():
        for lang, base in langs.items():
            mp4 = source(base + ".mp4")
            poster = source(base + ".webp")
            if not (mp4 and poster):
                log(f"  skip {stem} [{lang}]: {base} not found")
                continue
            out = ASSETS / "media" / f"{stem}-{lang}.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mp4, out)
            log(f"  copied {out.relative_to(ROOT)} {out.stat().st_size // 1024} KB")
            img = Image.open(poster).convert("RGB")
            img = img.resize((1200, round(img.size[1] * 1200 / img.size[0])), Image.LANCZOS)
            save_webp(img, ASSETS / "media" / f"{stem}-{lang}.webp", 80)


def build_pets():
    log("pets")
    for name, (path, row, frames) in PETS.items():
        src = source(path)
        if not src:
            log(f"  skip {name}: {path} not found")
            continue
        sheet = Image.open(src).convert("RGB")
        bg = sheet.getpixel((2, 2))
        strip = Image.new("RGBA", (32 * frames, 32), (0, 0, 0, 0))
        top = 12 + row * 104
        for col in range(frames):
            left = 108 + col * 104
            for y in range(32):
                for x in range(32):
                    p = sheet.getpixel((left + x * 3 + 1, top + y * 3 + 1))
                    if max(abs(p[i] - bg[i]) for i in range(3)) > 4:
                        strip.putpixel((col * 32 + x, y), p + (255,))
        out = ASSETS / "pets" / f"{name}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        strip.save(out, optimize=True)
        log(f"  wrote {out.relative_to(ROOT)} {strip.size[0]}x{strip.size[1]}")


# ---------------------------------------------------------------- brand mark

def squircle_mask(size, radius_ratio=0.2237):
    scale = 4
    big = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, size * scale - 1, size * scale - 1), radius=round(size * scale * radius_ratio), fill=255)
    return big.resize((size, size), Image.LANCZOS)


def gradient(size, top, bottom):
    w, h = size
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return g.resize((w, h))


BRAND_TILES = [(255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 214, 102)]


def brand_mark(size):
    """The hiimobapps mark: four app tiles on an indigo squircle."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    body = gradient((size, size), (124, 108, 255), (78, 70, 229)).convert("RGBA")
    img.paste(body, (0, 0), squircle_mask(size))
    scale = 4
    layer = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    s = size * scale
    pad, gap = s * 0.25, s * 0.07
    cell = (s - 2 * pad - gap) / 2
    for i, color in enumerate(BRAND_TILES):
        x = pad + (i % 2) * (cell + gap)
        y = pad + (i // 2) * (cell + gap)
        d.rounded_rectangle((x, y, x + cell, y + cell), radius=cell * 0.3, fill=color + (255,))
    img.alpha_composite(layer.resize((size, size), Image.LANCZOS))
    return img


def build_brand():
    log("brand")
    brand_mark(64).save(ASSETS / "favicon.png", optimize=True)
    touch = Image.new("RGBA", (180, 180), (255, 255, 255, 255))
    touch.alpha_composite(brand_mark(180))
    touch.convert("RGB").save(ASSETS / "apple-touch-icon.png", optimize=True)
    log("  wrote assets/favicon.png, assets/apple-touch-icon.png")


# ---------------------------------------------------------------- OG images

OG_COPY = {
    "en": ("Small apps, made with care.", "Indie apps and games for Mac, iPhone and iPad"),
    "zh": ("小而美的 App，用心打磨。", "为 Mac、iPhone 与 iPad 打造的独立 App 与小游戏"),
}


def font(lang, weight, size):
    if lang == "zh":
        return ImageFont.truetype(CJK, size, index=2 if weight == "bold" else 0)
    f = ImageFont.truetype(SF, size)
    try:
        f.set_variation_by_name({"bold": "Bold", "medium": "Medium"}.get(weight, "Regular"))
    except Exception:
        pass
    return f


def build_og():
    log("og")
    icons = [load_icon(slug) for slug in ICONS]
    if any(i is None for i in icons):
        log("  skip og: some icon sources are missing")
        return
    W, H = 1200, 630
    for lang, (title, subtitle) in OG_COPY.items():
        canvas = Image.new("RGB", (W, H), (245, 245, 247))
        glow = Image.new("RGB", (W, H), (245, 245, 247))
        gd = ImageDraw.Draw(glow)
        for (cx, cy, r, color) in [(330, 120, 300, (196, 190, 255)), (880, 90, 280, (255, 205, 235)),
                                   (620, 560, 360, (190, 235, 255))]:
            gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
        canvas = Image.blend(canvas, glow.filter(ImageFilter.GaussianBlur(120)), 0.55).convert("RGBA")
        d = ImageDraw.Draw(canvas)

        mark = brand_mark(56)
        name_font = font("en", "bold", 34)
        name_w = d.textlength("hiimobapps", font=name_font)
        x0 = (W - (56 + 14 + name_w)) / 2
        canvas.alpha_composite(mark, (round(x0), 70))
        d.text((x0 + 70, 98), "hiimobapps", font=name_font, fill=(29, 29, 31), anchor="lm")

        tf = font(lang, "bold", 66 if lang == "en" else 62)
        d.text((W / 2, 210), title, font=tf, fill=(29, 29, 31), anchor="mm")
        sf = font(lang, "regular", 28)
        d.text((W / 2, 280), subtitle, font=sf, fill=(110, 110, 115), anchor="mm")

        # A glass dock with every app icon.
        n, size, gap, pad = len(icons), 68, 14, 18
        dock_w = n * size + (n - 1) * gap + 2 * pad
        dx, dy = (W - dock_w) // 2, 400
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((dx, dy + 14, dx + dock_w, dy + size + 2 * pad + 14),
                                                 radius=34, fill=(40, 40, 80, 60))
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))
        panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(panel).rounded_rectangle((dx, dy, dx + dock_w, dy + size + 2 * pad), radius=30,
                                                fill=(255, 255, 255, 170), outline=(255, 255, 255, 230), width=2)
        canvas.alpha_composite(panel)
        mask = squircle_mask(size)
        for i, icon in enumerate(icons):
            tile = icon.resize((size, size), Image.LANCZOS)
            clipped = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            clipped.paste(tile, (0, 0), Image.composite(tile.getchannel("A"), Image.new("L", (size, size), 0), mask))
            canvas.alpha_composite(clipped, (dx + pad + i * (size + gap), dy + pad))
        out = ASSETS / f"og-{lang}.png"
        canvas.convert("RGB").save(out, optimize=True)
        log(f"  wrote {out.relative_to(ROOT)} {out.stat().st_size // 1024} KB")


GROUPS = {
    "icons": build_icons,
    "shots": build_shots,
    "media": build_media,
    "pets": build_pets,
    "brand": build_brand,
    "og": build_og,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--only", nargs="*", choices=GROUPS, help="build only these groups")
    args = parser.parse_args()
    if not (WORKSPACE / "NotchAny").exists():
        log(f"note: sibling app repositories were not found next to {ROOT.name}; most sources will be skipped")
    for name in args.only or GROUPS:
        GROUPS[name]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
