# North Hollywood TV Mounting: website

Static, fast, mobile-first website for North Hollywood TV Mounting. It has an
interactive price calculator, 3-step online booking (live Calendly
availability), a contact form, a gallery with before/after photos, reviews,
service-area pages and full local SEO.

- **Owner guide** (prices, photos, reviews, FAQs, go-live checklist): [docs/MANAGING.md](docs/MANAGING.md)
- **Edit content in:** `data/*.json` and `photos/`. Every edit rebuilds and redeploys automatically.
- **Build:** `python3 tools/build.py` · **Check:** `python3 tools/check_site.py` · **Test:** `node --test tests/journey.test.mjs`

## Pages

Home · TV Mounting · Pricing · Samsung Frame · Above Fireplace · Brick & Concrete ·
Soundbar · Service Areas (+ Studio City, Sherman Oaks, Burbank, Valley Village,
Toluca Lake, Van Nuys) · Reviews · About · Contact · FAQ · Book · Privacy · Terms · 404

## Before launch

`domain` and `email` in `data/site.json` are placeholders. The build prints a
warning until they're set. See the go-live checklist in the owner guide.
