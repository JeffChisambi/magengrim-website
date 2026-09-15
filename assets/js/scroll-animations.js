/* ==========================================================================
   Magengrim — motion layer
   Tags content elements for entrance animation and reveals them on scroll.
   No dependencies. Degrades to fully-visible content if anything is missing.
   ========================================================================== */

(function () {
  "use strict";

  var reduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (reduced) return;

  /* --- 1. Decide what animates ------------------------------------------ */

  // Selector -> animation style. Order matters: first match wins.
  var RULES = [
    [".elementor-widget-heading", "up"],
    [".elementor-widget-text-editor", "up"],
    [".elementor-widget-button", "up"],
    [".elementor-widget-jkit_button", "up"],
    [".elementor-widget-image", "zoom"],
    [".elementor-widget-icon-box", "up"],
    [".elementor-widget-image-box", "up"],
    [".elementor-widget-icon-list", "up"],
    [".elementor-widget-jkit_icon_box", "up"],
    [".elementor-widget-jkit_accordion", "fade"],
    [".elementor-widget-jkit_video_button", "zoom"],
    [".elementor-widget-social-icons", "up"],
    [".elementor-widget-jkit_nav_menu", null], // never animate the nav
    [".elementor-widget-form", "up"],
    [".elementor-widget-metform", "up"]
  ];

  function styleFor(el) {
    for (var i = 0; i < RULES.length; i++) {
      if (el.classList.contains(RULES[i][0].slice(1))) return RULES[i][1];
    }
    return null;
  }

  // Widgets inside the site header must not fade in on scroll.
  function inHeader(el) {
    return !!el.closest(".ekit-template-content-header");
  }

  var targets = [];

  // Elements that carry data-anim in the markup (hand-built sections such as
  // the hero). These are hidden by CSS until revealed, so they must be picked
  // up here or they never appear at all.
  var preTagged = document.querySelectorAll("[data-anim]");
  for (var p = 0; p < preTagged.length; p++) {
    if (inHeader(preTagged[p])) continue;
    targets.push(preTagged[p]);
  }

  // The hand-built sections reveal piece by piece rather than as one block:
  // headings, rows, cards and columns each come up in turn. Siblings stagger
  // (below). The hero's pieces sit inside its own fade and so reveal on load.
  var INNER = [
    [".mg-hero__title, .mg-hero__lede", "up"],
    [".mg-show__title, .mg-show__note, .mg-show__item", "up"],
    [".mg-show__device", "zoom"],
    [".mg-fut__tag, .mg-fut__title, .mg-fut__lede, .mg-fut__actions", "up"],
    [".mg-faq__head, .mg-faq__list > li, .mg-faq__foot", "up"],
    [".mg-ft__brand, .mg-ft__col, .mg-ft__bar", "up"],
    [".mg-ab__head, .mg-ab__card, .mg-ab__note, .mg-ab__meta", "up"],
    [".mg-fnd__wordmark, .mg-ct__wordmark", "fade"],
    [".mg-fnd__tagline, .mg-fnd__srtitle, .mg-fnd__person", "up"],
    [".mg-fnd__photo", "zoom"],
    [".magengrim-form-row", "up"]
  ];
  INNER.forEach(function (rule) {
    var els = document.querySelectorAll(rule[0]);
    for (var k = 0; k < els.length; k++) {
      if (els[k].hasAttribute("data-anim")) continue;
      els[k].setAttribute("data-anim", rule[1]);
      targets.push(els[k]);
    }
  });

  var widgets = document.querySelectorAll(".elementor-widget");

  for (var i = 0; i < widgets.length; i++) {
    var el = widgets[i];
    if (inHeader(el)) continue;
    if (el.hasAttribute("data-anim")) continue;
    // Never hide a widget nested inside an already-animating ancestor.
    if (el.closest("[data-anim]") && el.closest("[data-anim]") !== el) continue;
    var style = styleFor(el);
    if (!style) continue;
    el.setAttribute("data-anim", style);
    targets.push(el);
  }

  if (!targets.length) return;

  /* --- 2. Stagger siblings ---------------------------------------------- */

  // Elements that share a parent reveal one after another, capped so a long
  // column never leaves the reader waiting.
  var STEP = 90; // ms
  var MAX_STEP = 4;
  var seen = typeof Map === "function" ? new Map() : null;

  if (seen) {
    targets.forEach(function (el) {
      var parent = el.parentNode;
      var n = seen.get(parent) || 0;
      seen.set(parent, n + 1);
      if (n > 0) {
        el.style.setProperty("--mg-delay", Math.min(n, MAX_STEP) * STEP + "ms");
      }
    });
  }

  /* --- 3. Reveal on scroll ---------------------------------------------- */

  function revealAll() {
    targets.forEach(function (el) {
      el.classList.add("is-visible");
    });
  }

  if (!("IntersectionObserver" in window)) {
    revealAll();
    return;
  }

  // Two observers: one reveals a piece once a fair part of it is in the
  // viewport, the other hides it again only once it has left the viewport
  // entirely, so the motion runs both ways without flickering at the edges.
  var io = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) entry.target.classList.add("is-visible");
      });
    },
    { rootMargin: "0px 0px -10% 0px", threshold: 0.15 }
  );
  var out = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) entry.target.classList.remove("is-visible");
      });
    },
    { rootMargin: "0px", threshold: 0 }
  );

  targets.forEach(function (el) {
    io.observe(el);
    out.observe(el);
  });

  // Anything already on the first screen reveals on load, so the top of the
  // page is never blank.
  function revealAboveFold() {
    targets.forEach(function (el) {
      var rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight * 0.9 && rect.bottom > 0) {
        el.classList.add("is-visible");
      }
    });
  }
  revealAboveFold();
  window.requestAnimationFrame(revealAboveFold);

  /* --- 4. Sections fade as they leave --------------------------------- */

  // Whole sections dim in proportion to how much of them has left the
  // viewport, top or bottom, so the page reads as one band at a time.
  var SECTIONS = ".mg-hero, .mg-show, .mg-fut, .mg-faq, .mg-ft, .mg-ab, .mg-fnd, .mg-ct";
  var bands = Array.prototype.slice.call(document.querySelectorAll(SECTIONS));
  if (bands.length) {
    var ticking = false;
    function fadeBands() {
      ticking = false;
      var vh = window.innerHeight;
      bands.forEach(function (b) {
        var r = b.getBoundingClientRect();
        var seen = Math.min(r.bottom, vh) - Math.max(r.top, 0);
        var span = Math.min(r.height, vh * 0.7);         // a tall band counts as fully seen sooner
        var k = span > 0 ? Math.max(0, Math.min(1, seen / span)) : 1;
        k = k * k * (3 - 2 * k);                          // smoothstep
        b.style.setProperty("--mg-band", (0.08 + 0.92 * k).toFixed(3));
      });
    }
    function onScroll() {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(fadeBands);
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    fadeBands();
  }

  /* --- 5. Smooth in-page anchors ---------------------------------------- */

  document.addEventListener("click", function (e) {
    var link = e.target.closest('a[href^="#"]');
    if (!link) return;

    var id = link.getAttribute("href");
    if (!id || id === "#" || id.length < 2) return;

    var target = document.querySelector(id);
    if (!target) return;

    e.preventDefault();
    var header = document.querySelector(".ekit-template-content-header");
    var offset = header ? header.offsetHeight + 12 : 0;
    var top = target.getBoundingClientRect().top + window.scrollY - offset;
    window.scrollTo({ top: top, behavior: "smooth" });
  });
})();
