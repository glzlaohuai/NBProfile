#!/usr/bin/env python3
"""Check the generated pages: links and files resolve, in-page anchors exist,
images have alt text, nothing is loaded from another origin, absolute URLs
(canonical, hreflang, Open Graph, sitemap) point at generated files, and (with
--online) that outbound links answer.

Usage:
    python3 tools/check_site.py
    python3 tools/check_site.py --online
"""

import argparse
import posixpath
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from build_site import BASE_PATH, SITE_URL  # tools/ is on sys.path when run as a script

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "zh/index.html", "404.html", "panic/index.html", "zh/panic/index.html"]


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.refs, self.loads, self.urls, self.problems = set(), [], [], [], []
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                self.problems.append(f"duplicate id #{a['id']}")
            self.ids.add(a["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "img" and "alt" not in a:
            self.problems.append(f"img without alt: {a.get('src')}")
        if tag == "a" and "href" in a:
            self.refs.append(a["href"])
        for key in ("src", "poster"):
            if key in a:
                self.loads.append(a[key])
        if tag == "link" and a.get("rel") in ("stylesheet", "icon", "apple-touch-icon"):
            self.loads.append(a["href"])
        if tag == "link" and a.get("rel") in ("canonical", "alternate"):
            self.urls.append(a["href"])
        if tag == "meta" and a.get("property") in ("og:url", "og:image"):
            self.urls.append(a["content"])


def resolve(page, ref):
    """The file under ROOT that `ref` on `page` points to, or None if it leaves the site."""
    ref = ref.split("#")[0].split("?")[0]
    if ref.startswith(("http://", "https://")):
        if not ref.startswith(SITE_URL):
            return None
        rel = ref[len(SITE_URL):]
    elif ref.startswith("/"):
        if not ref.startswith(BASE_PATH):
            return None
        rel = ref[len(BASE_PATH):]
    else:
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(page), ref))
        if rel == ".." or rel.startswith("../"):
            return None
        rel = "" if rel == "." else rel
    target = ROOT / rel
    if rel == "" or ref.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--online", action="store_true", help="also request every outbound link")
    args = parser.parse_args()
    problems, outbound = [], set()
    for page in PAGES:
        html = (ROOT / page).read_text(encoding="utf-8")
        c = Collector()
        c.feed(html)
        problems += [f"{page}: {p}" for p in c.problems]
        if page != "404.html" and c.h1 != 1:
            problems.append(f"{page}: expected one <h1>, found {c.h1}")
        for ref in c.loads:
            target = resolve(page, ref)
            if target is None:
                problems.append(f"{page}: loads a resource from outside the site: {ref}")
            elif not target.exists():
                problems.append(f"{page}: missing file for {ref}")
        for url in c.urls:
            target = resolve(page, url)
            if not url.startswith(SITE_URL) or target is None or not target.exists():
                problems.append(f"{page}: absolute URL does not point at a generated file: {url}")
        for ref in c.refs:
            if ref.startswith("#"):
                if ref[1:] not in c.ids:
                    problems.append(f"{page}: broken anchor {ref}")
            elif ref.startswith("mailto:"):
                continue
            elif ref.startswith("http://"):
                problems.append(f"{page}: insecure link {ref}")
            elif ref.startswith("https://"):
                outbound.add(ref)
            else:
                target = resolve(page, ref)
                if target is None or not target.exists():
                    problems.append(f"{page}: broken link {ref}")
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    for url in re.findall(r'(?:<loc>|href=")([^<"]+)', sitemap):
        target = resolve("sitemap.xml", url)
        if not url.startswith(SITE_URL) or target is None or not target.exists():
            problems.append(f"sitemap.xml: {url} does not point at a generated file")
    if f"Sitemap: {SITE_URL}sitemap.xml" not in (ROOT / "robots.txt").read_text(encoding="utf-8"):
        problems.append("robots.txt: the sitemap URL does not match SITE_URL")
    if args.online:
        for url in sorted(outbound):
            try:
                req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    status = resp.status
            except Exception as exc:  # report and keep going
                status = getattr(exc, "code", None) or type(exc).__name__
            ok = status == 200
            print(f"{'ok ' if ok else 'BAD'} {status} {url}")
            if not ok:
                problems.append(f"outbound link failed ({status}): {url}")
    for p in problems:
        print(p)
    print(f"{len(PAGES)} pages, {len(outbound)} outbound links, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
