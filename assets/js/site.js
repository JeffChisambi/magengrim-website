/* ==========================================================================
   Magengrim — site behaviour
   Small, dependency-free helpers: sticky header state, mobile menu, scroll
   reveals, counters, a Lilongwe clock, the product rail and the forms.
   Everything degrades to a readable page without JS.
   ========================================================================== */

(function () {
  "use strict";

  var reduceMotion =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* --- Sticky header ---------------------------------------------------- */

  var header = document.querySelector("[data-header]");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-stuck", window.scrollY > 12);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* --- Mobile menu ------------------------------------------------------ */

  var burger = document.querySelector("[data-burger]");
  var menu = document.querySelector("[data-menu]");
  if (burger && menu) {
    var setMenu = function (open) {
      document.body.classList.toggle("nav-open", open);
      document.body.style.overflow = open ? "hidden" : "";
      burger.setAttribute("aria-expanded", open ? "true" : "false");
      burger.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      if (open) {
        menu.removeAttribute("inert");
        var first = menu.querySelector("a");
        if (first) window.setTimeout(function () { first.focus({ preventScroll: true }); }, 60);
      } else {
        menu.setAttribute("inert", "");
      }
    };

    setMenu(false);

    burger.addEventListener("click", function () {
      setMenu(!document.body.classList.contains("nav-open"));
    });

    menu.addEventListener("click", function (event) {
      if (event.target.closest("a")) setMenu(false);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && document.body.classList.contains("nav-open")) {
        setMenu(false);
        burger.focus();
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 1024 && document.body.classList.contains("nav-open")) {
        setMenu(false);
      }
    });
  }

  /* --- Video hero ------------------------------------------------------- */

  /* The render is decorative and heavy: keep it off when motion is reduced
     or the hero has scrolled out of view. */
  var heroVideo = document.querySelector(".hero__media");
  if (heroVideo) {
    var playHero = function () {
      if (reduceMotion) return;
      var p = heroVideo.play();
      if (p && p.catch) p.catch(function () {});
    };

    if (reduceMotion) {
      heroVideo.removeAttribute("autoplay");
      heroVideo.pause();
    } else if ("IntersectionObserver" in window) {
      new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) playHero();
            else heroVideo.pause();
          });
        },
        { threshold: 0.05 }
      ).observe(heroVideo);
    }
  }

  /* --- Reveal on scroll ------------------------------------------------- */

  var revealItems = document.querySelectorAll(".reveal");
  if (revealItems.length) {
    if (reduceMotion || !("IntersectionObserver" in window)) {
      revealItems.forEach(function (el) {
        el.classList.add("is-in");
      });
    } else {
      var io = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-in");
              io.unobserve(entry.target);
            }
          });
        },
        { rootMargin: "0px 0px -8% 0px", threshold: 0.12 }
      );
      revealItems.forEach(function (el) {
        io.observe(el);
      });
    }
  }

  /* --- Counters --------------------------------------------------------- */

  var counters = document.querySelectorAll("[data-count]");
  var runCount = function (el) {
    var target = parseFloat(el.getAttribute("data-count"));
    var decimals = parseInt(el.getAttribute("data-decimals") || "0", 10);
    var duration = reduceMotion ? 0 : 1400;
    var start = null;

    var pad = function (value) {
      return value.toFixed(decimals);
    };

    if (!duration) {
      el.textContent = pad(target);
      return;
    }

    var step = function (now) {
      if (start === null) start = now;
      var progress = Math.min((now - start) / duration, 1);
      // easeOutExpo
      var eased = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
      el.textContent = pad(target * eased);
      if (progress < 1) window.requestAnimationFrame(step);
      else el.textContent = pad(target);
    };

    window.requestAnimationFrame(step);
  };

  if (counters.length) {
    if (!("IntersectionObserver" in window)) {
      counters.forEach(runCount);
    } else {
      var countObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              runCount(entry.target);
              countObserver.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.6 }
      );
      counters.forEach(function (el) {
        countObserver.observe(el);
      });
    }
  }

  /* --- Lilongwe clock --------------------------------------------------- */

  var clocks = document.querySelectorAll("[data-clock]");
  if (clocks.length) {
    var timeFormat;
    var dateFormat;
    try {
      timeFormat = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Africa/Blantyre",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      });
      dateFormat = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Africa/Blantyre",
        weekday: "short",
        day: "2-digit",
        month: "short",
      });
    } catch (error) {
      timeFormat = null;
    }

    if (timeFormat) {
      var tick = function () {
        var now = new Date();
        var time = timeFormat.format(now);
        var date = dateFormat ? dateFormat.format(now) : "";
        clocks.forEach(function (el) {
          var timeEl = el.querySelector("[data-clock-time]");
          var dateEl = el.querySelector("[data-clock-date]");
          if (timeEl) timeEl.textContent = time;
          if (dateEl) dateEl.textContent = date + " · CAT";
        });
      };
      tick();
      window.setInterval(tick, 1000);
    }
  }

  /* --- Product rail ----------------------------------------------------- */

  document.querySelectorAll("[data-rail]").forEach(function (rail) {
    var wrap = rail.closest("[data-rail-wrap]") || rail.parentElement;
    var prev = wrap.querySelector("[data-rail-prev]");
    var next = wrap.querySelector("[data-rail-next]");
    var bar = wrap.querySelector("[data-rail-bar]");

    var stepSize = function () {
      var item = rail.querySelector(".rail__item");
      if (!item) return rail.clientWidth * 0.8;
      var gap = parseFloat(getComputedStyle(rail).columnGap || "20") || 20;
      return item.getBoundingClientRect().width + gap;
    };

    var maxScroll = function () {
      return rail.scrollWidth - rail.clientWidth;
    };

    var sync = function () {
      if (prev) prev.disabled = rail.scrollLeft <= 4;
      if (next) next.disabled = rail.scrollLeft >= maxScroll() - 4;
      if (bar) {
        var ratio = maxScroll() > 0 ? rail.scrollLeft / maxScroll() : 0;
        var width = maxScroll() > 0 ? rail.clientWidth / rail.scrollWidth : 1;
        bar.style.width = Math.max(width * 100, 12) + "%";
        var travel = 100 - Math.max(width * 100, 12);
        bar.style.transform = "translateX(" + ratio * travel + "%)";
      }
    };

    if (prev) {
      prev.addEventListener("click", function () {
        rail.scrollBy({ left: -stepSize(), behavior: reduceMotion ? "auto" : "smooth" });
      });
    }
    if (next) {
      next.addEventListener("click", function () {
        rail.scrollBy({ left: stepSize(), behavior: reduceMotion ? "auto" : "smooth" });
      });
    }

    rail.addEventListener("scroll", sync, { passive: true });
    window.addEventListener("resize", sync);
    if ("ResizeObserver" in window) {
      new ResizeObserver(sync).observe(rail);
    }
    sync();

    // Keyboard: left/right when the rail itself has focus.
    rail.addEventListener("keydown", function (event) {
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        event.preventDefault();
        rail.scrollBy({
          left: event.key === "ArrowRight" ? stepSize() : -stepSize(),
          behavior: reduceMotion ? "auto" : "smooth",
        });
      }
    });

    // Drag to scroll with a mouse. Touch keeps native momentum scrolling.
    var down = false;
    var startX = 0;
    var startScroll = 0;
    var moved = 0;

    rail.addEventListener("pointerdown", function (event) {
      if (event.pointerType !== "mouse" || event.button !== 0) return;
      down = true;
      moved = 0;
      startX = event.clientX;
      startScroll = rail.scrollLeft;
      rail.classList.add("is-dragging");
    });

    rail.addEventListener("pointermove", function (event) {
      if (!down) return;
      var delta = event.clientX - startX;
      moved = Math.max(moved, Math.abs(delta));
      rail.scrollLeft = startScroll - delta;
    });

    var endDrag = function () {
      if (!down) return;
      down = false;
      rail.classList.remove("is-dragging");
      sync();
    };

    rail.addEventListener("pointerup", endDrag);
    rail.addEventListener("pointercancel", endDrag);
    rail.addEventListener("pointerleave", endDrag);
    rail.addEventListener("click", function (event) {
      if (moved > 6) {
        event.preventDefault();
        event.stopPropagation();
      }
    });
  });

  /* --- FAQ: one answer open at a time ----------------------------------- */

  document.querySelectorAll("[data-faq]").forEach(function (list) {
    var items = Array.prototype.slice.call(list.querySelectorAll("details"));
    items.forEach(function (item) {
      item.addEventListener("toggle", function () {
        if (!item.open) return;
        items.forEach(function (other) {
          if (other !== item && other.open) other.open = false;
        });
      });
    });
  });

  /* --- Ticker: duplicate the group for a seamless loop ------------------ */

  document.querySelectorAll("[data-ticker]").forEach(function (track) {
    var group = track.querySelector(".ticker__group");
    if (!group) return;
    var copy = group.cloneNode(true);
    copy.setAttribute("aria-hidden", "true");
    track.appendChild(copy);

    if (reduceMotion) {
      track.style.animation = "none";
    }
  });

  /* --- Forms ------------------------------------------------------------ */

  var buildMailto = function (form) {
    var fields = new FormData(form);
    var lines = [];
    var subject = "Website enquiry";

    fields.forEach(function (value, key) {
      if (!value) return;
      if (key === "subject") {
        subject = String(value);
        return;
      }
      if (key === "interest" || key === "contact_method") {
        lines.push(key === "interest" ? "Interested in: " + value : "Contact by: " + value);
        return;
      }
      var label = key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, " ");
      lines.push(label + ": " + value);
    });

    return (
      "mailto:info@magengrim.com?subject=" +
      encodeURIComponent(subject) +
      "&body=" +
      encodeURIComponent(lines.join("\n\n"))
    );
  };

  document.querySelectorAll("[data-mailform]").forEach(function (form) {
    var status = form.querySelector("[data-form-status]");
    var button = form.querySelector("[type=submit]");
    var original = button ? button.innerHTML : "";

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!form.reportValidity()) return;

      var href = buildMailto(form);
      if (status) {
        status.textContent =
          "Opening your mail app… If nothing happens, write to info@magengrim.com.";
      }
      if (button) {
        button.disabled = true;
        button.innerHTML = "Opening mail app…";
      }

      window.location.href = href;

      window.setTimeout(function () {
        if (button) {
          button.disabled = false;
          button.innerHTML = original;
        }
      }, 2500);
    });

    form.addEventListener("input", function () {
      if (status) status.textContent = "";
    });
  });

  /* --- Contact method: show the WhatsApp field only when relevant ------- */

  var method = document.getElementById("contact-method");
  var whatsapp = document.querySelector("[data-whatsapp]");
  if (method && whatsapp) {
    var toggleWhatsapp = function () {
      var isWhatsapp = method.value === "WhatsApp";
      whatsapp.hidden = !isWhatsapp;
      var input = whatsapp.querySelector("input");
      if (input) input.required = isWhatsapp;
    };
    method.addEventListener("change", toggleWhatsapp);
    toggleWhatsapp();
  }

  /* --- Footer year ------------------------------------------------------ */

  document.querySelectorAll("[data-year]").forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });
})();
