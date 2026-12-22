/* The stage: how the game sits in its window (D81).
 *
 * - The war table is laid out once, at 1280 x 620, and scaled as a whole to fit, so its proportions never change.
 * - Pinching on the touchpad, Ctrl + wheel and Ctrl + plus / minus work like a magnifying glass over the picture:
 *   nothing is laid out again. Two fingers (or the wheel) then move the view. Ctrl + 0 puts it back.
 */
(function () {
  "use strict";
  var MAX = 4, z = 1, x = 0, y = 0, app = null, table = null, note = null, pan = null;
  var TW = 1280, TH = 620;

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function apply() {
    x = clamp(x, innerWidth * (1 - z), 0);
    y = clamp(y, innerHeight * (1 - z), 0);
    app.style.transform = z === 1 ? "" : "translate(" + x.toFixed(2) + "px," + y.toFixed(2) + "px) scale(" + z.toFixed(4) + ")";
    document.body.classList.toggle("magnified", z > 1);
  }
  /** Magnify by f, keeping the point under (cx, cy) where it is. */
  function zoomAt(f, cx, cy) {
    var was = z;
    z = clamp(z * f, 1, MAX);
    if (z < 1.02) z = 1;
    x = cx - ((cx - x) * z) / was;
    y = cy - ((cy - y) * z) / was;
    apply();
    if (z !== was && note) note(z);
  }
  function reset() { if (z !== 1) { z = 1; x = y = 0; apply(); } }
  function move(dx, dy) {
    var ox = x, oy = y;
    x -= dx; y -= dy; apply();
    return Math.abs(x - ox) > 0.5 || Math.abs(y - oy) > 0.5;
  }

  function onWheel(e) {
    if (e.target.closest && e.target.closest(".cz-preview, .mv")) return; // there the wheel frames a portrait, or moves over the map
    var k = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1, dx = e.deltaX * k, dy = e.deltaY * k;
    if (e.ctrlKey || e.metaKey) { // a pinch arrives as Ctrl + wheel, in small steps
      e.preventDefault(); e.stopPropagation();
      zoomAt(Math.exp(-clamp(dy, -20, 20) * 0.011), e.clientX, e.clientY);
    } else if (z > 1 && move(e.shiftKey && !dx ? dy : dx, e.shiftKey && !dx ? 0 : dy)) {
      e.preventDefault(); e.stopPropagation(); // at the edge of the view, the wheel scrolls the page underneath as usual
    }
  }
  function onKey(e) {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    var f = e.key === "+" || e.key === "=" ? 1.2 : e.key === "-" || e.key === "_" ? 1 / 1.2 : e.key === "0" ? 0 : null;
    if (f === null) return;
    e.preventDefault(); e.stopPropagation();
    if (window.CampaignMap && CampaignMap.active()) { if (f) CampaignMap.zoom(f); else CampaignMap.whole(); return; }
    if (f) zoomAt(f, innerWidth / 2, innerHeight / 2); else reset();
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
      app.style.transformOrigin = "0 0";
      window.addEventListener("wheel", onWheel, { passive: false, capture: true });
      window.addEventListener("keydown", onKey, true);
      window.addEventListener("resize", function () { apply(); fit(); });
      // with a mouse: hold the wheel button and drag
      window.addEventListener("pointerdown", function (e) { if (z > 1 && e.button === 1) { pan = [e.clientX, e.clientY]; e.preventDefault(); } }, true);
      window.addEventListener("pointermove", function (e) { if (pan) { move(pan[0] - e.clientX, pan[1] - e.clientY); pan = [e.clientX, e.clientY]; } }, true);
      window.addEventListener("pointerup", function () { pan = null; }, true);
    },
    fit: fit, reset: reset, zoom: function () { return z; }, zoomAt: zoomAt,
  };
})();
