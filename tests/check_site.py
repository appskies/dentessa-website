#!/usr/bin/env python3
"""Static SEO / content checks for the Dentessa site.

Run: python3 -I tests/check_site.py   (exit code 0 = all checks pass)
Stdlib only, so it runs anywhere without installing anything.
"""
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://dentessaclinic.com"
PHONE_DISPLAY = "0539 113 00 01"
PHONE_TEL = "tel:+905391130001"
# Footer credit: App Skies is named as the site's maker, no "iş birliği" wording.
CREDIT = 'Web tasarım ve geliştirme: <a href="https://appskies.com/" rel="noopener">App Skies</a>'
# Health-advertising guardrails: words that must never appear in visible copy.
FORBIDDEN = [r"\ben iyi\b", r"garanti", r"indirim", r"kampanya", r"invisalign", r"\b\d+\s?(tl|₺|€|\$|stg|gbp)\b", r"%\s?\d+", r"önce\s*/\s*sonra",
             # Owner sales decision: show the Google 5,0 rating without a review count while the count is small.
             r"\b\d+\s+(hasta\s+)?yorum"]


class PageParser(HTMLParser):
    """Collects the bits of a page the checks need."""

    def __init__(self):
        super().__init__()
        self.h1 = 0
        self.title = ""
        self._in_title = False
        self._in_ld = False
        self._ld_buf = ""
        self.ld = []
        self.meta = {}
        self.links = []
        self.canonical = None
        self.imgs = []
        self.lang = None
        self.text = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img":
            self.imgs.append(a)
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld = True
            self._ld_buf = ""
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._in_ld:
            self._in_ld = False
            self.ld.append(self._ld_buf)
        if tag in ("script", "style"):
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_ld:
            self._ld_buf += data
        if not self._skip:
            self.text.append(data)


def html_files():
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("tests", "assets", "content", "tools")]
        for f in files:
            if f.endswith(".html"):
                yield os.path.join(dirpath, f)


def url_for(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    if rel == "index.html":
        return DOMAIN + "/"
    if rel.endswith("/index.html"):
        return DOMAIN + "/" + rel[: -len("index.html")]
    return DOMAIN + "/" + rel


def resolve(href, page):
    """Map an internal href to a file on disk (or None if external)."""
    p = urlparse(href)
    if p.scheme in ("http", "https"):
        if not href.startswith(DOMAIN):
            return None
        path = p.path
    elif p.scheme or href.startswith("#"):
        return None
    else:
        path = p.path
        if not path.startswith("/"):
            base = os.path.dirname(os.path.relpath(page, ROOT))
            path = "/" + os.path.normpath(os.path.join(base, path)).replace(os.sep, "/")
            if href.endswith("/"):
                path += "/"
    fs = os.path.join(ROOT, path.lstrip("/"))
    if path.endswith("/"):
        fs = os.path.join(fs, "index.html")
    return fs


def main():
    errors = []
    pages = sorted(html_files())
    if len(pages) < 10:
        errors.append(f"expected at least 10 pages, found {len(pages)}")
    titles, descs, indexable = {}, {}, set()
    for page in pages:
        rel = os.path.relpath(page, ROOT)
        pp = PageParser()
        with open(page, encoding="utf-8") as fh:
            raw = fh.read()
        pp.feed(raw)
        is404 = rel == "404.html"
        e = lambda m: errors.append(f"{rel}: {m}")
        if pp.lang != "tr":
            e("html lang must be 'tr'")
        if pp.h1 != 1:
            e(f"expected exactly one h1, found {pp.h1}")
        t = pp.title.strip()
        if not (10 <= len(t) <= 65):
            e(f"title length {len(t)} outside 10-65: {t!r}")
        d = pp.meta.get("description", "")
        if not (70 <= len(d) <= 165):
            e(f"meta description length {len(d)} outside 70-165")
        if not is404:
            indexable.add(url_for(page))
            if pp.canonical != url_for(page):
                e(f"canonical {pp.canonical!r} != {url_for(page)!r}")
            for k in ("og:title", "og:description", "og:image", "og:url"):
                if not pp.meta.get(k):
                    e(f"missing {k}")
            titles.setdefault(t, []).append(rel)
            descs.setdefault(d, []).append(rel)
            if not pp.ld:
                e("missing JSON-LD")
        for block in pp.ld:
            try:
                json.loads(block)
            except ValueError as ex:
                e(f"invalid JSON-LD: {ex}")
        for img in pp.imgs:
            if "alt" not in img:
                e(f"img without alt: {img.get('src')}")
            if not (img.get("width") and img.get("height")):
                e(f"img without width/height: {img.get('src')}")
            src = img.get("src", "")
            if src and not src.startswith("http"):
                fs = resolve(src, page)
                if fs and not os.path.exists(fs):
                    e(f"missing image {src}")
        for href in pp.links:
            fs = resolve(href, page)
            if fs and not os.path.exists(fs):
                e(f"broken internal link {href}")
        if PHONE_TEL not in raw or PHONE_DISPLAY not in raw:
            e("phone (NAP) missing")
        if "appskies.com" not in raw or "App Skies" not in raw:
            e("App Skies credit missing")
        if CREDIT not in raw:
            e("credit line must read: " + CREDIT)
        made = re.search(r'<p class="made">(.*?)</p>', raw, re.S)
        if made and "iş birliği" in made.group(1):
            e("credit must not mention iş birliği")
        visible = " ".join(pp.text).lower()
        for pat in FORBIDDEN:
            if re.search(pat, visible):
                e(f"forbidden health-ad wording matched /{pat}/")
    for t, where in titles.items():
        if len(where) > 1:
            errors.append(f"duplicate title {t!r}: {where}")
    for d, where in descs.items():
        if len(where) > 1:
            errors.append(f"duplicate description: {where}")
    # sitemap must list exactly the indexable pages
    sm = os.path.join(ROOT, "sitemap.xml")
    if not os.path.exists(sm):
        errors.append("sitemap.xml missing")
    else:
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = {el.text.strip() for el in ET.parse(sm).getroot().findall("s:url/s:loc", ns)}
        if locs != indexable:
            errors.append(f"sitemap mismatch: missing {sorted(indexable - locs)}, extra {sorted(locs - indexable)}")
    rb = os.path.join(ROOT, "robots.txt")
    if not os.path.exists(rb) or "Sitemap: " + DOMAIN + "/sitemap.xml" not in open(rb, encoding="utf-8").read():
        errors.append("robots.txt missing or has no Sitemap line")
    if errors:
        print("\n".join("FAIL " + x for x in errors))
        print(f"{len(errors)} problem(s) in {len(pages)} page(s)")
        return 1
    print(f"OK {len(pages)} pages checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
