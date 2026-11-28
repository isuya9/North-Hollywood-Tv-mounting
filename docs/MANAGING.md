# Managing the North Hollywood TV Mounting website

This guide is for the owner. You don't need to write code. Every everyday change
(prices, photos, reviews, FAQs, services, areas) is a small edit to one file in
GitHub. The site then rebuilds and goes live by itself.

## How it works

```
You edit a file in GitHub (data/ or photos/)
        ↓
GitHub Action "Build and test site" rebuilds every page, checks links and
wording, and runs the customer-journey tests (about 3 minutes)
        ↓
It commits the rebuilt pages to main
        ↓
Hostinger pulls main and the live site updates
```

If a check fails, the live site is **not** changed. Open the repo's **Actions**
tab, click the red run, and read the error. It usually points to a typo in the
file you edited (for example, a missing comma).

### Editing a file in GitHub

1. Open the repo on github.com and click into the `data` folder.
2. Click the file, then the pencil icon (**Edit this file**).
3. Make your change, click **Commit changes…**, and commit to `main`.

The files are JSON: keep the quotes, colons and commas exactly as they are and
only change the text or numbers between them.

---

## Change prices: `data/prices.json`

Every price on the site comes from this one file: the calculator, the pricing
page, service cards, FAQs, area pages and Google structured data.

```json
{"id": "s75", "label": "65\"–75\"", "price": 120},
```

- Change `price` (a plain number, no `$`).
- Change `label` to rename an option. Keep `\"` for the inch mark.
- **Don't change an `id`**: the copy uses ids like `{{s85}}` to show live prices.

Sections:
- `tv_sizes`: labor by screen size
- `walls`: wall types (0 = included)
- `brackets`: mounts you supply
- `addons`: calculator extras (`requires` means it only unlocks with another add-on)
- `removal`: old-TV removal during an install
- `other_services`: listed on the pricing page only

`note` is the small print under the calculator total.

## Add installation photos: `photos/` (+ optional `data/gallery.json`)

1. In GitHub, open the `photos` folder, then **Add file → Upload files**. Drag in
   JPG/PNG photos (phone photos are fine; the build resizes and converts them to WebP).
2. Commit. The photo appears in the gallery on the home page and the Reviews page.

Use **real job photos only**, and nothing that shows a customer's face, house
number or anything private.

To add a title, description, area or before/after pair, add an entry to
`data/gallery.json`:

```json
[
  {
    "image": "photos/sherman-oaks-85.jpg",
    "before": "photos/sherman-oaks-85-before.jpg",
    "title": "85\" TV above a brick fireplace",
    "caption": "Full-motion mount, cord cover to the console",
    "area": "Sherman Oaks",
    "alt": "85 inch TV mounted above a brick fireplace in Sherman Oaks",
    "hero": true
  }
]
```

- `before` (optional) adds a **Show before** button.
- `area` (optional) also shows the photo on that area's page, if it has one.
- `hero: true` (on one photo only) replaces the drawing at the top of the home page with that photo.
  Pick a wide, bright, sharp shot.

Photos you upload without a `gallery.json` line still show, titled from the file name.

## Add a review: `data/reviews.json`

Only add **real** reviews, copied from Google, with the customer's OK to use their first name.

```json
[
  {"name": "Cody", "area": "Burbank", "rating": 5, "text": "Exact words from the review.", "source": "Google"}
]
```

When at least one review exists, the home page trust strip shows the real average
and count automatically. Area pages show reviews whose `area` matches.

## Edit FAQs: `data/faqs.json`

Each item is `{"q": "question", "a": "answer"}`. In answers you can use live tokens:

| Token | Shows |
|---|---|
| `{{phone}}` | the phone number |
| `{{size_list}}` | every TV size with its price |
| `{{area_list}}` | every service area |
| `{{s42}}`, `{{s85}}`, `{{fixed}}`, `{{full}}`, `{{masonry}}`, `{{cord}}` … | any price, by its `id` in prices.json |

Write `${{masonry}}` to show `$30`. The first six FAQs also appear on the home page.

## Services: `data/services.json`

These are the service cards. `price_label` can use the same tokens (`From ${{s42}}`).
`page` is where **Learn more** goes. The **Book** button presets the calculator for
that service.

## Service areas: `data/areas.json`

- All areas are listed on the Service Areas page and in the footer.
- `"page": true` gives an area its own landing page (`tv-mounting-<slug>.html`).
  Only turn it on when you can write a real `intro` and specific `notes` for that
  area: Google penalizes near-duplicate "doorway" pages.

## Business details: `data/site.json`

| Field | What it does |
|---|---|
| `domain` | **Set before launch.** Full address with https and no slash at the end, e.g. `https://nhtvmounting.com`. Used for canonical URLs, sitemap and Google data. |
| `email` | **Set before launch.** Turns on the contact form and owner booking emails (see below). |
| `phone_display` / `phone_e164` | Phone number shown / used in call and text links |
| `google_maps_url`, `google_review_url` | Google listing and "Leave a review" button. For the review button, use the "Ask for reviews" link from Google Business Profile once you have it. |
| `calendly_url` | The booking calendar |
| `google_analytics_id` | GA4 measurement ID (`G-XXXXXXX`). Leave empty to turn analytics off. |
| `google_site_verification` | Search Console HTML-tag code (only the `content="…"` value) |
| `description` | Business description in the footer, About page and Google data |
| `legal_updated` | Date shown on the Privacy and Terms pages |

---

## Booking: how it works

1. **Get your price.** The customer uses the calculator.
2. **Your details.** First/last name, phone, email, address, TV size, wall, service, notes.
   When the email is set, you get an email right away with the full price breakdown,
   even if they never pick a time.
3. **Choose a time & confirm.** Your live Calendly calendar loads with their details
   already filled in. Only real openings show. When they press **Schedule Event**,
   Calendly emails a confirmation to **them and to you**, and the site shows "You're booked!".

If Calendly can't load, the page shows a direct calendar link and your phone number.

### Calendly settings that matter

- **Event name:** "TV Mounting Install". It shows in confirmation emails, so keep it
  brand-neutral (the calendar is shared with your other business).
- **Invitee questions must stay in this order**, because the site fills them by position:
  1. What are you looking to mount today? (gets the job summary and price)
  2. What's your number? (phone)
  3. What's your address? (address)
  4. How did you find us? (filled with "North Hollywood TV Mounting website", so you can tell
     NH bookings from LA Mount & Tech bookings)
- The embed hides Calendly's left panel because your Calendly profile name is "LA Mount & Tech".
  Calendly's confirmation **emails** still show the profile name. To keep the brands fully separate,
  change it in Calendly → Profile → Name (for example to just your first name).
- Availability, buffer times and how far ahead people can book are set in Calendly, not on the site.

## Contact form email (FormSubmit)

Messages are delivered by formsubmit.co (free). After you set `email` in `site.json`:

1. Submit one test message from the live Contact page.
2. FormSubmit emails you an **activation link**. Click it once.
3. Every message after that arrives in your inbox.

Until the email is set, the form tells visitors to call or text instead.

---

## Go-live checklist

1. **Domain:** buy it on Hostinger and set `domain` in `data/site.json`.
2. **Email:** create the NH email and set `email`, then activate FormSubmit (above).
3. **Hostinger deploy:** in hPanel, go to **Websites → your site → Advanced → Git**, add the
   repository `https://github.com/isuya9/North-Hollywood-Tv-mounting`, branch `main`,
   install path `public_html` (empty). Turn on **Auto deployment** and add the webhook URL
   Hostinger shows to the GitHub repo (**Settings → Webhooks**).
4. **HTTPS:** in hPanel, go to **Security → SSL** and install the free SSL. `.htaccess` already
   forces https.
5. **Google Search Console:** add the domain property, verify it (DNS, or put the HTML-tag code in
   `google_site_verification`), then submit `https://<your-domain>/sitemap.xml`.
6. **Google Analytics (optional):** create a GA4 property and set `google_analytics_id`.
   The site sends events for calls, texts, quotes, booking steps, leads and confirmed bookings.
7. **Google Business Profile:** set the website link to the new domain.
8. Book a test appointment end to end on your phone, then cancel it in Calendly.

---

## For developers

```bash
pip install Pillow
python3 tools/build.py          # build pages into the repo root
python3 tools/check_site.py     # links, titles, descriptions, H1s, JSON-LD, banned wording
npm install --no-save playwright && npx playwright install chromium
node --test tests/journey.test.mjs   # full customer journey in Chromium
python3 -m http.server 8000     # preview at http://localhost:8000
```

- `tools/build.py`: all page templates and copy; reads `data/`.
- `tools/images.py`: logo, favicons, social image and gallery photo processing.
- `assets/site.css`, `assets/site.js`: hand-written, with no frameworks.
- Generated files in the root (`*.html`, `sitemap.xml`, `robots.txt`, `site.webmanifest`,
  `favicon.ico`, `assets/img/`, `assets/gallery/`) are rebuilt on every run. Don't edit them by hand.
- `tools/check_site.py` fails the build if the copy calls the business licensed or insured,
  claims guarantees or invented counts, or mentions in-wall work. Keep it that way.
