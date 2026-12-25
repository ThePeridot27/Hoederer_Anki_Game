/* The test page's own controls: nothing here goes into the add-on. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); }, SKIES = [["frost", "Clear frost"], ["cloud", "Heavy cloud"], ["snow", "Snow"], ["mist", "Mist"], ["thaw", "Thaw"]], w = { sign: "snow" }, day = new Date(), run = false;
  var pad = function (n) { return (n < 10 ? "0" : "") + n; };
  function clock() { var d = new Date(day.getTime()), m = +$("hour").value; d.setHours(Math.floor(m / 60), m % 60, 0, 0); return d; }
  function away(d) { return d < 1 ? 0 : Math.min(1, (d - 1) / 4); }
  function put() {
    var m = Math.round(+$("hour").value), s = +$("study").value, a = +$("away").value; $("hourT").textContent = pad(Math.floor(m / 60)) + ":" + pad(m % 60);
    $("studyT").textContent = s >= 100 ? "all of it" : s ? s + "%" : "nothing yet"; $("awayT").textContent = a < 1 ? "none" : (a % 1 ? a.toFixed(2).replace(/0$/, "") : a) + (a === 1 ? " day" : " days");
    Array.prototype.forEach.call($("sky").children, function (b) { b.setAttribute("aria-pressed", b.dataset.k === w.sign); }); Place.set({ at: clock(), sign: w.sign, study: s / 100, away: away(a) }); if (window.Around) Around.set();
  }
  $("sky").innerHTML = SKIES.map(function (s) { return '<button data-k="' + s[0] + '">' + s[1] + "</button>"; }).join("");
  $("sky").onclick = function (e) { var b = e.target.closest("button"); if (b) { w.sign = b.dataset.k; put(); } };
  ["hour", "study", "away"].forEach(function (k) { $(k).oninput = put; });
  function real() { var d = new Date(); $("hour").value = d.getHours() * 60 + d.getMinutes(); } real();
  $("nowB").onclick = function () { run = false; $("run").setAttribute("aria-pressed", false); real(); put(); };
  $("run").onclick = function () { run = !run; this.setAttribute("aria-pressed", run); };
  $("fold").onclick = function () { var s = $("panel").classList.toggle("shut"); this.textContent = s ? "Controls" : "Hide"; this.setAttribute("aria-expanded", !s); };
  $("sound").onclick = function () { if (!window.Around) return; var on = Around.toggle((CAMP_ART.places["toll.yard"] || {}).sounds); this.setAttribute("aria-pressed", on); };
  setInterval(function () { if (run) { $("hour").value = (+$("hour").value + 2) % 1440; put(); } }, 100);
  setInterval(function () { var m = Place.meter(); if (!m.ms) return; $("fps").textContent = Math.round(1000 / m.ms) + " fps"; $("more").textContent = m.ms.toFixed(1) + " ms · " + m.w + " × " + m.h + (m.scale < 1 ? " (made coarser)" : "") + (m.slow ? " · light version" : ""); }, 400);
  var host = $("place"), down = null;
  host.addEventListener("pointermove", function (e) { Place.look(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); });
  host.addEventListener("click", function (e) { if (down) { down = null; Place.lean(null); } else { down = Place.at(e.clientX / innerWidth, e.clientY / innerHeight); Place.lean(down, 2.1); } });
  addEventListener("keydown", function (e) { if (e.key === "Escape") { down = null; Place.lean(null); } });
  function fail(t) { $("fail").hidden = false; $("why").textContent = t; }
  Place.init({ report: function (e) { console.error(e); fail("Something went wrong here: " + (e && e.message || e)); } }); put();
  Place.show(host, "toll.yard").then(function (ok) { if (!ok) fail("This browser can't draw the live version (no WebGL2)."); });
})();
