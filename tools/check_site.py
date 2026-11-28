#!/usr/bin/env python3
"""Check the built site: broken links, SEO basics, structured data, honest copy.

    python3 tools/check_site.py          (exits 1 if anything fails)
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANNED = [r"\blicensed\b", r"\binsured\b", r"\bbonded\b", r"\bguarantee", r"\bwarranty\b", r"LA Mount", r"lamounttech",
          r"424[-) .]*217[- .]*7389", r"in-wall", r"\b\d{2,}\+? (?:happy |satisfied )?customers\b", r"\b\d{2,}\+? installs?\b"]
# Allowed phrases that contain a banned word on purpose.
ALLOWED = ["run wiring inside walls", "We do not run wires inside the wall"]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.h1, self.imgs, self.ld = [], set(), 0, [], []
        self.title = self.desc = self.canonical = None
        self._in, self._buf = None, ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in ("link", "script", "img", "source") and (a.get("href") or a.get("src") or a.get("srcset")):
            if tag == "link" and a.get("rel") in ("preconnect", "canonical"):
                pass
            else:
                self.links.append(a.get("href") or a.get("src") or a.get("srcset").split()[0])
        if tag == "h1":
            self.h1 += 1
        if tag == "img":
            self.imgs.append(a)
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag in ("title",) or (tag == "script" and a.get("type") == "application/ld+json"):
            self._in, self._buf = tag, ""

    def handle_data(self, data):
        if self._in:
            self._buf += data

    def handle_endtag(self, tag):
        if self._in and tag == self._in:
            if tag == "title":
                self.title = self._buf.strip()
            else:
                self.ld.append(self._buf)
            self._in = None


def visible_text(html):
    html = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def main():
    pages = sorted(ROOT.glob("*.html"))
    errors, titles, descs = [], {}, {}
    parsed = {}
    for p in pages:
        html = p.read_text(encoding="utf-8")
        pg = Page(); pg.feed(html); parsed[p.name] = (pg, html)
    for name, (pg, html) in parsed.items():
        where = name
        if not pg.title:
            errors.append(f"{where}: missing <title>")
        elif len(pg.title) > 70:
            errors.append(f"{where}: title is {len(pg.title)} chars (keep under 70)")
        if not pg.desc:
            errors.append(f"{where}: missing meta description")
        elif not 50 <= len(pg.desc) <= 170 and name != "404.html":
            errors.append(f"{where}: meta description is {len(pg.desc)} chars (aim for 50-170)")
        if pg.h1 != 1:
            errors.append(f"{where}: has {pg.h1} <h1> tags (need exactly 1)")
        if not pg.canonical:
            errors.append(f"{where}: missing canonical")
        for img in pg.imgs:
            if "alt" not in img:
                errors.append(f"{where}: <img src={img.get('src')}> has no alt")
        for raw in pg.ld:
            try:
                json.loads(raw)
            except ValueError as ex:
                errors.append(f"{where}: invalid JSON-LD ({ex})")
        if name != "404.html":
            titles.setdefault(pg.title, []).append(name)
            descs.setdefault(pg.desc, []).append(name)
        for href in pg.links:
            if re.match(r"^(https?:|tel:|sms:|mailto:|data:|//)", href):
                continue
            path, _, frag = href.partition("#")
            path = path.split("?")[0]
            target = name if not path else path
            if path and not (ROOT / path).exists():
                errors.append(f"{where}: broken link {href}")
            elif frag and target.endswith(".html") and target in parsed and frag not in parsed[target][0].ids:
                errors.append(f"{where}: link {href} points to missing #{frag}")
        text = visible_text(html)
        for pat in BANNED:
            for m in re.finditer(pat, text, flags=re.I):
                ctx = text[max(0, m.start() - 60): m.end() + 60]
                if not any(a in ctx for a in ALLOWED):
                    errors.append(f"{where}: banned wording '{m.group(0)}' in: ...{' '.join(ctx.split())}...")
        if "{{" in text:
            errors.append(f"{where}: unfilled {{{{token}}}} in page text")
    for t, names in titles.items():
        if len(names) > 1:
            errors.append(f"duplicate title on {names}")
    for d, names in descs.items():
        if len(names) > 1:
            errors.append(f"duplicate meta description on {names}")
    sitemap = (ROOT / "sitemap.xml").read_text()
    for name in parsed:
        if name != "404.html" and (f"/{name}<" not in sitemap and not (name == "index.html" and "/</loc>" in sitemap)):
            errors.append(f"sitemap.xml is missing {name}")
    for e in errors:
        print("FAIL", e)
    print(f"Checked {len(pages)} pages: {'OK' if not errors else str(len(errors)) + ' problem(s)'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
