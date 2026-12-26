/* Ambient embers rising behind the interface. Intensity follows momentum. */
(function () {
  "use strict";
  var canvas, g, w = 0, h = 0, parts = [], running = false, intensity = 0, reduce = false, last = 0, mode = "embers", fresh = 0, hidden = false;

  function resize() {
    var dpr = 1; // soft dots: no finer than this
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function spawn(initial) {
    if (mode === "snow") {
      if (fresh > 0) { fresh--; initial = true; }
      return {
        x: Math.random() * w, y: initial ? Math.random() * h : -10,
        r: 0.7 + Math.random() * 2.2, vy: -(18 + Math.random() * 46), vx: -10 + Math.random() * 14,
        life: 0, max: 40, phase: Math.random() * Math.PI * 2, snow: true,
      };
    }
    return {
      x: Math.random() * w,
      y: initial ? Math.random() * h : h + 10,
      r: 0.6 + Math.random() * 1.8,
      vy: 12 + Math.random() * 28,
      vx: -6 + Math.random() * 12,
      life: 0,
      max: 5 + Math.random() * 8,
      phase: Math.random() * Math.PI * 2,
    };
  }

  function target() { return mode === "snow" ? 110 : Math.round(34 + intensity * 4); }

  // They are soft and slow: 30 pictures a second are enough, and none where nobody can see them (in the camp, on the table).
  function again() { setTimeout(function () { requestAnimationFrame(frame); }, 22); }
  function frame(ts) {
    if (!running) return;
    if (hidden) { running = false; g.clearRect(0, 0, w, h); return; }
    if (window.Stage && !Stage.resting()) { last = ts; again(); return; } // the view is moving: every frame goes to that
    var dt = Math.min(0.05, (ts - (last || ts)) / 1000); last = ts;
    g.clearRect(0, 0, w, h);
    while (parts.length < target()) parts.push(spawn(parts.length < 20));
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      p.life += dt;
      p.y -= p.vy * dt;
      p.x += (p.vx + Math.sin(p.life * 1.7 + p.phase) * 8) * dt;
      if (p.snow) {
        if (p.y > h + 10 || p.life > p.max || mode !== "snow") {
          if (parts.length > target() || mode !== "snow") parts.splice(i, 1); else parts[i] = spawn(false);
          continue;
        }
        var sa = Math.min(1, p.life / 1.5) * 0.75;
        g.fillStyle = "rgba(236,240,248," + sa + ")";
        g.beginPath(); g.arc(p.x, p.y, p.r, 0, Math.PI * 2); g.fill();
        continue;
      }
      var fade = Math.min(1, p.life / 1.2) * Math.max(0, 1 - p.life / p.max);
      if (p.y < -10 || p.life > p.max || mode === "snow") {
        if (parts.length > target()) parts.splice(i, 1); else parts[i] = spawn(false);
        continue;
      }
      var flick = 0.65 + 0.35 * Math.sin(p.life * 9 + p.phase);
      var a = fade * flick * 0.85;
      var grad = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 4);
      grad.addColorStop(0, "rgba(255,196,128," + a + ")");
      grad.addColorStop(0.35, "rgba(232,104,44," + a * 0.6 + ")");
      grad.addColorStop(1, "rgba(232,104,44,0)");
      g.fillStyle = grad;
      g.beginPath(); g.arc(p.x, p.y, p.r * 4, 0, Math.PI * 2); g.fill();
    }
    again();
  }

  window.Embers = {
    start: function (el) {
      canvas = el; g = canvas.getContext("2d");
      resize(); window.addEventListener("resize", resize);
      document.addEventListener("visibilitychange", function () {
        if (document.hidden) running = false; else if (!reduce) Embers.resume();
      });
      if (!reduce) Embers.resume();
    },
    resume: function () { if (running || reduce || hidden || !g) return; running = true; last = 0; requestAnimationFrame(frame); },
    /** Nobody sees them now. */
    hide: function (on) { hidden = !!on; if (!hidden) Embers.resume(); },
    setIntensity: function (v) { intensity = Math.max(0, Math.min(20, v)); },
    setMode: function (m) { var next = m === "snow" ? "snow" : "embers"; if (next === "snow" && mode !== "snow") fresh = 110; mode = next; },
    setReduced: function (on) {
      reduce = !!on;
      if (reduce) { running = false; if (g) g.clearRect(0, 0, w, h); } else Embers.resume();
    },
  };
})();
