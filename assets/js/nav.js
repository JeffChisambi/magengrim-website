/* ==========================================================================
   Magengrim — mobile navigation
   Builds a drawer from the existing header menu and appends it to <body>, so
   it escapes the header's stacking and overflow context entirely. Replaces the
   theme's own off-canvas menu below 1025px.
   ========================================================================== */

(function () {
  "use strict";

  var BREAKPOINT = 1024;

  function init() {
    var host = document.querySelector(".jeg-elementor-kit.jkit-nav-menu");
    var sourceList = document.querySelector(".jkit-menu");
    if (!host || !sourceList) return;
    if (document.querySelector(".mg-drawer")) return; // already built

    document.documentElement.classList.add("mg-nav");

    /* --- Trigger, injected into the header ------------------------------ */

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "mg-navbtn";
    btn.setAttribute("aria-label", "Open menu");
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-controls", "mg-drawer");
    btn.innerHTML = '<span class="mg-navbtn__bars"><i></i><i></i></span>';
    host.appendChild(btn);

    /* --- Scrim ---------------------------------------------------------- */

    var scrim = document.createElement("div");
    scrim.className = "mg-scrim";
    scrim.hidden = false;

    /* --- Drawer --------------------------------------------------------- */

    var drawer = document.createElement("div");
    drawer.className = "mg-drawer";
    drawer.id = "mg-drawer";
    drawer.setAttribute("role", "dialog");
    drawer.setAttribute("aria-modal", "true");
    drawer.setAttribute("aria-label", "Site menu");

    // The drawer is dark, so it needs the light-ink logo regardless of which
    // variant the header is showing.
    var headerLogo = document.querySelector(".elementor-element-1d9ff4 img") ||
                     document.querySelector(".jkit-nav-logo img");
    var logoHtml = "";
    if (headerLogo) {
      var src = headerLogo.getAttribute("src") || "";
      var root = src.indexOf("../") === 0 ? "../" : "";
      logoHtml =
        '<a class="mg-drawer__logo" href="' + root + 'index.html" aria-label="Home">' +
        '<img src="' + root + 'assets/images/footer-logo-dark.png" alt="Magengrim"></a>';
    }

    drawer.innerHTML =
      '<div class="mg-drawer__head">' +
        logoHtml +
        '<button type="button" class="mg-drawer__close" aria-label="Close menu">' +
          '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">' +
          '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>' +
        '</button>' +
      '</div>' +
      '<nav class="mg-drawer__nav"><ul class="mg-drawer__list"></ul></nav>';

    // Copy the header's links across.
    var list = drawer.querySelector(".mg-drawer__list");
    var items = sourceList.querySelectorAll(":scope > li");

    Array.prototype.forEach.call(items, function (li) {
      var a = li.querySelector("a");
      if (!a) return;
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.href = a.getAttribute("href") || "#";
      link.textContent = (a.textContent || "").trim();
      if (li.classList.contains("current-menu-item")) {
        link.setAttribute("aria-current", "page");
      }
      item.appendChild(link);
      list.appendChild(item);
    });

    // Mirror the header's call-to-action, if there is one.
    var cta = document.querySelector(
      ".ekit-template-content-header .mg-calllink, .ekit-template-content-header .elementor-button, .ekit-template-content-header .jkit-button-wrapper"
    );
    if (cta) {
      // The two-tone link splits its label across spans, so collapse the
      // whitespace between them rather than trimming only the ends.
      var label =
        cta.getAttribute("data-cta-label") ||
        (cta.textContent || "").replace(/\s+/g, " ").trim() ||
        "Contact Sales";
      var foot = document.createElement("div");
      foot.className = "mg-drawer__foot";
      foot.innerHTML =
        '<a class="mg-drawer__cta" href="' + (cta.getAttribute("href") || "#") + '">' +
        label + "</a>";
      drawer.appendChild(foot);
    }

    document.body.appendChild(scrim);
    document.body.appendChild(drawer);

    /* --- Behaviour ------------------------------------------------------ */

    var closeBtn = drawer.querySelector(".mg-drawer__close");
    var isOpen = false;
    var scrollY = 0;

    function lock() {
      scrollY = window.scrollY || window.pageYOffset || 0;
      document.body.style.position = "fixed";
      document.body.style.top = -scrollY + "px";
      document.body.style.left = "0";
      document.body.style.right = "0";
      document.body.style.width = "100%";
    }

    function unlock() {
      document.body.style.position = "";
      document.body.style.top = "";
      document.body.style.left = "";
      document.body.style.right = "";
      document.body.style.width = "";
      window.scrollTo(0, scrollY);
    }

    function open() {
      if (isOpen) return;
      isOpen = true;
      lock();
      drawer.classList.add("is-open");
      scrim.classList.add("is-open");
      btn.setAttribute("aria-expanded", "true");
      btn.setAttribute("aria-label", "Close menu");
      window.setTimeout(function () {
        closeBtn.focus();
      }, 140);
    }

    function close() {
      if (!isOpen) return;
      isOpen = false;
      drawer.classList.remove("is-open");
      scrim.classList.remove("is-open");
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-label", "Open menu");
      unlock();
      btn.focus();
    }

    btn.addEventListener("click", function () {
      isOpen ? close() : open();
    });

    closeBtn.addEventListener("click", close);
    scrim.addEventListener("click", close);

    // Following a link closes the drawer so the destination is not covered.
    list.addEventListener("click", function (e) {
      if (e.target.closest("a")) close();
    });

    document.addEventListener("keydown", function (e) {
      if (!isOpen) return;

      if (e.key === "Escape") {
        close();
        return;
      }

      // Keep tabbing inside the drawer while it is open.
      if (e.key !== "Tab") return;
      var focusable = drawer.querySelectorAll("a[href], button:not([disabled])");
      if (!focusable.length) return;
      var first = focusable[0];
      var last = focusable[focusable.length - 1];

      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    });

    // Returning to desktop must never leave the page scroll-locked.
    var timer;
    window.addEventListener("resize", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        if (window.innerWidth > BREAKPOINT && isOpen) close();
      }, 120);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
