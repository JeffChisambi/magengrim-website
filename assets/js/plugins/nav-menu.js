/* ==========================================================================
   Magengrim — mobile navigation drawer
   Opens from the right, traps scroll while open, closes on overlay click,
   Escape, link activation, or a resize back to desktop.
   ========================================================================== */

(function () {
  "use strict";

  function init() {
    var wrapper = document.querySelector(".jkit-menu-wrapper");
    if (!wrapper) return;

    var overlay = document.querySelector(".jkit-overlay");
    var openBtn = document.querySelector(".jkit-hamburger-menu");
    var closeBtn = document.querySelector(".jkit-close-menu");
    var scrollY = 0;
    var isOpen = false;

    if (openBtn) {
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.setAttribute("aria-controls", "jkit-mobile-menu");
    }
    wrapper.id = wrapper.id || "jkit-mobile-menu";

    function lockScroll() {
      scrollY = window.scrollY || window.pageYOffset || 0;
      document.body.style.position = "fixed";
      document.body.style.top = -scrollY + "px";
      document.body.style.left = "0";
      document.body.style.right = "0";
      document.body.style.width = "100%";
    }

    function unlockScroll() {
      document.body.style.position = "";
      document.body.style.top = "";
      document.body.style.left = "";
      document.body.style.right = "";
      document.body.style.width = "";
      window.scrollTo(0, scrollY);
    }

    function openMenu(e) {
      if (e) e.preventDefault();
      if (isOpen) return;
      isOpen = true;

      lockScroll();
      wrapper.classList.add("active");
      if (overlay) overlay.classList.add("active");
      if (openBtn) openBtn.setAttribute("aria-expanded", "true");

      // Move focus into the panel for keyboard and screen-reader users.
      window.setTimeout(function () {
        if (closeBtn) closeBtn.focus();
      }, 120);
    }

    function closeMenu(e) {
      if (e) e.preventDefault();
      if (!isOpen) return;
      isOpen = false;

      wrapper.classList.remove("active");
      if (overlay) overlay.classList.remove("active");
      if (openBtn) {
        openBtn.setAttribute("aria-expanded", "false");
        openBtn.focus();
      }
      unlockScroll();
    }

    if (openBtn) openBtn.addEventListener("click", openMenu);
    if (closeBtn) closeBtn.addEventListener("click", closeMenu);
    if (overlay) overlay.addEventListener("click", closeMenu);

    // Escape closes the drawer.
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isOpen) closeMenu();
    });

    // Following a link closes the drawer first, so the destination page (or
    // the in-page scroll) is not hidden behind the panel.
    wrapper.addEventListener("click", function (e) {
      var link = e.target.closest("a");
      if (!link) return;
      if (link.parentElement && link.parentElement.classList.contains("menu-item-has-children")) return;
      closeMenu();
    });

    // Returning to desktop widths must never leave the page scroll-locked.
    var resizeTimer;
    window.addEventListener("resize", function () {
      window.clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(function () {
        if (window.innerWidth > 1024 && isOpen) closeMenu();
      }, 120);
    });

    // Accordion behaviour for nested menus on touch widths.
    var parents = document.querySelectorAll(
      ".jkit-menu-wrapper .menu-item-has-children > a, .jkit-menu-wrapper .has-mega-menu > a"
    );

    Array.prototype.forEach.call(parents, function (link) {
      link.addEventListener("click", function (e) {
        if (window.innerWidth > 1024) return;
        e.preventDefault();
        var li = this.parentElement;
        li.classList.toggle("submenu-open");
        var sub = li.querySelector(".sub-menu");
        if (sub) sub.classList.toggle("dropdown-open");
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
