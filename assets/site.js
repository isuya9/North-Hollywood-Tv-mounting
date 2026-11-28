/* North Hollywood TV Mounting — site behavior. No dependencies. */
(function () {
  "use strict";
  var NH = window.NH || {};
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var money = function (n) { return "$" + Number(n).toLocaleString("en-US"); };

  /* ---------- analytics (no-op unless GA is configured) ---------- */
  function track(name, params) {
    try { if (typeof window.gtag === "function") window.gtag("event", name, params || {}); } catch (e) { /* ignore */ }
    (window.nhEvents = window.nhEvents || []).push({ name: name, params: params || {} });
  }
  document.addEventListener("click", function (ev) {
    var el = ev.target.closest && ev.target.closest("[data-track]");
    if (el) track(el.getAttribute("data-track"), { link: el.getAttribute("href") || "", page: location.pathname });
  });

  /* ---------- mobile nav ---------- */
  var toggle = $(".nav-toggle");
  if (toggle) {
    var setNav = function (open) {
      document.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    };
    toggle.addEventListener("click", function () { setNav(!document.body.classList.contains("nav-open")); });
    $$(".main-nav a").forEach(function (a) { a.addEventListener("click", function () { setNav(false); }); });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && document.body.classList.contains("nav-open")) { setNav(false); toggle.focus(); } });
  }

  /* ---------- price calculator ---------- */
  function Calc(form) {
    this.form = form;
    this.mode = form.getAttribute("data-mode");
    var self = this;
    form.addEventListener("change", function () { self.update(); });
    this.restore();
    this.update();
  }
  Calc.prototype.val = function (name) {
    var el = this.form.querySelector('[name="' + name + '"]:checked') || this.form.querySelector('select[name="' + name + '"]');
    return el;
  };
  Calc.prototype.state = function () {
    var f = this.form, size = this.val("size"), wall = this.val("wall"), need = this.val("needmount"), mount = this.val("mount"), rm = f.querySelector('select[name="removal"]');
    var adds = $$('input[name="addon"]:checked', f).filter(function (a) { return !a.disabled; });
    var lines = [];
    lines.push({ label: "TV mounting, " + size.getAttribute("data-label"), price: +size.getAttribute("data-price") });
    if (+wall.getAttribute("data-price")) lines.push({ label: wall.getAttribute("data-label") + " wall", price: +wall.getAttribute("data-price") });
    var needMount = need && need.value === "yes";
    if (needMount && mount) lines.push({ label: mount.getAttribute("data-label") + " (we supply)", price: +mount.getAttribute("data-price") });
    adds.forEach(function (a) { lines.push({ label: a.getAttribute("data-label"), price: +a.getAttribute("data-price") }); });
    var rmOpt = rm.options[rm.selectedIndex];
    if (+rmOpt.getAttribute("data-price")) lines.push({ label: rmOpt.getAttribute("data-label"), price: +rmOpt.getAttribute("data-price") });
    var total = lines.reduce(function (s, l) { return s + l.price; }, 0);
    return {
      size: size.value, wall: wall.value, mount: needMount && mount ? mount.value : "own",
      add: adds.map(function (a) { return a.value; }), rm: rm.value, lines: lines, total: total,
      sizeLabel: size.getAttribute("data-label"), wallLabel: wall.getAttribute("data-label"),
      mountLabel: needMount && mount ? mount.getAttribute("data-label") : "Customer's own mount"
    };
  };
  Calc.prototype.update = function () {
    var f = this.form;
    var need = this.val("needmount");
    var mt = $("#mount-type", f);
    var needMount = need && need.value === "yes";
    if (mt) { mt.hidden = !needMount; $$("input", mt).forEach(function (i) { i.disabled = !needMount; }); }
    // add-ons that depend on another add-on (e.g. soundbar mount needs soundbar mounting)
    $$("input[data-requires]", f).forEach(function (inp) {
      var req = f.querySelector('input[name="addon"][value="' + inp.getAttribute("data-requires") + '"]');
      var on = req && req.checked;
      inp.disabled = !on;
      if (!on) inp.checked = false;
      var lab = inp.closest(".opt"); if (lab) lab.setAttribute("data-locked", on ? "false" : "true");
    });
    var s = this.state();
    Calc.current = s;
    var html = s.lines.map(function (l) { return "<li><span>" + esc(l.label) + "</span><span>" + money(l.price) + "</span></li>"; }).join("");
    $$("[data-sum-lines]").forEach(function (ul) { ul.innerHTML = html; });
    $$("[data-sum-total]").forEach(function (el) { el.textContent = money(s.total); });
    var q = this.query(s);
    var go = $("#calc-go", f); if (go) go.href = "book.html?" + q;
    var txt = $("#calc-text", f);
    if (txt) {
      var body = "Hi! I'd like to book TV mounting: " + s.lines.map(function (l) { return l.label + " " + money(l.price); }).join(", ") + ". Total " + money(s.total) + ".";
      txt.href = "sms:" + NH.phone + "?&body=" + encodeURIComponent(body);
    }
    try { sessionStorage.setItem("nh_calc", q); } catch (e) { /* private mode */ }
    if (this.mode === "book") syncDetailsFromCalc(s);
  };
  Calc.prototype.query = function (s) {
    var p = new URLSearchParams();
    p.set("size", s.size); p.set("wall", s.wall); p.set("mount", s.mount);
    if (s.add.length) p.set("add", s.add.join(","));
    if (s.rm !== "none") p.set("rm", s.rm);
    return p.toString();
  };
  Calc.prototype.restore = function () {
    var q = location.search.slice(1);
    if (!/size=/.test(q)) { try { q = sessionStorage.getItem("nh_calc") || ""; } catch (e) { q = ""; } }
    if (!q) return;
    var p = new URLSearchParams(q), f = this.form;
    var pick = function (name, v) { var el = v && f.querySelector('input[name="' + name + '"][value="' + cssEsc(v) + '"]'); if (el) el.checked = true; };
    pick("size", p.get("size")); pick("wall", p.get("wall"));
    var m = p.get("mount");
    if (m === "own") pick("needmount", "no");
    else if (m) { pick("needmount", "yes"); pick("mount", m); }
    (p.get("add") || "").split(",").forEach(function (a) { var el = a && f.querySelector('input[name="addon"][value="' + cssEsc(a) + '"]'); if (el) el.checked = true; });
    var rm = f.querySelector('select[name="removal"]');
    if (rm && p.get("rm") && rm.querySelector('option[value="' + cssEsc(p.get("rm")) + '"]')) rm.value = p.get("rm");
  };
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function cssEsc(s) { return String(s).replace(/[^a-zA-Z0-9_-]/g, ""); }

  var calcForm = $("#calc");
  var calc = calcForm ? new Calc(calcForm) : null;

  /* ---------- form helpers ---------- */
  var PHONE_RE = /^\D*(\d\D*){10,11}$/;
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  function validate(form) {
    var ok = true, first = null;
    $$(".field", form).forEach(function (f) { f.classList.remove("has-error"); var m = $(".field-err", f); if (m) m.remove(); });
    $$("[required]", form).forEach(function (el) {
      var v = (el.value || "").trim(), msg = "";
      if (!v) msg = "Please fill this in.";
      else if (el.type === "email" && !EMAIL_RE.test(v)) msg = "Please enter a valid email.";
      else if (el.type === "tel" && !PHONE_RE.test(v)) msg = "Please enter a 10-digit phone number.";
      if (msg) {
        ok = false;
        var field = el.closest(".field");
        if (field) {
          field.classList.add("has-error");
          var s = document.createElement("span"); s.className = "field-err"; s.id = el.id + "-err"; s.textContent = msg; field.appendChild(s);
          el.setAttribute("aria-describedby", s.id); el.setAttribute("aria-invalid", "true");
        }
        if (!first) first = el;
      } else { el.removeAttribute("aria-invalid"); }
    });
    if (first) first.focus();
    return ok;
  }
  function showMsg(el, kind, html) { el.hidden = false; el.className = "form-msg " + kind; el.innerHTML = html; }
  function formData(form) {
    var data = {};
    $$("input, select, textarea", form).forEach(function (el) { if (el.name && !(el.type === "checkbox" && !el.checked)) data[el.name] = el.value; });
    return data;
  }
  function post(endpoint, data) {
    return fetch(endpoint, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(data) })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json().catch(function () { return {}; }); })
      .then(function (j) { if (j && (j.success === false || j.success === "false")) throw new Error(j.message || "Rejected"); return j; });
  }
  var fallback = function () {
    return 'Please call or text <a href="tel:' + NH.phone + '">' + NH.phoneDisplay + '</a> and we\'ll get back to you right away.';
  };

  /* ---------- contact form ---------- */
  var cf = $("#contact-form");
  if (cf) {
    cf.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var msg = $(".form-msg", cf);
      msg.hidden = true;
      if (!validate(cf)) return;
      var data = formData(cf);
      if (data._honey) return;
      var endpoint = cf.getAttribute("data-endpoint");
      if (!endpoint) { showMsg(msg, "err", "Sorry, online messages aren't switched on yet. " + fallback()); return; }
      var btn = $('button[type="submit"]', cf); btn.disabled = true; btn.textContent = "Sending...";
      post(endpoint, data).then(function () {
        showMsg(msg, "ok", "<strong>Thanks, " + esc(data.first_name) + "!</strong> Your message was sent. We'll reply soon, usually within a few hours.");
        cf.reset(); track("generate_lead", { form: "contact" });
      }).catch(function () {
        showMsg(msg, "err", "Sorry, your message didn't go through. " + fallback());
      }).then(function () { btn.disabled = false; btn.textContent = "Send message"; });
    });
  }

  /* ---------- booking wizard ---------- */
  var booking = $("#booking");
  var details = null;
  function syncDetailsFromCalc(s) {
    var size = $("#b-size"), wall = $("#b-wall");
    if (size) size.value = s.size;
    if (wall) wall.value = s.wall;
  }
  function goStep(n) {
    $$(".book-panel").forEach(function (p) { p.hidden = p.getAttribute("data-step") !== String(n); });
    $$("[data-step-ind]").forEach(function (li) {
      var i = +li.getAttribute("data-step-ind");
      li.classList.toggle("is-active", i === n); li.classList.toggle("is-done", i < n);
      if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    });
    var top = $("#booking"); if (top) top.scrollIntoView({ block: "start" });
    var h = $('.book-panel[data-step="' + n + '"] .book-h'); if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: true }); }
    track("booking_step", { step: n });
    if (n === 3) loadCalendly();
  }
  function summary(s, d) {
    var svc = (NH.services && NH.services[d.service]) || d.service;
    var parts = [svc, "TV " + (NH.sizes[d.tv_size] || s.sizeLabel), (NH.walls[d.wall] || s.wallLabel) + " wall", s.mountLabel];
    s.lines.slice(1).forEach(function (l) { if (!/wall$|we supply/.test(l.label)) parts.push(l.label); });
    var text = parts.join(" · ") + " · Quoted " + money(s.total);
    if (d.details) text += " · Notes: " + d.details;
    return text;
  }
  if (booking) {
    var svcParam = new URLSearchParams(location.search).get("service");
    var svcSel = $("#b-service");
    if (svcSel && svcParam && NH.services && NH.services[svcParam]) svcSel.value = NH.services[svcParam];
    // Service pages pass ?service=...; preset obvious calculator options for them.
    if (calc && svcParam) {
      var preset = { fullmotion: ["needmount", "yes", "mount", "full"], masonry: ["wall", "masonry"], soundbar: ["addon", "soundbar"], cords: ["addon", "cord"], large: ["size", "s85"] }[svcParam];
      if (preset) {
        for (var i = 0; i < preset.length; i += 2) { var el = calcForm.querySelector('[name="' + preset[i] + '"][value="' + preset[i + 1] + '"]'); if (el) el.checked = true; }
        calc.update();
      }
    }
    $$("[data-step-next]").forEach(function (b) { b.addEventListener("click", function () { goStep(+b.getAttribute("data-step-next")); }); });
    var df = $("#details-form");
    df.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (!validate(df)) return;
      details = formData(df);
      // keep the calculator in sync if the customer changed size or wall here
      var sz = calcForm.querySelector('input[name="size"][value="' + cssEsc(details.tv_size) + '"]'); if (sz) sz.checked = true;
      var wl = calcForm.querySelector('input[name="wall"][value="' + cssEsc(details.wall) + '"]'); if (wl) wl.checked = true;
      calc.update();
      details.summary = summary(Calc.current, details);
      try { sessionStorage.setItem("nh_details", JSON.stringify(details)); } catch (e) { /* ignore */ }
      if (NH.leadEndpoint) {
        // Owner gets the full quote right away, even before a time is picked.
        post(NH.leadEndpoint, {
          _subject: "Booking started - " + details.first_name + " " + details.last_name + " - " + money(Calc.current.total),
          _template: "table", _captcha: "false",
          name: details.first_name + " " + details.last_name, phone: details.phone, email: details.email, address: details.address,
          tv_size: NH.sizes[details.tv_size], wall: NH.walls[details.wall], service: details.service,
          price_breakdown: Calc.current.lines.map(function (l) { return l.label + " " + money(l.price); }).join("; "),
          total: money(Calc.current.total), details: details.details || "", status: "Choosing a time in the calendar"
        }).catch(function () { /* booking continues through the calendar either way */ });
      }
      track("generate_lead", { form: "booking", value: Calc.current.total });
      goStep(3);
    });
    var restoreDetails = function () {
      try {
        var saved = JSON.parse(sessionStorage.getItem("nh_details") || "null");
        if (saved) ["first_name", "last_name", "phone", "email", "address", "details"].forEach(function (k) { var el = df.querySelector('[name="' + k + '"]'); if (el && saved[k] && !el.value) el.value = saved[k]; });
      } catch (e) { /* ignore */ }
    };
    restoreDetails();
  }

  var calendlyLoaded = false;
  function calendlyUrl() {
    var u = NH.calendly;
    return u + (u.indexOf("?") > -1 ? "&" : "?") + "hide_gdpr_banner=1&hide_event_type_details=1&primary_color=fd5d01";
  }
  function loadCalendly() {
    var el = $("#calendly-embed");
    if (!el) return;
    var direct = $("#cal-direct");
    var prefill = {
      name: details ? details.first_name + " " + details.last_name : "",
      firstName: details ? details.first_name : "", lastName: details ? details.last_name : "",
      email: details ? details.email : "",
      customAnswers: details ? { a1: details.summary, a2: details.phone, a3: details.address, a4: NH.siteName + " website" } : { a4: NH.siteName + " website" }
    };
    if (direct) {
      var p = new URLSearchParams();
      if (prefill.name) p.set("name", prefill.name);
      if (prefill.email) p.set("email", prefill.email);
      Object.keys(prefill.customAnswers).forEach(function (k) { p.set(k, prefill.customAnswers[k]); });
      direct.href = NH.calendly + (p.toString() ? "?" + p.toString() : "");
    }
    var init = function () {
      el.innerHTML = "";
      window.Calendly.initInlineWidget({ url: calendlyUrl(), parentElement: el, prefill: prefill, utm: { utmSource: "website", utmMedium: "booking" } });
    };
    if (window.Calendly) { init(); return; }
    if (calendlyLoaded) return;
    calendlyLoaded = true;
    var link = document.createElement("link"); link.rel = "stylesheet"; link.href = "https://assets.calendly.com/assets/external/widget.css"; document.head.appendChild(link);
    var s = document.createElement("script"); s.src = "https://assets.calendly.com/assets/external/widget.js"; s.async = true;
    var failed = function () { var fb = $(".cal-fallback"); if (fb) fb.hidden = false; el.style.height = "auto"; track("calendar_failed"); };
    var timer = setTimeout(function () { if (!window.Calendly) failed(); }, 10000);
    s.onload = function () { clearTimeout(timer); if (window.Calendly) init(); else failed(); };
    s.onerror = function () { clearTimeout(timer); calendlyLoaded = false; failed(); };
    document.head.appendChild(s);
  }
  window.addEventListener("message", function (ev) {
    if (!ev.data || typeof ev.data !== "object" || typeof ev.data.event !== "string") return;
    if (ev.origin && !/^https:\/\/([a-z0-9-]+\.)*calendly\.com$/.test(ev.origin) && ev.origin !== location.origin) return;
    if (ev.data.event === "calendly.event_scheduled") {
      track("booking_confirmed", { value: Calc.current ? Calc.current.total : 0, currency: "USD" });
      if (booking) goStep(4);
    }
  });

  /* ---------- gallery lightbox + before/after ---------- */
  $$(".g-toggle").forEach(function (b) {
    b.addEventListener("click", function () {
      var img = b.closest(".g-card").querySelector("img");
      var showBefore = b.getAttribute("aria-pressed") !== "true";
      if (!img.getAttribute("data-thumb")) img.setAttribute("data-thumb", img.src);
      img.src = showBefore ? b.getAttribute("data-before") : img.getAttribute("data-thumb");
      b.setAttribute("aria-pressed", String(showBefore));
      b.textContent = showBefore ? "Show after" : "Show before";
    });
  });
  var opens = $$(".g-open");
  if (opens.length) {
    var lb = document.createElement("div");
    lb.className = "lightbox"; lb.hidden = true; lb.setAttribute("role", "dialog"); lb.setAttribute("aria-modal", "true"); lb.setAttribute("aria-label", "Photo viewer");
    var arrow = '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg>';
    lb.innerHTML = '<button class="lb-btn lb-close" type="button" aria-label="Close"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M5.5 5.5l13 13M18.5 5.5l-13 13"/></svg></button>' +
      '<button class="lb-btn lb-prev" type="button" aria-label="Previous photo">' + arrow + '</button><button class="lb-btn lb-next" type="button" aria-label="Next photo">' + arrow + '</button>' +
      '<figure><img alt=""><figcaption></figcaption><button class="g-toggle lb-ba" type="button" aria-pressed="false" hidden>Show before</button></figure>';
    document.body.appendChild(lb);
    var idx = 0, lastFocus = null, lbImg = $("img", lb), lbCap = $("figcaption", lb), lbBa = $(".lb-ba", lb);
    var show = function (i) {
      idx = (i + opens.length) % opens.length;
      var a = opens[idx];
      lbImg.src = a.getAttribute("data-full"); lbImg.alt = a.querySelector("img").alt;
      lbCap.textContent = a.getAttribute("data-caption").replace(/\.\s*$/, "");
      var before = a.getAttribute("data-before");
      lbBa.hidden = !before; lbBa.setAttribute("aria-pressed", "false"); lbBa.textContent = "Show before";
      lbBa.onclick = function () { var on = lbBa.getAttribute("aria-pressed") !== "true"; lbImg.src = on ? before : a.getAttribute("data-full"); lbBa.setAttribute("aria-pressed", String(on)); lbBa.textContent = on ? "Show after" : "Show before"; };
    };
    var close = function () { lb.hidden = true; document.body.style.overflow = ""; if (lastFocus) lastFocus.focus(); };
    opens.forEach(function (a, i) {
      a.addEventListener("click", function (ev) { ev.preventDefault(); lastFocus = a; show(i); lb.hidden = false; document.body.style.overflow = "hidden"; $(".lb-close", lb).focus(); });
    });
    $(".lb-close", lb).addEventListener("click", close);
    $(".lb-prev", lb).addEventListener("click", function () { show(idx - 1); });
    $(".lb-next", lb).addEventListener("click", function () { show(idx + 1); });
    lb.addEventListener("click", function (ev) { if (ev.target === lb) close(); });
    document.addEventListener("keydown", function (ev) {
      if (lb.hidden) return;
      if (ev.key === "Escape") close();
      else if (ev.key === "ArrowLeft") show(idx - 1);
      else if (ev.key === "ArrowRight") show(idx + 1);
    });
    if (opens.length < 2) { $(".lb-prev", lb).hidden = true; $(".lb-next", lb).hidden = true; }
  }

  /* ---------- small touches ---------- */
  var date = $("#c-date");
  if (date) { var t = new Date(); date.min = new Date(t.getTime() - t.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }
})();
