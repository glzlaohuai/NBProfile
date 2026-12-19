#!/usr/bin/env python3
"""Render the hiimobapps portfolio with the Python standard library.

English is written to index.html and Simplified Chinese to zh/index.html, plus
404.html, sitemap.xml and robots.txt; a Panic-style variant goes to panic/ and
zh/panic/. App data lives in tools/apps.json, copy in tools/i18n/<lang>.json,
images in assets/ (see tools/build_assets.py).

Links inside the pages are relative, so the site works from any folder.
Absolute URLs (canonical, hreflang, Open Graph, sitemap, the 404 page) are
built from SITE_URL.

Usage:
    python3 tools/build_site.py          # write the pages
    python3 tools/build_site.py --check  # fail if the committed pages are stale
"""

import argparse
import hashlib
import json
import struct
import sys
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
ASSETS = ROOT / "assets"

# Where the site is published: GitHub Pages, see .github/workflows/pages.yml. For a
# custom domain, set e.g. "https://hiimobapps.cn/" here and the same domain in the
# repository's Pages settings.
SITE_URL = "https://glzlaohuai.github.io/NBProfile/"
BASE_PATH = urlparse(SITE_URL).path  # "/NBProfile/"
assert SITE_URL.endswith("/"), "SITE_URL must end with a slash"
LANGS = ("en", "zh")
YEAR = 2026
# Mainland-China hosting requires the ICP filing number in the footer, linked to
# https://beian.miit.gov.cn/. Fill it in once the filing is approved.
ICP = ""

DATA = json.loads((TOOLS / "apps.json").read_text(encoding="utf-8"))
COPY = {lang: json.loads((TOOLS / "i18n" / f"{lang}.json").read_text(encoding="utf-8")) for lang in LANGS}
APPS = DATA["apps"]
SECTIONS = DATA["sections"]
DEV = DATA["developer"]


# ------------------------------------------------------------------ helpers

def e(text):
    return escape(str(text), quote=True)


def lang_dir(lang):
    """Site-relative directory of the main page in `lang`."""
    return "" if lang == "en" else "zh/"


def other(lang):
    return "zh" if lang == "en" else "en"


def image_size(path):
    """Width and height of a PNG or WebP file, read from its header."""
    data = path.read_bytes()[:64]
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return w, h
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            b = int.from_bytes(data[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
    raise ValueError(f"unsupported image: {path}")


def asset(rel):
    path = ASSETS / rel
    if not path.exists():
        sys.exit(f"missing asset: assets/{rel} (run tools/build_assets.py)")
    return path


def version(rel):
    return hashlib.sha1(asset(rel).read_bytes()).hexdigest()[:10]


class Page:
    """Rendering context for one generated page."""

    def __init__(self, lang, path):
        self.lang = lang
        self.c = COPY[lang]
        # `path` is the page's site-relative directory ("", "zh/", "panic/" ...). The
        # 404 page is served at any depth, so it passes None and gets absolute paths.
        self.base = BASE_PATH if path is None else "../" * path.count("/")

    def href(self, target):
        """Link to a site-relative directory such as "" or "zh/"."""
        return self.base + target or "./"

    def url(self, rel):
        asset(rel)
        return self.base + "assets/" + rel

    def localized(self, stem):
        """assets/shots/<stem>-<lang>.webp when it exists, else <stem>.webp."""
        rel = f"shots/{stem}-{self.lang}.webp"
        return rel if (ASSETS / rel).exists() else f"shots/{stem}.webp"

    def img(self, rel, cls="", alt="", lazy=True):
        w, h = image_size(asset(rel))
        attrs = [f'src="{e(self.url(rel))}"', f'width="{w}"', f'height="{h}"', f'alt="{e(alt)}"']
        if cls:
            attrs.insert(0, f'class="{cls}"')
        if lazy:
            attrs += ['loading="lazy"', 'decoding="async"']
        return f"<img {' '.join(attrs)}>"


def app_href(slug, lang):
    app = APPS[slug]
    if "url" in app:
        return app["url"][lang]
    return f"https://apps.apple.com/app/id{app['app_store_id']}"


def app_store_url(slug):
    app = APPS[slug]
    return f"https://apps.apple.com/app/id{app['app_store_id']}" if "app_store_id" in app else None


ICONS = {
    "arrow": '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    "down": '<path d="M12 5v14M5.5 12.5 12 19l6.5-6.5"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    "moon": '<path d="M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5a7 7 0 0 0 10.7 10.7z"/>',
    "copy": '<rect x="9" y="9" width="11.5" height="11.5" rx="2.5"/><path d="M5.5 15V6a2.5 2.5 0 0 1 2.5-2.5h8"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "laptop": '<rect x="4" y="5" width="16" height="11" rx="1.8"/><path d="M2 19h20"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2.6"/><path d="M11 18.5h2"/>',
    "gamepad": '<path d="M7.5 8.5h9a4.5 4.5 0 0 1 4.3 5.8l-.9 3a2.4 2.4 0 0 1-4 1L14 16.5h-4l-1.9 1.8a2.4 2.4 0 0 1-4-1l-.9-3A4.5 4.5 0 0 1 7.5 8.5z"/><path d="M8 11.5v3M6.5 13h3M15.5 12.5h.01M17.5 14.5h.01"/>',
    "paw": '<circle cx="6.8" cy="10" r="1.7"/><circle cx="10.3" cy="6.6" r="1.7"/><circle cx="14.3" cy="6.6" r="1.7"/><circle cx="17.8" cy="10" r="1.7"/><path d="M12.3 11.6c-2.6 0-5.2 3.4-5.2 5.6 0 1.6 1.2 2.4 2.6 2.4 1.1 0 1.7-.6 2.6-.6s1.5.6 2.6.6c1.4 0 2.6-.8 2.6-2.4 0-2.2-2.6-5.6-5.2-5.6z"/>',
    "help": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.5"/><path d="m6 6 3.5 3.5M14.5 14.5 18 18M18 6l-3.5 3.5M9.5 14.5 6 18"/>',
    "mail": '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7 8 6 8-6"/>',
    "bag": '<path d="M5.5 8h13l-1 12h-11z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.4 5.4 3.4 8.5s-1 6.1-3.4 8.5c-2.4-2.4-3.4-5.4-3.4-8.5s1-6.1 3.4-8.5z"/>',
}


def icon(name, cls="i"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def brand_mark(uid):
    """Four app tiles on an indigo squircle (same geometry as build_assets.brand_mark)."""
    cell, pad, gap = 13.76, 16, 4.48
    tiles = []
    for i in range(4):
        x = pad + (i % 2) * (cell + gap)
        y = pad + (i // 2) * (cell + gap)
        fill = "#ffd666" if i == 3 else "#fff"
        tiles.append(f'<rect x="{x:g}" y="{y:g}" width="{cell}" height="{cell}" rx="4.13" fill="{fill}"/>')
    return (f'<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true"><defs>'
            f'<linearGradient id="{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c6cff"/>'
            f'<stop offset="1" stop-color="#4e46e5"/></linearGradient></defs>'
            f'<rect width="64" height="64" rx="14.3" fill="url(#{uid})"/>{"".join(tiles)}</svg>')


# ------------------------------------------------------------------ app visuals

def visual(p, slug):
    """Decorative artwork for each tile; the tile text carries the meaning."""
    lang = p.lang
    if slug == "notchany":
        poster = p.url(f"media/notchany-drop-{lang}.webp")
        video = p.url(f"media/notchany-drop-{lang}.mp4")
        return (f'<video class="v-video" muted loop playsinline preload="none" poster="{e(poster)}" '
                f'width="1200" height="675" data-autoplay><source src="{e(video)}" type="video/mp4"></video>')
    if slug == "pasteman":
        return p.img(p.localized("pasteman"), "v-shot") + p.img("shots/pasteman-mascot.webp", "v-mascot")
    if slug in ("tokenwise", "pinfolder", "mdman"):
        return p.img(p.localized(slug), "v-shot")
    if slug == "fancyweather":
        return p.img(p.localized("fancyweather"), "v-cover") + '<canvas class="v-snow" data-snow></canvas>'
    if slug == "quietroom":
        rings = '<div class="v-rings"><i></i><i></i><i></i></div>'
        return rings + f'<div class="v-phone">{p.img(p.localized("quietroom"))}</div>'
    if slug == "desktoppet":
        pets = "".join(f'<span class="pet pet-{k}"></span>' for k in ("cat", "shiba", "corgi"))
        return f'<div class="v-ground">{pets}</div>'
    if slug == "nbcleaner":
        return f'<div class="v-phone">{p.img(p.localized("nbcleaner"))}</div>'
    if slug == "aiglassaware":
        waves = '<div class="v-waves"><i></i><i></i><i></i></div>'
        return waves + f'<div class="v-phone">{p.img(p.localized("aiglassaware"))}</div>'
    if slug == "crystalbastion":
        return p.img(p.localized("crystalbastion"), "v-cover")
    if slug == "pileblocks":
        return f'<div class="v-handheld">{p.img(p.localized("pileblocks"))}</div>'
    raise KeyError(slug)


def chips(p, slug):
    app, c = APPS[slug], p.c
    items = [f"<li>{' · '.join(e(c['platforms'][k]) for k in app['platforms'])}</li>"]
    if app["status"] == "soon":
        items.append(f'<li class="chip-soon">{e(c["status"]["soon"])}</li>')
    else:
        items.append(f'<li class="chip-strong">{e(c["pricing"][app["pricing"]])}</li>')
    return f'<ul class="chips">{"".join(items)}</ul>'


def tile(p, slug, index):
    app, t = APPS[slug], p.c["apps"][slug]
    classes = f"tile s-{app['size']} t-{slug}" + (" is-soon" if app["status"] == "soon" else "")
    return f"""
        <a class="{classes}" id="app-{slug}" href="{e(app_href(slug, p.lang))}" data-reveal style="--i:{index}">
          <div class="tile-visual" aria-hidden="true">{visual(p, slug)}</div>
          <div class="tile-body">
            {p.img(f"icons/{slug}.webp", "app-icon", lazy=index > 3)}
            <div class="tile-text">
              <h3 class="tile-name">{e(t["name"])}</h3>
              <p class="tile-tagline">{e(t["tagline"])}</p>
            </div>
            <p class="tile-blurb">{e(t["blurb"])}</p>
            {chips(p, slug)}
          </div>
          <span class="tile-arrow" aria-hidden="true">{icon("arrow")}</span>
        </a>"""


# ------------------------------------------------------------------ sections

def nav(p):
    c = p.c
    o = other(p.lang)
    return f"""
  <header class="nav" data-nav>
    <div class="container nav-inner">
      <a class="brand" href="{p.href(lang_dir(p.lang))}" aria-label="{e(c["nav"]["home"])}">{brand_mark("bm-nav")}<span class="brand-name">hiimobapps</span></a>
      <nav class="nav-links" aria-label="{e(c["nav"]["label"])}">
        <a href="#apps">{e(c["nav"]["apps"])}</a>
        <a href="#contact">{e(c["nav"]["contact"])}</a>
      </nav>
      <div class="nav-actions">
        <a class="nav-lang" href="{p.href(lang_dir(o))}" hreflang="{COPY[o]["meta"]["html_lang"]}" lang="{COPY[o]["meta"]["html_lang"]}" title="{e(c["meta"]["switch_title"])}">{e(c["meta"]["switch_label"])}</a>
        <button class="nav-theme" type="button" aria-label="{e(c["nav"]["theme"])}" title="{e(c["nav"]["theme"])}" data-theme-toggle>{icon("moon", "i i-moon")}{icon("sun", "i i-sun")}</button>
      </div>
    </div>
  </header>"""


def dock(p):
    groups = []
    for section in SECTIONS:
        items = []
        for slug in section["apps"]:
            app, name = APPS[slug], p.c["apps"][slug]["name"]
            tip = name + (f" · {p.c['status']['soon']}" if app["status"] == "soon" else "")
            live = " is-live" if app["status"] == "live" else ""
            items.append(
                f'<li class="dock-item{live}"><a class="dock-link" href="#app-{slug}">'
                f'{p.img(f"icons/{slug}.webp", alt=name, lazy=False)}'
                f'<span class="dock-tip" aria-hidden="true">{e(tip)}</span></a></li>')
        groups.append("".join(items))
    sep = '<li class="dock-sep" aria-hidden="true"></li>'
    return (f'<nav class="dock-wrap" aria-label="{e(p.c["hero"]["dock_label"])}">'
            f'<ul class="dock">{sep.join(groups)}</ul></nav>')


def hero(p):
    h = p.c["hero"]
    stats = "".join(f'<li><strong>{e(s["value"])}</strong><span>{e(s["label"])}</span></li>' for s in h["stats"])
    return f"""
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-glow" aria-hidden="true"></div>
      <div class="container hero-inner">
        <p class="eyebrow-pill"><span class="pulse-dot" aria-hidden="true"></span>{e(h["eyebrow"])}</p>
        <h1 class="hero-title" id="hero-title"><span>{e(h["title"][0])}</span> <span class="grad">{e(h["title"][1])}</span></h1>
        <p class="hero-lede">{e(h["lede"])}</p>
        <div class="hero-cta">
          <a class="btn btn-primary" href="#apps">{e(h["cta_primary"])}{icon("down")}</a>
          <a class="btn btn-ghost" href="{e(DEV["app_store"])}">{e(h["cta_secondary"])}{icon("arrow")}</a>
        </div>
        <ul class="stats">{stats}</ul>
      </div>
      {dock(p)}
    </section>"""


def group(p, section):
    sid = section["id"]
    s = p.c["sections"][sid]
    tiles = "".join(tile(p, slug, i) for i, slug in enumerate(section["apps"]))
    return f"""
      <section class="group" id="{sid}" aria-labelledby="{sid}-title">
        <div class="container">
          <header class="group-head" data-reveal>
            <div>
              <p class="eyebrow">{e(s["eyebrow"])}<span class="count">{len(section["apps"])}</span></p>
              <h2 class="group-title" id="{sid}-title">{e(s["title"])}</h2>
            </div>
            <p class="group-desc">{e(s["desc"])}</p>
          </header>
          <div class="bento">{tiles}
          </div>
        </div>
      </section>"""


def contact(p):
    ct = p.c["contact"]
    email = DEV["email"]
    return f"""
    <section class="contact" id="contact" aria-labelledby="contact-title">
      <div class="container">
        <div class="contact-card" data-reveal>
          <div class="contact-text">
            <p class="eyebrow">{e(ct["eyebrow"])}</p>
            <h2 id="contact-title">{e(ct["title"])}</h2>
            <p>{e(ct["body"])}</p>
          </div>
          <div class="contact-row">
            <a class="email" href="mailto:{e(email)}">{e(email)}</a>
            <button class="btn btn-light" type="button" data-copy="{e(email)}" data-copied="{e(ct["copied"])}">{icon("copy", "i i-copy")}{icon("check", "i i-check")}<span data-label aria-live="polite">{e(ct["copy"])}</span></button>
            <a class="btn btn-glass" href="{e(DEV["app_store"])}">{e(ct["store"])}{icon("arrow")}</a>
          </div>
        </div>
      </div>
    </section>"""


def footer(p):
    c, f = p.c, p.c["footer"]
    cols = []
    for section in SECTIONS:
        links = "".join(
            f'<li><a href="{e(app_href(slug, p.lang))}">{e(c["apps"][slug]["name"])}</a></li>'
            for slug in section["apps"])
        cols.append(f'<div><h2>{e(f["groups"][section["id"]])}</h2><ul>{links}</ul></div>')
    o = other(p.lang)
    more = (f'<li><a href="{e(DEV["app_store"])}">App Store</a></li>'
            f'<li><a href="mailto:{e(DEV["email"])}">{e(f["email"])}</a></li>'
            f'<li><a href="{p.href(lang_dir(o))}" hreflang="{COPY[o]["meta"]["html_lang"]}" lang="{COPY[o]["meta"]["html_lang"]}">{e(COPY[o]["meta"]["label"])}</a></li>')
    cols.append(f'<div><h2>{e(f["groups"]["more"])}</h2><ul>{more}</ul></div>')
    icp = f' · <a href="https://beian.miit.gov.cn/">{e(ICP)}</a>' if ICP else ""
    return f"""
  <footer class="footer">
    <div class="container footer-inner">
      <div class="footer-brand">
        <a class="brand" href="{p.href(lang_dir(p.lang))}" aria-label="{e(c["nav"]["home"])}">{brand_mark("bm-foot")}<span class="brand-name">hiimobapps</span></a>
        <p>{e(f["tagline"])}</p>
      </div>
      <nav class="footer-cols" aria-label="hiimobapps">{"".join(cols)}</nav>
    </div>
    <div class="container footer-bottom">
      <p>© {YEAR} hiimobapps · {e(f["privacy"])}{icp}</p>
      <a href="#top">{e(f["top"])} ↑</a>
    </div>
  </footer>"""


def json_ld(p):
    items = []
    position = 0
    for section in SECTIONS:
        for slug in section["apps"]:
            position += 1
            app = APPS[slug]
            item = {
                "@type": "SoftwareApplication",
                "name": p.c["apps"][slug]["name"],
                "description": p.c["apps"][slug]["blurb"],
                "applicationCategory": app["category"],
                "operatingSystem": app["os"],
                "url": app_href(slug, p.lang),
                "image": f"{SITE_URL}assets/icons/{slug}.webp",
                "author": {"@id": f"{SITE_URL}#org"},
            }
            if app_store_url(slug) and app["status"] == "live":
                item["sameAs"] = app_store_url(slug)
            items.append({"@type": "ListItem", "position": position, "item": item})
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "@id": f"{SITE_URL}#org", "name": "hiimobapps", "url": SITE_URL,
             "logo": f"{SITE_URL}assets/apple-touch-icon.png", "email": DEV["email"], "sameAs": [DEV["app_store"]]},
            {"@type": "WebSite", "@id": f"{SITE_URL}#website", "url": SITE_URL + lang_dir(p.lang), "name": "hiimobapps",
             "inLanguage": p.c["meta"]["html_lang"], "publisher": {"@id": f"{SITE_URL}#org"}},
            {"@type": "ItemList", "name": p.c["hero"]["dock_label"], "itemListElement": items},
        ],
    }
    return json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


THEME_BOOT = ("(function(){var d=document.documentElement;d.classList.add('js');"
              "try{var t=localStorage.getItem('hiimobapps:theme');if(t==='light'||t==='dark')d.dataset.theme=t}catch(e){}})();")


def head(p, title, desc, canonical=True, stylesheet="styles.css", light_only=False, noindex=False):
    c, lang = p.c, p.lang
    css, js = p.url(stylesheet) + "?v=" + version(stylesheet), p.url("site.js") + "?v=" + version("site.js")
    o = other(lang)
    meta = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
    ]
    if light_only:
        meta += ['<meta name="color-scheme" content="light">', '<meta name="theme-color" content="#111111">']
    else:
        meta += [
            '<meta name="color-scheme" content="light dark">',
            '<meta name="theme-color" content="#f5f5f7" media="(prefers-color-scheme: light)">',
            '<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">',
        ]
    if noindex:
        meta.append('<meta name="robots" content="noindex">')
    if canonical:
        meta += [
            f'<link rel="canonical" href="{SITE_URL}{lang_dir(lang)}">',
            f'<link rel="alternate" hreflang="en" href="{SITE_URL}">',
            f'<link rel="alternate" hreflang="zh-Hans" href="{SITE_URL}zh/">',
            f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}">',
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="hiimobapps">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            f'<meta property="og:url" content="{SITE_URL}{lang_dir(lang)}">',
            f'<meta property="og:image" content="{SITE_URL}assets/og-{lang}.png">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:locale" content="{c["meta"]["locale"]}">',
            f'<meta property="og:locale:alternate" content="{COPY[o]["meta"]["locale"]}">',
            '<meta name="twitter:card" content="summary_large_image">',
        ]
    meta += [
        f'<link rel="icon" href="{p.url("favicon.png")}" type="image/png">',
        f'<link rel="icon" href="{p.url("logo.svg")}" type="image/svg+xml">',
        f'<link rel="apple-touch-icon" href="{p.url("apple-touch-icon.png")}">',
        f'<link rel="stylesheet" href="{css}">',
        f"<script>{THEME_BOOT}</script>",
        f'<script src="{js}" defer></script>',
    ]
    if canonical:
        meta.append(f'<script type="application/ld+json">{json_ld(p)}</script>')
    return "\n  ".join(meta)


def page(lang):
    p = Page(lang, lang_dir(lang))
    c = p.c
    groups = "".join(group(p, s) for s in SECTIONS)
    return f"""<!doctype html>
<html lang="{c["meta"]["html_lang"]}" id="top">
<head>
  {head(p, c["title"], c["desc"])}
</head>
<body>
  <a class="skip" href="#apps">{e(c["skip"])}</a>
  {nav(p).strip()}
  <main>
    {hero(p).strip()}
    <div class="apps" id="apps">{groups}
    </div>
    {contact(p).strip()}
  </main>
  {footer(p).strip()}
</body>
</html>
"""


def not_found():
    p = Page("en", None)
    en, zh = COPY["en"]["notfound"], COPY["zh"]["notfound"]
    icons = "".join(p.img(f"icons/{slug}.webp", lazy=False) for s in SECTIONS for slug in s["apps"][:2])
    return f"""<!doctype html>
<html lang="en">
<head>
  {head(p, en["title"], en["body"], canonical=False, noindex=True)}
</head>
<body class="nf">
  <main class="nf-main container">
    <div class="nf-icons" aria-hidden="true">{icons}</div>
    <h1>{e(en["heading"])}</h1>
    <p>{e(en["body"])}</p>
    <p lang="zh-Hans">{e(zh["heading"])}{e(zh["body"])}</p>
    <div class="hero-cta">
      <a class="btn btn-primary" href="{p.href("")}">{e(en["cta"])}</a>
      <a class="btn btn-ghost" href="{p.href("zh/")}" lang="zh-Hans">{e(zh["cta"])}</a>
    </div>
  </main>
</body>
</html>
"""


# ------------------------------------------------------------------ Panic-style variant

def panic_dir(lang):
    return "panic/" if lang == "en" else "zh/panic/"


PANIC_LINE_ICONS = {"mac": "laptop", "iphone": "phone", "games": "gamepad"}


def panic_app(p, slug):
    app, t = APPS[slug], p.c["apps"][slug]
    soon = f'<span class="pn-soon">{e(p.c["panic"]["soon"])}</span>' if app["status"] == "soon" else ""
    return (f'<li><a class="pn-app" href="{e(app_href(slug, p.lang))}" title="{e(t["tagline"])}">'
            f'{p.img(f"icons/{slug}.webp")}<span class="pn-name">{e(t["name"])}</span>{soon}</a></li>')


def panic_line(lang, text):
    """In Chinese, allow a line break only after the leading brand name."""
    head_word, _, rest = text.partition(" ")
    if lang != "zh" or not rest:
        return e(text)
    return e(head_word) + " " + e(rest).replace(" ", "&nbsp;")


def panic_page(lang):
    """A design alternative in the spirit of panic.com: sentence headings over big icons."""
    p = Page(lang, panic_dir(lang))
    c, k, h = p.c, p.c["panic"], p.c["panic"]["help"]
    o = other(lang)
    olang = COPY[o]["meta"]["html_lang"]
    feat = "notchany"
    email = DEV["email"]
    cats = "".join(f"""
      <section class="pn-cat" aria-labelledby="pn-{s["id"]}">
        <h2 class="pn-line" id="pn-{s["id"]}">{icon(PANIC_LINE_ICONS[s["id"]], "pn-line-icon")}<span>{panic_line(lang, k["lines"][s["id"]])}</span></h2>
        <ul class="pn-icons n{len(s["apps"])}">{"".join(panic_app(p, slug) for slug in s["apps"])}</ul>
      </section>""" for s in SECTIONS)
    pets = "".join(f'<span class="pet pet-{kind}"></span>' for kind in ("cat", "shiba", "corgi"))
    every = [slug for s in SECTIONS for slug in s["apps"]]
    options = "".join(f'<option value="{e(app_href(slug, lang))}">{e(c["apps"][slug]["name"])}</option>' for slug in every)
    fallback = " · ".join(f'<a href="{e(app_href(slug, lang))}">{e(c["apps"][slug]["name"])}</a>' for slug in every)
    f0, f1, f2 = k["follow"]
    return f"""<!doctype html>
<html lang="{c["meta"]["html_lang"]}">
<head>
  {head(p, k["title"], c["desc"], canonical=False, stylesheet="panic.css", light_only=True, noindex=True)}
</head>
<body class="pn">
  <header class="pn-top">
    <a class="pn-brand" href="{p.href(panic_dir(lang))}">{brand_mark("bm-pn")}<span>hiimobapps</span></a>
    <a class="pn-lang" href="{p.href(panic_dir(o))}" hreflang="{olang}" lang="{olang}" title="{e(c["meta"]["switch_title"])}">{e(c["meta"]["switch_label"])}</a>
  </header>
  <main>
    <section class="pn-hero" aria-labelledby="pn-featured">
      <video class="pn-hero-media" muted loop playsinline preload="none" poster="{e(p.url(f"media/notchany-drop-{lang}.webp"))}" data-autoplay><source src="{e(p.url(f"media/notchany-drop-{lang}.mp4"))}" type="video/mp4"></video>
      <div class="pn-hero-shade" aria-hidden="true"></div>
      <div class="pn-hero-body">
        <p class="pn-kicker">{e(k["featured"])}</p>
        {p.img(f"icons/{feat}.webp", "pn-hero-icon", lazy=False)}
        <h1 class="pn-hero-title" id="pn-featured">{e(c["apps"][feat]["name"])}</h1>
        <p class="pn-hero-tag">{e(c["apps"][feat]["tagline"])}</p>
        <a class="pn-hero-cta" href="{e(app_href(feat, lang))}">{e(k["featured_cta"])}{icon("arrow")}</a>
      </div>
    </section>
    <div class="pn-body">{cats}
      <section class="pn-cat" aria-labelledby="pn-pets">
        <h2 class="pn-line" id="pn-pets">{icon("paw", "pn-line-icon")}<span>{panic_line(lang, k["lines"]["pets"])}</span></h2>
        <a class="pn-pets" href="{e(app_href("desktoppet", lang))}" aria-label="{e(c["apps"]["desktoppet"]["name"])}">{pets}</a>
      </section>
      <p class="pn-follow">{e(f0)}<a href="mailto:{e(email)}">{e(f1)}</a>{e(f2)}</p>
    </div>
  </main>
  <footer class="pn-foot">
    <h2 class="pn-help-title">{e(k["help_title"])}</h2>
    <ul class="pn-help">
      <li><span class="pn-glyph g-blue">{icon("help")}</span><span>{e(h["goto"])}</span><form class="pn-goto" data-goto><select aria-label="{e(h["goto"])}">{options}</select><button type="submit">{e(h["goto_button"])}</button></form><noscript><span class="pn-fallback">{fallback}</span></noscript></li>
      <li><span class="pn-glyph g-pink">{icon("mail")}</span><span>{e(h["mail"])}</span><a href="mailto:{e(email)}">{e(email)}</a></li>
      <li><span class="pn-glyph g-orange">{icon("bag")}</span><a href="{e(DEV["app_store"])}">{e(h["store"])}</a></li>
      <li><span class="pn-glyph g-green">{icon("globe")}</span><a href="{p.href(panic_dir(o))}" hreflang="{olang}" lang="{olang}">{e(h["lang"])}</a></li>
    </ul>
    <p class="pn-legal">© {YEAR} hiimobapps · {e(c["footer"]["privacy"])}</p>
  </footer>
</body>
</html>
"""


def sitemap():
    urls = []
    for lang in LANGS:
        alternates = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{h}" href="{SITE_URL}{d}"/>'
            for h, d in (("en", ""), ("zh-Hans", "zh/"), ("x-default", "")))
        urls.append(f"  <url>\n    <loc>{SITE_URL}{lang_dir(lang)}</loc>{alternates}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")


def outputs():
    return {
        ROOT / "index.html": page("en"),
        ROOT / "zh" / "index.html": page("zh"),
        ROOT / "404.html": not_found(),
        ROOT / "panic" / "index.html": panic_page("en"),
        ROOT / "zh" / "panic" / "index.html": panic_page("zh"),
        ROOT / "sitemap.xml": sitemap(),
        ROOT / "robots.txt": f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="fail if generated files are out of date")
    args = parser.parse_args()
    stale = []
    for path, text in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        if args.check:
            stale.append(path.relative_to(ROOT))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")
    if stale:
        print("out of date: " + ", ".join(map(str, stale)) + " (run python3 tools/build_site.py)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
