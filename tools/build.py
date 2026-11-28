#!/usr/bin/env python3
"""Build the North Hollywood TV Mounting website.

    python3 tools/build.py

Reads data/*.json (prices, services, FAQs, areas, reviews, gallery, site
settings) and photos/, and writes the finished HTML pages, sitemap.xml,
robots.txt and images into the repository root, ready for Hostinger.
Never edit the generated .html files by hand: edit data/ or this file and
rebuild.
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import images  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ASSET_VERSION = __import__("hashlib").sha1(
    (ROOT / "assets" / "site.css").read_bytes() + (ROOT / "assets" / "site.js").read_bytes()).hexdigest()[:10]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


SITE = load("site.json")
PRICES = load("prices.json")
SERVICES = load("services.json")
FAQS = load("faqs.json")
AREAS = load("areas.json")
REVIEWS = [r for r in load("reviews.json") if r.get("text") and r.get("name")]
GALLERY_CFG = load("gallery.json")

PLACEHOLDER_DOMAIN = "REPLACE-WITH-DOMAIN" in SITE["domain"]
PLACEHOLDER_EMAIL = "REPLACE-WITH-EMAIL" in SITE["email"]
DOMAIN = SITE["domain"].rstrip("/")
PHONE = SITE["phone_display"]
TEL = "tel:" + SITE["phone_e164"]
SMS = "sms:" + SITE["phone_e164"]
EMAIL = "" if PLACEHOLDER_EMAIL else SITE["email"]
AREA_NAMES = [a["name"] for a in AREAS["areas"]]
AREA_PAGES = [a for a in AREAS["areas"] if a.get("page")]

e = html.escape


# ---------------------------------------------------------------- prices
def price_table():
    t = {}
    for group in ("tv_sizes", "walls", "brackets", "addons", "removal", "other_services"):
        for item in PRICES[group]:
            t[item["id"]] = item["price"]
    return t


P = price_table()


def money(n):
    return f"${n:,.0f}"


def fill(text):
    """Replace {{tokens}} in editable copy with live prices and details."""
    sizes = [f'{s["label"][0].lower() + s["label"][1:] if s["label"][:1].isalpha() else s["label"]} {money(s["price"])}' for s in PRICES["tv_sizes"]]
    tokens = {
        "phone": PHONE,
        "size_list": ", ".join(sizes[:-1]) + " and " + sizes[-1],
        "area_list": ", ".join(AREA_NAMES[:-1]) + " and " + AREA_NAMES[-1],
        "min_price": str(min(s["price"] for s in PRICES["tv_sizes"])),
    }
    tokens.update({k: str(v) for k, v in P.items()})

    def sub(m):
        key = m.group(1)
        if key not in tokens:
            raise KeyError(f"Unknown {{{{{key}}}}} in copy. Known: {sorted(tokens)}")
        return tokens[key]

    return re.sub(r"\{\{(\w+)\}\}", sub, text)


# ---------------------------------------------------------------- icons
_I = {
    "tv": '<rect x="2.5" y="4" width="19" height="12.5" rx="1.5"/><path d="M8 20h8M12 16.5V20"/>',
    "tvlarge": '<rect x="1.5" y="3" width="21" height="14" rx="1.5"/><path d="M7 21h10M12 17v4M5 6.5h4"/>',
    "frame": '<rect x="3" y="4" width="18" height="13" rx="1"/><rect x="6" y="7" width="12" height="7"/><path d="M9 20h6"/>',
    "fire": '<rect x="4" y="2.5" width="16" height="8" rx="1"/><path d="M3 13h18M5 13v8.5M19 13v8.5M9 21.5c0-2 3-2.5 3-5 1.5 1.5 3 2.8 3 5"/>',
    "brick": '<rect x="2.5" y="4" width="19" height="16" rx="1"/><path d="M2.5 9.3h19M2.5 14.6h19M9 4v5.3M15 9.3v5.3M9 14.6V20M15 4v5.3"/>',
    "arm": '<path d="M2.5 6v12M2.5 9h4l4 3-4 3h-4"/><rect x="12" y="5" width="10" height="14" rx="1"/><path d="M10.5 12H12"/>',
    "soundbar": '<rect x="3" y="3" width="18" height="10" rx="1"/><rect x="5" y="16.5" width="14" height="4" rx="2"/><path d="M8 18.5h.01M12 18.5h.01M16 18.5h.01"/>',
    "remove": '<rect x="3" y="5" width="13" height="9" rx="1"/><path d="M16 18l5 0M18.5 15.5l2.5 2.5-2.5 2.5M6 18h6"/>',
    "cord": '<rect x="4" y="2.5" width="16" height="9" rx="1"/><rect x="10.5" y="11.5" width="3" height="9" rx=".6"/><path d="M9 21.5h6"/>',
    "phone": '<path d="M5 3.5h3.5l1.5 4.5-2 1.5a12 12 0 0 0 6.5 6.5l1.5-2 4.5 1.5V19a2 2 0 0 1-2 2A17 17 0 0 1 3 5.5a2 2 0 0 1 2-2z"/>',
    "sms": '<path d="M4 4.5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H9l-5 4v-4H4a1 1 0 0 1-1-1v-10a1 1 0 0 1 1-1z"/><path d="M8 10.5h.01M12 10.5h.01M16 10.5h.01"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="M3.5 6l8.5 7 8.5-7"/>',
    "calendar": '<rect x="3" y="4.5" width="18" height="16.5" rx="1.5"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4M7.5 13.5h3v3h-3z"/>',
    "check": '<path d="M4.5 12.5l5 5L19.5 7"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8 6.6 19.7l1.1-6.1L3.2 9.4l6.1-.8z"/>',
    "pin": '<path d="M12 21.5s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "bolt": '<path d="M13 2.5L4.5 13.5H11l-1 8 8.5-11H12z"/>',
    "tag": '<path d="M3 12.5V4a1 1 0 0 1 1-1h8.5L21 11.5 12.5 20z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
    "level": '<rect x="2.5" y="8.5" width="19" height="7" rx="1.5"/><path d="M10 12h4M6 8.5v7M18 8.5v7"/>',
    "card": '<rect x="2.5" y="5" width="19" height="14" rx="1.5"/><path d="M2.5 9.5h19M6 15h4"/>',
    "menu": '<path d="M3.5 6.5h17M3.5 12h17M3.5 17.5h17"/>',
    "close": '<path d="M5.5 5.5l13 13M18.5 5.5l-13 13"/>',
    "arrow": '<path d="M4.5 12h15M13.5 6l6 6-6 6"/>',
    "google": '<path d="M20.5 12.2c0-.6-.1-1.2-.2-1.7H12v3.3h4.8a4.2 4.2 0 0 1-1.8 2.7v2.2h2.9c1.7-1.6 2.6-3.9 2.6-6.5z"/><path d="M12 21c2.4 0 4.5-.8 5.9-2.2l-2.9-2.2c-.8.5-1.8.9-3 .9-2.3 0-4.3-1.6-5-3.7H4v2.3A9 9 0 0 0 12 21z"/><path d="M7 13.8a5.4 5.4 0 0 1 0-3.5V8H4a9 9 0 0 0 0 8.1z"/><path d="M12 6.6c1.3 0 2.5.5 3.4 1.3l2.6-2.6A9 9 0 0 0 4 8l3 2.3c.7-2.1 2.7-3.7 5-3.7z"/>',
}


def icon(name, cls="ico"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{_I[name]}</svg>')


def stars(n=5):
    return '<span class="stars" aria-label="%d out of 5 stars">%s</span>' % (
        n, "".join('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8 6.6 19.7l1.1-6.1L3.2 9.4l6.1-.8z"/></svg>' for _ in range(n)))


# ---------------------------------------------------------------- gallery
def gallery_items():
    processed = images.gallery_images()
    items, used = [], set()
    for g in GALLERY_CFG:
        img = Path(g.get("image", "")).name
        if img not in processed:
            print(f"WARNING: gallery.json lists {g.get('image')} but it is not in photos/", file=sys.stderr)
            continue
        item = dict(g, img=processed[img])
        used.add(img)
        before = Path(g.get("before", "")).name if g.get("before") else ""
        if before:
            if before in processed:
                item["before_img"] = processed[before]
                used.add(before)
            else:
                print(f"WARNING: before photo {g['before']} is not in photos/", file=sys.stderr)
        items.append(item)
    for name, img in processed.items():  # photos added without a gallery.json line still show
        if name not in used:
            title = Path(name).stem.replace("-", " ").replace("_", " ").strip().capitalize()
            items.append({"title": title, "img": img})
    return items


GALLERY = None


def gallery_html(items, limit=None):
    if not items:
        return ""
    cards = []
    for i, g in enumerate(items[:limit] if limit else items):
        title = e(g.get("title") or "TV installation")
        alt = e(g.get("alt") or f'{g.get("title") or "TV mounting"}{", " + g["area"] if g.get("area") else ""} by North Hollywood TV Mounting')
        caption = e(g.get("caption", ""))
        area = f'<span class="g-area">{icon("pin")}{e(g["area"])}</span>' if g.get("area") else ""
        before = ""
        if g.get("before_img"):
            b = g["before_img"]
            before = (f'<button type="button" class="g-toggle" data-before="{b["full"]}" data-after="{g["img"]["full"]}" '
                      f'aria-pressed="false">Show before</button>')
        cards.append(
            f'<figure class="g-card">'
            f'<a class="g-open" href="{g["img"]["jpg"]}" data-full="{g["img"]["full"]}" data-caption="{title}. {caption}" '
            f'{"data-before=" + chr(34) + g["before_img"]["full"] + chr(34) if g.get("before_img") else ""}>'
            f'<img src="{g["img"]["thumb"]}" alt="{alt}" width="640" height="480" loading="lazy" decoding="async"></a>'
            f'<figcaption><strong>{title}</strong>{area}{"<span>" + caption + "</span>" if caption else ""}{before}</figcaption></figure>')
    return '<div class="gallery">' + "".join(cards) + "</div>"


# ---------------------------------------------------------------- shared blocks
NAV = [("index.html", "Home"), ("tv-mounting.html", "TV Mounting"), ("pricing.html", "Pricing"),
       ("service-areas.html", "Service Areas"), ("reviews.html", "Reviews"), ("contact.html", "Contact")]


def header(active):
    links = "".join(
        f'<li><a href="{href}"{" aria-current=" + chr(34) + "page" + chr(34) if href == active else ""}>{label}</a></li>'
        for href, label in NAV)
    lw, lh = LOGO["logo_w"], LOGO["logo_h"]
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap nav-row">
    <a class="brand" href="index.html" aria-label="{e(SITE["name"])} home">
      <picture><source srcset="assets/img/logo.webp" type="image/webp"><img src="assets/img/logo.png" alt="{e(SITE["name"])}" width="{round(lw / 3)}" height="{round(lh / 3)}"></picture>
    </a>
    <nav class="main-nav" id="main-nav" aria-label="Main">
      <ul>{links}</ul>
      <a class="nav-call" href="{TEL}" data-track="call_click">{icon("phone")}{PHONE}</a>
    </nav>
    <div class="nav-actions">
      <a class="hdr-phone" href="{TEL}" data-track="call_click">{icon("phone")}<span>{PHONE}</span></a>
      <a class="btn btn-primary btn-book" href="book.html" data-track="book_click">Book Now</a>
      <button class="nav-toggle" type="button" aria-controls="main-nav" aria-expanded="false" aria-label="Open menu">{icon("menu", "ico i-open")}{icon("close", "ico i-close")}</button>
    </div>
  </div>
</header>'''


def footer():
    svc_links = "".join(f'<li><a href="{s["page"]}">{e(s["title"])}</a></li>' for s in SERVICES[:7])
    area_links = "".join(
        f'<li><a href="tv-mounting-{a["slug"]}.html">{e(a["name"])}</a></li>' for a in AREA_PAGES)
    year = dt.date.today().year
    mail = f'<li><a href="mailto:{e(EMAIL)}">{icon("mail")}{e(EMAIL)}</a></li>' if EMAIL else ""
    return f'''<footer class="site-footer">
  <div class="wrap foot-grid">
    <div class="foot-brand">
      <a href="index.html" class="foot-logo"><picture><source srcset="assets/img/logo.webp" type="image/webp"><img src="assets/img/logo.png" alt="{e(SITE["name"])}" width="{round(LOGO["logo_w"] / 3)}" height="{round(LOGO["logo_h"] / 3)}" loading="lazy"></picture></a>
      <p>{e(SITE["description"])}</p>
      <ul class="foot-contact">
        <li><a href="{TEL}" data-track="call_click">{icon("phone")}Call {PHONE}</a></li>
        <li><a href="{SMS}" data-track="text_click">{icon("sms")}Text {PHONE}</a></li>
        {mail}
        <li><a href="{SITE["google_maps_url"]}" target="_blank" rel="noopener">{icon("pin")}Find us on Google Maps</a></li>
      </ul>
    </div>
    <div><h2 class="foot-h">Services</h2><ul>{svc_links}<li><a href="pricing.html">Pricing</a></li></ul></div>
    <div><h2 class="foot-h">Service areas</h2><ul><li><a href="service-areas.html">North Hollywood</a></li>{area_links}<li><a href="service-areas.html">All areas</a></li></ul></div>
    <div><h2 class="foot-h">Company</h2><ul>
      <li><a href="about.html">About</a></li><li><a href="reviews.html">Reviews</a></li><li><a href="faq.html">FAQ</a></li>
      <li><a href="contact.html">Contact</a></li><li><a href="book.html">Book online</a></li>
      <li><a href="{SITE["google_review_url"]}" target="_blank" rel="noopener" data-track="review_click">Leave a Google review</a></li></ul></div>
  </div>
  <div class="wrap foot-legal">
    <p>&copy; {year} {e(SITE["name"])}. All rights reserved.</p>
    <p><a href="privacy.html">Privacy Policy</a> · <a href="terms.html">Terms of Service</a></p>
  </div>
</footer>
<div class="mobile-bar" role="navigation" aria-label="Quick contact">
  <a href="{TEL}" data-track="call_click">{icon("phone")}Call</a>
  <a href="{SMS}" data-track="text_click">{icon("sms")}Text</a>
  <a href="book.html" class="mb-book" data-track="book_click">{icon("calendar")}Book Now</a>
</div>'''


def breadcrumb_ld(trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": f"{DOMAIN}/{href}" if href != "index.html" else f"{DOMAIN}/"}
        for i, (name, href) in enumerate(trail)]}


def business_ld():
    ld = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "@id": f"{DOMAIN}/#business",
        "name": SITE["name"],
        "description": SITE["description"],
        "url": f"{DOMAIN}/",
        "telephone": SITE["phone_e164"],
        "logo": f"{DOMAIN}/assets/img/icon-512.png",
        "image": f"{DOMAIN}/assets/img/og-image.jpg",
        "priceRange": "$$",
        "address": {"@type": "PostalAddress", "addressLocality": SITE["city"], "addressRegion": SITE["region"], "addressCountry": "US"},
        "areaServed": [{"@type": "City", "name": n} for n in [AREAS["primary"]] + AREA_NAMES],
        "hasMap": SITE["google_maps_url"],
        "sameAs": [SITE["google_maps_url"]],
        "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": f'TV mounting, {s["label"]}'},
                        "price": s["price"], "priceCurrency": "USD"} for s in PRICES["tv_sizes"]],
    }
    if EMAIL:
        ld["email"] = EMAIL
    return ld


def service_ld(name, desc, url, low=None):
    ld = {"@context": "https://schema.org", "@type": "Service", "name": name, "serviceType": "TV mounting",
          "description": desc, "url": url, "provider": {"@id": f"{DOMAIN}/#business"},
          "areaServed": [{"@type": "City", "name": n} for n in [AREAS["primary"]] + AREA_NAMES]}
    if low is not None:
        ld["offers"] = {"@type": "Offer", "price": low, "priceCurrency": "USD",
                        "priceSpecification": {"@type": "PriceSpecification", "minPrice": low, "priceCurrency": "USD"}}
    return ld


def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": fill(f["a"])}} for f in faqs]}


def page(slug, title, desc, body, active=None, trail=None, ld=(), noindex=False, extra_head=""):
    canonical = f"{DOMAIN}/" if slug == "index.html" else f"{DOMAIN}/{slug}"
    lds = list(ld)
    if trail:
        lds.append(breadcrumb_ld(trail))
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    ga = ""
    if SITE.get("google_analytics_id"):
        gid = e(SITE["google_analytics_id"])
        ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{gid}");</script>')
    verify = ""
    if SITE.get("google_site_verification"):
        verify = f'<meta name="google-site-verification" content="{e(SITE["google_site_verification"])}">'
    crumbs = ""
    if trail and len(trail) > 1:
        crumbs = '<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>' + "".join(
            f'<li>{"<a href=" + chr(34) + href + chr(34) + ">" + e(name) + "</a>" if i < len(trail) - 1 else "<span aria-current=" + chr(34) + "page" + chr(34) + ">" + e(name) + "</span>"}</li>'
            for i, (name, href) in enumerate(trail)) + "</ol></nav>"
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
{'<meta name="robots" content="noindex, follow">' if noindex else '<meta name="robots" content="index, follow, max-image-preview:large">'}
<meta name="theme-color" content="#0b0b0c">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE["name"])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{DOMAIN}/assets/img/og-image.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{verify}
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="icon" href="assets/img/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
<link rel="manifest" href="site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,600..900&family=Inter:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="assets/site.css?v={ASSET_VERSION}">
{extra_head}{ga}{ld_html}
</head>
<body>
{header(active)}
{crumbs}
<main id="main">
{body}
</main>
{footer()}
<script>window.NH={json.dumps(JS_CONFIG, ensure_ascii=False)};</script>
<script src="assets/site.js?v={ASSET_VERSION}" defer></script>
</body>
</html>
'''
    (ROOT / slug).write_text(doc, encoding="utf-8")
    BUILT.append((slug, noindex))


# ---------------------------------------------------------------- sections
def hero():
    photo = next((g for g in (GALLERY or []) if g.get("hero")), None)
    if photo:
        visual = (f'<div class="hero-photo"><img src="{photo["img"]["full"]}" alt="{e(photo.get("alt") or photo.get("title") or "TV mounted by North Hollywood TV Mounting")}" '
                  f'width="{photo["img"]["w"]}" height="{photo["img"]["h"]}" fetchpriority="high"></div>')
    else:
        visual = HERO_ART
    return f'''<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow">{icon("pin")}North Hollywood, CA &amp; nearby LA</p>
      <h1>Professional TV Mounting in North Hollywood</h1>
      <p class="lead">Expert TV installation, secure mounting, and precision placement. Serving North Hollywood and surrounding Los Angeles communities.</p>
      <div class="hero-cta">
        <a class="btn btn-primary btn-lg" href="#quote" data-track="quote_click">Get a Quote</a>
        <a class="btn btn-outline-light btn-lg" href="book.html" data-track="book_click">{icon("calendar")}Book Now</a>
      </div>
      <a class="hero-call" href="{TEL}" data-track="call_click">{icon("phone")}<span>Call or text <strong>{PHONE}</strong></span></a>
      <ul class="hero-points">
        <li>{icon("tag")}Flat prices from {money(min(s["price"] for s in PRICES["tv_sizes"]))}</li>
        <li>{icon("bolt")}Same-day times when open</li>
        <li>{icon("card")}Pay after the job is done</li>
      </ul>
    </div>
    {visual}
  </div>
</section>'''


HERO_ART = '''<div class="hero-art" aria-hidden="true">
  <svg viewBox="0 0 560 420" xmlns="http://www.w3.org/2000/svg" role="presentation">
    <defs>
      <linearGradient id="scr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b1d22"/><stop offset="1" stop-color="#07080a"/></linearGradient>
      <linearGradient id="glare" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".09"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>
    </defs>
    <rect x="18" y="40" width="524" height="340" rx="10" fill="#15161a" stroke="#26282e"/>
    <g stroke="#2a2c33" stroke-width="1">
      <path d="M18 120h524M18 200h524M18 280h524"/>
    </g>
    <rect x="62" y="150" width="34" height="120" rx="4" fill="#2b2d33"/>
    <circle cx="79" cy="166" r="5" fill="#0b0b0c"/><circle cx="79" cy="254" r="5" fill="#0b0b0c"/>
    <path d="M96 184h70l40 26-40 26H96" fill="none" stroke="#3a3d45" stroke-width="16" stroke-linejoin="round"/>
    <path d="M96 184h70l40 26-40 26H96" fill="none" stroke="#fd5d01" stroke-width="3" stroke-linejoin="round" opacity=".9"/>
    <g class="tv">
      <rect x="196" y="98" width="320" height="196" rx="8" fill="#0b0b0c" stroke="#3a3d45" stroke-width="3"/>
      <rect x="206" y="108" width="300" height="168" rx="3" fill="url(#scr)"/>
      <path d="M206 108h150l-60 168h-90z" fill="url(#glare)"/>
      <rect x="338" y="282" width="36" height="4" rx="2" fill="#3a3d45"/>
      <text x="356" y="198" text-anchor="middle" font-family="Archivo, Arial Black, sans-serif" font-weight="900" font-size="62" letter-spacing="-1" fill="#fff">N<tspan fill="#fd5d01">H</tspan></text>
    </g>
    <g font-family="Inter, Arial, sans-serif" font-size="13" font-weight="600">
      <rect x="370" y="316" width="146" height="34" rx="17" fill="#fd5d01"/>
      <text x="443" y="338" text-anchor="middle" fill="#0b0b0c">LEVEL &#183; 0.0&#176;</text>
    </g>
  </svg>
</div>'''


def trust_strip():
    items = []
    if REVIEWS:
        avg = sum(r.get("rating", 5) for r in REVIEWS) / len(REVIEWS)
        items.append((icon("star"), f"{avg:.1f}-star Google reviews", f'From {len(REVIEWS)} verified customer review{"s" if len(REVIEWS) != 1 else ""}'))
    else:
        items.append((icon("star"), "Reviewed on Google", "Read or leave a review on our Google listing"))
    items += [
        (icon("level"), "Professional installation", "Stud-anchored, level and tested before we leave"),
        (icon("bolt"), "Same-day availability", "When the calendar has an opening, book it today"),
        (icon("pin"), "Local service", "Based in North Hollywood, serving the East Valley"),
        (icon("tag"), "Upfront pricing", "See your full price before you book"),
    ]
    review_link = f' href="{SITE["google_review_url"]}" target="_blank" rel="noopener"'
    lis = []
    for i, (ic, t, s) in enumerate(items):
        inner = f'{ic}<div><strong>{t}</strong><span>{s}</span></div>'
        lis.append(f'<li><a class="trust-link"{review_link}>{inner}</a></li>' if i == 0 else f"<li>{inner}</li>")
    return f'<section class="trust" aria-label="Why customers choose us"><ul class="wrap trust-row">{"".join(lis)}</ul></section>'


def service_cards(heading=True):
    cards = "".join(f'''<article class="svc-card">
  <div class="svc-ico">{icon(s["icon"])}</div>
  <h3><a href="{s["page"]}">{e(s["title"])}</a></h3>
  <p>{e(s["short"])}</p>
  <p class="svc-price">{e(fill(s["price_label"]))}</p>
  <div class="svc-actions"><a class="link-arrow" href="{s["page"]}">Learn more{icon("arrow")}</a><a class="btn btn-sm btn-dark" href="book.html?service={s["id"]}" data-track="book_click">Book</a></div>
</article>''' for s in SERVICES)
    head = '''<div class="sec-head"><p class="eyebrow">Services</p><h2>TV mounting, done right the first time</h2>
<p>Every install is measured, leveled and anchored into studs or masonry. Cables are tidied and the TV is tested before we leave.</p></div>''' if heading else ""
    return f'<section class="section" id="services"><div class="wrap">{head}<div class="svc-grid">{cards}</div></div></section>'


def calculator(mode="home"):
    """The price calculator. mode='home' links out to booking; mode='book' is step 1 of booking."""
    def radio_group(name, items, checked, show_price=True, extra=""):
        out = []
        for it in items:
            p = it["price"]
            label = money(p) if name == "size" else ("Included" if p == 0 else "+" + money(p))
            out.append(f'<label class="opt"><input type="radio" name="{name}" value="{it["id"]}" data-price="{p}" '
                       f'data-label="{e(it["label"])}"{" checked" if it["id"] == checked else ""}{extra}>'
                       f'<span class="opt-body"><span class="opt-label">{e(it["label"])}</span>'
                       f'{"<span class=" + chr(34) + "opt-price" + chr(34) + ">" + label + "</span>" if show_price else ""}</span></label>')
        return "".join(out)

    addons = "".join(
        f'<label class="opt opt-check"{" data-requires=" + chr(34) + a["requires"] + chr(34) if a.get("requires") else ""}><input type="checkbox" name="addon" value="{a["id"]}" data-price="{a["price"]}" '
        f'data-label="{e(a["label"])}"{" data-requires=" + chr(34) + a["requires"] + chr(34) if a.get("requires") else ""}>'
        f'<span class="opt-body"><span class="opt-label">{e(a["label"])}<small>{e(a.get("note", ""))}</small></span>'
        f'<span class="opt-price">+{money(a["price"])}</span></span></label>' for a in PRICES["addons"])
    removal = "".join(f'<option value="{r["id"]}" data-price="{r["price"]}" data-label="{e(r["label"])}">'
                      f'{e(r["label"])}{" (+" + money(r["price"]) + ")" if r["price"] else ""}</option>' for r in PRICES["removal"])
    brackets = radio_group("mount", PRICES["brackets"], PRICES["brackets"][0]["id"])
    if mode == "book":
        action = '<button type="button" class="btn btn-primary btn-lg btn-block" data-step-next="2">Continue to your details' + icon("arrow") + '</button>'
    else:
        action = (f'<a class="btn btn-primary btn-lg btn-block" href="book.html" id="calc-go" data-track="exact_price_click">Get My Exact Price{icon("arrow")}</a>'
                  f'<a class="calc-text" href="{SMS}" id="calc-text" data-track="text_click">{icon("sms")}Or text this quote to {PHONE}</a>')
    return f'''<form class="calc" id="calc" data-mode="{mode}" novalidate onsubmit="return false">
  <div class="calc-inputs">
    <fieldset class="calc-step"><legend><span class="n">1</span>TV screen size</legend>
      <div class="opt-grid opt-grid-3">{radio_group("size", PRICES["tv_sizes"], PRICES["tv_sizes"][2]["id"])}</div></fieldset>
    <fieldset class="calc-step"><legend><span class="n">2</span>Wall type</legend>
      <div class="opt-grid opt-grid-3">{radio_group("wall", PRICES["walls"], PRICES["walls"][0]["id"])}</div>
      <p class="hint">Not sure? Choose drywall. If it turns out to be brick or concrete, the {money(P["masonry"])} masonry charge is the only change.</p></fieldset>
    <fieldset class="calc-step"><legend><span class="n">3</span>Do you need a mount (bracket)?</legend>
      <div class="opt-grid opt-grid-2">
        <label class="opt"><input type="radio" name="needmount" value="no" data-label="Customer has a mount"><span class="opt-body"><span class="opt-label">No, I have one</span><span class="opt-price">$0</span></span></label>
        <label class="opt"><input type="radio" name="needmount" value="yes" checked data-label="We bring the mount"><span class="opt-body"><span class="opt-label">Yes, bring one</span><span class="opt-price">from +{money(min(b["price"] for b in PRICES["brackets"]))}</span></span></label>
      </div></fieldset>
    <fieldset class="calc-step" id="mount-type"><legend><span class="n">4</span>Type of mount</legend>
      <div class="opt-grid opt-grid-2">{brackets}</div>
      <p class="hint">Fixed or tilt keeps the TV close to the wall. Full-motion swings out and turns.</p></fieldset>
    <fieldset class="calc-step"><legend><span class="n">5</span>Additional services</legend>
      <div class="opt-grid opt-grid-2">{addons}</div></fieldset>
    <fieldset class="calc-step"><legend><span class="n">6</span>Remove an old TV? <small>(optional)</small></legend>
      <label class="sr-only" for="calc-removal-{mode}">Old TV removal</label>
      <select name="removal" id="calc-removal-{mode}" class="select">{removal}</select></fieldset>
  </div>
  <aside class="calc-summary" aria-live="polite">
    <div class="sum-card">
      <p class="sum-title">Your price</p>
      <ul class="sum-lines" id="sum-lines-{mode}" data-sum-lines></ul>
      <p class="sum-total"><span>Total</span><strong data-sum-total>$0</strong></p>
      <p class="sum-note">{e(PRICES["note"])}</p>
      {action}
    </div>
  </aside>
</form>'''


def quote_section():
    return f'''<section class="section section-alt" id="quote">
  <div class="wrap">
    <div class="sec-head"><p class="eyebrow">Instant price</p><h2>See your exact price in 30 seconds</h2>
      <p>Pick your TV size and options. The total updates as you go, and the price you see is the price you book.</p></div>
    {calculator("home")}
  </div>
</section>'''


def steps_section():
    return f'''<section class="section">
  <div class="wrap">
    <div class="sec-head"><p class="eyebrow">How booking works</p><h2>Booked in three steps</h2></div>
    <ol class="steps">
      <li><span class="step-n">1</span><h3>Get your price</h3><p>Choose your TV size, wall, mount and extras. Your total shows right away.</p></li>
      <li><span class="step-n">2</span><h3>Choose your appointment</h3><p>Pick an open time from our live calendar. Only real openings are shown.</p></li>
      <li><span class="step-n">3</span><h3>Confirm your installation</h3><p>You and our team both get a confirmation by email with all the details.</p></li>
    </ol>
    <p class="center"><a class="btn btn-primary btn-lg" href="book.html" data-track="book_click">Start booking{icon("arrow")}</a></p>
  </div>
</section>'''


def gallery_section(limit=6, heading="Recent installations", sub=None, items=None):
    items = GALLERY if items is None else items
    if not items:
        return ""
    more = '<p class="center"><a class="link-arrow" href="reviews.html#gallery">See all photos' + icon("arrow") + '</a></p>' if limit and len(items) > limit else ""
    return f'''<section class="section" id="gallery"><div class="wrap">
  <div class="sec-head"><p class="eyebrow">Our work</p><h2>{e(heading)}</h2>{"<p>" + e(sub) + "</p>" if sub else ""}</div>
  {gallery_html(items, limit)}{more}
</div></section>'''


def review_cards(reviews):
    return '<div class="reviews">' + "".join(f'''<figure class="review">
  {stars(int(r.get("rating", 5)))}
  <blockquote><p>{e(r["text"])}</p></blockquote>
  <figcaption><strong>{e(r["name"])}</strong>{"<span>" + e(r["area"]) + "</span>" if r.get("area") else ""}{"<span class=" + chr(34) + "src" + chr(34) + ">" + icon("google") + e(r.get("source", "Google")) + "</span>"}</figcaption>
</figure>''' for r in reviews) + "</div>"


def reviews_section(limit=3, reviews=None):
    reviews = REVIEWS if reviews is None else reviews
    btns = (f'<div class="center btn-row"><a class="btn btn-primary" href="{SITE["google_review_url"]}" target="_blank" rel="noopener" data-track="review_click">{icon("star")}Leave a Google review</a>'
            f'<a class="btn btn-ghost" href="{SITE["google_maps_url"]}" target="_blank" rel="noopener">Read reviews on Google</a></div>')
    if reviews:
        body = review_cards(reviews[:limit] if limit else reviews)
    else:
        body = ('<div class="empty-note"><p>We\'re a new local business, so our Google reviews are just getting started. '
                'Every review shown on this site will be from a real customer. You can read our reviews or leave one on our Google listing.</p></div>')
    return f'''<section class="section section-alt" id="reviews"><div class="wrap">
  <div class="sec-head"><p class="eyebrow">Reviews</p><h2>What customers say</h2></div>
  {body}{btns}
</div></section>'''


def areas_section():
    chips = "".join(
        f'<li><a href="tv-mounting-{a["slug"]}.html">{e(a["name"])}</a></li>' if a.get("page") else f'<li><span>{e(a["name"])}</span></li>'
        for a in AREAS["areas"])
    return f'''<section class="section section-dark" id="areas"><div class="wrap areas-grid">
  <div><p class="eyebrow">Service areas</p><h2>Based in North Hollywood, serving the Valley and nearby LA</h2>
  <p>We're local to North Hollywood, so most of the East San Fernando Valley is a short drive away. If you're in or near one of these neighborhoods, we can come to you.</p>
  <p><a class="btn btn-primary" href="service-areas.html">View all service areas</a></p></div>
  <ul class="area-chips"><li class="primary"><a href="service-areas.html">North Hollywood</a></li>{chips}</ul>
</div></section>'''


def faq_list(faqs):
    return '<div class="faq">' + "".join(
        f'<details class="faq-item"{" open" if i == 0 else ""}><summary><h3>{e(f["q"])}</h3></summary><div class="faq-a"><p>{e(fill(f["a"]))}</p></div></details>'
        for i, f in enumerate(faqs)) + "</div>"


def faq_section(faqs=None, heading="Frequently asked questions"):
    faqs = FAQS if faqs is None else faqs
    return f'''<section class="section" id="faq"><div class="wrap narrow">
  <div class="sec-head"><p class="eyebrow">FAQ</p><h2>{e(heading)}</h2></div>
  {faq_list(faqs)}
  <p class="center"><a class="link-arrow" href="faq.html">All questions{icon("arrow")}</a></p>
</div></section>'''


def cta_band(title="Ready to get your TV on the wall?", text=None):
    text = text or f"See your price, pick a time, and you're booked. Questions? Call or text {PHONE}."
    return f'''<section class="cta-band"><div class="wrap cta-inner">
  <div><h2>{e(title)}</h2><p>{e(text)}</p></div>
  <div class="btn-row"><a class="btn btn-primary btn-lg" href="book.html" data-track="book_click">Book Now</a>
  <a class="btn btn-outline-light btn-lg" href="{TEL}" data-track="call_click">{icon("phone")}{PHONE}</a></div>
</div></section>'''


def service_options():
    return "".join(f'<option value="{e(s["title"])}">{e(s["title"])}</option>' for s in SERVICES) + '<option value="Other">Something else</option>'


def contact_form():
    endpoint = f"https://formsubmit.co/ajax/{EMAIL}" if EMAIL else ""
    sizes = "".join(f'<option>{e(s["label"])}</option>' for s in PRICES["tv_sizes"])
    return f'''<form class="form" id="contact-form" data-endpoint="{endpoint}" novalidate>
  <input type="hidden" name="_subject" value="New website message - {e(SITE["name"])}">
  <input type="hidden" name="_template" value="table"><input type="hidden" name="_captcha" value="false">
  <div class="hp" aria-hidden="true"><label>Leave this empty<input type="text" name="_honey" tabindex="-1" autocomplete="off"></label></div>
  <div class="row2">
    <div class="field"><label for="c-first">First name</label><input id="c-first" name="first_name" autocomplete="given-name" required></div>
    <div class="field"><label for="c-last">Last name</label><input id="c-last" name="last_name" autocomplete="family-name" required></div>
  </div>
  <div class="row2">
    <div class="field"><label for="c-phone">Phone number</label><input id="c-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" required></div>
    <div class="field"><label for="c-email">Email</label><input id="c-email" name="email" type="email" autocomplete="email" required></div>
  </div>
  <div class="row2">
    <div class="field"><label for="c-service">Service needed</label><select id="c-service" name="service" class="select" required><option value="">Choose a service</option>{service_options()}</select></div>
    <div class="field"><label for="c-size">TV size <small>(optional)</small></label><select id="c-size" name="tv_size" class="select"><option value="">Choose a size</option>{sizes}</select></div>
  </div>
  <div class="field"><label for="c-address">Installation address</label><input id="c-address" name="address" autocomplete="street-address" required placeholder="Street, city, ZIP"></div>
  <div class="row2">
    <div class="field"><label for="c-date">Preferred appointment date</label><input id="c-date" name="preferred_date" type="date"></div>
    <div class="field"><label for="c-time">Preferred time <small>(optional)</small></label><select id="c-time" name="preferred_time" class="select"><option value="">Any time</option><option>Morning</option><option>Afternoon</option><option>Evening</option></select></div>
  </div>
  <div class="field"><label for="c-details">Project details</label><textarea id="c-details" name="details" rows="4" placeholder="TV size and model, wall type, mount, anything we should know" required></textarea></div>
  <button class="btn btn-primary btn-lg btn-block" type="submit">Send message</button>
  <div class="form-msg" role="status" aria-live="polite" hidden></div>
</form>'''


def contact_section(heading=True):
    mail = f'<li><a href="mailto:{e(EMAIL)}">{icon("mail")}<span><strong>Email</strong>{e(EMAIL)}</span></a></li>' if EMAIL else ""
    head = '<div class="sec-head"><p class="eyebrow">Contact</p><h2>Get in touch</h2><p>Send the details and we\'ll reply with your price and the next open times. For the fastest answer, call or text.</p></div>' if heading else ""
    return f'''<section class="section" id="contact"><div class="wrap">
  {head}
  <div class="contact-grid">
    {contact_form()}
    <aside class="contact-side">
      <ul class="contact-list">
        <li><a href="{TEL}" data-track="call_click">{icon("phone")}<span><strong>Call</strong>{PHONE}</span></a></li>
        <li><a href="{SMS}" data-track="text_click">{icon("sms")}<span><strong>Text</strong>{PHONE}</span></a></li>
        {mail}
        <li><a href="{SITE["google_maps_url"]}" target="_blank" rel="noopener">{icon("pin")}<span><strong>Google Maps</strong>North Hollywood, CA</span></a></li>
      </ul>
      <div class="side-cta"><h3>Want to skip the back-and-forth?</h3><p>See your price and pick a time online.</p><a class="btn btn-primary btn-block" href="book.html" data-track="book_click">Book Now</a></div>
    </aside>
  </div>
</div></section>'''


def page_hero(eyebrow, h1, lead, cta=True, dark=True):
    btns = (f'<div class="hero-cta"><a class="btn btn-primary btn-lg" href="book.html" data-track="book_click">Book Now</a>'
            f'<a class="btn {"btn-outline-light" if dark else "btn-ghost"} btn-lg" href="pricing.html#calc">See prices</a></div>') if cta else ""
    return f'''<section class="page-hero{" page-hero-light" if not dark else ""}"><div class="wrap">
  <p class="eyebrow">{eyebrow}</p><h1>{h1}</h1><p class="lead">{lead}</p>{btns}
</div></section>'''


def price_tables():
    def rows(items, plus=False):
        return "".join(f'<tr><th scope="row">{e(i["label"])}</th><td>{"+" if plus and i["price"] else ""}{money(i["price"]) if i["price"] else "Included"}</td></tr>' for i in items)
    return f'''<div class="price-tables">
  <div class="ptable"><h3>TV mounting labor</h3><table><tbody>{rows(PRICES["tv_sizes"])}</tbody></table></div>
  <div class="ptable"><h3>Mounts we supply</h3><table><tbody>{rows(PRICES["brackets"], True)}<tr><th scope="row">Your own mount</th><td>Included</td></tr></tbody></table>
    <h3>Wall type</h3><table><tbody>{rows(PRICES["walls"], True)}</tbody></table></div>
  <div class="ptable"><h3>Add-ons</h3><table><tbody>{rows(PRICES["addons"], True)}</tbody></table>
    <h3>Old TV removal (with an install)</h3><table><tbody>{rows([r for r in PRICES["removal"] if r["price"]], True)}</tbody></table></div>
  <div class="ptable" id="other-services"><h3>Other services</h3><table><tbody>{rows(PRICES["other_services"])}</tbody></table></div>
</div>'''


def two_col(title, paras, bullets=None, aside=""):
    ps = "".join(f"<p>{p}</p>" for p in paras)
    ul = ('<ul class="checks">' + "".join(f"<li>{icon('check')}<span>{b}</span></li>" for b in bullets) + "</ul>") if bullets else ""
    return f'<div class="prose-grid"><div class="prose"><h2>{title}</h2>{ps}{ul}</div>{aside}</div>'


def price_aside(title, lines, note=""):
    li = "".join(f"<li><span>{e(a)}</span><strong>{e(b)}</strong></li>" for a, b in lines)
    return (f'<aside class="price-aside"><h3>{e(title)}</h3><ul>{li}</ul>{"<p>" + e(note) + "</p>" if note else ""}'
            f'<a class="btn btn-primary btn-block" href="book.html" data-track="book_click">Get my exact price</a></aside>')


def size_lines():
    return [(s["label"], money(s["price"])) for s in PRICES["tv_sizes"]]


def faqs_by(*keywords):
    return [f for f in FAQS if any(k.lower() in f["q"].lower() for k in keywords)]


# ---------------------------------------------------------------- pages
def build_home():
    body = (hero() + trust_strip() + service_cards() + quote_section() + steps_section()
            + gallery_section() + reviews_section() + areas_section() + faq_section(FAQS[:6]) + contact_section() + cta_band())
    page("index.html", "TV Mounting North Hollywood | Same-Day TV Installation",
         f"Professional TV mounting in North Hollywood, CA. Flat prices from {money(min(P[s['id']] for s in PRICES['tv_sizes']))}, instant online quote and booking. Call or text {PHONE}.",
         body, active="index.html", ld=[business_ld(), {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": f"{DOMAIN}/"}])


def build_tv_mounting():
    b = page_hero("TV mounting services", "TV Mounting Services in North Hollywood",
                  "Wall-mounted TVs of every size, on every common wall, with clean cable management and flat, upfront prices.")
    b += service_cards(heading=False)
    b += f'''<section class="section"><div class="wrap">
{two_col("What every TV install includes", [
        "Whether it's a 43\" bedroom TV or an 85\" living-room centerpiece, the process is the same: plan the height with you, find the studs, mount level, and test before we leave."],
        ["We help you choose the viewing height and position before drilling",
         "Mount anchored into wood studs, or rated anchors for steel studs and masonry",
         "TV leveled precisely and checked from your seating position",
         "Cables neatly tied; on-wall cord covers available",
         "TV powered on and inputs checked before we go",
         "Packaging and debris cleaned up"],
        price_aside("TV mounting labor", size_lines(), "Mount supplied: fixed/tilt +" + money(P["fixed"]) + ", full-motion +" + money(P["full"]) + ". Or use yours."))}
</div></section>
<section class="section section-alt" id="large-tvs"><div class="wrap">
{two_col("Large TV mounting: 76\" to 100\" and up", [
        f"Big screens need heavy-duty mounts and careful handling. We lift and hang large TVs safely and anchor the mount into multiple studs or masonry. Mounting is {money(P['s85'])} for 76\"–85\", {money(P['s100'])} for 86\"–100\" and {money(P['s100plus'])} for TVs over 100\"."],
        ["Mounts rated well above your TV's weight", "Two-person lift available on request for the largest screens", "Extra care on plaster and older walls"])}
</div></section>
<section class="section" id="full-motion"><div class="wrap">
{two_col("Full-motion TV mount installation", [
        f"A full-motion (articulating) arm lets the TV pull out, tilt and swivel, which is ideal for corners, open floor plans and rooms where you watch from more than one spot. We can bring a full-motion mount for +{money(P['full'])}, or install the one you bought."],
        ["Arm extension and swing range checked so the TV clears walls and furniture", "Leveled when folded flat and when extended", "Works on drywall, plaster, brick and concrete"])}
</div></section>
<section class="section section-alt" id="cord-covers"><div class="wrap">
{two_col("Cord covers and cable management", [
        f"Hide the cables between the TV and your outlet or media console with a paintable on-wall cord cover for +{money(P['cord'])}. We cut it to length and mount it straight.",
        "We do not run wires inside the wall or move outlets."],
        ["Paintable cover to blend with your wall", "Cables tied and labeled behind the TV", "Soundbar cables routed neatly too"])}
</div></section>'''
    b += gallery_section(limit=6) + faq_section(faqs_by("cost", "long", "bracket", "85", "mount?")) + cta_band()
    page("tv-mounting.html", "TV Mounting Services in North Hollywood, CA | NH TV Mounting",
         "TV wall mounting in North Hollywood for every size and wall: large TVs, full-motion mounts, cord covers and more. Flat prices, book online.",
         b, active="tv-mounting.html", trail=[("Home", "index.html"), ("TV Mounting", "tv-mounting.html")],
         ld=[service_ld("TV Mounting", "TV wall mounting for all TV sizes and wall types in North Hollywood and nearby Los Angeles.", f"{DOMAIN}/tv-mounting.html", P["s42"])])


def build_pricing():
    b = page_hero("Pricing", "TV Mounting Prices in North Hollywood",
                  "Flat, upfront prices. Build your quote below and book the exact price you see.", cta=False)
    b += f'''<section class="section" id="calc-section"><div class="wrap" id="calc-wrap">
<div class="sec-head"><h2>Price calculator</h2><p>Select your TV size, wall, mount and extras. Your total updates instantly.</p></div>
{calculator("home")}</div></section>
<section class="section section-alt"><div class="wrap"><div class="sec-head"><h2>Full price list</h2><p>{e(PRICES["note"])}</p></div>{price_tables()}</div></section>'''
    b += faq_section(faqs_by("cost", "bracket", "own")) + cta_band()
    page("pricing.html", "TV Mounting Prices North Hollywood | Instant Price Calculator",
         f"See TV mounting prices in North Hollywood: from {money(P['s42'])} by screen size, mounts from +{money(P['fixed'])}. Use the calculator for your exact price.",
         b, active="pricing.html", trail=[("Home", "index.html"), ("Pricing", "pricing.html")],
         ld=[service_ld("TV Mounting", "Flat-price TV mounting by screen size.", f"{DOMAIN}/pricing.html", P["s42"])])


def build_service_page(slug, title, h1, lead, desc, sections, faq_keys, crumb, ld_name):
    b = page_hero(crumb, h1, lead)
    for i, s in enumerate(sections):
        b += f'<section class="section{" section-alt" if i % 2 else ""}"><div class="wrap">{s}</div></section>'
    faqs = faqs_by(*faq_keys)
    b += gallery_section(limit=3) + (faq_section(faqs, "Common questions") if faqs else "") + cta_band()
    page(slug, title, desc, b, active="tv-mounting.html",
         trail=[("Home", "index.html"), ("TV Mounting", "tv-mounting.html"), (crumb, slug)],
         ld=[service_ld(ld_name, desc, f"{DOMAIN}/{slug}", P["s42"]), faq_ld(faqs)] if faqs else [service_ld(ld_name, desc, f"{DOMAIN}/{slug}", P["s42"])])


def build_frame():
    build_service_page(
        "samsung-frame-tv-mounting.html", "Samsung Frame TV Installation North Hollywood | NH TV Mounting",
        "Samsung Frame TV Installation in North Hollywood",
        "A flush, picture-frame look on the wall, with the One Connect box placed where you want it.",
        f"Samsung Frame TV installation in North Hollywood. Flush, level gallery-style mounting with the Frame's slim mount. From {money(P['s42'])}, book online.",
        [two_col("Built to look like art", [
            "The Frame is designed to hang nearly flush, like a picture. We install it with Samsung's slim-fit wall mount (included with most Frame TVs) so it sits tight to the wall and perfectly level.",
            "The Frame connects through a single thin cable to the One Connect box, so most of the hardware can sit on a shelf or inside a console. We plan where that box goes before we drill."],
            ["Slim-fit mount installed level and centered", "One Connect cable routed neatly; on-wall cord cover available (+" + money(P["cord"]) + ")",
             "Height planned for both art mode and viewing", "Works on drywall, plaster, brick and stone"],
            price_aside("Frame TV mounting", size_lines(), "Using the slim mount that came with the TV adds nothing. Brick or stone adds " + money(P["masonry"]) + ".")),
         two_col("Above a fireplace or console", [
             "The Frame is popular above fireplaces and media consoles. Because the slim mount doesn't tilt, we'll talk through height so the screen is comfortable to watch.",
             f'See <a href="above-fireplace-tv-mounting.html">above-fireplace mounting</a> for more on that setup.'])],
        ["bracket", "fireplace", "long"], "Samsung Frame", "Samsung Frame TV Installation")


def build_fireplace():
    build_service_page(
        "above-fireplace-tv-mounting.html", "TV Mounting Above Fireplace North Hollywood | NH TV Mounting",
        "TV Mounting Above Your Fireplace",
        "Centered over the mantel, at a comfortable angle, on drywall, brick or stone.",
        f"Mount your TV above the fireplace in North Hollywood. Tilt and full-motion mounts, brick and stone walls. Flat prices from {money(P['s42'])}.",
        [two_col("Planned for comfortable viewing", [
            "A fireplace usually puts the TV higher than ideal, so we plan the height with you and often recommend a tilt or full-motion mount so the screen angles down toward your seating.",
            "We check the wall above the mantel first. Drywall over wood framing, brick and stone are all common, and each gets the right anchors."],
            ["Height and angle planned from your couch", "Centered on the mantel and leveled", f"Brick, stone or concrete: +{money(P['masonry'])}",
             f"Tilt mount +{money(P['fixed'])} or full-motion +{money(P['full'])}, or use yours", "Cord cover from the TV down the wall available"],
            price_aside("Above-fireplace mounting", size_lines(), "Add the mount and wall type in the calculator for your exact total.")),
         two_col("Heat and safety", [
             "We'll check how warm the wall above the firebox gets and keep the TV clear of the mantel. If your TV maker lists limits for mounting above a heat source, follow those first; we'll ask before we start."])],
        ["fireplace", "brick", "bracket"], "Above Fireplace", "Above-Fireplace TV Mounting")


def build_masonry():
    build_service_page(
        "brick-concrete-tv-mounting.html", "Brick & Concrete TV Mounting North Hollywood | NH TV Mounting",
        "Brick and Concrete TV Mounting",
        "Masonry bits and rated anchors for brick, block, concrete and stone walls.",
        f"TV mounting on brick, concrete, block and stone walls in North Hollywood and nearby LA. Masonry add-on just {money(P['masonry'])}. Book online.",
        [two_col("The right anchors for masonry", [
            "Masonry walls hold a TV extremely well when they're drilled and anchored correctly. We use hammer-drill masonry bits and anchors rated for your TV and mount, and we keep dust to a minimum.",
            f"Brick, concrete, block and stone add {money(P['masonry'])} to the install. Plaster and steel studs cost nothing extra."],
            ["Brick fireplaces and accent walls", "Poured concrete walls in condos and lofts", "Cinder-block walls in garages and patios", "Stone fireplace surrounds",
             "Anchor holes placed in solid brick, not mortar, wherever possible"],
            price_aside("Masonry pricing", size_lines() + [("Masonry wall add-on", "+" + money(P["masonry"]))]))],
        ["brick", "fireplace", "85"], "Brick & Concrete", "Brick and Concrete TV Mounting")


def build_soundbar():
    build_service_page(
        "soundbar-mounting.html", "Soundbar Mounting North Hollywood | NH TV Mounting",
        "Soundbar Mounting in North Hollywood",
        "Your soundbar mounted level and centered under or above the TV, with tidy cables.",
        f"Soundbar mounting in North Hollywood with your TV install: +{money(P['soundbar'])}, or +{money(P['sbmount'])} more if we supply the bracket. Book online.",
        [two_col("A clean, centered setup", [
            f"Add soundbar mounting to any TV install for +{money(P['soundbar'])}. We center it on the TV, leave the right gap for the remote sensor, and route the cables neatly.",
            f"Don't have a soundbar bracket? We can supply one for +{money(P['sbmount'])}. Some soundbars attach directly to the TV mount; we'll check which fits yours."],
            ["Centered and leveled with the TV", "Mounted on the wall or to the TV mount", "Cables tied together with the TV's", "Sound and HDMI/optical connection tested"],
            price_aside("Soundbar pricing", [("Soundbar mounting (with a TV install)", "+" + money(P["soundbar"])), ("We supply the soundbar mount", "+" + money(P["sbmount"])), ("On-wall cord cover", "+" + money(P["cord"]))]))],
        ["bracket"], "Soundbar", "Soundbar Mounting")


def build_areas():
    cards = []
    for a in AREAS["areas"]:
        if a.get("page"):
            cards.append(f'<li class="area-card"><a href="tv-mounting-{a["slug"]}.html"><strong>{e(a["name"])}</strong><span>TV mounting in {e(a["name"])}{icon("arrow")}</span></a></li>')
        else:
            cards.append(f'<li class="area-card area-card-plain"><strong>{e(a["name"])}</strong><span>Book online or call</span></li>')
    b = page_hero("Service areas", "TV Mounting Service Areas",
                  "Based in North Hollywood and serving nearby neighborhoods across the San Fernando Valley and Los Angeles.")
    b += f'''<section class="section"><div class="wrap">
{two_col("North Hollywood, CA", [
        "North Hollywood is home base, so it's where we can usually offer the most appointment times. Whether you're in the NoHo Arts District, near Valley Village or out toward Sun Valley, we come to you with the tools and mounts for the job.",
        f'Find us on <a href="{SITE["google_maps_url"]}" target="_blank" rel="noopener">Google Maps</a>.'],
        ["Same-day times when the calendar has an opening", "All TV sizes and wall types", "Flat prices; the same price in every area we serve"])}
</div></section>
<section class="section section-alt"><div class="wrap"><div class="sec-head"><h2>Nearby areas we serve</h2><p>Not sure if you're in range? Call or text {PHONE}.</p></div>
<ul class="area-cards">{"".join(cards)}</ul></div></section>'''
    b += faq_section(faqs_by("areas", "same-day")) + cta_band()
    page("service-areas.html", "TV Mounting Service Areas | North Hollywood, Studio City, Burbank",
         "TV mounting in North Hollywood and nearby: Studio City, Sherman Oaks, Burbank, Valley Village, Toluca Lake, Van Nuys, Glendale, Hollywood and more.",
         b, active="service-areas.html", trail=[("Home", "index.html"), ("Service Areas", "service-areas.html")], ld=[business_ld()])


def build_area_page(a):
    name = a["name"]
    notes = '<ul class="checks">' + "".join(f"<li>{icon('check')}<span>{e(fill(n))}</span></li>" for n in a.get("notes", [])) + "</ul>"
    local_reviews = [r for r in REVIEWS if r.get("area", "").lower() == name.lower()]
    local_photos = [g for g in (GALLERY or []) if (g.get("area") or "").lower() == name.lower()]
    others = "".join(f'<li><a href="tv-mounting-{o["slug"]}.html">TV mounting in {e(o["name"])}</a></li>' for o in AREA_PAGES if o["slug"] != a["slug"])
    svc = "".join(f'<li><a href="{s["page"]}">{e(s["title"])}</a> <span>{e(fill(s["price_label"]))}</span></li>' for s in SERVICES)
    b = page_hero(f"Service area · {e(name)}", f"TV Mounting in {e(name)}", e(a["intro"]))
    b += f'''<section class="section"><div class="wrap">
<div class="prose-grid"><div class="prose"><h2>TV mounting for {e(name)} homes</h2>
<p>We drive over from North Hollywood with mounts, anchors and tools for every common wall. Prices are the same flat rates we charge everywhere: see your total in the calculator before you book.</p>
<h3>What to know in {e(name)}</h3>{notes}
<h3>Services available in {e(name)}</h3><ul class="svc-list">{svc}</ul></div>
{price_aside("Prices in " + name, size_lines(), "Mounts, masonry walls and add-ons are listed on the pricing page.")}</div>
</div></section>'''
    if local_photos:
        b += gallery_section(limit=6, heading=f"Installations in {name}", items=local_photos)
    if local_reviews:
        b += f'<section class="section section-alt"><div class="wrap"><div class="sec-head"><h2>Reviews from {e(name)}</h2></div>{review_cards(local_reviews)}</div></section>'
    faqs = faqs_by("cost", "same-day", "brick", "book")
    b += faq_section(faqs, f"TV mounting in {name}: common questions")
    b += f'<section class="section section-alt"><div class="wrap"><h2>Other nearby areas</h2><ul class="link-list">{others}<li><a href="service-areas.html">All service areas</a></li></ul></div></section>'
    b += cta_band(f"Book TV mounting in {name}")
    slug = f'tv-mounting-{a["slug"]}.html'
    page(slug, f"TV Mounting {name}, CA | North Hollywood TV Mounting",
         f"TV mounting in {name}, CA from a local North Hollywood installer. Flat prices from {money(P['s42'])}, all wall types, book online.",
         b, active="service-areas.html", trail=[("Home", "index.html"), ("Service Areas", "service-areas.html"), (name, slug)],
         ld=[{**service_ld(f"TV Mounting in {name}", f"TV mounting in {name}, CA.", f"{DOMAIN}/{slug}", P["s42"]), "areaServed": {"@type": "City", "name": name}}, faq_ld(faqs)])


def build_reviews():
    b = page_hero("Reviews", "Customer Reviews", "Real reviews from real customers. We never post made-up testimonials.", cta=False)
    b += reviews_section(limit=None)
    b += gallery_section(limit=None, heading="Installation gallery", sub="Photos from our recent jobs. Tap any photo to enlarge it.")
    if not GALLERY:
        b += '<section class="section" id="gallery"><div class="wrap narrow"><div class="sec-head"><h2>Installation gallery</h2></div><div class="empty-note"><p>Photos from our first North Hollywood installs are coming soon.</p></div></div></section>'
    b += cta_band()
    page("reviews.html", "Customer Reviews | North Hollywood TV Mounting",
         "Read genuine customer reviews for North Hollywood TV Mounting and see photos of recent TV installations. Leave us a Google review.",
         b, active="reviews.html", trail=[("Home", "index.html"), ("Reviews", "reviews.html")])


def build_about():
    b = page_hero("About us", "About North Hollywood TV Mounting", e(SITE["description"]))
    b += f'''<section class="section"><div class="wrap">
{two_col("Local, focused, and straightforward", [
        "We do one thing and do it well: TV mounting, plus the soundbars, cord covers and removals that go with it. Focusing on TV installs means we show up with the right mounts and anchors for your wall and get it done cleanly.",
        "Pricing is flat and published. You see your full price in the calculator, book a real open time, and pay after the job is done."],
        ["Owner-operated and based in North Hollywood", "Flat, published prices with no surprise fees", "Level, stud-anchored installs, tested before we leave",
         "Clear communication by call or text", "Clean-up included"])}
</div></section>'''
    b += steps_section() + reviews_section() + cta_band()
    page("about.html", "About Us | North Hollywood TV Mounting",
         "North Hollywood TV Mounting is a local, owner-operated TV installation service with flat prices and online booking.",
         b, trail=[("Home", "index.html"), ("About", "about.html")])


def build_contact():
    b = page_hero("Contact", "Contact North Hollywood TV Mounting",
                  f"Call or text {PHONE}, send a message below, or book online.", cta=False)
    b += contact_section(heading=False)
    page("contact.html", "Contact | North Hollywood TV Mounting",
         f"Contact North Hollywood TV Mounting. Call or text {PHONE}, send a message, or book TV mounting online.",
         b, active="contact.html", trail=[("Home", "index.html"), ("Contact", "contact.html")], ld=[business_ld()])


def build_faq():
    b = page_hero("FAQ", "TV Mounting FAQ", "Answers about pricing, timing, walls, mounts and booking.", cta=False)
    b += f'<section class="section"><div class="wrap narrow">{faq_list(FAQS)}</div></section>' + cta_band("Still have a question?", f"Call or text {PHONE}, or book online.")
    page("faq.html", "TV Mounting FAQ | North Hollywood TV Mounting",
         "Answers to common TV mounting questions: cost in North Hollywood, install time, brick and concrete, large TVs, fireplaces, mounts and booking.",
         b, trail=[("Home", "index.html"), ("FAQ", "faq.html")], ld=[faq_ld(FAQS)])


def build_book():
    sizes = "".join(f'<option value="{s["id"]}">{e(s["label"])}</option>' for s in PRICES["tv_sizes"])
    b = f'''<section class="page-hero page-hero-compact"><div class="wrap">
  <p class="eyebrow">Online booking</p><h1>Book Your TV Mounting</h1>
  <p class="lead">Three quick steps. Only real open times are shown, and you pay after the job is done.</p>
</div></section>
<section class="section book" id="booking"><div class="wrap">
  <ol class="book-steps" aria-label="Booking progress">
    <li data-step-ind="1" class="is-active"><span>1</span>Get your price</li>
    <li data-step-ind="2"><span>2</span>Your details</li>
    <li data-step-ind="3"><span>3</span>Choose a time &amp; confirm</li>
  </ol>
  <div class="book-panel" data-step="1">
    <h2 class="book-h">Step 1: Get your price</h2>
    {calculator("book")}
  </div>
  <div class="book-panel" data-step="2" hidden>
    <h2 class="book-h">Step 2: Your details</h2>
    <div class="book-two">
    <form class="form" id="details-form" novalidate>
      <div class="row2">
        <div class="field"><label for="b-first">First name</label><input id="b-first" name="first_name" autocomplete="given-name" required></div>
        <div class="field"><label for="b-last">Last name</label><input id="b-last" name="last_name" autocomplete="family-name" required></div>
      </div>
      <div class="row2">
        <div class="field"><label for="b-phone">Phone number</label><input id="b-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required></div>
        <div class="field"><label for="b-email">Email address</label><input id="b-email" name="email" type="email" autocomplete="email" required></div>
      </div>
      <div class="field"><label for="b-address">Service address</label><input id="b-address" name="address" autocomplete="street-address" placeholder="Street, city, ZIP" required></div>
      <div class="row2">
        <div class="field"><label for="b-size">TV size</label><select id="b-size" name="tv_size" class="select" required>{sizes}</select></div>
        <div class="field"><label for="b-wall">Wall type</label><select id="b-wall" name="wall" class="select" required>{"".join(f'<option value="{w["id"]}">{e(w["label"])}</option>' for w in PRICES["walls"])}</select></div>
      </div>
      <div class="field"><label for="b-service">Requested service</label><select id="b-service" name="service" class="select" required>{service_options()}</select></div>
      <div class="field"><label for="b-details">Additional installation details <small>(optional)</small></label><textarea id="b-details" name="details" rows="3" placeholder="TV brand/model, gate code, parking, which wall, anything else"></textarea></div>
      <div class="form-actions"><button type="button" class="btn btn-ghost" data-step-next="1">Back</button>
      <button type="submit" class="btn btn-primary btn-lg">Continue to available times{icon("arrow")}</button></div>
      <div class="form-msg" role="alert" hidden></div>
    </form>
    <aside class="sum-card sum-mini"><p class="sum-title">Your price</p><ul class="sum-lines" data-sum-lines></ul><p class="sum-total"><span>Total</span><strong data-sum-total>$0</strong></p></aside>
    </div>
  </div>
  <div class="book-panel" data-step="3" hidden>
    <h2 class="book-h">Step 3: Choose a time &amp; confirm</h2>
    <p class="book-sub">These are live openings from our booking calendar. Pick a time, then press <strong>Schedule Event</strong> to confirm. Your details are already filled in.</p>
    <div class="cal-wrap"><div id="calendly-embed" class="cal-embed" aria-label="Booking calendar"></div>
      <div class="cal-fallback" hidden><p>The calendar didn't load. You can <a href="{e(SITE["calendly_url"])}" target="_blank" rel="noopener" id="cal-direct">open the booking calendar in a new tab</a>, or call or text <a href="{TEL}">{PHONE}</a> and we'll book you.</p></div></div>
    <p><button type="button" class="btn btn-ghost" data-step-next="2">Back</button></p>
  </div>
  <div class="book-panel book-done" data-step="4" hidden tabindex="-1">
    <div class="done-ico">{icon("check")}</div>
    <h2 class="book-h">You're booked!</h2>
    <p>A confirmation email is on its way to you, and our team has your appointment and details. We'll text you before we arrive.</p>
    <div class="sum-card sum-mini"><p class="sum-title">Booked price</p><ul class="sum-lines" data-sum-lines></ul><p class="sum-total"><span>Total</span><strong data-sum-total>$0</strong></p></div>
    <p class="btn-row center"><a class="btn btn-primary" href="index.html">Back to home</a><a class="btn btn-ghost" href="{SMS}">Text us</a></p>
  </div>
</div></section>'''
    page("book.html", "Book TV Mounting Online | North Hollywood TV Mounting",
         "Book TV mounting in North Hollywood online: see your exact price, pick a real open time, and confirm in minutes.",
         b, trail=[("Home", "index.html"), ("Book", "book.html")],
         extra_head='<link rel="preconnect" href="https://assets.calendly.com"><link rel="preconnect" href="https://calendly.com">')


def legal_page(slug, title, h1, sections, desc):
    body = "".join(f"<h2>{e(h)}</h2>" + "".join(f"<p>{p}</p>" for p in ps) for h, ps in sections)
    d = dt.date.fromisoformat(SITE["legal_updated"])
    updated = f"{d:%B} {d.day}, {d.year}"
    b = f'<section class="page-hero page-hero-compact"><div class="wrap"><h1>{e(h1)}</h1><p class="lead">Last updated {updated}</p></div></section>'
    b += f'<section class="section"><div class="wrap narrow legal">{body}</div></section>'
    page(slug, title, desc, b, trail=[("Home", "index.html"), (h1, slug)])


def build_legal():
    contact = f'call or text {PHONE}' + (f' or email <a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a>' if EMAIL else "")
    legal_page("privacy.html", "Privacy Policy | North Hollywood TV Mounting", "Privacy Policy", [
        ("What we collect", ["When you request a quote, send a message or book, we collect what you give us: your name, phone number, email, service address, TV and wall details, and any notes. Our booking calendar also records the time you choose."]),
        ("How we use it", ["We use your information only to quote, schedule and complete your installation, to contact you about your appointment, and to ask for a review after the job. We do not sell or rent your information."]),
        ("Services we use", ["Online booking is handled by Calendly, and website messages are delivered by FormSubmit. If analytics is turned on, Google Analytics collects anonymous usage data such as pages visited. Fonts load from Google Fonts. Each service handles data under its own privacy policy."]),
        ("Text messages and calls", ["If you contact us or book, we may call or text you about your appointment. Reply STOP to any text to opt out of further messages."]),
        ("Cookies", ["This site does not set its own tracking cookies. The booking calendar and analytics (if enabled) may set cookies to work."]),
        ("Your choices", [f"To see, correct or delete the information we have about you, {contact}."]),
        ("Changes", ["We may update this policy. The date at the top shows the latest version."]),
    ], "How North Hollywood TV Mounting collects, uses and protects your information.")
    legal_page("terms.html", "Terms of Service | North Hollywood TV Mounting", "Terms of Service", [
        ("Quotes and prices", ["Prices shown on this site and in the price calculator are for the services and options you select. If the job on site is different from what was booked (for example a different TV size, wall type or extra work), we will tell you the new price and get your OK before starting."]),
        ("Appointments", [f"Appointments are booked through our online calendar or by phone. If you need to reschedule or cancel, please use the link in your confirmation email or {contact} as early as possible."]),
        ("Payment", ["Payment is due when the work is complete. We do not take payment in advance for standard TV mounting."]),
        ("Your TV, mount and wall", ["You are responsible for having the TV and any customer-supplied mount on site and in working condition. We check that the wall and mount are suitable before installing, and may decline to install if the wall or mount cannot safely hold the TV."]),
        ("Scope of work", ["We mount TVs, soundbars and related hardware on the wall surface and install on-wall cord covers. We do not do electrical work, run wiring inside walls, or move outlets."]),
        ("Liability", ["We take care to protect your home and equipment. Please tell us about anything inside the wall we should know about (pipes, wiring, heating) before we drill. We are not responsible for pre-existing damage or for hidden conditions inside walls that we could not reasonably detect."]),
        ("Website", ["Information on this site is provided as-is and may change. These terms are governed by the laws of the State of California."]),
    ], "Terms for quotes, appointments and TV mounting services from North Hollywood TV Mounting.")


def build_404():
    b = '''<section class="page-hero page-hero-compact"><div class="wrap"><h1>Page not found</h1>
<p class="lead">That page doesn't exist. Try one of these instead.</p>
<div class="hero-cta"><a class="btn btn-primary btn-lg" href="index.html">Home</a><a class="btn btn-outline-light btn-lg" href="pricing.html">Pricing</a><a class="btn btn-outline-light btn-lg" href="book.html">Book Now</a></div></div></section>'''
    page("404.html", "Page Not Found | North Hollywood TV Mounting", "Page not found.", b, noindex=True)


# ---------------------------------------------------------------- site files
def site_files():
    today = dt.date.today().isoformat()
    urls = "".join(
        f"<url><loc>{DOMAIN}/{'' if s == 'index.html' else s}</loc><lastmod>{today}</lastmod></url>\n"
        for s, noindex in BUILT if not noindex)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /data/\nDisallow: /tools/\n\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")
    (ROOT / "site.webmanifest").write_text(json.dumps({
        "name": SITE["name"], "short_name": SITE["short_name"], "start_url": "/", "display": "browser",
        "background_color": "#ffffff", "theme_color": "#0b0b0c",
        "icons": [{"src": "assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=2), encoding="utf-8")


def js_config():
    return {
        "calendly": SITE["calendly_url"],
        "phone": SITE["phone_e164"],
        "phoneDisplay": PHONE,
        "leadEndpoint": f"https://formsubmit.co/ajax/{EMAIL}" if EMAIL else "",
        "siteName": SITE["name"],
        "services": {s["id"]: s["title"] for s in SERVICES},
        "sizes": {s["id"]: s["label"] for s in PRICES["tv_sizes"]},
        "walls": {w["id"]: w["label"] for w in PRICES["walls"]},
    }


BUILT = []


def main():
    global LOGO, GALLERY, JS_CONFIG
    LOGO = images.brand_assets()
    GALLERY = gallery_items()
    JS_CONFIG = js_config()
    build_home(); build_tv_mounting(); build_pricing(); build_frame(); build_fireplace(); build_masonry(); build_soundbar()
    build_areas()
    for a in AREA_PAGES:
        build_area_page(a)
    build_reviews(); build_about(); build_contact(); build_faq(); build_book(); build_legal(); build_404()
    site_files()
    print(f"Built {len(BUILT)} pages, {len(GALLERY)} gallery photos, {len(REVIEWS)} reviews.")
    if PLACEHOLDER_DOMAIN:
        print("WARNING: data/site.json 'domain' is still a placeholder. Set it before launch (canonical URLs and sitemap use it).")
    if PLACEHOLDER_EMAIL:
        print("WARNING: data/site.json 'email' is still a placeholder. The contact form shows a call/text message until it is set.")


if __name__ == "__main__":
    main()
