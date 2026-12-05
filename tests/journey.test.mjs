// End-to-end customer journey tests (real Chromium via Playwright).
//   python3 tools/build.py && node --test tests/
// Calendly and FormSubmit are stubbed, so no real bookings or emails happen.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, cpSync, writeFileSync, rmSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

let browser, servers = [], BASE, FIX_BASE, fixtureDir;

function serve(dir, port) {
  const p = spawn("python3", ["-m", "http.server", String(port), "--bind", "127.0.0.1"], { cwd: dir, stdio: "ignore" });
  servers.push(p);
  return `http://127.0.0.1:${port}`;
}
async function waitUp(url) {
  for (let i = 0; i < 50; i++) { try { const r = await fetch(url); if (r.ok) return; } catch {} await new Promise(r => setTimeout(r, 100)); }
  throw new Error("server did not start: " + url);
}

// A stand-in for Calendly's widget.js that records what the site sends it.
const CALENDLY_STUB = `window.Calendly={initInlineWidget:function(o){window.__calendly=o;var d=document.createElement('div');d.id='fake-calendly';d.textContent='calendar loaded';o.parentElement.appendChild(d);}};`;

async function newPage(opts = {}) {
  const ctx = await browser.newContext(opts.device ? { ...devices[opts.device] } : { viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.posts = [];
  await page.route(/^https?:\/\/(?!127\.0\.0\.1)/, route => {
    const url = route.request().url();
    if (url.includes("assets.calendly.com") && url.endsWith("widget.js")) {
      if (opts.calendlyDown) return route.abort();
      return route.fulfill({ contentType: "application/javascript", body: CALENDLY_STUB });
    }
    if (url.includes("formsubmit.co")) {
      page.posts.push({ url, body: JSON.parse(route.request().postData() || "{}") });
      return opts.formFail ? route.fulfill({ status: 500, body: "{}" }) : route.fulfill({ contentType: "application/json", body: '{"success":"true"}' });
    }
    return route.fulfill({ status: 204, body: "" }); // fonts, analytics: not needed offline
  });
  page.errors = errors;
  return page;
}
const total = page => page.locator("#calc [data-sum-total]").first().textContent();

before(async () => {
  BASE = serve(ROOT, 8931);
  // Second copy of the site with a sample photo + review, to test gallery and reviews.
  fixtureDir = mkdtempSync(join(tmpdir(), "nhsite-"));
  cpSync(ROOT, fixtureDir, { recursive: true, filter: s => !s.includes("/.git") && !s.includes("node_modules") });
  // only the sample photos below, not the real ones
  for (const d of ["photos", "assets/gallery"]) { rmSync(join(fixtureDir, d), { recursive: true, force: true }); mkdirSync(join(fixtureDir, d)); }
  execFileSync("python3", ["-c", `
from PIL import Image, ImageDraw
for n,c in (("living-room",(40,40,48)),("living-room-before",(200,190,170))):
    im=Image.new("RGB",(1200,900),c); ImageDraw.Draw(im).rectangle((300,200,900,560),fill=(10,10,10)); im.save("photos/"+n+".jpg")
`], { cwd: fixtureDir });
  writeFileSync(join(fixtureDir, "data/gallery.json"), JSON.stringify([{ image: "photos/living-room.jpg", before: "photos/living-room-before.jpg", title: "75 inch TV over fireplace", caption: "Full-motion mount on brick", area: "Studio City" }]));
  writeFileSync(join(fixtureDir, "data/reviews.json"), JSON.stringify([{ name: "Test", area: "Burbank", rating: 5, text: "Fixture review text.", source: "Google" }]));
  execFileSync("python3", ["tools/build.py"], { cwd: fixtureDir });
  FIX_BASE = serve(fixtureDir, 8932);
  await Promise.all([waitUp(BASE), waitUp(FIX_BASE)]);
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  servers.forEach(s => s.kill());
  if (fixtureDir) rmSync(fixtureDir, { recursive: true, force: true });
});

test("every internal link on every page works, with no script errors", async () => {
  const page = await newPage();
  const seen = new Set(), queue = ["/index.html"];
  while (queue.length) {
    const path = queue.shift();
    if (seen.has(path)) continue;
    seen.add(path);
    const res = await page.goto(BASE + path);
    assert.equal(res.status(), 200, `${path} returned ${res.status()}`);
    const hrefs = await page.$$eval("a[href]", as => as.map(a => a.getAttribute("href")));
    for (const h of hrefs) {
      if (/^(https?:|tel:|sms:|mailto:|#)/.test(h)) continue;
      const clean = "/" + h.split("#")[0].split("?")[0];
      if (clean !== "/" && !seen.has(clean)) queue.push(clean);
    }
  }
  assert.ok(seen.size >= 21, `crawled only ${seen.size} pages`);
  assert.deepEqual(page.errors, []);
});

test("header nav has the required links and a Book Now button", async () => {
  const page = await newPage();
  await page.goto(BASE + "/index.html");
  const labels = await page.$$eval(".main-nav ul a", as => as.map(a => a.textContent.trim()));
  assert.deepEqual(labels, ["Home", "TV Mounting", "Pricing", "Service Areas", "Reviews", "Contact"]);
  assert.equal(await page.locator(".site-header .btn-book").getAttribute("href"), "book.html");
  assert.equal(await page.locator(".hero-call").getAttribute("href"), "tel:+17473234860");
});

test("price calculator updates live and carries the quote into booking", async () => {
  const page = await newPage();
  await page.goto(BASE + "/index.html");
  assert.equal(await total(page), "$160"); // 65-75" $120 + fixed mount $40
  await page.click('#calc label:has(input[name="size"][value="s85"])');
  await page.click('#calc label:has(input[name="wall"][value="masonry"])');
  await page.click('#calc label:has(input[name="mount"][value="full"])');
  assert.equal(await page.locator('#calc input[value="sbmount"]').isDisabled(), true, "soundbar mount needs soundbar mounting first");
  await page.click('#calc label:has(input[name="addon"][value="soundbar"])');
  await page.click('#calc label:has(input[name="addon"][value="sbmount"])');
  await page.selectOption("#calc select[name=removal]", "r65");
  // 150 + 30 + 50 + 40 + 30 + 40
  assert.equal(await total(page), "$340");
  const lines = await page.locator("#calc [data-sum-lines] li").count();
  assert.equal(lines, 6);
  // "I have my own mount" removes the mount charge and hides the mount type step
  await page.click('#calc label:has(input[name="needmount"][value="no"])');
  assert.equal(await total(page), "$290");
  assert.equal(await page.locator("#mount-type").isHidden(), true);
  await page.click('#calc label:has(input[name="needmount"][value="yes"])');
  assert.equal(await total(page), "$340");
  const sms = await page.locator("#calc-text").getAttribute("href");
  assert.match(decodeURIComponent(sms), /Total \$340/);
  await page.click("#calc-go");
  await page.waitForURL(/book\.html\?/);
  assert.equal(await total(page), "$340", "booking page restores the same quote");
  assert.deepEqual(page.errors, []);
});

test("full booking: price -> details -> live calendar (prefilled) -> confirmed", async () => {
  const page = await newPage();
  await page.goto(BASE + "/book.html?size=s100&wall=drywall&mount=fixed&add=cord");
  assert.equal(await total(page), "$245"); // 175 + 40 + 30
  await page.click('[data-step="1"] [data-step-next="2"]');
  assert.equal(await page.locator('[data-step="2"]').isVisible(), true);
  assert.equal(await page.locator("#b-size").inputValue(), "s100");

  // empty submit shows field errors and stays on step 2
  await page.click('#details-form button[type="submit"]');
  assert.ok(await page.locator(".field-err").count() >= 5);
  assert.equal(await page.locator('[data-step="3"]').isHidden(), true);

  await page.fill("#b-first", "Jamie");
  await page.fill("#b-last", "Rivera");
  await page.fill("#b-phone", "(818) 555-0142");
  await page.fill("#b-email", "not-an-email");
  await page.fill("#b-address", "123 Test St, North Hollywood, CA 91601");
  await page.selectOption("#b-service", "Large TV Mounting");
  await page.fill("#b-details", "Gate code 1234");
  await page.click('#details-form button[type="submit"]');
  assert.equal(await page.locator("#b-email-err").textContent(), "Please enter a valid email.");
  await page.fill("#b-email", "jamie@example.com");
  await page.click('#details-form button[type="submit"]');

  await page.waitForSelector("#fake-calendly");
  const cal = await page.evaluate(() => ({ url: window.__calendly.url, prefill: window.__calendly.prefill }));
  assert.match(cal.url, /^https:\/\/calendly\.com\/suyacryptoking\/30min\?/);
  assert.match(cal.url, /hide_event_type_details=1/, "host panel (shared calendar profile name) is hidden");
  assert.equal(cal.prefill.customAnswers.a4, "North Hollywood TV Mounting website");
  assert.equal(cal.prefill.name, "Jamie Rivera");
  assert.equal(cal.prefill.email, "jamie@example.com");
  assert.equal(cal.prefill.customAnswers.a2, "(818) 555-0142");
  assert.equal(cal.prefill.customAnswers.a3, "123 Test St, North Hollywood, CA 91601");
  assert.match(cal.prefill.customAnswers.a1, /86"–100"/);
  assert.match(cal.prefill.customAnswers.a1, /Quoted \$245/);
  assert.match(cal.prefill.customAnswers.a1, /Gate code 1234/);
  assert.match(await page.locator("#cal-direct").getAttribute("href"), /name=Jamie\+Rivera/);

  // Calendly tells the page the booking went through
  await page.evaluate(() => window.postMessage({ event: "calendly.event_scheduled", payload: {} }, "*"));
  await page.waitForSelector('[data-step="4"]:not([hidden])');
  assert.match(await page.locator('[data-step="4"]').textContent(), /You're booked!/);
  assert.equal(await page.locator('[data-step="4"] [data-sum-total]').textContent(), "$245");
  const names = await page.evaluate(() => window.nhEvents.map(e => e.name));
  assert.ok(names.includes("generate_lead") && names.includes("booking_confirmed"));
  assert.deepEqual(page.errors, []);
});

test("booking shows a fallback (link + phone) if the calendar can't load", async () => {
  const page = await newPage({ calendlyDown: true });
  await page.goto(BASE + "/book.html");
  await page.click('[data-step="1"] [data-step-next="2"]');
  await page.fill("#b-first", "A"); await page.fill("#b-last", "B");
  await page.fill("#b-phone", "8185550100"); await page.fill("#b-email", "a@b.co"); await page.fill("#b-address", "1 Main St");
  await page.click('#details-form button[type="submit"]');
  await page.waitForSelector(".cal-fallback:not([hidden])");
  assert.match(await page.locator(".cal-fallback").textContent(), /\(747\) 323-4860/);
});

test("service Book buttons preset the calculator", async () => {
  const page = await newPage();
  await page.goto(BASE + "/book.html?service=fullmotion");
  assert.equal(await page.locator('#calc input[name="mount"][value="full"]').isChecked(), true);
  assert.equal(await page.locator("#b-service").inputValue(), "Full-Motion Mounts");
});

test("contact form: validation, not-configured message, success and failure", async () => {
  const page = await newPage();
  await page.goto(BASE + "/contact.html");
  await page.click('#contact-form button[type="submit"]');
  assert.ok(await page.locator("#contact-form .field-err").count() >= 6);
  await page.fill("#c-first", "Sam"); await page.fill("#c-last", "Lee");
  await page.fill("#c-phone", "818-555-0199"); await page.fill("#c-email", "sam@example.com");
  await page.selectOption("#c-service", "Soundbar Mounting");
  await page.fill("#c-address", "1 Main St, Burbank"); await page.fill("#c-details", "65 inch + soundbar");
  const configured = await page.locator("#contact-form").getAttribute("data-endpoint");
  if (!configured) {
    await page.click('#contact-form button[type="submit"]');
    await page.waitForSelector("#contact-form .form-msg.err");
    assert.match(await page.locator("#contact-form .form-msg").innerHTML(), /tel:\+17473234860/);
    await page.evaluate(() => document.querySelector("#contact-form").setAttribute("data-endpoint", "https://formsubmit.co/ajax/test@example.com"));
  }
  await page.click('#contact-form button[type="submit"]');
  await page.waitForSelector("#contact-form .form-msg.ok");
  assert.match(await page.locator("#contact-form .form-msg").textContent(), /Thanks, Sam!/);
  assert.equal(page.posts.at(-1).body.service, "Soundbar Mounting");
  assert.equal(page.posts.at(-1).body.first_name, "Sam");

  const bad = await newPage({ formFail: true });
  await bad.goto(BASE + "/contact.html");
  await bad.evaluate(() => document.querySelector("#contact-form").setAttribute("data-endpoint", "https://formsubmit.co/ajax/test@example.com"));
  await bad.fill("#c-first", "Sam"); await bad.fill("#c-last", "Lee"); await bad.fill("#c-phone", "8185550199");
  await bad.fill("#c-email", "sam@example.com"); await bad.selectOption("#c-service", "Other");
  await bad.fill("#c-address", "1 Main"); await bad.fill("#c-details", "x");
  await bad.click('#contact-form button[type="submit"]');
  await bad.waitForSelector("#contact-form .form-msg.err");
  assert.match(await bad.locator("#contact-form .form-msg").textContent(), /didn't go through/);
});

test("FAQ items expand and collapse", async () => {
  const page = await newPage();
  await page.goto(BASE + "/faq.html");
  const second = page.locator(".faq-item").nth(1);
  assert.equal(await second.getAttribute("open"), null);
  await second.locator("summary").click();
  assert.notEqual(await second.getAttribute("open"), null);
  assert.equal(await page.locator(".faq-item").count(), 10);
});

test("mobile: menu opens, quick-contact bar shows, no sideways scrolling", async () => {
  const page = await newPage({ device: "iPhone 13" });
  for (const p of ["index.html", "pricing.html", "book.html", "contact.html", "tv-mounting-burbank.html", "service-areas.html", "faq.html"]) {
    await page.goto(`${BASE}/${p}`);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(overflow <= 0, `${p} scrolls sideways by ${overflow}px`);
  }
  await page.goto(BASE + "/index.html");
  assert.equal(await page.locator(".mobile-bar").isVisible(), true);
  assert.equal(await page.locator(".main-nav").isVisible(), false);
  await page.click(".nav-toggle");
  await page.waitForFunction(() => getComputedStyle(document.querySelector(".main-nav")).visibility === "visible");
  assert.equal(await page.locator(".nav-toggle").getAttribute("aria-expanded"), "true");
  await page.click('.main-nav a:has-text("Pricing")');
  await page.waitForURL(/pricing\.html/);
  assert.deepEqual(page.errors, []);
});

test("gallery: photos show, lightbox opens, before/after toggles (fixture build)", async () => {
  const page = await newPage();
  await page.goto(FIX_BASE + "/index.html");
  assert.equal(await page.locator(".g-card").count(), 1, "the before photo is paired, not shown separately");
  await page.click(".g-toggle");
  assert.match(await page.locator(".g-card img").getAttribute("src"), /living-room-before\.webp/);
  await page.click(".g-open");
  assert.equal(await page.locator(".lightbox").isVisible(), true);
  assert.match(await page.locator(".lightbox figcaption").textContent(), /75 inch TV over fireplace/);
  await page.keyboard.press("Escape");
  assert.equal(await page.locator(".lightbox").isHidden(), true);
  // area page shows that area's photo; review shows with stars
  await page.goto(FIX_BASE + "/tv-mounting-studio-city.html");
  assert.equal(await page.locator(".g-card").count(), 1);
  await page.goto(FIX_BASE + "/reviews.html");
  assert.match(await page.locator(".review").first().textContent(), /Fixture review text/);
  assert.equal(await page.locator(".trust-row").count(), 0); // trust strip lives on the home page only
  await page.goto(FIX_BASE + "/index.html");
  assert.match(await page.locator(".trust-row li").first().textContent(), /5\.0-star Google reviews/);
  assert.deepEqual(page.errors, []);
});

test("real site makes no rating claims while there are no reviews", async () => {
  const page = await newPage();
  await page.goto(BASE + "/index.html");
  const html = await page.content();
  assert.doesNotMatch(html, /aggregateRating|\d\.\d-star/);
  assert.equal(await page.locator(".review").count(), 0);
});
