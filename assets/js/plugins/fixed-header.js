/* ==========================================================================
   Magengrim — header height
   The header scrolls with the page, so nothing needs a top offset any more.
   --site-header-h is still published because the home page's hero pulls up
   underneath the header to run its background behind it, and needs to pad
   exactly that height back.
   ========================================================================== */

(function () {
  "use strict";

  var header = document.querySelector(".ekit-template-content-header");
  if (!header) return;

  var last = -1;

  function measure() {
    var h = Math.round(header.getBoundingClientRect().height);

    if (h > 0 && h !== last) {
      last = h;
      document.documentElement.style.setProperty("--site-header-h", h + "px");
    }
  }

  measure();

  window.addEventListener("load", measure);
  window.addEventListener("resize", measure);

  // The logo and web fonts settle after first paint and can change the height.
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(measure);
  }

  var logo = header.querySelector("img");
  if (logo && !logo.complete) {
    logo.addEventListener("load", measure);
  }

  if (typeof ResizeObserver === "function") {
    new ResizeObserver(measure).observe(header);
  } else {
    window.setTimeout(measure, 400);
    window.setTimeout(measure, 1200);
  }

})();

