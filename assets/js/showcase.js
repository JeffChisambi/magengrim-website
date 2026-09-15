/* ==========================================================================
   Magengrim — "What We Build" showcase
   Three tabs on the left drive three working demos on the laptop screen:
   a trading desk (watchlist, chart, order ticket), a wallet (deposit and
   withdraw flows, a ledger) and a brand studio (rename and re-skin the app
   live). Everything is illustrative — the screen says so — and nothing
   leaves the page. No dependencies.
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

  // MSE names are real; every figure is illustrative and the screen says so.
  var STOCKS = [
    { sym: "NBM",      name: "National Bank of Malawi", px: 1940.00, chg: 2.14 },
    { sym: "FDH",      name: "FDH Bank",                px: 212.50,  chg: 1.02 },
    { sym: "STANDARD", name: "Standard Bank Malawi",    px: 2850.00, chg: -0.61 },
    { sym: "TNM",      name: "Telekom Networks Malawi", px: 27.00,   chg: -1.36 },
    { sym: "NICO",     name: "NICO Holdings",           px: 1345.00, chg: 0.84 },
    { sym: "AIRTEL",   name: "Airtel Malawi",           px: 118.00,  chg: 3.51 },
    { sym: "ILLOVO",   name: "Illovo Sugar Malawi",     px: 1620.00, chg: 0.00 },
    { sym: "PCL",      name: "Press Corporation",       px: 3210.00, chg: -0.42 }
  ];
  var RANGE_N = { "1D": 48, "1W": 60, "1M": 66, "1Y": 90 };

  // deterministic per symbol+range, so a chart looks the same every visit
  function rng(seed) {
    var s = seed >>> 0;
    return function () {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }
  function hash(str) {
    var h = 2166136261;
    for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function series(stock, range) {
    var n = RANGE_N[range] || 48;
    var r = rng(hash(stock.sym + range));
    var drift = stock.chg / 100 / n;
    var vol = (range === "1Y" ? 0.05 : range === "1M" ? 0.03 : 0.012);
    var v = stock.px / (1 + stock.chg / 100), out = [];
    for (var i = 0; i < n; i++) {
      v = v * (1 + drift + (r() - 0.5) * vol);
      out.push(v);
    }
    // land on today's price so the chart agrees with the header
    var k = stock.px / out[n - 1];
    return out.map(function (x, i) { return x * (1 + (k - 1) * (i / (n - 1))); });
  }
  function pathFor(vals, w, h, pad) {
    var min = Math.min.apply(null, vals), max = Math.max.apply(null, vals);
    var span = (max - min) || 1;
    var pts = vals.map(function (v, i) {
      var x = (i / (vals.length - 1)) * w;
      var y = pad + (1 - (v - min) / span) * (h - pad * 2);
      return [x, y];
    });
    var d = "M" + pts[0][0].toFixed(1) + "," + pts[0][1].toFixed(1);
    for (var i = 1; i < pts.length; i++) {
      var p0 = pts[i - 1], p1 = pts[i], cx = ((p0[0] + p1[0]) / 2).toFixed(1);
      d += " C" + cx + "," + p0[1].toFixed(1) + " " + cx + "," + p1[1].toFixed(1) + " " + p1[0].toFixed(1) + "," + p1[1].toFixed(1);
    }
    return { line: d, area: d + " L" + w + "," + h + " L0," + h + " Z" };
  }

  var invest = $(".mg-app--invest");
  if (invest) {
    var list = $("#mg-stocks", invest);
    var cur = STOCKS[0], range = "1D", side = "buy", qty = 10;

    STOCKS.forEach(function (s) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button";
      b.className = "mg-app__stock" + (s === cur ? " is-on" : "");
      b.setAttribute("data-sym", s.sym);
      b.innerHTML = "<b>" + s.sym + "</b><small>" + s.name + "</small>" +
        '<span class="mg-app__chg ' + (s.chg >= 0 ? "is-up" : "is-down") + '">' + (s.chg >= 0 ? "+" : "") + s.chg.toFixed(2) + "%</span>";
      b.addEventListener("click", function () { cur = s; paint(); });
      li.appendChild(b);
      list.appendChild(li);
    });

    var svg = $("#mg-svg", invest), line = $("#mg-line", invest), area = $("#mg-area", invest);

    function paint() {
      $$(".mg-app__stock", invest).forEach(function (b) {
        b.classList.toggle("is-on", b.getAttribute("data-sym") === cur.sym);
      });
      $("#mg-sym", invest).textContent = cur.sym;
      $("#mg-name", invest).textContent = cur.name;
      $("#mg-px", invest).textContent = fmt(cur.px);
      var chg = $("#mg-chg", invest);
      chg.textContent = (cur.chg >= 0 ? "+" : "") + cur.chg.toFixed(2) + "%";
      chg.className = "mg-app__chg " + (cur.chg >= 0 ? "is-up" : "is-down");
      line.setAttribute("stroke", cur.chg >= 0 ? "var(--app-up)" : "var(--app-down)");

      var p = pathFor(series(cur, range), 600, 220, 14);
      line.setAttribute("d", p.line);
      area.setAttribute("d", p.area);
      if (!reduced) {
        var len = line.getTotalLength();
        line.style.strokeDasharray = len;
        line.style.strokeDashoffset = len;
        line.getBoundingClientRect();
        line.style.transition = "stroke-dashoffset 700ms cubic-bezier(0.22,0.61,0.36,1)";
        line.style.strokeDashoffset = 0;
      }
      ticket();
    }

    function ticket() {
      $("#mg-qty", invest).textContent = qty;
      $("#mg-tpx", invest).textContent = fmt(cur.px);
      $("#mg-total", invest).textContent = fmt(cur.px * qty);
      var place = $("#mg-place", invest);
      place.textContent = (side === "buy" ? "Buy " : "Sell ") + cur.sym;
      place.style.background = side === "buy" ? "" : "var(--app-down)";
    }

    $$(".mg-app__ranges button", invest).forEach(function (b) {
      b.addEventListener("click", function () {
        range = b.getAttribute("data-range");
        $$(".mg-app__ranges button", invest).forEach(function (x) { x.classList.toggle("is-on", x === b); });
        paint();
      });
    });
    $$(".mg-app__seg [data-side]", invest).forEach(function (b) {
      b.addEventListener("click", function () {
        side = b.getAttribute("data-side");
        $$(".mg-app__seg [data-side]", invest).forEach(function (x) { x.classList.toggle("is-on", x === b); });
        ticket();
      });
    });
    $$(".mg-app__stepper [data-step]", invest).forEach(function (b) {
      b.addEventListener("click", function () {
        qty = Math.max(1, Math.min(999, qty + parseInt(b.getAttribute("data-step"), 10) * (qty >= 100 ? 10 : 1)));
        ticket();
      });
    });
    $("#mg-place", invest).addEventListener("click", function () {
      var orders = $("#mg-orders", invest);
      var empty = orders.querySelector(".mg-app__empty");
      if (empty) empty.remove();
      var li = document.createElement("li");
      li.innerHTML = "<b>" + (side === "buy" ? "Bought " : "Sold ") + qty + " " + cur.sym + "</b><span>" + fmt(cur.px * qty, 0) + "</span>";
      orders.insertBefore(li, orders.firstChild);
      while (orders.children.length > 4) orders.removeChild(orders.lastChild);
      toast($("#mg-toast", invest), "Order placed: " + (side === "buy" ? "buy " : "sell ") + qty + " " + cur.sym);
    });

    paint();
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
