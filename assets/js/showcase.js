/* ==========================================================================
   Magengrim — "What We Build" showcase
   Three tabs on the left drive what the laptop screen shows: a recording
   of the live Pine site, the KwathuPay card film, and a self-scrolling rail
   of cards for the Kwathu business operating system. No dependencies.
   ========================================================================== */

(function () {
  "use strict";

  var root = document.querySelector(".mg-show");
  if (!root) return;

  var reduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var $ = function (sel, ctx) { return (ctx || root).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || root).querySelectorAll(sel)); };



  /* ========================================================= tabs */

  var tabs = $$(".mg-show__tab");
  var screens = $$(".mg-app");

  function select(key, focus) {
    tabs.forEach(function (t) {
      var on = t.getAttribute("data-show") === key;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      var panel = document.getElementById(t.getAttribute("aria-controls"));
      if (panel) panel.hidden = !on;
      if (on && focus) t.focus();
    });
    screens.forEach(function (s) {
      var on = s.getAttribute("data-screen") === key;
      if (on && s.hidden) {
        s.hidden = false;
        if (!reduced) {
          s.classList.remove("is-entering");
          void s.offsetWidth;              // restart the entrance
          s.classList.add("is-entering");
        }
      } else if (!on) {
        s.hidden = true;
      }
    });
  }

  // Below 960px the laptop sits under the tabs, out of view; bring it up so a
  // tap has something to show for itself.
  var stacked = window.matchMedia && window.matchMedia("(max-width: 960px)");
  var device = $(".mg-show__device");
  function reveal() {
    if (!device || !stacked || !stacked.matches) return;
    device.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" });
  }

  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { select(t.getAttribute("data-show")); reveal(); });
    t.addEventListener("keydown", function (e) {
      var n = null;
      if (e.key === "ArrowDown" || e.key === "ArrowRight") n = (i + 1) % tabs.length;
      if (e.key === "ArrowUp" || e.key === "ArrowLeft") n = (i - 1 + tabs.length) % tabs.length;
      if (e.key === "Home") n = 0;
      if (e.key === "End") n = tabs.length - 1;
      if (n === null) return;
      e.preventDefault();
      select(tabs[n].getAttribute("data-show"), true);
    });
  });

  /* ========================================================= 1. invest */
  // The Investment Platforms tab is a plain looping recording of the live Pine
  // site; the markup and the reduced-motion guard in the page handle it.

  /* ========================================================= 2. wallet */
  // The Wallets & Payments tab plays the KwathuPay card film the same way.

  /* ========================================================= 3. business OS */
  // A rail of cards that drifts left on its own and loops without a seam:
  // the set is cloned once, and when the scroll passes the first set it is
  // wound back by exactly one set, which is invisible. The drift pauses under
  // the pointer or while the rail has focus; arrows, wheel, drag and keyboard
  // move it by hand and the drift resumes a moment later.
  var railApp = $(".mg-app--rail");
  if (railApp) {
    var rail = $(".mg-app__rail", railApp), track = $(".mg-app__rtrack", railApp);
    var originals = $$(".mg-app__rcard", railApp);
    originals.forEach(function (c) {
      var clone = c.cloneNode(true);
      clone.setAttribute("aria-hidden", "true");
      track.appendChild(clone);
    });
    var stepPx = function () {
      return originals[0] ? originals[0].getBoundingClientRect().width + parseFloat(getComputedStyle(track).gap || 0) : 200;
    };
    var setWidth = function () { return stepPx() * originals.length; };

    function wrap() {
      var w = setWidth();
      if (!w) return;
      if (rail.scrollLeft >= w) rail.scrollLeft -= w;
      else if (rail.scrollLeft < 0) rail.scrollLeft += w;
    }

    // --- the drift
    // The position is kept as a float: some browsers round scrollLeft to
    // whole pixels, and a sub-pixel step per frame would round away to nothing.
    var paused = false, holdUntil = 0, last = null, pos = null, SPEED = 28;   // px per second
    function tick(ts) {
      if (last === null) last = ts;
      var dt = Math.min(64, ts - last);
      last = ts;
      if (!paused && ts > holdUntil && !railApp.hidden && !document.hidden) {
        if (pos === null || Math.abs(rail.scrollLeft - pos) > 1.5) pos = rail.scrollLeft;   // moved by hand
        pos += SPEED * dt / 1000;
        var w = setWidth();
        if (w && pos >= w) pos -= w;
        rail.scrollLeft = pos;
      }
      window.requestAnimationFrame(tick);
    }
    if (!reduced) window.requestAnimationFrame(tick);
    function hold(ms) { holdUntil = performance.now() + (ms || 1800); }

    rail.addEventListener("mouseenter", function () { paused = true; });
    rail.addEventListener("mouseleave", function () { paused = false; });
    rail.addEventListener("focusin", function () { paused = true; });
    rail.addEventListener("focusout", function () { paused = false; });
    rail.addEventListener("scroll", wrap, { passive: true });

    // --- by hand
    $$(".mg-app__railbtn", railApp).forEach(function (b) {
      b.addEventListener("click", function () {
        hold(2200);
        rail.scrollBy({ left: stepPx() * parseInt(b.getAttribute("data-dir"), 10), behavior: reduced ? "auto" : "smooth" });
      });
    });
    rail.addEventListener("wheel", function (e) {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        hold();
        rail.scrollLeft += e.deltaY;
      }
    }, { passive: false });
    rail.addEventListener("keydown", function (e) {
      var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      hold(2200);
      rail.scrollBy({ left: stepPx() * d, behavior: reduced ? "auto" : "smooth" });
    });

    var dragX = null, dragS = 0;
    rail.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse") return;          // touch scrolls natively
      dragX = e.clientX; dragS = rail.scrollLeft;
      rail.classList.add("is-dragging");
    });
    window.addEventListener("pointermove", function (e) {
      if (dragX === null) return;
      hold();
      rail.scrollLeft = dragS - (e.clientX - dragX);
    });
    window.addEventListener("pointerup", function () {
      if (dragX === null) return;
      dragX = null;
      rail.classList.remove("is-dragging");
      hold();
    });
    rail.addEventListener("touchstart", function () { hold(2500); }, { passive: true });
    rail.addEventListener("touchmove", function () { hold(2500); }, { passive: true });
  }
})();
