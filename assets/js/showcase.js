/* ==========================================================================
   Magengrim — "What We Build" showcase
   Three tabs on the left drive what the laptop screen shows: a screenshot
   of the live Pine site, a working wallet (deposit and withdraw flows, a
   ledger) and a brand studio (rename and re-skin the app live). Figures in
   the demos are illustrative — the screen says so — and nothing leaves the
   page. No dependencies.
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

  function fmt(n, dp) {
    dp = dp == null ? 2 : dp;
    return "MWK " + n.toLocaleString("en-US", { minimumFractionDigits: dp, maximumFractionDigits: dp });
  }

  function toast(el, msg) {
    if (!el) return;
    el.textContent = msg;
    el.classList.add("is-on");
    window.clearTimeout(el._t);
    el._t = window.setTimeout(function () { el.classList.remove("is-on"); }, 2200);
  }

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
  // The Investment Platforms tab plays a recording of the live Pine site over
  // a blurred copy of itself. Two decoders of one file; the blurred one just
  // has to stay close enough to the sharp one that the edges agree.
  var shot = $(".mg-app__shot"), shotbg = $(".mg-app__shotbg");
  if (shot && shotbg) {
    function align() {
      if (Math.abs(shotbg.currentTime - shot.currentTime) > 0.12) shotbg.currentTime = shot.currentTime;
    }
    shot.addEventListener("play", function () { align(); shotbg.play && shotbg.play().catch(function () {}); });
    shot.addEventListener("pause", function () { shotbg.pause(); });
    shot.addEventListener("seeked", align);
    window.setInterval(function () { if (!shot.paused) align(); }, 2000);
  }

  /* ========================================================= 2. wallet */

  var wallet = $(".mg-app--wallet");
  if (wallet) {
    var bal = $("#mg-wbal", wallet), balance = parseFloat(bal.getAttribute("data-value")) || 0;
    var tx = $("#mg-tx", wallet), flow = $("#mg-flow", wallet);
    var mode = "deposit", method = "Airtel Money", amount = 20000;

    var SEED = [
      { t: "Deposit via Airtel Money", when: "Yesterday", amt: 50000, dir: "in" },
      { t: "Bought 20 NBM",            when: "Mon",       amt: -38800, dir: "out" },
      { t: "Deposit via Visa card",    when: "Last week", amt: 100000, dir: "in" },
      { t: "Withdrawal to TNM Mpamba", when: "Last week", amt: -15000, dir: "out" }
    ];

    function txRow(item) {
      var li = document.createElement("li");
      li.innerHTML =
        '<span class="mg-app__txicon' + (item.dir === "in" ? "" : " is-out") + '" aria-hidden="true">' + (item.dir === "in" ? "&#8600;" : "&#8599;") + "</span>" +
        "<b>" + item.t + "</b><small>" + item.when + "</small>" +
        '<span class="mg-app__amt' + (item.dir === "in" ? " is-in" : "") + '">' + (item.amt > 0 ? "+" : "&minus;") + fmt(Math.abs(item.amt), 0).replace("MWK ", "") + "</span>";
      return li;
    }
    SEED.forEach(function (s) { tx.appendChild(txRow(s)); });

    var balSeq = 0;
    function setBalance(n) {
      var from = balance; balance = n;
      bal.setAttribute("data-value", String(n));
      if (reduced) { bal.textContent = fmt(n); return; }
      var seq = ++balSeq, t0 = null;
      function step(ts) {
        if (seq !== balSeq) return;          // a newer change took over
        if (!t0) t0 = ts;
        var k = Math.min(1, (ts - t0) / 600);
        k = 1 - Math.pow(1 - k, 3);
        bal.textContent = fmt(from + (n - from) * k);
        if (k < 1) window.requestAnimationFrame(step);
      }
      window.requestAnimationFrame(step);
      // rAF is throttled in background tabs; whatever happens to the
      // animation, the figure must land on the real balance.
      window.setTimeout(function () { if (seq === balSeq) bal.textContent = fmt(n); }, 650);
    }

    function openFlow(which) {
      mode = which;
      flow.hidden = false;
      $("#mg-flowTitle", wallet).textContent = which === "deposit" ? "Deposit" : "Withdraw";
      $("#mg-confirm", wallet).textContent = which === "deposit" ? "Confirm deposit" : "Confirm withdrawal";
    }

    $$("[data-flow]", wallet).forEach(function (b) {
      b.addEventListener("click", function () { openFlow(b.getAttribute("data-flow")); });
    });
    $$(".mg-app__methods button", wallet).forEach(function (b) {
      b.addEventListener("click", function () {
        method = b.getAttribute("data-method");
        $$(".mg-app__methods button", wallet).forEach(function (x) { x.classList.toggle("is-on", x === b); });
      });
    });
    $$(".mg-app__amounts button", wallet).forEach(function (b) {
      b.addEventListener("click", function () {
        amount = parseInt(b.getAttribute("data-amt"), 10);
        $$(".mg-app__amounts button", wallet).forEach(function (x) { x.classList.toggle("is-on", x === b); });
      });
    });
    $("#mg-cancel", wallet).addEventListener("click", function () { flow.hidden = true; });
    $("#mg-confirm", wallet).addEventListener("click", function () {
      if (mode === "withdraw" && amount > balance) {
        toast($("#mg-wtoast", wallet), "Not enough balance for that withdrawal");
        return;
      }
      var signed = mode === "deposit" ? amount : -amount;
      setBalance(balance + signed);
      tx.insertBefore(txRow({
        t: (mode === "deposit" ? "Deposit via " : "Withdrawal to ") + method,
        when: "Just now", amt: signed, dir: mode === "deposit" ? "in" : "out"
      }), tx.firstChild);
      while (tx.children.length > 5) tx.removeChild(tx.lastChild);
      flow.hidden = true;
      toast($("#mg-wtoast", wallet), (mode === "deposit" ? "Deposited " : "Withdrew ") + fmt(amount, 0) + " via " + method);
    });
  }

  /* ========================================================= 3. brand */

  var brand = $(".mg-app--brand");
  if (brand) {
    var preview = $("#mg-preview", brand);
    var nameIn = $("#mg-bname", brand), nameOut = $("#mg-pname", brand);

    nameIn.addEventListener("input", function () {
      nameOut.textContent = nameIn.value.trim() || "Your Brokerage";
    });
    $$(".mg-app__swatches button", brand).forEach(function (b) {
      b.addEventListener("click", function () {
        $$(".mg-app__swatches button", brand).forEach(function (x) { x.classList.toggle("is-on", x === b); });
        preview.style.setProperty("--app-accent", b.getAttribute("data-accent"));
      });
    });
    $$(".mg-app__toggles input", brand).forEach(function (c) {
      c.addEventListener("change", function () {
        var row = preview.querySelector('.mg-app__prow[data-inst="' + c.getAttribute("data-inst") + '"]');
        if (row) row.hidden = !c.checked;
      });
    });
    $$("[data-theme]", brand).forEach(function (b) {
      b.addEventListener("click", function () {
        $$("[data-theme]", brand).forEach(function (x) { x.classList.toggle("is-on", x === b); });
        preview.classList.toggle("is-light", b.getAttribute("data-theme") === "light");
      });
    });
  }
})();
