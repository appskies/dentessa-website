#!/usr/bin/env python3
"""Static site generator for the Dentessa Dental Klinik website.

Reads content/*.json and writes plain HTML pages that GitHub Pages serves as-is.
Run from the repo root:  python3 -I tools/build.py
Stdlib only. Generated HTML is committed, so the live site needs no build step.
"""
import html
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
SITE = json.load(open(os.path.join(CONTENT, "site.json"), encoding="utf-8"))
DOMAIN = SITE["domain"]
VERSION = "20261221b"  # bump to bust CSS/JS caches after a redesign
TODAY = date.today().isoformat()

# --------------------------------------------------------------------------
# Content loading
# --------------------------------------------------------------------------

GROUPS = [
    ("estetik", "Estetik diş hekimliği"),
    ("implant-cerrahi", "İmplant ve cerrahi"),
    ("ortodonti-genel", "Ortodonti ve genel tedaviler"),
]
CATEGORIES = [
    ("implant-cerrahi", "İmplant ve cerrahi"),
    ("estetik", "Estetik"),
    ("ortodonti", "Ortodonti"),
    ("genel", "Genel diş sağlığı"),
    ("dis-eti", "Diş eti"),
    ("koruyucu", "Koruyucu bakım"),
]
CAT_NAME = dict(CATEGORIES)
TREAT_ORDER = ["implant", "all-on-four", "zirkonyum-kaplama", "lamine-veneer", "gulus-tasarimi",
               "dis-beyazlatma", "ortodonti", "kanal-tedavisi", "dis-tasi-temizligi", "dolgu-tedavisi",
               "bruksizm-tedavisi", "dis-eti-tedavisi"]


def load_dir(name):
    """Load every JSON file in content/<name>/ keyed by slug."""
    out = {}
    folder = os.path.join(CONTENT, name)
    for fn in sorted(os.listdir(folder)):
        if fn.endswith(".json"):
            data = json.load(open(os.path.join(folder, fn), encoding="utf-8"))
            out[data["slug"]] = data
    return out


TREATS = load_dir("treatments")
ARTICLES = sorted(load_dir("articles").values(), key=lambda a: a["date"], reverse=True)
ART_BY_SLUG = {a["slug"]: a for a in ARTICLES}
DOCTORS = SITE["doctors"]
TREAT_LIST = [TREATS[s] for s in TREAT_ORDER if s in TREATS]

# Every page URL the site will have; used to validate internal links.
KNOWN_URLS = {"/", "/tedaviler/", "/blog/", "/hekimlerimiz/", "/klinigimiz/", "/hakkimizda/",
              "/hasta-rehberi/", "/iletisim/", "/kvkk/", "/sss/",
              "/hakkimizda/degerlerimiz/", "/hakkimizda/hijyen-ve-sterilizasyon/", "/hakkimizda/sosyal-medya/"}
KNOWN_URLS |= {"/tedaviler/%s/" % s for s in TREATS}
KNOWN_URLS |= {"/blog/%s/" % s for s in ART_BY_SLUG}
KNOWN_URLS |= {"/hekimlerimiz/%s/" % d["slug"] for d in DOCTORS}
WARNINGS = []

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

e = html.escape


def wa_link(text="Merhaba, randevu almak istiyorum."):
    """WhatsApp click-to-chat URL with a prefilled message."""
    from urllib.parse import quote
    return "https://wa.me/%s?text=%s" % (SITE["wa"], quote(text))


def rich(text):
    """Turn article text into safe HTML: escape, then allow <strong> and [[/url/|label]] links."""
    out = e(text, quote=False)
    out = out.replace("&lt;strong&gt;", "<strong>").replace("&lt;/strong&gt;", "</strong>")

    def link(m):
        url, label = m.group(1).strip(), m.group(2).strip()
        if url not in KNOWN_URLS:
            WARNINGS.append("dropped unknown link %s" % url)
            return label
        return '<a href="%s">%s</a>' % (url, label)

    return re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", link, out)


def plain(text):
    """Strip link markup and tags for meta text and excerpts."""
    text = re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", text)
    return re.sub(r"<[^>]+>", "", text)


def tr_date(iso):
    months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
              "Ekim", "Kasım", "Aralık"]
    y, m, d = iso.split("-")
    return "%d %s %s" % (int(d), months[int(m) - 1], y)


def img(src, alt, w, h, cls="", lazy=True, sizes=None):
    """<img> with explicit size (CLS-safe) and lazy loading below the fold."""
    attrs = ' class="%s"' % cls if cls else ""
    load = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    return '<img src="%s" alt="%s" width="%d" height="%d"%s%s>' % (src, e(alt), w, h, attrs, load)


def render_img(key, size="wide"):
    """Path of a generated render: wide = 1600x900 banner, card = 800x600 crop."""
    return "/assets/img/r/%s-%s.webp" % (key, size)


ICON = {
    "wa": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.8-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.5-.3Z"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7Zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5Z"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm1 10.4 3.5 2-1 1.7L11 13V6h2v6.4Z"/></svg>',
    "star": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="m12 17.3 6.2 3.7-1.6-7 5.4-4.7-7.1-.6L12 2 9.1 8.7 2 9.3l5.4 4.7-1.6 7z"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M13.2 5.3 19.9 12l-6.7 6.7-1.4-1.4 4.3-4.3H4v-2h12.1l-4.3-4.3z"/></svg>',
    "prev": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="m15.4 7.4-1.4-1.4-6 6 6 6 1.4-1.4L10.8 12z"/></svg>',
    "next": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="m8.6 16.6 1.4 1.4 6-6-6-6-1.4 1.4 4.6 4.6z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10Zm0 8.2a3.2 3.2 0 1 1 0-6.4 3.2 3.2 0 0 1 0 6.4ZM17.3 5.5a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4ZM21.9 7c-.1-1.6-.4-3-1.6-4.2S17.6 1.2 16 1.1C14.4 1 9.6 1 8 1.1 6.4 1.2 5 1.5 3.8 2.7S2.2 5.4 2.1 7C2 8.6 2 13.4 2.1 15c.1 1.6.4 3 1.6 4.2s2.6 1.6 4.2 1.6c1.6.1 6.4.1 8 0 1.6-.1 3-.4 4.2-1.6s1.6-2.6 1.6-4.2c.1-1.6.1-6.4.2-8Zm-2.2 10a3.2 3.2 0 0 1-1.8 1.8c-1.3.5-4.3.4-5.9.4s-4.6.1-5.9-.4A3.2 3.2 0 0 1 4.3 17c-.5-1.3-.4-4.3-.4-5.9s-.1-4.6.4-5.9A3.2 3.2 0 0 1 6.1 3.5c1.3-.5 4.3-.4 5.9-.4s4.6-.1 5.9.4a3.2 3.2 0 0 1 1.8 1.8c.5 1.3.4 4.3.4 5.9s.1 4.6-.4 5.9Z"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M14 8V6.3c0-.8.2-1.3 1.4-1.3H17V2h-2.6C11.6 2 10.6 3.4 10.6 5.9V8H8v3h2.6v11H14V11h2.6l.4-3H14Z"/></svg>',
    "search": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M10 3a7 7 0 0 1 5.6 11.2l5.1 5.1-1.4 1.4-5.1-5.1A7 7 0 1 1 10 3Zm0 2a5 5 0 1 0 0 10 5 5 0 0 0 0-10Z"/></svg>',
    "check": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="m9 16.2-4.2-4.2-1.4 1.4L9 19 21 7l-1.4-1.4z"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M11 5h2v14h-2zM5 11h14v2H5z"/></svg>',
}

LOGO = ('<a class="logo" href="/" aria-label="Dentessa Dental Klinik ana sayfa">'
        '<svg class="logo-mark" viewBox="0 0 32 32" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M9.5 4.5c-3.3 0-5.5 2.6-5.5 6.4 0 3.2 1.3 5.3 2.2 8.3.8 2.7 1 8.3 3.6 8.3 2.4 0 2.2-6.3 3.6-8 .6-.8 1.6-1.2 2.6-1.2s2 .4 2.6 1.2c1.4 1.7 1.2 8 3.6 8 2.6 0 2.8-5.6 3.6-8.3.9-3 2.2-5.1 2.2-8.3 0-3.8-2.2-6.4-5.5-6.4-2.4 0-3.9 1.5-6.5 1.5S11.9 4.5 9.5 4.5Z"/></svg>'
        '<span class="logo-text"><span class="logo-name">dentessa</span><span class="logo-sub">Dental Klinik</span></span></a>')

# --------------------------------------------------------------------------
# Page chrome: head, header with mega menu, footer
# --------------------------------------------------------------------------


def jsonld_dentist():
    a = SITE["address"]
    return {
        "@context": "https://schema.org", "@type": "Dentist", "@id": DOMAIN + "/#klinik",
        "name": SITE["name"], "url": DOMAIN + "/", "telephone": SITE["phoneTel"],
        "image": DOMAIN + "/assets/img/og.jpg", "logo": DOMAIN + "/assets/img/apple-touch-icon.png",
        "address": {"@type": "PostalAddress", "streetAddress": a["street"], "addressLocality": a["city"],
                    "addressRegion": a["region"], "addressCountry": a["country"]},
        "geo": {"@type": "GeoCoordinates", "latitude": SITE["geo"]["lat"], "longitude": SITE["geo"]["lng"]},
        "hasMap": SITE["maps"],
        "openingHoursSpecification": [
            {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "18:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "09:00", "closes": "14:00"}],
        "sameAs": [SITE["instagram"], SITE["facebook"]],
        "medicalSpecialty": ["Dentistry", "Orthodontic"],
    }


def breadcrumb_ld(crumbs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": DOMAIN + url}
        for i, (name, url) in enumerate(crumbs)]}


def head(title, desc, path, image="/assets/img/og.jpg", ld=(), noindex=False, og_type="website"):
    """Document head with SEO, Open Graph and structured data."""
    full = title if title.endswith("Dentessa") or "Dentessa" in title else title + " | Dentessa"
    lds = [jsonld_dentist()] + list(ld)
    scripts = "".join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False) for x in lds)
    canon = "" if noindex else '<link rel="canonical" href="%s%s">' % (DOMAIN, path)
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
{canon}{robots}
<meta name="theme-color" content="#0A1424">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Dentessa Dental Klinik">
<meta property="og:locale" content="tr_TR">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{DOMAIN}{path}">
<meta property="og:image" content="{DOMAIN}{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/calsans-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/figtree-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/style.css?v={VERSION}">
{scripts}
</head>
"""


def mega_menu():
    cols = []
    for gid, gname in GROUPS:
        items = "".join('<li><a href="/tedaviler/%s/">%s</a></li>' % (t["slug"], e(t["name"])) for t in TREAT_LIST if t["group"] == gid)
        cols.append('<div class="mega-col"><p class="mega-title">%s</p><ul>%s</ul></div>' % (gname, items))
    feat = ('<a class="mega-feature" href="/tedaviler/">%s<span>Tüm tedaviler</span></a>'
            % img(render_img("t-gulus-tasarimi", "card"), "", 400, 300))
    return '<div class="mega" id="mega-tedaviler"><div class="mega-inner">%s%s</div></div>' % ("".join(cols), feat)


NAV = [("Kliniğimiz", "/klinigimiz/"), ("Hekimlerimiz", "/hekimlerimiz/"), ("Blog", "/blog/"),
       ("Hakkımızda", "/hakkimizda/"), ("İletişim", "/iletisim/")]


def header(active=""):
    links = ['<li class="has-mega"><button class="nav-link mega-toggle%s" aria-expanded="false" aria-controls="mega-tedaviler">Tedaviler<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="m7 9.5 5 5 5-5z"/></svg></button>%s</li>'
             % (" is-active" if active == "/tedaviler/" else "", mega_menu())]
    for name, url in NAV:
        cur = ' aria-current="page"' if active == url else ""
        links.append('<li><a class="nav-link" href="%s"%s>%s</a></li>' % (url, cur, name))
    drawer_treats = "".join('<li><a href="/tedaviler/%s/">%s</a></li>' % (t["slug"], e(t["name"])) for t in TREAT_LIST)
    drawer_main = "".join('<li><a href="%s">%s</a></li>' % (u, n) for n, u in NAV)
    return f"""<body>
<a class="skip" href="#main">İçeriğe geç</a>
<header class="site-header">
  <nav class="nav" aria-label="Ana menü">
    {LOGO}
    <ul class="nav-links">{''.join(links)}</ul>
    <a class="btn btn-sm btn-blue nav-cta" href="{wa_link()}" rel="noopener">{ICON['wa']}Randevu al</a>
    <button class="menu-btn" aria-expanded="false" aria-controls="drawer"><span></span><span></span><span class="sr-only">Menüyü aç</span></button>
  </nav>
  <div class="drawer" id="drawer" hidden>
    <ul class="drawer-main">{drawer_main}</ul>
    <p class="drawer-title">Tedaviler</p>
    <ul class="drawer-treats">{drawer_treats}</ul>
    <div class="drawer-actions"><a class="btn btn-blue" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp'tan yazın</a><a class="btn btn-line" href="tel:{SITE['phoneTel']}">{ICON['phone']}{SITE['phoneDisplay']}</a></div>
  </div>
</header>
"""


def footer():
    a = SITE["address"]
    treats = "".join('<li><a href="/tedaviler/%s/">%s</a></li>' % (t["slug"], e(t["name"])) for t in TREAT_LIST[:7])
    return f"""<footer class="site-footer">
  <div class="footer-card">
    <div class="footer-grid">
      <div class="footer-brand">
        {LOGO}
        <p>Girne'de estetik diş hekimliği, implant ve ortodonti tedavileri. Her tedavi muayene ve size özel bir planla başlar.</p>
        <p class="footer-address">{e(a['street'])}<br>{a['city']}, {a['region']}</p>
        <p><a href="tel:{SITE['phoneTel']}">{SITE['phoneDisplay']}</a></p>
      </div>
      <div><p class="footer-title">Tedaviler</p><ul>{treats}<li><a href="/tedaviler/">Tüm tedaviler</a></li></ul></div>
      <div><p class="footer-title">Klinik</p><ul><li><a href="/klinigimiz/">Kliniğimiz</a></li><li><a href="/hekimlerimiz/">Hekimlerimiz</a></li><li><a href="/hakkimizda/">Hakkımızda</a></li><li><a href="/iletisim/">İletişim</a></li><li><a href="/kvkk/">Kişisel veriler ve çerezler</a></li></ul></div>
      <div><p class="footer-title">Bilgi</p><ul><li><a href="/blog/">Blog</a></li><li><a href="/hasta-rehberi/">Hasta rehberi</a></li><li><a href="/sss/">Sıkça sorulan sorular</a></li><li><a href="/hakkimizda/hijyen-ve-sterilizasyon/">Hijyen ve sterilizasyon</a></li><li><a href="{SITE['maps']}" rel="noopener">Yol tarifi</a></li></ul>
        <div class="socials"><a href="{SITE['instagram']}" rel="noopener" aria-label="Instagram">{ICON['ig']}</a><a href="{SITE['facebook']}" rel="noopener" aria-label="Facebook">{ICON['fb']}</a><a href="{SITE['maps']}" rel="noopener" aria-label="Google Haritalar">{ICON['pin']}</a></div>
      </div>
    </div>
    <div class="footer-bottom">
      <p class="made">Web tasarım ve geliştirme: <a href="https://appskies.com/" rel="noopener">App Skies</a></p>
      <p class="disclaimer">Sitedeki bilgiler genel bilgilendirme amaçlıdır, tanı ve tedavi yerine geçmez. Size uygun tedaviyi muayene sonrasında hekiminiz belirler.</p>
      <p class="disclaimer">© 2026 Dentessa Dental Klinik</p>
    </div>
  </div>
</footer>
<a class="wa-float" href="{wa_link()}" rel="noopener" aria-label="WhatsApp'tan yazın">{ICON['wa']}</a>
<div class="action-bar"><a class="btn btn-line" href="tel:{SITE['phoneTel']}">{ICON['phone']}Ara</a><a class="btn btn-blue" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp</a></div>
<script src="/js/main.js?v={VERSION}" defer></script>
</body>
</html>
"""


def crumbs_html(crumbs):
    parts = []
    for i, (name, url) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            parts.append('<li aria-current="page">%s</li>' % e(name))
        else:
            parts.append('<li><a href="%s">%s</a></li>' % (url, e(name)))
    return '<nav class="crumbs" aria-label="Sayfa konumu"><ol>%s</ol></nav>' % "".join(parts)


def band(title, crumbs, lead="", bg=None, extra=""):
    """Dark navy page header under the floating nav (inner pages)."""
    bgimg = '<div class="band-bg">%s</div>' % img(render_img(bg, "wide"), "", 1600, 900, lazy=False) if bg else ""
    lead_html = '<p class="band-lead">%s</p>' % e(lead) if lead else ""
    cls = "band band-img" if bg else "band"
    return f"""<section class="{cls}">{bgimg}<div class="container band-inner">{crumbs_html(crumbs)}<h1>{e(title)}</h1>{lead_html}{extra}</div></section>"""

# --------------------------------------------------------------------------
# Reusable blocks
# --------------------------------------------------------------------------

TREAT_OPTIONS = "".join('<option>%s</option>' % e(t["name"]) for t in TREAT_LIST)


def consult_form(compact=False, heading="Ücretsiz ön bilgi alın"):
    """Contact form. GitHub Pages is static, so on submit js/main.js opens WhatsApp with the message filled in."""
    cls = "consult consult-compact" if compact else "consult"
    side = "" if compact else f"""<aside class="consult-side">
      <div class="rating">{ICON['star']*5}</div>
      <p class="consult-side-big">{SITE['rating']['value']}</p>
      <p>Hastalarımızın Google'da verdiği puan</p>
      <a class="btn btn-sm btn-glass" href="{SITE['maps']}" rel="noopener">Yorumları görün</a>
      <ul class="consult-hours">{''.join('<li><span>%s</span><span>%s</span></li>' % (d, h) for d, h in SITE['hours'])}</ul>
    </aside>"""
    return f"""<div class="{cls}">
  <form class="consult-form" data-wa-form novalidate>
    <h2 class="consult-title">{heading}</h2>
    <p class="consult-note">Formu doldurun, mesajınız WhatsApp'ta hazır olarak açılsın. Hekimlerimiz size dönüş yapsın.</p>
    <div class="field-row">
      <label class="field"><span>Ad soyad</span><input name="ad" autocomplete="name" required placeholder="Adınız ve soyadınız"></label>
      <label class="field"><span>Telefon</span><input name="tel" type="tel" autocomplete="tel" required placeholder="05xx xxx xx xx"></label>
    </div>
    <label class="field"><span>İlgilendiğiniz tedavi</span><select name="tedavi"><option value="">Henüz bilmiyorum</option>{TREAT_OPTIONS}</select></label>
    <label class="field"><span>Mesajınız</span><textarea name="mesaj" rows="3" placeholder="Şikayetinizi ya da sorunuzu kısaca yazın"></textarea></label>
    <label class="check"><input type="checkbox" name="kvkk" required><span><a href="/kvkk/">Kişisel verilerin işlenmesi</a> metnini okudum, bilgilerimin bu talep için kullanılmasını kabul ediyorum.</span></label>
    <p class="form-error" role="alert" hidden></p>
    <button class="btn btn-blue btn-block" type="submit">{ICON['wa']}WhatsApp ile gönder</button>
  </form>
  {side}
</div>"""


def faq_block(items, title="Sıkça sorulan sorular", sub="Aklınıza takılanlar için kısa yanıtlar.", search=True):
    """Two-pane FAQ: searchable question list + answer panel. Falls back to <details> without JS."""
    qs = "".join(
        '<details class="faq-item"%s><summary>%s</summary><div class="faq-a"><p>%s</p></div></details>'
        % (" open" if i == 0 else "", e(q), rich(a)) for i, (q, a) in enumerate(items))
    s = ('<label class="faq-search">%s<input type="search" placeholder="Sorunuzu yazın" aria-label="Sorularda ara" data-faq-search></label>' % ICON["search"]) if search else ""
    return f"""<section class="section">
  <div class="container narrow">
    <div class="section-head"><h2>{title}</h2><p>{sub}</p></div>
    <div class="faq" data-faq>
      <div class="faq-list">{s}{qs}<p class="faq-empty" hidden>Sonuç bulunamadı. Sorunuzu <a href="{wa_link()}" rel="noopener">WhatsApp'tan</a> iletebilirsiniz.</p></div>
      <div class="faq-panel" aria-live="polite"><p class="faq-panel-label">Yanıt</p><div class="faq-panel-body"></div></div>
    </div>
  </div>
</section>"""


def article_card(a, size="card"):
    cat = CAT_NAME.get(a["category"], "")
    return f"""<article class="post-card" data-cat="{a['category']}" data-text="{e((a['title'] + ' ' + a['description']).lower())}">
  <a href="/blog/{a['slug']}/" class="post-card-link">
    <div class="post-card-img">{img(render_img(a['cover'], 'card'), '', 800, 600)}<span class="tag">{cat}</span></div>
    <div class="post-card-body"><h3>{e(a['title'])}</h3><p>{e(plain(a['description']))}</p>
    <p class="post-meta">{tr_date(a['date'])} · {a['readMin']} dk okuma</p></div>
  </a>
</article>"""


def treat_card(t):
    return f"""<a class="treat-card" href="/tedaviler/{t['slug']}/">
  <div class="treat-card-img">{img(render_img(t['cover'], 'card'), '', 800, 600)}</div>
  <div class="treat-card-body"><h3>{e(t['name'])}</h3><p>{e(t['lead'])}</p><span class="link-arrow">İncele{ICON['arrow']}</span></div>
</a>"""


def doctor_card(d):
    return f"""<article class="doc-card">
  <a href="/hekimlerimiz/{d['slug']}/">
    <div class="doc-card-img">{img('/assets/img/hekim/%s.webp' % d['slug'], d['name'], 640, 800)}<span class="tag">{e(d['role'])}</span></div>
    <h3>{e(d['name'])}</h3><span class="btn btn-sm btn-line btn-block">Hekim profili</span>
  </a>
</article>"""


def carousel(items_html, label, cls=""):
    return f"""<div class="carousel {cls}" data-carousel>
  <div class="carousel-track" tabindex="0" aria-label="{label}">{items_html}</div>
  <div class="carousel-nav"><button class="icon-btn" data-prev aria-label="Önceki">{ICON['prev']}</button><button class="icon-btn" data-next aria-label="Sonraki">{ICON['next']}</button></div>
</div>"""


def cta_band():
    return f"""<section class="section"><div class="container"><div class="cta">
  <div><h2>Muayene için randevu alın</h2><p>Telefonla arayın ya da WhatsApp'tan yazın, size uygun bir gün ve saat ayarlayalım.</p></div>
  <div class="btn-row"><a class="btn btn-white" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp'tan yazın</a><a class="btn btn-glass" href="tel:{SITE['phoneTel']}">{ICON['phone']}{SITE['phoneDisplay']}</a></div>
</div></div></section>"""


def write(path, content):
    full = os.path.join(ROOT, path.strip("/"), "index.html") if not path.endswith(".html") else os.path.join(ROOT, path.strip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    PAGES.append(path)


PAGES = []

# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------


def page_home():
    s = SITE
    plates = (f"""<div class="plates">
      <div class="plate">{ICON['pin']}<div><p class="plate-label">Adres</p><p>{e(s['address']['street'])}, Girne</p><a href="{s['maps']}" rel="noopener">Yol tarifi alın</a></div></div>
      <div class="plate">{ICON['clock']}<div><p class="plate-label">Çalışma saatleri</p><p>Pazartesi - Cuma 09:00 - 18:00</p><p>Cumartesi 09:00 - 14:00</p></div></div>
      <div class="plate">{ICON['phone']}<div><p class="plate-label">Randevu</p><p><a href="tel:{s['phoneTel']}">{s['phoneDisplay']}</a></p><a href="{wa_link()}" rel="noopener">WhatsApp ile mesaj</a></div></div>
    </div>""")
    hero = f"""<section class="hero">
  <div class="hero-stars" aria-hidden="true"></div>
  <div class="container hero-inner">
    <p class="hero-kicker">{ICON['star']}Google'da {s['rating']['value']} puan, hastalarımızın onayıyla</p>
    <h1>Girne'de diş sağlığı, estetik ve gülüş tasarımı</h1>
    <p class="hero-lead">Estetik, cerrahi ve ortodonti tedavileri tek klinikte. Her tedavi ayrıntılı bir muayeneyle başlar ve size özel bir planla ilerler.</p>
    <div class="btn-row center"><a class="btn btn-blue" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp'tan yazın</a><a class="btn btn-glass" href="tel:{s['phoneTel']}">{ICON['phone']}{s['phoneDisplay']}</a></div>
    <div class="hero-visual" data-hero-visual>{img('/assets/img/r/hero-implant-hero.webp', 'Beyaz porselen kronlu titanyum diş implantı', 1600, 900, lazy=False)}</div>
    {plates}
  </div>
</section>"""

    # Standards block: Google rating card + real clinic photos + area strip
    g = s["gallery"]
    photos = "".join(f'<figure class="std-photo">{img("/assets/img/klinik/%s.webp" % k, cap, 1080, 1440)}<figcaption>{e(cap)}</figcaption></figure>' for k, _sc, cap in g[:3])
    standards = f"""<section class="section section-tight">
  <div class="container">
    <div class="section-head"><h2>Kliniğimiz, hekimlerimiz ve yaklaşımımız</h2><p>Ocak 2026'da Girne'de hasta kabulüne başlayan kliniğimizi yakından tanıyın.</p></div>
    <div class="std">
      <div class="std-card">
        <div class="rating">{ICON['star']*5}</div>
        <p class="std-big">{s['rating']['value']}</p>
        <p class="std-sub">Hastalarımızın Google'da verdiği puan</p>
        <a class="btn btn-sm btn-glass" href="{s['maps']}" rel="noopener">Yorumları okuyun</a>
      </div>
      <div class="std-main">
        <p class="std-title">Muayeneyle başlayan, planlı tedavi</p>
        <p class="std-text">Her hastamızla önce ağız içi muayene ve gerekirse röntgenle başlıyoruz. Bulguları ve seçenekleri anlaşılır biçimde konuşuyor, tedaviye birlikte karar veriyoruz.</p>
        <blockquote class="std-quote">Gülüş estetiği yalnızca güzel görünmek değildir, doğru çiğneme ve sağlıklı diş eti de bu işin parçasıdır.</blockquote>
        <div class="std-photos">{photos}</div>
      </div>
    </div>
    <ul class="strip">
      <li>Estetik diş hekimliği</li><li>İmplant ve cerrahi</li><li>Ortodonti</li><li>Koruyucu bakım</li><li>Hafta içi 09:00 - 18:00</li><li>Cumartesi 09:00 - 14:00</li>
    </ul>
  </div>
</section>"""

    # Instagram block (adapted from a "press" section): featured post + list
    ig = s["ig"]
    feat = ig[0]
    rest = "".join(f"""<li><a href="https://www.instagram.com/p/{p['sc']}/" rel="noopener">{img('/assets/img/ig/%s.webp' % p['sc'], '', 720, 900, cls='ig-thumb')}<span><span class="ig-src">Instagram · {tr_date(p['date'])}</span><span class="ig-title">{e(p['title'])}</span></span>{ICON['arrow']}</a></li>""" for p in ig[1:])
    insta = f"""<section class="section">
  <div class="container">
    <div class="section-head"><h2>Dentessa'dan güncel paylaşımlar</h2><p>Klinikten kareler ve bilgilendirici içerikler Instagram hesabımızda.</p></div>
    <div class="ig">
      <a class="ig-feature" href="https://www.instagram.com/p/{feat['sc']}/" rel="noopener">{img('/assets/img/ig/%s.webp' % feat['sc'], 'Dentessa hekimi tedavi sırasında', 720, 960)}
        <span class="ig-feature-text"><span class="tag tag-light">Instagram</span><span class="ig-feature-title">{e(feat['title'])}</span><span class="ig-src">{tr_date(feat['date'])}</span></span></a>
      <div class="ig-list"><ul>{rest}</ul><a class="btn btn-blue btn-block" href="{s['instagram']}" rel="noopener">{ICON['ig']}Instagram'da takip edin</a></div>
    </div>
  </div>
</section>"""

    # Patient guide cards
    guides = [("İmplant", "implant-nedir-nasil-yapilir", "t-implant"), ("Zirkonyum kaplama", "zirkonyum-kaplama-nedir", "t-zirkonyum"),
              ("Lamine veneer", "lamine-veneer-nedir", "t-lamine-veneer"), ("All-on-four", "all-on-four-nedir", "t-all-on-four")]
    gcards = "".join(f"""<a class="guide-card" href="/blog/{slug}/">{img(render_img(cov, 'card'), '', 800, 600)}<span class="guide-name">{name}</span><span class="tag tag-glass">Rehber</span></a>""" for name, slug, cov in guides if slug in ART_BY_SLUG)
    guide = f"""<section class="section">
  <div class="container">
    <div class="section-head"><h2>Karar vermeden önce bilmeniz gerekenler</h2><p>Her tedavinin nasıl ilerlediğini, ne kadar sürdüğünü ve sonrasında nelere dikkat etmeniz gerektiğini adım adım anlattık.</p></div>
    <div class="guides">
      <a class="guide-main" href="/hasta-rehberi/">{img('/assets/img/klinik/klinik-hasta.webp', 'Hekim hastasıyla tedavi planını konuşuyor', 1080, 1440)}<span class="guide-main-text"><span class="guide-main-title">Hasta rehberi</span><span>İlk muayeneden tedavi sonrası bakıma kadar bilmeniz gerekenler.</span><span class="btn btn-sm btn-white">Rehbere göz atın{ICON['arrow']}</span></span></a>
      <div class="guide-grid">{gcards}</div>
    </div>
  </div>
</section>"""

    approach_items = [
        ("Ayrıntılı muayene ve değerlendirme", "Ağız içi muayene ve gerekirse röntgenle mevcut durumu birlikte değerlendiriyoruz. Tedavi seçenekleri bu değerlendirmeye göre belirleniyor."),
        ("Anlaşılır tedavi planı", "Planın her adımını, seans sayısını ve yaklaşık süreyi tedaviye başlamadan önce sizinle paylaşıyoruz."),
        ("Farklı alanlarda hekimler", "Genel ve estetik diş hekimliği ile ortodonti alanında çalışan hekimlerimiz, gerektiğinde tedaviyi birlikte planlıyor."),
        ("Tedavi sonrası takip", "Tedaviden sonra kontrol randevularıyla sürecin sağlıklı ilerlediğini takip ediyor, bakım önerilerimizi paylaşıyoruz."),
    ]
    acc = "".join(f'<details class="acc"{" open" if i == 0 else ""}><summary>{t}<span class="acc-icon">{ICON["plus"]}</span></summary><p>{d}</p></details>' for i, (t, d) in enumerate(approach_items))
    approach = f"""<section class="section">
  <div class="container narrow">
    <div class="section-head"><h2>Dentessa'da klinik yaklaşımımız</h2><p>İhtiyaçlarınızı, klinik bulguları ve tedavi adımlarını birlikte değerlendiriyor, açık ve planlı bir süreç sunuyoruz.</p></div>
    <div class="approach">
      <div class="approach-banner">{img('/assets/img/klinik/klinik-calisma.webp', '', 1080, 1440)}<div><p class="approach-banner-title">Muayeneden kontrole tek bir plan</p><p>Tedavinin her aşamasında ne yapıldığını ve neden yapıldığını bilerek ilerlersiniz.</p></div></div>
      {acc}
    </div>
  </div>
</section>"""

    steps = [("Değerlendirme", "Muayene ve röntgenle çene kemiği ve diş eti değerlendirilir, implantın yeri ve boyutu planlanır.", "j-1"),
             ("Yerleştirme", "İmplant, lokal anestezi altında çene kemiğine yerleştirilir. Bu titanyum vida yeni dişin kökü olur.", "j-2"),
             ("Restorasyon", "Kemikle kaynaşma tamamlandıktan sonra implantın üzerine size özel hazırlanan diş yerleştirilir.", "j-3")]
    jsteps = "".join(f'<li><button class="journey-step{" is-active" if i == 0 else ""}" data-step="{i}" aria-pressed="{"true" if i == 0 else "false"}"><span class="journey-dot"></span><span class="journey-name">{t}</span><span class="journey-text">{d}</span></button></li>' for i, (t, d, _k) in enumerate(steps))
    jimgs = "".join(f'<div class="journey-img{" is-active" if i == 0 else ""}" data-step-img="{i}">{img(render_img(k, "card"), t, 800, 600)}</div>' for i, (t, _d, k) in enumerate(steps))
    journey = f"""<section class="section">
  <div class="container">
    <div class="journey" data-journey>
      <div class="journey-text-col"><h2>Adım adım <span class="blue">implant</span> yolculuğu</h2><ol class="journey-steps">{jsteps}</ol><a class="link-arrow" href="/tedaviler/implant/">İmplant tedavisini inceleyin{ICON['arrow']}</a></div>
      <div class="journey-visual">{jimgs}</div>
    </div>
  </div>
</section>"""

    docs = "".join(doctor_card(d) for d in DOCTORS)
    doctors = f"""<section class="section">
  <div class="container">
    <div class="section-head"><h2>Hekimlerimizle tanışın</h2><p>Genel ve estetik diş hekimliği ile ortodonti alanlarında hasta kabul eden hekimlerimiz.</p></div>
    <div class="doc-grid">{docs}</div>
  </div>
</section>"""

    proc = [("Muayene", "Ağız içi muayene, gerekirse röntgen ve şikayetlerinizin dinlenmesi.", "j-1"),
            ("Tedavi planı", "Seçenekler, seans sayısı ve süre sizinle konuşularak netleşir.", "t-gulus-tasarimi"),
            ("Uygulama", "Planlanan işlemler randevularınıza göre adım adım yapılır.", "t-zirkonyum"),
            ("Kontrol", "Tedavi sonrası kontroller ve evde bakım önerileri.", "c-fircalama")]
    panels = "".join(f'<div class="proc-panel" tabindex="0"><span class="proc-num">{i+1}</span><p class="proc-title">{t}</p><p class="proc-text">{d}</p>{img(render_img(k, "card"), "", 800, 600, cls="proc-img")}</div>' for i, (t, d, k) in enumerate(proc))
    process = f"""<section class="section">
  <div class="container">
    <div class="proc">
      <div class="proc-intro"><svg class="proc-badge" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2 3"/></svg><h2>Dentessa'da tedavi süreci</h2><p>Muayeneden kontrole kadar her aşamada ne olacağını bilirsiniz. Hangi aşamada neler yapıldığını görmek ister misiniz?</p><a class="btn btn-sm btn-glass" href="/hasta-rehberi/">Hasta rehberi</a></div>
      {panels}
    </div>
  </div>
</section>"""

    form = f"""<section class="section" id="iletisim-formu"><div class="container">{consult_form()}</div></section>"""

    posts = "".join(article_card(a) for a in ARTICLES[:8])
    blog = f"""<section class="section">
  <div class="container">
    <div class="section-head"><h2>Daha fazla bilgi mi arıyorsunuz?</h2><p>Diş sağlığı ve tedaviler hakkında hazırladığımız makalelerden seçtiklerimiz.</p></div>
    {carousel(posts, 'Makaleler')}
    <div class="center"><a class="btn btn-blue" href="/blog/">Tüm makaleleri görün{ICON['arrow']}</a></div>
  </div>
</section>"""

    treat_tabs = "".join(treat_card(t) for t in TREAT_LIST[:6])
    treats = f"""<section class="section">
  <div class="container">
    <div class="section-head"><h2>Tedavilerimiz</h2><p>Estetik, cerrahi ve ortodonti alanındaki tedavilerimiz. Her birinin nasıl ilerlediğini ayrı sayfalarda anlattık.</p></div>
    <div class="treat-grid">{treat_tabs}</div>
    <div class="center"><a class="btn btn-line" href="/tedaviler/">Tüm tedaviler{ICON['arrow']}</a></div>
  </div>
</section>"""

    body = hero + standards + treats + insta + guide + approach + journey + doctors + process + form + blog + faq_block(SITE["faq"], sub="Dentessa hakkında daha fazla bilgi mi arıyorsunuz? İşte burada.")
    write("/", head("Dentessa Dental Klinik | Girne Diş Kliniği", "Girne'de diş kliniği Dentessa: implant, zirkonyum kaplama, lamine veneer, gülüş tasarımı ve ortodonti. Randevu için arayın ya da WhatsApp'tan yazın.", "/")
          + header("/") + '<main id="main" class="home">' + body + "</main>" + footer())


def page_treat_hub():
    groups = ""
    for gid, gname in GROUPS:
        cards = "".join(treat_card(t) for t in TREAT_LIST if t["group"] == gid)
        groups += f'<section class="section section-tight"><div class="container"><h2 class="group-title">{gname}</h2><div class="treat-grid">{cards}</div></div></section>'
    crumbs = [("Ana sayfa", "/"), ("Tedaviler", "/tedaviler/")]
    write("/tedaviler/", head("Diş Tedavileri Girne", "Girne'de Dentessa Dental Klinik'te uygulanan diş tedavileri: implant, all-on-four, zirkonyum, lamine veneer, beyazlatma, ortodonti ve daha fazlası.", "/tedaviler/", ld=[breadcrumb_ld(crumbs)])
          + header("/tedaviler/") + '<main id="main">' + band("Tedavilerimiz", crumbs, "Estetik, cerrahi ve ortodonti tedavileri. Her tedavinin nasıl ilerlediğini, kimlere uygun olduğunu ve sonrasında nelere dikkat etmeniz gerektiğini ayrı sayfalarda anlattık.") + groups + cta_band() + "</main>" + footer())


def sections_html(sections):
    out = ""
    for i, sec in enumerate(sections):
        sid = sec.get("id") or "b%d" % (i + 1)
        paras = "".join("<p>%s</p>" % rich(p) for p in sec.get("paragraphs", []))
        bl = sec.get("bullets") or []
        bullets = ("<ul>%s</ul>" % "".join("<li>%s</li>" % rich(b) for b in bl)) if bl else ""
        out += f'<section class="prose-sec" id="{e(sid)}"><h2>{e(sec["h2"])}</h2>{paras}{bullets}</section>'
    return out


def toc_html(sections, extra=()):
    items = "".join('<li><a href="#%s">%s</a></li>' % (e(s.get("id") or "b%d" % (i + 1)), e(s["h2"])) for i, s in enumerate(sections))
    items += "".join('<li><a href="#%s">%s</a></li>' % (a, e(n)) for a, n in extra)
    return f'<nav class="toc" aria-label="İçindekiler" data-toc><p class="toc-title">İçindekiler</p><ol>{items}</ol></nav>'


def faq_inline(items, anchor="sss"):
    qs = "".join('<details class="acc"><summary>%s<span class="acc-icon">%s</span></summary><p>%s</p></details>' % (e(f["q"]), ICON["plus"], rich(f["a"])) for f in items)
    return f'<section class="prose-sec" id="{anchor}"><h2>Sıkça sorulan sorular</h2>{qs}</section>'


def page_treatment(t):
    path = "/tedaviler/%s/" % t["slug"]
    crumbs = [("Ana sayfa", "/"), ("Tedaviler", "/tedaviler/"), (t["name"], path)]
    hl = "".join(f'<div class="hl"><span class="hl-icon">{ICON["check"]}</span><p class="hl-title">{e(h["title"])}</p><p>{e(h["text"])}</p></div>' for h in t["highlights"])
    steps = "".join(f'<li><span class="step-num">{i+1}</span><div><p class="step-title">{e(s["title"])}</p><p>{rich(s["text"])}</p></div></li>' for i, s in enumerate(t["steps"]))
    rel = [ART_BY_SLUG[s] for s in t.get("relatedArticles", []) if s in ART_BY_SLUG][:3]
    rel_html = ('<section class="prose-sec" id="makaleler"><h2>İlgili makaleler</h2><div class="post-grid post-grid-sm">%s</div></section>' % "".join(article_card(a) for a in rel)) if rel else ""
    extra = [("surec", "Tedavi adımları"), ("sss", "Sıkça sorulan sorular")]
    content = f"""<div class="container layout-3">
  <aside class="layout-left">{toc_html(t['sections'], extra)}</aside>
  <article class="prose">
    <p class="prose-lead">{rich(t['summary'])}</p>
    <div class="hl-grid">{hl}</div>
    {sections_html(t['sections'])}
    <section class="prose-sec" id="surec"><h2>Tedavi adımları</h2><ol class="steps">{steps}</ol><p class="note">{e(t['duration'])}</p></section>
    {faq_inline(t['faq'])}
    {rel_html}
  </article>
  <aside class="layout-right">{consult_form(compact=True, heading='Bilgi alın')}</aside>
</div>"""
    others = "".join(treat_card(x) for x in TREAT_LIST if x["slug"] != t["slug"] and x["group"] == t["group"])[:4000]
    more = f'<section class="section"><div class="container"><div class="section-head"><h2>Diğer tedaviler</h2></div>{carousel(others, "Diğer tedaviler")}</div></section>' if others else ""
    ld = [breadcrumb_ld(crumbs), {"@context": "https://schema.org", "@type": "MedicalWebPage", "name": t["name"], "url": DOMAIN + path,
          "description": t["description"], "inLanguage": "tr", "about": {"@type": "MedicalProcedure", "name": t["name"]},
          "publisher": {"@id": DOMAIN + "/#klinik"}}]
    write(path, head(t["seoTitle"], t["description"], path, image=render_img(t["cover"], "wide"), ld=ld)
          + header("/tedaviler/") + '<main id="main">' + band(t["name"], crumbs, t["lead"], bg=t["cover"]) + content + more + cta_band() + "</main>" + footer())


def page_blog():
    crumbs = [("Ana sayfa", "/"), ("Blog", "/blog/")]
    feat = ARTICLES[0]
    chips = '<button class="chip is-active" data-cat="all" aria-pressed="true">Tümü <span>%d</span></button>' % len(ARTICLES)
    for cid, cname in CATEGORIES:
        n = sum(1 for a in ARTICLES if a["category"] == cid)
        if n:
            chips += '<button class="chip" data-cat="%s" aria-pressed="false">%s <span>%d</span></button>' % (cid, cname, n)
    cards = "".join(article_card(a) for a in ARTICLES)
    recent = "".join(f'<li><a href="/blog/{a["slug"]}/">{img(render_img(a["cover"], "card"), "", 800, 600)}<span>{e(a["title"])}</span></a></li>' for a in ARTICLES[:4])
    search = f'<label class="band-search">{ICON["search"]}<input type="search" placeholder="Makalelerde arayın" aria-label="Makalelerde ara" data-blog-search></label>'
    body = f"""<section class="section section-tight"><div class="container">
  <a class="post-hero" href="/blog/{feat['slug']}/">{img(render_img(feat['cover'], 'wide'), '', 1600, 900)}
    <span class="post-hero-text"><span class="tag tag-light">{CAT_NAME[feat['category']]}</span><span class="post-hero-title">{e(feat['title'])}</span><span class="post-meta">{tr_date(feat['date'])} · {feat['readMin']} dk okuma</span></span></a>
  <div class="chips" role="group" aria-label="Kategoriler" data-blog-chips>{chips}</div>
  <div class="blog-layout">
    <div><div class="post-grid" data-blog-list>{cards}</div><p class="empty" data-blog-empty hidden>Aramanıza uygun makale bulunamadı.</p></div>
    <aside class="blog-side"><div class="side-card"><p class="side-title">Son yazılar</p><ul class="recent">{recent}</ul></div>
      <div class="side-card side-dark"><p class="side-title">Sorunuz mu var?</p><p>Hekimlerimize WhatsApp'tan yazabilirsiniz.</p><a class="btn btn-sm btn-white" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp</a></div></aside>
  </div>
</div></section>"""
    write("/blog/", head("Diş Sağlığı Blogu", "Dentessa Dental Klinik blogu: implant, estetik diş hekimliği, ortodonti, diş eti sağlığı ve koruyucu bakım hakkında anlaşılır rehberler.", "/blog/", ld=[breadcrumb_ld(crumbs)])
          + header("/blog/") + '<main id="main">' + band("Blog", crumbs, "Diş sağlığı ve tedaviler hakkında anlaşılır rehberler.", extra=search) + body + "</main>" + footer())


def page_article(a):
    path = "/blog/%s/" % a["slug"]
    crumbs = [("Ana sayfa", "/"), ("Blog", "/blog/"), (a["title"], path)]
    kp = "".join("<li>%s</li>" % rich(k) for k in a["keyPoints"])
    t = TREATS.get(a.get("treatment") or "")
    treat_box = (f'<a class="treat-box" href="/tedaviler/{t["slug"]}/">{img(render_img(t["cover"], "card"), "", 800, 600)}<span><span class="treat-box-label">İlgili tedavi</span><span class="treat-box-name">{e(t["name"])}</span><span class="link-arrow">Tedaviyi inceleyin{ICON["arrow"]}</span></span></a>') if t else ""
    wa1 = wa_link("Merhaba, \"%s\" yazınızı okudum. Muayene için randevu almak istiyorum." % a["title"])
    chooser = f"""<div class="chooser"><p class="chooser-title">Şu an durumunuz hangisine yakın?</p>
  <div class="chooser-grid">
    <a href="{wa_link('Merhaba, bir şikayetim var ve muayene olmak istiyorum.')}" rel="noopener">Bir şikayetim var, muayene olmak istiyorum</a>
    <a href="{wa_link('Merhaba, bu tedavi hakkında bilgi almak istiyorum: ' + a['title'])}" rel="noopener">Bu tedavi hakkında bilgi almak istiyorum</a>
    <a href="{wa1}" rel="noopener">Randevu almak istiyorum</a>
  </div></div>"""
    same = [x for x in ARTICLES if x["slug"] != a["slug"] and x["category"] == a["category"]][:3]
    if len(same) < 3:
        same += [x for x in ARTICLES if x["slug"] != a["slug"] and x not in same][:3 - len(same)]
    extra = [("sss", "Sıkça sorulan sorular")]
    content = f"""<div class="container layout-3">
  <aside class="layout-left">{toc_html(a['sections'], extra)}</aside>
  <article class="prose">
    <figure class="post-cover">{img(render_img(a['cover'], 'wide'), '', 1600, 900, lazy=False)}</figure>
    <div class="post-info"><span>Yazan: Dentessa Editör Ekibi</span><span>{tr_date(a['date'])}</span><span>{a['readMin']} dk okuma</span></div>
    <p class="prose-lead">{rich(a['summary'])}</p>
    <div class="keypoints"><p class="keypoints-title">Kısaca</p><ul>{kp}</ul></div>
    {sections_html(a['sections'])}
    {chooser}
    {faq_inline(a['faq'])}
    {treat_box}
  </article>
  <aside class="layout-right">{consult_form(compact=True, heading='Bilgi alın')}</aside>
</div>
<section class="section"><div class="container"><div class="section-head"><h2>Bunlar da ilginizi çekebilir</h2></div><div class="post-grid post-grid-3">{''.join(article_card(x) for x in same)}</div></div></section>"""
    ld = [breadcrumb_ld(crumbs), {"@context": "https://schema.org", "@type": "BlogPosting", "headline": a["title"], "description": a["description"],
          "datePublished": a["date"], "dateModified": a["date"], "inLanguage": "tr", "url": DOMAIN + path, "image": DOMAIN + render_img(a["cover"], "wide"),
          "author": {"@type": "Organization", "name": "Dentessa Dental Klinik", "@id": DOMAIN + "/#klinik"}, "publisher": {"@id": DOMAIN + "/#klinik"},
          "mainEntityOfPage": DOMAIN + path}]
    write(path, head(a["seoTitle"], a["description"], path, image=render_img(a["cover"], "wide"), ld=ld, og_type="article")
          + header("/blog/") + '<main id="main">' + band(a["title"], crumbs) + content + "</main>" + footer())


def page_doctors():
    crumbs = [("Ana sayfa", "/"), ("Hekimlerimiz", "/hekimlerimiz/")]
    body = f'<section class="section section-tight"><div class="container"><div class="doc-grid">{"".join(doctor_card(d) for d in DOCTORS)}</div></div></section>'
    write("/hekimlerimiz/", head("Hekimlerimiz | Dentessa Girne", "Dentessa Dental Klinik hekimleri: Dt. Eren Aşut, Dt. Zennup Ertem Akyüz ve Ortodonti Uzmanı Uzm. Dt. Mustafa Uzun.", "/hekimlerimiz/", ld=[breadcrumb_ld(crumbs)])
          + header("/hekimlerimiz/") + '<main id="main">' + band("Hekimlerimiz", crumbs, "Genel ve estetik diş hekimliği ile ortodonti alanlarında hasta kabul eden hekimlerimiz.") + body
          + f'<section class="section"><div class="container">{consult_form()}</div></section>' + "</main>" + footer())


def cv_block(d):
    """CV sections (education, experience, languages, certificates, publications).
    Each list renders only when the clinic has supplied it in site.json, so nothing is ever guessed."""
    sections = [("education", "Eğitim"), ("experience", "Deneyim"), ("certificates", "Kurslar ve sertifikalar"),
                ("memberships", "Üyelikler"), ("languages", "Konuştuğu diller"), ("publications", "Bilimsel yayınlar")]
    out = ""
    for key, title in sections:
        items = d.get(key) or []
        if items:
            out += f'<div class="cv-sec"><h3>{title}</h3><ul class="cv-list">' + "".join(f"<li>{rich(x)}</li>" for x in items) + "</ul></div>"
    return f'<div class="cv">{out}</div>' if out else ""


def page_doctor(d):
    path = "/hekimlerimiz/%s/" % d["slug"]
    crumbs = [("Ana sayfa", "/"), ("Hekimlerimiz", "/hekimlerimiz/"), (d["name"], path)]
    first = d["name"].split()[-2] if len(d["name"].split()) > 2 else d["name"]
    areas = "".join(f'<li>{ICON["check"]}{e(x)}</li>' for x in d["areas"])
    bio = "".join("<p>%s</p>" % rich(p) for p in d["bio"])
    facts = "".join(f'<li><span class="info-label">{e(k)}</span><span>{e(v)}</span></li>' for k, v in d.get("facts", []))
    treats = [TREATS[s] for s in d.get("treatments", []) if s in TREATS]
    arts = [a for a in ARTICLES if a["category"] in d.get("articleCats", [])][:4]
    others = "".join(doctor_card(x) for x in DOCTORS if x["slug"] != d["slug"])
    ig = d.get("ig")
    ig_html = ""
    if ig:
        ig_html = f"""<a class="doc-ig" href="https://www.instagram.com/p/{ig['sc']}/" rel="noopener">{img('/assets/img/ig/%s-s.webp' % ig['sc'], ig['caption'], 600, 750)}<span><span class="ig-src">Instagram, {tr_date(ig['date'])}</span><span class="ig-title">{e(ig['caption'])}</span></span></a>"""
    faq = [(f"{d['name']} ile nasıl randevu alabilirim?", f"0539 113 00 01 numarasını arayabilir ya da WhatsApp'tan yazabilirsiniz. Mesajınızda {d['name']} ile görüşmek istediğinizi belirtmeniz yeterli."),
           ("İlk muayenede neler yapılır?", "Ağız içi muayene yapılır, gerekirse röntgen çekilir. Bulgular ve tedavi seçenekleri sizinle konuşulur, karar birlikte verilir."),
           ("Muayeneye gelmeden önce bir hazırlık gerekir mi?", "Özel bir hazırlık gerekmez. Kullandığınız ilaçları, varsa önceki röntgen ve tedavi raporlarınızı yanınızda getirmeniz değerlendirmeyi kolaylaştırır.")]
    body = f"""<section class="section section-tight"><div class="container">
  <div class="profile">
    <div class="profile-img">{img('/assets/img/hekim/%s.webp' % d['slug'], d['name'], 640, 800, lazy=False)}</div>
    <div class="profile-text"><span class="tag">{e(d['role'])}</span><h2>{e(d['name'])}</h2>{bio}
      <ul class="areas">{areas}</ul>
      <ul class="doc-facts">{facts}</ul>
      <div class="btn-row"><a class="btn btn-blue" href="{wa_link('Merhaba, ' + d['name'] + ' ile randevu almak istiyorum.')}" rel="noopener">{ICON['wa']}Randevu için yazın</a><a class="btn btn-line" href="tel:{SITE['phoneTel']}">{ICON['phone']}{SITE['phoneDisplay']}</a></div>
    </div>
  </div>
</div></section>
<section class="section section-tight"><div class="container layout-2 doc-detail">
  <div class="prose prose-plain">
    <h2>Hakkında</h2>{''.join('<p>%s</p>' % rich(p) for p in d.get('about', []))}
    {cv_block(d)}
    <h2>Muayene nasıl ilerler?</h2>
    <ol class="steps">{''.join(f'<li><span class="step-num">{i+1}</span><div><p class="step-title">{e(t)}</p><p>{e(x)}</p></div></li>' for i, (t, x) in enumerate(d.get('process', [])))}</ol>
  </div>
  <aside class="doc-side">{ig_html}{consult_form(compact=True, heading=d['name'] + ' ile görüşün')}</aside>
</div></section>
{'<section class="section"><div class="container"><div class="section-head"><h2>Çalıştığı tedaviler</h2><p>Tedavilerin nasıl ilerlediğini ayrıntılı sayfalarında okuyabilirsiniz.</p></div><div class="treat-grid">' + ''.join(treat_card(t) for t in treats) + '</div></div></section>' if len(treats) > 1 else ''}
{'<section class="section"><div class="container"><div class="section-head"><h2>İlgili yazılar</h2></div><div class="post-grid post-grid-3 post-grid-4">' + ''.join(article_card(a) for a in arts) + '</div></div></section>' if arts else ''}
{faq_block(faq, title='Sıkça sorulan sorular', sub='Randevu ve muayene hakkında.', search=False)}
<section class="section"><div class="container"><div class="section-head"><h2>Diğer hekimlerimiz</h2></div><div class="doc-grid doc-grid-2">{others}</div></div></section>"""
    person = {"@context": "https://schema.org", "@type": "Person", "name": d["name"], "jobTitle": d["role"],
              "image": DOMAIN + "/assets/img/hekim/%s.webp" % d["slug"], "worksFor": {"@id": DOMAIN + "/#klinik"}, "url": DOMAIN + path,
              "knowsAbout": d["areas"]}
    if d.get("knowsLanguage"):
        person["knowsLanguage"] = d["knowsLanguage"]
    ld = [breadcrumb_ld(crumbs), person]
    write(path, head("%s | %s" % (d["name"], d["role"]), "%s, Girne'deki Dentessa Dental Klinik'te %s olarak hasta kabul ediyor. Çalıştığı alanlar, muayene süreci ve randevu bilgisi." % (d["name"], d["role"].lower()), path,
                     image="/assets/img/hekim/%s.webp" % d["slug"], ld=ld) + header("/hekimlerimiz/") + '<main id="main">' + band(d["name"], crumbs, d["role"] + ", Dentessa Dental Klinik") + body + "</main>" + footer())


def map_block():
    return f"""<div class="map" data-map>
  <div class="map-facade">{img('/assets/img/klinik/klinik-koridor.webp', '', 1080, 1440)}
    <div class="map-facade-text"><p>Harita, Google tarafından sağlanır ve açıldığında Google çerezleri kullanılabilir.</p>
    <button class="btn btn-blue" data-map-load data-map-src="{SITE['mapEmbed']}">{ICON['pin']}Haritayı göster</button>
    <a class="btn btn-glass" href="{SITE['maps']}" rel="noopener">Google Haritalar'da aç</a></div></div>
</div>"""


def page_clinic():
    crumbs = [("Ana sayfa", "/"), ("Kliniğimiz", "/klinigimiz/")]
    g = SITE["gallery"]
    main = "".join(f'<figure class="gal-slide{" is-active" if i == 0 else ""}" data-gal-slide="{i}">{img("/assets/img/klinik/%s.webp" % k, cap, 1080, 1440, lazy=i > 0)}<figcaption>{e(cap)}</figcaption></figure>' for i, (k, _s, cap) in enumerate(g))
    thumbs = "".join(f'<button class="gal-thumb{" is-active" if i == 0 else ""}" data-gal-thumb="{i}" aria-label="{e(cap)}">{img("/assets/img/klinik/%s.webp" % k, "", 1080, 1440)}</button>' for i, (k, _s, cap) in enumerate(g))
    hours = "".join("<li><span>%s</span><span>%s</span></li>" % (d, h) for d, h in SITE["hours"])
    body = f"""<section class="section section-tight"><div class="container">
  <div class="clinic">
    <div class="gal" data-gallery><div class="gal-main">{main}<button class="icon-btn gal-prev" data-gal-prev aria-label="Önceki fotoğraf">{ICON['prev']}</button><button class="icon-btn gal-next" data-gal-next aria-label="Sonraki fotoğraf">{ICON['next']}</button></div><div class="gal-thumbs">{thumbs}</div></div>
    <div class="clinic-info"><span class="tag">Girne, Kuzey Kıbrıs</span><h2>Dentessa Dental Klinik</h2>
      <ul class="info-list"><li>{ICON['pin']}<span>{e(SITE['address']['street'])}<br>Girne, Kuzey Kıbrıs</span></li><li>{ICON['phone']}<a href="tel:{SITE['phoneTel']}">{SITE['phoneDisplay']}</a></li><li>{ICON['star']}<span>Google'da {SITE['rating']['value']} puan, hastalarımızın onayıyla</span></li></ul>
      <p class="info-title">Çalışma saatleri</p><ul class="hours">{hours}</ul>
      <div class="btn-row"><a class="btn btn-blue" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp</a><a class="btn btn-line" href="{SITE['maps']}" rel="noopener">{ICON['pin']}Yol tarifi</a></div>
    </div>
  </div>
</div></section>
<section class="section"><div class="container"><div class="section-head"><h2>Konum</h2><p>{e(SITE['address']['street'])}, Girne</p></div>{map_block()}</div></section>
<section class="section"><div class="container"><div class="section-head"><h2>Kliniğimizdeki hekimler</h2></div><div class="doc-grid">{''.join(doctor_card(d) for d in DOCTORS)}</div></div></section>
<section class="section"><div class="container">{consult_form()}</div></section>"""
    write("/klinigimiz/", head("Kliniğimiz | Dentessa Girne", "Dentessa Dental Klinik, Girne Semih Sancar Caddesi'nde. Klinikten fotoğraflar, çalışma saatleri, konum ve yol tarifi.", "/klinigimiz/", ld=[breadcrumb_ld(crumbs)])
          + header("/klinigimiz/") + '<main id="main">' + band("Kliniğimiz", crumbs, "Girne'deki kliniğimizden kareler, çalışma saatleri ve konum bilgisi.") + body + "</main>" + footer())


ABOUT_TABS = [("Yolculuğumuz", "/hakkimizda/"), ("Değerlerimiz", "/hakkimizda/degerlerimiz/"),
              ("Hijyen ve sterilizasyon", "/hakkimizda/hijyen-ve-sterilizasyon/"), ("Sosyal medyada biz", "/hakkimizda/sosyal-medya/")]


def about_tabs(active):
    items = "".join('<a href="%s"%s>%s</a>' % (u, ' aria-current="page" class="is-active"' if u == active else "", n) for n, u in ABOUT_TABS)
    return '<nav class="tabs" aria-label="Hakkımızda bölümleri"><div class="container"><div class="tabs-inner">%s</div></div></nav>' % items


def about_page(path, title, seo, desc, lead, body):
    crumbs = [("Ana sayfa", "/"), ("Hakkımızda", "/hakkimizda/")] + ([(title, path)] if path != "/hakkimizda/" else [])
    write(path, head(seo, desc, path, ld=[breadcrumb_ld(crumbs)]) + header("/hakkimizda/") + '<main id="main">'
          + band(title, crumbs, lead) + about_tabs(path) + body + cta_band() + "</main>" + footer())


def page_about():
    timeline = [("Ocak 2026", "Dentessa Dental Klinik, Girne'de Semih Sancar Caddesi'nde hasta kabulüne başladı."),
                ("Şubat 2026", "Ortodonti uzmanımız Uzm. Dt. Mustafa Uzun ekibimize katıldı ve hasta kabulüne başladı."),
                ("Bugün", "Estetik diş hekimliği, implant ve ortodonti tedavilerini tek klinikte sunuyoruz.")]
    tl = "".join(f'<li><span class="tl-date">{d}</span><p>{t}</p></li>' for d, t in timeline)
    body = f"""<section class="section section-tight"><div class="container">
  <div class="about">
    <div class="about-text"><h2>Girne'de yeni bir diş kliniği</h2>
      <p>Dentessa Dental Klinik, Ocak 2026'da Girne'de hasta kabulüne başladı. Kliniğimizde estetik diş hekimliği, implant ve cerrahi uygulamalar ile ortodonti tedavileri yürütülüyor.</p>
      <p>Bizim için iyi bir tedavi, doğru bir muayeneyle ve hastanın ne yapılacağını anlamasıyla başlar. Bu yüzden her tedaviden önce bulguları ve seçenekleri sizinle konuşuyor, kararı birlikte veriyoruz.</p>
      <ol class="timeline">{tl}</ol>
      <div class="btn-row"><a class="btn btn-blue" href="/klinigimiz/">Kliniğimizi görün</a><a class="btn btn-line" href="/hekimlerimiz/">Hekimlerimiz</a></div></div>
    <div class="about-photos">{img('/assets/img/klinik/klinik-giris.webp', 'Dentessa Dental Klinik girişi', 1080, 1440)}{img('/assets/img/klinik/klinik-2.webp', 'Klinik 2 tedavi odası', 1080, 1440)}</div>
  </div>
</div></section>"""
    about_page("/hakkimizda/", "Hakkımızda", "Hakkımızda | Dentessa Girne", "Dentessa Dental Klinik, Ocak 2026'dan bu yana Girne'de estetik diş hekimliği, implant ve ortodonti tedavileri sunuyor.",
               "Muayeneyle başlayan, açık ve planlı bir tedavi süreci.", body)

    values = [("Önce muayene", "Hiçbir tedaviye muayene ve değerlendirme yapılmadan karar verilmez."),
              ("Açık iletişim", "Seçenekleri, süreyi ve tedavinin adımlarını anlaşılır biçimde anlatırız."),
              ("Planlı süreç", "Her tedavi size özel bir planla ve randevularla ilerler."),
              ("Takip", "Tedavi sonrası kontrollerle süreci birlikte takip ederiz."),
              ("Doğal sonuç", "Estetik tedavilerde yüz hatlarınıza uyumlu, doğal görünen bir gülüş hedefleriz."),
              ("Sağlık önce gelir", "Estetik kararları diş ve diş eti sağlığınızı koruyacak şekilde planlarız.")]
    vals = "".join(f'<div class="hl"><span class="hl-icon">{ICON["check"]}</span><p class="hl-title">{t}</p><p>{d}</p></div>' for t, d in values)
    body = f"""<section class="section section-tight"><div class="container narrow"><div class="section-head"><h2>Amacımız</h2><p>Girne'de hastalarımızın tedavilerini anlayarak, güvenle ve planlı biçimde tamamlayabildiği bir klinik olmak.</p></div></div>
<div class="container"><div class="hl-grid hl-grid-3">{vals}</div></div></section>"""
    about_page("/hakkimizda/degerlerimiz/", "Değerlerimiz", "Amacımız ve Değerlerimiz | Dentessa", "Dentessa Dental Klinik'in amacı ve tedavi yaklaşımını şekillendiren değerler: önce muayene, açık iletişim, planlı süreç ve takip.",
               "Tedavi yaklaşımımızı şekillendiren ilkeler.", body)

    steps = [("Ön temizlik", "Kullanılan aletler işlemden sonra kan ve doku artıklarından arındırılmak için temizlenir."),
             ("Paketleme", "Temizlenen aletler kurutulur ve sterilizasyon poşetlerine paketlenir."),
             ("Sterilizasyon", "Paketler, buharlı basınçlı sterilizasyon cihazında (otoklav) sterilize edilir."),
             ("Saklama ve açma", "Steril paketler kapalı olarak saklanır ve hastanın yanında açılır.")]
    st = "".join(f'<li><span class="step-num">{i+1}</span><div><p class="step-title">{t}</p><p>{d}</p></div></li>' for i, (t, d) in enumerate(steps))
    body = f"""<section class="section section-tight"><div class="container layout-2">
  <div class="prose prose-plain"><h2>Diş hekimliğinde enfeksiyon kontrolü</h2>
    <p>Diş tedavilerinde kullanılan aletlerin her hasta için temiz ve steril olması, tedavinin en temel güvenlik koşuludur. Enfeksiyon kontrolü; aletlerin sterilizasyonunu, yüzeylerin dezenfeksiyonunu ve tek kullanımlık malzemelerin doğru kullanımını kapsar.</p>
    <p>Aşağıda, bir diş kliniğinde aletlerin hangi adımlardan geçtiğini özetledik. Tedaviniz sırasında bu konuda merak ettiğiniz her şeyi hekiminize sorabilirsiniz.</p>
    <ol class="steps">{st}</ol>
    <h2>Tek kullanımlık malzemeler</h2>
    <p>Eldiven, maske, tükürük emici, hasta önlüğü ve benzeri malzemeler her hasta için yenisiyle değiştirilir. Tedavi ünitesinin yüzeyleri hastalar arasında dezenfekte edilir.</p>
  </div>
  <div class="side-photo">{img('/assets/img/klinik/klinik-tedavi-odasi.webp', 'Dentessa tedavi odası', 1080, 1440)}</div>
</div></section>"""
    about_page("/hakkimizda/hijyen-ve-sterilizasyon/", "Hijyen ve sterilizasyon", "Hijyen ve Sterilizasyon | Dentessa", "Diş hekimliğinde enfeksiyon kontrolü: aletlerin temizlenmesi, paketlenmesi ve sterilizasyonu, tek kullanımlık malzemeler ve yüzey dezenfeksiyonu.",
               "Diş tedavilerinde enfeksiyon kontrolü nasıl sağlanır?", body)

    posts = SITE.get("igAll", [])
    grid = "".join(f'<a class="ig-tile" href="https://www.instagram.com/p/{p["sc"]}/" rel="noopener">{img("/assets/img/ig/%s-s.webp" % p["sc"], "", 600, 750)}<span class="ig-tile-text"><span class="ig-src">{tr_date(p["date"])}</span><span>{e(p["title"])}</span></span></a>' for p in posts)
    body = f"""<section class="section section-tight"><div class="container"><div class="section-head"><h2>Instagram'da Dentessa</h2><p>Klinikten kareler, hekimlerimiz ve bilgilendirici içerikler. Tüm paylaşımlar <a href="{SITE['instagram']}" rel="noopener">@dentessaclinic</a> hesabında.</p></div>
<div class="ig-grid">{grid}</div><div class="center"><a class="btn btn-blue" href="{SITE['instagram']}" rel="noopener">{ICON['ig']}Instagram'da takip edin</a></div></div></section>"""
    about_page("/hakkimizda/sosyal-medya/", "Sosyal medyada biz", "Sosyal Medyada Dentessa", "Dentessa Dental Klinik'in Instagram paylaşımları: klinikten kareler, hekimlerimiz ve diş sağlığı hakkında bilgilendirici içerikler.",
               "Instagram hesabımızdaki paylaşımlar.", body)


def page_faq():
    crumbs = [("Ana sayfa", "/"), ("Sıkça sorulan sorular", "/sss/")]
    items = list(SITE["faq"])
    for t in TREAT_LIST:
        items += [(f["q"], f["a"]) for f in t["faq"][:2]]
    write("/sss/", head("Sıkça Sorulan Sorular | Dentessa", "Randevu, ilk muayene, tedavi süreleri ve tedaviler hakkında sıkça sorulan sorular ve yanıtları. Dentessa Dental Klinik, Girne.", "/sss/", ld=[breadcrumb_ld(crumbs)])
          + header("") + '<main id="main">' + band("Sıkça sorulan sorular", crumbs, "Randevu, muayene ve tedaviler hakkında merak edilenler.") + faq_block(items, title="Tüm sorular", sub="Sorunuzu arayın ya da listeden seçin.") + cta_band() + "</main>" + footer())


def page_guide():
    crumbs = [("Ana sayfa", "/"), ("Hasta rehberi", "/hasta-rehberi/")]
    first = [("Randevu", "Telefonla ya da WhatsApp'tan size uygun bir gün ve saat belirlenir."),
             ("İlk muayene", "Ağız içi muayene yapılır, gerekirse röntgen çekilir ve şikayetleriniz dinlenir."),
             ("Tedavi planı", "Seçenekler, seans sayısı ve yaklaşık süre sizinle konuşulur."),
             ("Tedavi ve kontroller", "Planlanan işlemler yapılır, ardından kontrol randevularıyla süreç takip edilir.")]
    steps = "".join(f'<li><span class="step-num">{i+1}</span><div><p class="step-title">{t}</p><p>{d}</p></div></li>' for i, (t, d) in enumerate(first))
    cats = ""
    for cid, cname in CATEGORIES:
        arts = [a for a in ARTICLES if a["category"] == cid]
        if arts:
            cats += f'<div class="guide-cat"><h3>{cname}</h3><ul>{"".join(f"<li><a href=\"/blog/{a["slug"]}/\">{e(a["title"])}</a></li>" for a in arts)}</ul></div>'
    body = f"""<section class="section section-tight"><div class="container narrow"><div class="section-head"><h2>Dentessa'da ilk ziyaretiniz</h2></div><ol class="steps steps-lg">{steps}</ol></div></section>
<section class="section"><div class="container"><div class="section-head"><h2>Konu konu rehberler</h2><p>Tedaviler ve diş sağlığı hakkında bilmeniz gerekenler.</p></div><div class="guide-cats">{cats}</div></div></section>"""
    write("/hasta-rehberi/", head("Hasta Rehberi | Dentessa Girne", "İlk muayeneden tedavi sonrası bakıma kadar: Dentessa hasta rehberi ve implant, estetik, ortodonti ve diş eti sağlığı hakkında rehber yazılar.", "/hasta-rehberi/", ld=[breadcrumb_ld(crumbs)])
          + header("") + '<main id="main">' + band("Hasta rehberi", crumbs, "Karar vermeden önce bilmeniz gerekenler.") + body + cta_band() + "</main>" + footer())


def page_contact():
    crumbs = [("Ana sayfa", "/"), ("İletişim", "/iletisim/")]
    hours = "".join("<li><span>%s</span><span>%s</span></li>" % (d, h) for d, h in SITE["hours"])
    body = f"""<section class="section section-tight"><div class="container">
  <div class="help">
    <div class="help-text"><h2>Size nasıl <span class="blue">yardımcı olabiliriz?</span></h2><p>Randevu, tedavi hakkında bilgi ya da kliniğe ulaşım için bize dilediğiniz kanaldan ulaşabilirsiniz.</p>
      <div class="btn-row"><a class="btn btn-blue" href="tel:{SITE['phoneTel']}">{ICON['phone']}Arayın</a><a class="btn btn-line" href="{wa_link()}" rel="noopener">{ICON['wa']}WhatsApp</a><a class="btn btn-line" href="{SITE['maps']}" rel="noopener">{ICON['pin']}Yol tarifi</a></div></div>
    <div class="help-photos">{img('/assets/img/klinik/klinik-hasta.webp', '', 1080, 1440)}{img('/assets/img/klinik/klinik-tedavi-odasi.webp', '', 1080, 1440)}{img('/assets/img/klinik/klinik-ozen.webp', '', 1080, 1440)}</div>
  </div>
</div></section>
<section class="section"><div class="container">
  <div class="contact-grid">
    <div class="contact-card">{img('/assets/img/klinik/klinik-muayene.webp', '', 1080, 1440, cls='contact-card-img')}
      <ul class="info-list"><li>{ICON['phone']}<span><span class="info-label">Telefon</span><a href="tel:{SITE['phoneTel']}">{SITE['phoneDisplay']}</a></span></li>
      <li>{ICON['wa']}<span><span class="info-label">WhatsApp</span><a href="{wa_link()}" rel="noopener">Mesaj gönderin</a></span></li>
      <li>{ICON['pin']}<span><span class="info-label">Adres</span>{e(SITE['address']['street'])}, Girne</span></li>
      <li>{ICON['clock']}<span><span class="info-label">Çalışma saatleri</span><ul class="hours">{hours}</ul></span></li></ul></div>
    {consult_form(compact=True, heading='Sizi arayalım')}
  </div>
</div></section>
<section class="section"><div class="container"><div class="section-head"><h2>Konum</h2></div>{map_block()}</div></section>
<section class="section"><div class="container"><div class="section-head"><h2>Diğer iletişim kanalları</h2></div>
  <div class="channels"><a href="{SITE['instagram']}" rel="noopener">{ICON['ig']}<span>Instagram</span><span>@dentessaclinic</span></a><a href="{SITE['facebook']}" rel="noopener">{ICON['fb']}<span>Facebook</span><span>Dentessa Clinic</span></a><a href="{SITE['maps']}" rel="noopener">{ICON['pin']}<span>Google Haritalar</span><span>Yol tarifi ve yorumlar</span></a></div>
</div></section>"""
    write("/iletisim/", head("İletişim ve Konum | Dentessa Girne", "Dentessa Dental Klinik iletişim: 0539 113 00 01, WhatsApp, adres Semih Sancar Caddesi Girne, çalışma saatleri ve yol tarifi.", "/iletisim/", ld=[breadcrumb_ld(crumbs)])
          + header("/iletisim/") + '<main id="main">' + band("İletişim", crumbs) + body + "</main>" + footer())


def page_kvkk():
    crumbs = [("Ana sayfa", "/"), ("Kişisel veriler ve çerezler", "/kvkk/")]
    text = open(os.path.join(CONTENT, "kvkk.html"), encoding="utf-8").read()
    write("/kvkk/", head("Kişisel Veriler ve Çerezler", "Dentessa Dental Klinik web sitesinde kişisel verilerin işlenmesi, iletişim formu ve çerezler hakkında bilgilendirme.", "/kvkk/", ld=[breadcrumb_ld(crumbs)])
          + header("") + '<main id="main">' + band("Kişisel veriler ve çerezler", crumbs) + '<section class="section section-tight"><div class="container narrow prose prose-plain">' + text + "</div></section></main>" + footer())


def page_404():
    body = f'<section class="section"><div class="container narrow center"><p class="big-404">404</p><h2>Aradığınız sayfa bulunamadı</h2><p>Sayfa taşınmış ya da kaldırılmış olabilir.</p><div class="btn-row center"><a class="btn btn-blue" href="/">Ana sayfa</a><a class="btn btn-line" href="/tedaviler/">Tedaviler</a></div></div></section>'
    write("404.html", head("Sayfa bulunamadı", "Aradığınız sayfa bulunamadı. Dentessa Dental Klinik ana sayfasına dönebilirsiniz.", "/404.html", noindex=True)
          + header("") + '<main id="main">' + band("Sayfa bulunamadı", [("Ana sayfa", "/"), ("404", "/404.html")]) + body + "</main>" + footer())


def write_sitemap():
    urls = [p for p in PAGES if not p.endswith(".html")]
    items = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod></url>" % (DOMAIN, u, TODAY) for u in sorted(urls))
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % items)


def main():
    page_home()
    page_treat_hub()
    for t in TREAT_LIST:
        page_treatment(t)
    page_blog()
    for a in ARTICLES:
        page_article(a)
    page_doctors()
    for d in DOCTORS:
        page_doctor(d)
    page_clinic()
    page_about()
    page_faq()
    page_guide()
    page_contact()
    page_kvkk()
    page_404()
    write_sitemap()
    print("built %d pages" % len(PAGES))
    for w in WARNINGS:
        print("WARN", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
