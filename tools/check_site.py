#!/usr/bin/env python3
"""Check the generated pages: local files exist, in-page anchors resolve, images
have alt text, nothing is loaded from another origin, and (with --online) that
outbound links answer.

Usage:
    python3 tools/check_site.py
    python3 tools/check_site.py --online
"""

import argparse
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "zh/index.html", "404.html", "panic/index.html", "zh/panic/index.html"]
SITE = "https://hiimobapps.cn"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.refs, self.loads, self.problems = set(), [], [], []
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


def local_path(page, ref):
    url = urljoin(f"{SITE}/{page}", ref)
    parsed = urlparse(url)
    if parsed.netloc != urlparse(SITE).netloc:
        return None
    path = parsed.path
    if path.endswith("/"):
        path += "index.html"
    return ROOT / path.lstrip("/")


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
            target = local_path(page, ref) if not ref.startswith("/") else ROOT / ref.split("?")[0].lstrip("/")
            if target is None:
                problems.append(f"{page}: loads a third-party resource: {ref}")
            elif not Path(str(target).split("?")[0]).exists():
                problems.append(f"{page}: missing file for {ref}")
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
                target = ROOT / ref.lstrip("/") if ref.startswith("/") else local_path(page, ref)
                if target and target.is_dir():
                    target = target / "index.html"
                if not target or not target.exists():
                    problems.append(f"{page}: broken link {ref}")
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
