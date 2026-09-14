/* ==========================================================================
   Magengrim — FAQ accordion
   Height-animated open/close with a single panel expanded at a time.
   Animation is handled by measuring the panel and transitioning its height,
   so `display: none` never causes the snap the original implementation had.
   ========================================================================== */

(function () {
  "use strict";

  var DURATION = 460; // ms, matches the CSS transition

  var reduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function init() {
    var groups = document.querySelectorAll(".jkit-accordion");
    if (!groups.length) return;

    Array.prototype.forEach.call(groups, function (group) {
      var cards = group.querySelectorAll(".card-wrapper");

      Array.prototype.forEach.call(cards, function (card, i) {
        var header = card.querySelector(".card-header");
        var button = card.querySelector(".card-header-button");
        var panel = card.querySelector(".card-expand");
        if (!header || !panel) return;

        // Panels are measured, not display-toggled.
        panel.style.display = "block";
        panel.style.overflow = "hidden";
        panel.classList.add("is-animated");

        var open = card.classList.contains("expand");
        panel.style.height = open ? "auto" : "0px";
        card.classList.toggle("is-open", open);

        if (button) {
          button.setAttribute("aria-expanded", open ? "true" : "false");
        }

        // Reveal order for the entrance animation.
        card.style.setProperty("--mg-card-index", i);

        header.addEventListener("click", function (e) {
          e.preventDefault();
          toggle(group, card);
        });

        // Keyboard support on the header control.
        if (button) {
          button.addEventListener("keydown", function (e) {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              toggle(group, card);
            }
          });
        }
      });
    });
  }

  function panelOf(card) {
    return card.querySelector(".card-expand");
  }

  function collapse(card) {
    var panel = panelOf(card);
    if (!panel) return;

    card.classList.remove("expand", "is-open");
    var button = card.querySelector(".card-header-button");
    if (button) button.setAttribute("aria-expanded", "false");

    if (reduced) {
      panel.style.height = "0px";
      return;
    }

    // From its measured height down to zero, so the transition has a start.
    panel.style.height = panel.scrollHeight + "px";
    // Force a reflow so the browser registers the starting height.
    void panel.offsetHeight;
    panel.style.height = "0px";
  }

  function expand(card) {
    var panel = panelOf(card);
    if (!panel) return;

    card.classList.add("expand", "is-open");
    var button = card.querySelector(".card-header-button");
    if (button) button.setAttribute("aria-expanded", "true");

    if (reduced) {
      panel.style.height = "auto";
      return;
    }

    panel.style.height = panel.scrollHeight + "px";

    // Once open, release to `auto` so the panel reflows with its content
    // (window resize, font loading) instead of being pinned to a stale height.
    window.setTimeout(function () {
      if (card.classList.contains("is-open")) panel.style.height = "auto";
    }, DURATION);
  }

  function toggle(group, card) {
    var wasOpen = card.classList.contains("is-open");

    Array.prototype.forEach.call(
      group.querySelectorAll(".card-wrapper.is-open"),
      function (openCard) {
        if (openCard !== card) collapse(openCard);
      }
    );

    if (wasOpen) {
      collapse(card);
    } else {
      // The closing panel is mid-transition; pin it first so the opening one
      // measures against a settled layout.
      var others = group.querySelectorAll(".card-wrapper.is-open");
      if (others.length) collapse(others[0]);
      expand(card);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
