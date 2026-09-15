/* ==========================================================================
   Magengrim — "What We Build" showcase
   Three tabs on the left drive what the laptop screen shows: a recording
   of the live Pine site, the KwathuPay card film, and a scrolling rail of
   cards for the Kwathu business operating system. No dependencies.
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
  // A rail of cards the visitor can scroll sideways: the arrows glide one card
  // at a time, the wheel is turned sideways, and a drag works with the mouse.
  var railApp = $(".mg-app--rail");
  if (railApp) {
    var rail = $(".mg-app__rail", railApp), track = $(".mg-app__rtrack", railApp);
    var first = $(".mg-app__rcard", railApp);
    var stepPx = function () { return first ? first.getBoundingClientRect().width + parseFloat(getComputedStyle(track).gap || 0) : 200; };

    $$(".mg-app__railbtn", railApp).forEach(function (b) {
      b.addEventListener("click", function () {
        rail.scrollBy({ left: stepPx() * parseInt(b.getAttribute("data-dir"), 10), behavior: reduced ? "auto" : "smooth" });
      });
    });
    rail.addEventListener("wheel", function (e) {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        rail.scrollBy({ left: e.deltaY, behavior: reduced ? "auto" : "smooth" });
      }
    }, { passive: false });
    rail.addEventListener("keydown", function (e) {
      var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      rail.scrollBy({ left: stepPx() * d, behavior: reduced ? "auto" : "smooth" });
    });

    var dragX = null, dragS = 0, moved = false;
    rail.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse") return;          // touch scrolls natively
      dragX = e.clientX; dragS = rail.scrollLeft; moved = false;
      rail.classList.add("is-dragging");
    });
    window.addEventListener("pointermove", function (e) {
      if (dragX === null) return;
      var dx = e.clientX - dragX;
      if (Math.abs(dx) > 3) moved = true;
      rail.scrollLeft = dragS - dx;
    });
    window.addEventListener("pointerup", function () {
      if (dragX === null) return;
      dragX = null;
      rail.classList.remove("is-dragging");
      if (moved) {                                    // settle on the nearest card
        var st = stepPx();
        rail.scrollTo({ left: Math.round(rail.scrollLeft / st) * st, behavior: reduced ? "auto" : "smooth" });
      }
    });

    // arrows dim at the ends
    function edges() {
      var max = rail.scrollWidth - rail.clientWidth - 1;
      $$(".mg-app__railbtn", railApp).forEach(function (b) {
        var d = parseInt(b.getAttribute("data-dir"), 10);
        b.classList.toggle("is-off", d < 0 ? rail.scrollLeft <= 1 : rail.scrollLeft >= max);
      });
    }
    rail.addEventListener("scroll", edges, { passive: true });
    window.addEventListener("resize", edges);
    // the screen starts hidden, where it has no width: measure once it shows
    tabs.forEach(function (t) { t.addEventListener("click", function () { window.setTimeout(edges, 60); }); });
    edges();
  }
})();
