/* ==========================================================================
   Magengrim — payments card
   Pointer tilt with a tracked specular sweep, plus a click/keyboard flip to
   the card's back. Progressive enhancement: without JS the card still
   renders, just static.
   ========================================================================== */

(function () {
  'use strict';

  var reduced = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var MAX = 11;   // peak tilt in degrees

  function init(root) {
    var stage = root.querySelector('[data-mg-stage]');
    var card = root.querySelector('[data-mg-card]');
    var sheens = root.querySelectorAll('[data-mg-sheen]');
    if (!stage || !card) return;

    /* ---------------------------------------------------- tilt + sheen */
    var frame = null;
    var pending = null;

    function apply() {
      frame = null;
      if (!pending) return;
      card.style.setProperty('--rx', pending.rx.toFixed(2) + 'deg');
      card.style.setProperty('--ry', pending.ry.toFixed(2) + 'deg');
      for (var i = 0; i < sheens.length; i++) {
        sheens[i].style.setProperty('--mx', pending.mx.toFixed(1) + '%');
        sheens[i].style.setProperty('--my', pending.my.toFixed(1) + '%');
      }
    }

    function onMove(e) {
      if (reduced) return;
      var b = stage.getBoundingClientRect();
      if (!b.width || !b.height) return;
      var px = (e.clientX - b.left) / b.width;     // 0..1 across the stage
      var py = (e.clientY - b.top) / b.height;
      pending = {
        ry: (px - 0.5) * 2 * MAX,
        rx: (0.5 - py) * 2 * MAX * 0.72,
        mx: px * 100,
        my: py * 100
      };
      if (!frame) frame = requestAnimationFrame(apply);
    }

    function onEnter() {
      if (reduced) return;
      root.setAttribute('data-hover', 'true');
      root.setAttribute('data-tilting', 'true');
    }

    function onLeave() {
      root.removeAttribute('data-hover');
      root.removeAttribute('data-tilting');
      pending = null;
      if (frame) { cancelAnimationFrame(frame); frame = null; }
      card.style.setProperty('--rx', '0deg');
      card.style.setProperty('--ry', '0deg');
    }

    stage.addEventListener('pointermove', onMove);
    stage.addEventListener('pointerenter', onEnter);
    stage.addEventListener('pointerleave', onLeave);

    /* ---------------------------------------------------------- flip */
    var flipped = false;

    function toggleFlip() {
      flipped = !flipped;
      card.style.setProperty('--flip', flipped ? '180deg' : '0deg');
      card.setAttribute('aria-pressed', String(flipped));
      card.setAttribute('aria-label',
        flipped
          ? 'Magengrim platform card, back shown. Activate to show the front.'
          : 'Magengrim platform card, front shown. Activate to show the back.');
    }

    card.addEventListener('click', toggleFlip);
    card.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') {
        e.preventDefault();
        toggleFlip();
      }
    });
  }

  function boot() {
    var roots = document.querySelectorAll('[data-mg-paycard]');
    for (var i = 0; i < roots.length; i++) init(roots[i]);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
