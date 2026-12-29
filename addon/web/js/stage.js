/* The stage: how the game sits in its window (D81, D85, D88).
 *
 * - The war table is laid out once, at 1280 x 620, and scaled as a whole to fit, so its proportions never change.
 * - Pinching on the touchpad, Ctrl + wheel and Ctrl + plus / minus work like a magnifying glass over the picture:
 *   nothing is laid out again. Two fingers (or the wheel) then move the view. Ctrl + 0 puts it back.
 * - The glass glides: fingers set where it should go, and every frame goes part of the way. While it moves, the picture
 *   already drawn is only stretched (will-change), because drawing every letter again at every step is what made it
 *   stutter and blink; once it rests, everything is drawn sharp at its new size, once.
 * - On the way out from a sharp picture that isn't enough (D88): the browser would keep that sharpness for the whole page
 *   as it comes into view, up to nine times the memory, and drop pieces of it. So while a sharp picture rests, a plain
 *   copy of the page is kept with it, drawn once at its normal size (the understudy). The way out is glided on the
 *   copy, which needs nothing drawn, and the page takes over again when the glass rests.
 * - If the copy isn't ready, a transform animation that moves nothing runs until the glass rests: while one runs, the
 *   browser settles for a coarser picture that fits in memory.
 */
(function () {
  "use strict";
  var MAX = 3, app = null, table = null, note = null, drag = null;
  var at = { z: 1, x: 0, y: 0 }, to = { z: 1, x: 0, y: 0 }, moving = false, last = 0, rest = 0, told = 1, drawn = 1, coarse = null;
  var under = null, copy = null, ready = false, acting = false, soon = 0, watch = null; // the understudy: its host, the copy in it
  var TW = 1280, TH = 620;

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function bound(p) { p.x = clamp(p.x, innerWidth * (1 - p.z), 0); p.y = clamp(p.y, innerHeight * (1 - p.z), 0); return p; }
  function show() {
    // always a layer of its own, so that starting to zoom never rebuilds the page's layers
    (acting ? under : app).style.transform = "translate3d(" + at.x.toFixed(3) + "px," + at.y.toFixed(3) + "px,0) scale(" + at.z.toFixed(5) + ")";
  }

  // ---------- the understudy ----------
  /** Copy the page as it stands. In a closed shadow tree, so that no id or selector ever finds the copy. It lies over the
   *  page, too faint to see: that way the browser really has it drawn, and showing it costs nothing. */
  function rehearse() {
    soon = 0;
    if (moving || drawn <= 1 || still() || app.querySelector(".mv, .mn.on, .sh.on")) return; // the map and the water have cameras of their own; the places of the shelf are drawn anew all the time
    if (!under) {
      under = document.createElement("div");
      under.setAttribute("aria-hidden", "true"); under.setAttribute("inert", "");
      under.style.cssText = "position:fixed;left:0;top:0;width:100%;height:100%;overflow:hidden;pointer-events:none;transform-origin:0 0;will-change:transform,opacity;opacity:.001;z-index:2147483000;background:#100d0d";
      copy = under.attachShadow({ mode: "closed" });
      [].forEach.call(document.querySelectorAll('style, link[rel="stylesheet"]'), function (s) { copy.appendChild(s.cloneNode(true)); });
      var calm = document.createElement("style");
      calm.textContent = "*, *::before, *::after { animation: none !important; transition: none !important; will-change: auto !important; caret-color: transparent; }";
      copy.appendChild(calm);
      [].forEach.call(document.querySelectorAll("body > svg"), function (s) { copy.appendChild(s.cloneNode(true)); }); // the icons
      copy.appendChild(document.createElement("body")).style.cssText = "margin:0;position:absolute;inset:0;overflow:hidden";
      document.body.appendChild(under);
    }
    var twin = app.cloneNode(true), old = copy.lastChild, was = app.querySelectorAll("*"), now = twin.querySelectorAll("*");
    twin.style.transform = "none"; twin.style.willChange = "auto";
    old.className = document.body.className;
    old.replaceChildren(twin);
    for (var i = 0; i < was.length; i++) { // what a copy of the markup leaves out
      var a = was[i], b = now[i];
      if (a.scrollTop || a.scrollLeft) { b.scrollTop = a.scrollTop; b.scrollLeft = a.scrollLeft; }
      if (a.nodeName === "INPUT" || a.nodeName === "TEXTAREA") b.value = a.value;
      else if (a.nodeName === "CANVAS" && a.width) { try { b.getContext("2d").drawImage(a, 0, 0); } catch (e) { /* stays empty */ } }
      else if (a.nodeName === "AUDIO" || a.nodeName === "VIDEO") b.removeAttribute("autoplay");
    }
    under.style.transform = "translate3d(0,0,0) scale(1)"; under.style.display = "";
    ready = true;
  }
  function rehearseSoon() {
    clearTimeout(soon); soon = drawn > 1 ? setTimeout(rehearse, 160) : 0;
    if (drawn > 1 && !watch) { // whatever changes on the magnified page changes in the copy a moment later
      watch = new MutationObserver(function (list) { if (!moving && list.some(function (m) { return m.target !== app; })) rehearseSoon(); });
      watch.observe(app, { subtree: true, childList: true, characterData: true, attributes: true });
    }
  }
  function curtain() { // the page itself again
    if (!acting) return;
    acting = false;
    under.style.opacity = ".001";
  }
  function dismiss() {
    clearTimeout(soon); soon = 0; curtain();
    if (watch) { watch.disconnect(); watch = null; }
    if (ready) { ready = false; under.style.display = "none"; copy.lastChild.replaceChildren(); }
  }
  function still() { return !!document.querySelector(".quick, .reduce"); }
  function sharpen() {
    rest = 0; drawn = to.z;
    if (coarse) { coarse.cancel(); coarse = null; }
    if (acting) { curtain(); show(); }
    app.style.willChange = "auto"; if (note && to.z !== told) note(told = to.z);
    if (drawn > 1) rehearseSoon(); else dismiss();
  }
  function go() {
    clearTimeout(rest); rest = 0;
    if (!acting && !coarse && to.z < drawn - 0.01) {
      if (ready && !still()) { acting = true; show(); under.style.opacity = "1"; }
      else coarse = app.animate([{ translate: "0px" }, { translate: "0.02px" }], { duration: 6e5, iterations: Infinity });
    }
    if (!acting) app.style.willChange = coarse ? "auto" : "transform";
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
  function reset() { if (to.z !== 1 || at.z !== 1) { to = { z: 1, x: 0, y: 0 }; at = { z: 1, x: 0, y: 0 }; moving = false; told = 1; clearTimeout(rest); curtain(); show(); sharpen(); } }
  function move(dx, dy, now) {
    var ox = to.x, oy = to.y;
    to = bound({ z: to.z, x: to.x - dx, y: to.y - dy });
    var did = Math.abs(to.x - ox) > 0.5 || Math.abs(to.y - oy) > 0.5;
    if (did) { if (now) { at.x += to.x - ox; at.y += to.y - oy; } go(); }
    return did;
  }

  function onWheel(e) {
    if (e.target.closest && e.target.closest(".cz-preview, .mv, .mn.full")) return; // there the wheel frames a portrait, or moves over the map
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
      window.addEventListener("resize", function () { to = bound(to); at = { z: to.z, x: to.x, y: to.y }; show(); fit(); if (drawn > 1) rehearseSoon(); });
      // while the copy is on stage the page under it isn't where it looks (pointer-events would redraw the whole page)
      ["pointerdown", "mousedown", "click"].forEach(function (k) { window.addEventListener(k, function (e) { if (acting && e.isTrusted) { e.preventDefault(); e.stopImmediatePropagation(); } }, true); });
      window.addEventListener("scroll", function () { if (drawn > 1 && !moving) rehearseSoon(); }, true);
      // with a mouse: hold the wheel button and drag
      window.addEventListener("pointerdown", function (e) { if (to.z > 1 && e.button === 1) { drag = [e.clientX, e.clientY]; e.preventDefault(); } }, true);
      window.addEventListener("pointermove", function (e) { if (drag) { move(drag[0] - e.clientX, drag[1] - e.clientY, true); drag = [e.clientX, e.clientY]; } }, true);
      window.addEventListener("pointerup", function () { drag = null; }, true);
    },
    fit: fit, reset: reset, zoom: function () { return to.z; }, zoomAt: zoomAt, resting: function () { return !moving && !rest; },
    understudy: function () { return { ready: ready, acting: acting }; },
  };
})();
