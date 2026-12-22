/* The stage: how the game sits in its window (D81, D85).
 *
 * - The war table is laid out once, at 1280 x 620, and scaled as a whole to fit, so its proportions never change.
 * - Pinching on the touchpad, Ctrl + wheel and Ctrl + plus / minus work like a magnifying glass over the picture:
 *   nothing is laid out again. Two fingers (or the wheel) then move the view. Ctrl + 0 puts it back.
 * - The glass glides: fingers set where it should go, and every frame goes part of the way. While it moves, the picture
 *   already drawn is only stretched (will-change), because drawing every letter again at every step is what made it
 *   stutter and blink; once it rests, everything is drawn sharp at its new size, once.
 */
(function () {
  "use strict";
  var MAX = 3, app = null, table = null, note = null, drag = null;
  var at = { z: 1, x: 0, y: 0 }, to = { z: 1, x: 0, y: 0 }, moving = false, last = 0, rest = 0, told = 1;
  var TW = 1280, TH = 620;

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function bound(p) { p.x = clamp(p.x, innerWidth * (1 - p.z), 0); p.y = clamp(p.y, innerHeight * (1 - p.z), 0); return p; }
  function show() {
    // always a layer of its own, so that starting to zoom never rebuilds the page's layers
    app.style.transform = "translate3d(" + at.x.toFixed(3) + "px," + at.y.toFixed(3) + "px,0) scale(" + at.z.toFixed(5) + ")";
  }
  function still() { return !!document.querySelector(".quick, .reduce"); }
  function sharpen() { rest = 0; app.style.willChange = "auto"; if (note && to.z !== told) note(told = to.z); }
  function go() {
    clearTimeout(rest); rest = 0; app.style.willChange = "transform";
    if (still()) { at = { z: to.z, x: to.x, y: to.y }; show(); rest = setTimeout(sharpen, 260); return; }
    if (!moving) { moving = true; last = 0; requestAnimationFrame(frame); }
  }
  function frame(ts) {
    var dt = Math.min(0.05, last ? (ts - last) / 1000 : 0.016), k = 1 - Math.exp(-dt * 17); last = ts;
    // all three move by the same share, so the point under the fingers stays under them all the way
    at.z += (to.z - at.z) * k; at.x += (to.x - at.x) * k; at.y += (to.y - at.y) * k;
    if (Math.abs(to.z - at.z) < 0.0008 && Math.abs(to.x - at.x) < 0.12 && Math.abs(to.y - at.y) < 0.12) { at = { z: to.z, x: to.x, y: to.y }; moving = false; }
    show();
    if (moving) requestAnimationFrame(frame); else rest = setTimeout(sharpen, 260);
  }
  /** Magnify by f, keeping the point under (cx, cy) where it is. */
  function zoomAt(f, cx, cy) {
    var z = clamp(to.z * f, 1, MAX);
    if (f < 1 && z < 1.02) z = 1;
    if (z === to.z) return;
    // the point of the page now meant to be under the fingers stays there
    to = bound({ z: z, x: cx - ((cx - to.x) * z) / to.z, y: cy - ((cy - to.y) * z) / to.z });
    go();
  }
  function reset() { if (to.z !== 1 || at.z !== 1) { to = { z: 1, x: 0, y: 0 }; at = { z: 1, x: 0, y: 0 }; moving = false; told = 1; clearTimeout(rest); show(); sharpen(); } }
  function move(dx, dy, now) {
    var ox = to.x, oy = to.y;
    to = bound({ z: to.z, x: to.x - dx, y: to.y - dy });
    var did = Math.abs(to.x - ox) > 0.5 || Math.abs(to.y - oy) > 0.5;
    if (did) { if (now) { at.x += to.x - ox; at.y += to.y - oy; } go(); }
    return did;
  }

  function onWheel(e) {
    if (e.target.closest && e.target.closest(".cz-preview, .mv")) return; // there the wheel frames a portrait, or moves over the map
    var k = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1, dx = e.deltaX * k, dy = e.deltaY * k;
    if (e.ctrlKey || e.metaKey) { // a pinch arrives as Ctrl + wheel, in small steps
      e.preventDefault(); e.stopPropagation();
      zoomAt(Math.exp(-clamp(dy, -40, 40) * (Math.abs(dy) < 30 ? 0.012 : 0.006)), e.clientX, e.clientY);
    } else if (to.z > 1 && move(e.shiftKey && !dx ? dy : dx, e.shiftKey && !dx ? 0 : dy)) {
      e.preventDefault(); e.stopPropagation(); // at the edge of the view, the wheel scrolls the page underneath as usual
    }
  }
  function onKey(e) {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    var f = e.key === "+" || e.key === "=" ? 1.2 : e.key === "-" || e.key === "_" ? 1 / 1.2 : e.key === "0" ? 0 : null;
    if (f === null) return;
    e.preventDefault(); e.stopPropagation();
    if (window.CampaignMap && CampaignMap.active()) { if (f) CampaignMap.zoom(f); else CampaignMap.whole(); return; }
    if (f) zoomAt(f, innerWidth / 2, innerHeight / 2); else { to = { z: 1, x: 0, y: 0 }; go(); }
  }

  /** Scale the table to the room between the top bar and the keys. */
  function fit() {
    table = document.querySelector("#screen > .table");
    if (!table) return;
    var scr = document.getElementById("screen"), w = scr.clientWidth, h = scr.clientHeight;
    var s = Math.min(w / (TW + 8), h / TH);
    table.style.transform = "translate(" + ((w - TW * s) / 2).toFixed(2) + "px," + Math.max(0, (h - TH * s) / 2).toFixed(2) + "px) scale(" + s.toFixed(4) + ")";
  }

  window.Stage = {
    init: function (el, onZoom) {
      app = el; note = onZoom;
      app.style.transformOrigin = "0 0"; show();
      window.addEventListener("wheel", onWheel, { passive: false, capture: true });
      window.addEventListener("keydown", onKey, true);
      window.addEventListener("resize", function () { to = bound(to); at = { z: to.z, x: to.x, y: to.y }; show(); fit(); });
      // with a mouse: hold the wheel button and drag
      window.addEventListener("pointerdown", function (e) { if (to.z > 1 && e.button === 1) { drag = [e.clientX, e.clientY]; e.preventDefault(); } }, true);
      window.addEventListener("pointermove", function (e) { if (drag) { move(drag[0] - e.clientX, drag[1] - e.clientY, true); drag = [e.clientX, e.clientY]; } }, true);
      window.addEventListener("pointerup", function () { drag = null; }, true);
    },
    fit: fit, reset: reset, zoom: function () { return to.z; }, zoomAt: zoomAt, resting: function () { return !moving && !rest; },
  };
})();
