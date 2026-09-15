/* ==========================================================================
   Magengrim — "What We Build" showcase
   Three tabs on the left drive what the laptop screen shows: a recording
   of the live Pine site, the KwathuPay card film, and a set of cards for the
   Kwathu business operating system. Figures on the cards are illustrative —
   the screen says so — and nothing leaves the page. No dependencies.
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
  // The cards and the flow strip share data-node keys. Hovering or focusing a
  // card lights its node; left alone, the highlight walks the flow so the
  // screen reads as a system that is connected, not a grid of boxes.
  var bos = $(".mg-app--bos");
  if (bos) {
    var cards = $$(".mg-app__bcard", bos), nodes = $$(".mg-app__flownode", bos);
    var order = ["chat", "os", "books"], at = 0, held = false;

    function light(key) {
      nodes.forEach(function (n) { n.classList.toggle("is-on", n.getAttribute("data-node") === key); });
      cards.forEach(function (c) { c.classList.toggle("is-on", c.getAttribute("data-node") === key); });
    }
    function walk() {
      if (held || bos.hidden) return;
      light(order[at]);
      at = (at + 1) % order.length;
    }
    light(order[0]); at = 1;
    if (!reduced) window.setInterval(walk, 2600);

    cards.forEach(function (c) {
      function hold() { held = true; light(c.getAttribute("data-node")); }
      function release() { held = false; }
      c.addEventListener("mouseenter", hold);
      c.addEventListener("focus", hold);
      c.addEventListener("mouseleave", release);
      c.addEventListener("blur", release);
    });
  }
})();
