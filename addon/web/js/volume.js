/* How loud things are: what is around one (the camp, the fire, the fighting under the cards) apart from the game's own sounds
 * (cards, pages, coins), so that music can go on beside it.
 *
 * A button in the top bar opens two sliders; comma and full stop make the surroundings quieter and louder from anywhere, also
 * under a card or in a scene. What is heard changes at once; what is kept is written a moment later.
 */
window.Volume = (function () {
  "use strict";
  var U = {}, open = false, note = null, gone = 0, late = {};
  var NAMES = { amb_volume: "Around you", sfx_volume: "The game's own sounds" }, STEP = .05;
  function settings() { return (U.G && U.G.settings) || {}; }
  /** The volume of the surroundings, 0 to 1; 0 also where the ambience was switched off before it had a volume. */
  function around() { var s = settings(); return s.ambience === false ? 0 : s.amb_volume == null ? .35 : s.amb_volume; }
  function get(key) { return key === "amb_volume" ? around() : settings()[key] == null ? .5 : settings()[key]; }
  function set(key, v) {
    var s = settings(); v = Math.round(Math.max(0, Math.min(1, v)) * 100) / 100; if (key === "amb_volume" && v > 0 && s.ambience === false) { s.ambience = true; U.save("ambience", true); }
    s[key] = v; U.heard(); clearTimeout(late[key]); late[key] = setTimeout(function () { U.save(key, v); }, 450); fill();
  }
  function sliders() {
    return Object.keys(NAMES).map(function (k) { var v = Math.round(get(k) * 100); return '<label class="vol-row"><span>' + NAMES[k] + '</span><b>' + v + '</b><input type="range" min="0" max="100" step="5" value="' + v + '" data-vol="' + k + '" aria-label="' + NAMES[k] + '"></label>'; }).join("");
  }
  function fill() { // whatever shows the numbers now: the little page under the button, the settings
    document.querySelectorAll("[data-vol]").forEach(function (i) { var v = Math.round(get(i.dataset.vol) * 100); if (Number(i.value) !== v) i.value = v; var b = i.parentNode.querySelector("b"); if (b) b.textContent = v; });
    var btn = document.getElementById("btnSound"); if (btn) btn.classList.toggle("mute", around() === 0 && get("sfx_volume") === 0);
  }
  function show(on) {
    var btn = document.getElementById("btnSound"), box = document.getElementById("vol"); if (!btn || !box) return; open = on; box.hidden = !on; btn.setAttribute("aria-expanded", on);
    if (on) box.innerHTML = sliders() + '<p>' + U.kbd(",") + " quieter around you " + U.kbd(".") + " louder</p>";
  }
  function tell() { // a line at the edge of the page, for as long as one listens
    if (!note) { note = document.createElement("div"); note.className = "vol-note"; note.setAttribute("role", "status"); document.getElementById("app").appendChild(note); }
    var v = Math.round(around() * 100); note.innerHTML = "<span>" + NAMES.amb_volume + "</span><i><em style=\"width:" + v + "%\"></em></i><b>" + (v || "off") + "</b>"; note.classList.add("on"); clearTimeout(gone); gone = setTimeout(function () { note.classList.remove("on"); }, 1400);
  }
  function key(e) {
    if ((e.key !== "," && e.key !== ".") || e.ctrlKey || e.metaKey || e.altKey) return false; var t = e.target && e.target.tagName; if ((t === "INPUT" && e.target.type !== "range") || t === "TEXTAREA" || t === "SELECT") return false;
    e.preventDefault(); e.stopPropagation(); set("amb_volume", around() + (e.key === "," ? -STEP : STEP)); if (!open) tell(); return true;
  }
  function begin(u) {
    U = u; var btn = document.getElementById("btnSound"); if (btn) btn.addEventListener("click", function (e) { e.stopPropagation(); show(!open); });
    document.addEventListener("input", function (e) { var k = e.target.dataset && e.target.dataset.vol; if (k) set(k, Number(e.target.value) / 100); });
    document.addEventListener("pointerdown", function (e) { if (open && !e.target.closest(".vol-wrap")) show(false); }, true);
    window.addEventListener("keydown", function (e) { if (open && e.key === "Escape") { e.preventDefault(); e.stopPropagation(); show(false); return; } key(e); }, true); // a held key goes on turning it: nothing is answered by it
    fill();
  }
  return { begin: begin, around: around, sliders: sliders, fill: fill, close: function () { show(false); }, get open() { return open; } };
})();
