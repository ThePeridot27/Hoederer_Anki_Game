/* Atmosphere that follows Luke's clarity. Runs only on the camp screen, never
 * during encounters, and never touches card content or answer checking.
 * Player setting: full | reduced (colour only) | off. */
(function () {
  "use strict";
  var tier = 0, mode = "full", running = false, timers = [];
  var STRAY = ["hungry", "inside", "listen", "open", "closer", "room", "cold", "empty", "still", "yours", "hollow", "wait"];

  function rand(a, b) { return a + Math.random() * (b - a); }
  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }
  function later(fn, ms) {
    var t = setTimeout(function () {
      var i = timers.indexOf(t); if (i >= 0) timers.splice(i, 1);
      if (running) fn();
    }, ms);
    timers.push(t);
  }
  function reduced() { return document.body.classList.contains("reduce"); }
  function speech() { return document.querySelector(".commander .speech:not(.quiet)"); }

  function swapWord() {
    var sp = speech();
    if (sp) {
      var orig = sp.textContent, words = orig.split(" ");
      if (words.length > 3) {
        var i = 1 + Math.floor(Math.random() * (words.length - 2));
        var tail = (words[i].match(/[.,!?…]+$/) || [""])[0];
        words[i] = pick(STRAY) + tail;
        sp.textContent = words.join(" ");
        setTimeout(function () { if (sp.isConnected && running) sp.textContent = orig; else if (sp.isConnected) sp.textContent = orig; }, tier >= 3 ? 650 : 380);
      }
    }
    later(swapWord, tier >= 3 ? rand(5000, 11000) : rand(9000, 17000));
  }

  function doubleWord() {
    var sp = speech();
    if (sp) {
      var orig = sp.textContent, words = orig.split(" ");
      if (words.length > 3) {
        var i = 1 + Math.floor(Math.random() * (words.length - 2));
        words.splice(i, 0, words[i].replace(/[.,!?…]+$/, ""));
        sp.textContent = words.join(" ");
        setTimeout(function () { if (sp.isConnected) sp.textContent = orig; }, 2600);
      }
    }
    later(doubleWord, rand(16000, 32000));
  }

  function twitch() {
    var p = document.querySelector(".commander .portrait");
    if (p && !reduced()) {
      p.classList.add("twitch");
      setTimeout(function () { p.classList.remove("twitch"); }, 220);
    }
    later(twitch, rand(10000, 20000));
  }

  function miscount() {
    var cells = Array.prototype.filter.call(document.querySelectorAll(".ledger .metric .v"), function (el) { return /\d/.test(el.textContent); });
    if (cells.length) {
      var el = pick(cells), orig = el.textContent;
      var digits = orig.replace(/\D/g, "");
      var pos = orig.search(/\d(?!.*\d)/); // last digit
      var d = Number(orig[pos]);
      var next = orig.slice(0, pos) + String((d + (Math.random() < 0.5 ? 1 : 9)) % 10) + orig.slice(pos + 1);
      if (digits.length) {
        el.textContent = next;
        var restore = function () { if (el.isConnected) el.textContent = orig; el.removeEventListener("mouseenter", restore); };
        el.addEventListener("mouseenter", restore);
        setTimeout(restore, 7000);
      }
    }
    later(miscount, rand(14000, 26000));
  }

  function watcher() {
    var w = document.getElementById("watcher");
    if (w) {
      w.classList.toggle("left", Math.random() < 0.5);
      w.classList.add("show");
      setTimeout(function () { w.classList.remove("show"); }, reduced() ? 900 : 1400);
    }
    later(watcher, rand(22000, 45000));
  }

  function stop() {
    running = false;
    timers.forEach(clearTimeout);
    timers = [];
    document.body.classList.remove("cl-1", "cl-2", "cl-3");
    var w = document.getElementById("watcher");
    if (w) w.classList.remove("show");
  }

  function start(t, m) {
    stop();
    tier = Math.max(0, Math.min(3, t | 0));
    mode = m || "full";
    if (mode === "off" || tier === 0) return;
    running = true;
    document.body.classList.add("cl-" + tier);
    if (mode === "reduced") return;
    if (tier >= 2) { later(swapWord, rand(5000, 10000)); later(twitch, rand(8000, 15000)); }
    if (tier >= 3) { later(watcher, rand(9000, 18000)); later(miscount, rand(4000, 9000)); later(doubleWord, rand(14000, 26000)); }
  }

  window.Unease = { start: start, stop: stop };
})();
