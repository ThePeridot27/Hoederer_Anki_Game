/* The test page for what happens behind the cards of the Siege and the watch (D108): the game's own files, without the game. */
(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); }, S = { horror_effects: "full", reduce_motion: matchMedia("(prefers-reduced-motion: reduce)").matches, sfx_volume: .5, ambience: true }, amb = .45, door = true, voice = true, D = null, momentum = 0, hall = false, card = null, phase = "prompt", at = 0, t0 = performance.now(), used = {};
  window.Volume = { around: function () { return amb; }, fill: function () {} };
  function sec() { return (performance.now() - t0) / 250; } // four times as fast
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  var words = [], P = TEST.mind.places; for (var i = 0; i < 24; i++) P.forEach(function (p) { var w = p.words[(i * 5 + 2) % p.words.length]; if (words.indexOf(w) < 0) words.push(w); });
  function sitting() { D = Dread.make({ horror: S.horror_effects, day: 9, seen: Object.assign({}, TEST.kept, used), door: function () { return hall; }, still: S.reduce_motion, remember: function (id) { used[id] = 9; } }); mood(true); }
  function mood(now) { var m = { dread: D.value, warm: (1 - Math.pow(.8, momentum)) * (1 - .8 * D.value), arc: D.arc, now: now }; Reflection.mood(m); Halls.mood(m); document.body.style.setProperty("--dread", m.dread.toFixed(2)); document.body.style.setProperty("--warm", m.warm.toFixed(2)); return m; }
  function moment(id, wait) { if (id) Reflection.moment(id, { wait: wait, seen: function (x) { D.began(x, sec()); } }); }
  function edge(c) { var p = $("#plate"); p.classList.remove("warm", "dim"); void p.offsetWidth; p.classList.add(c); }
  function draw() {
    var w = card, done = phase !== "prompt"; hall = door && Reflection.can(w[0]) && Reflection.beside(w[0], {}); if (!hall) Reflection.close();
    $("#run").textContent = momentum + " in a row";
    $("#plate").innerHTML = done ? '<div class="read" lang="ja">' + esc(w[2]) + '</div><div class="word small" lang="ja">' + esc(w[1]) + '</div><div class="verdict ' + (phase === "right" ? 'good">Held' + (momentum > 2 ? " · " + momentum + " in a row" : "") : 'bad">Lost') + '</div><div class="mean">' + esc(w[3].replace(/&nbsp;/g, " ")) + "</div>" : '<div class="word" lang="ja">' + esc(w[1]) + '</div><p class="ask">How would it have gone?</p>';
    $("#acts").innerHTML = done ? '<button class="go" data-a="next">Next card<kbd>Enter</kbd></button>' : '<button data-a="none">Didn’t know it<kbd>3</kbd></button><button data-a="wrong">Wrong<kbd>2</kbd></button><button class="go" data-a="right">Right<kbd>1</kbd></button>';
  }
  function say() {
    if (!voice || !window.speechSynthesis) return; Sfx.duck(3); var w = card; setTimeout(function () { if (card !== w) return; var u = new SpeechSynthesisUtterance(w[2].split(/[、,・ ]/)[0]); u.lang = "ja-JP"; var v = speechSynthesis.getVoices().filter(function (x) { return /^ja/i.test(x.lang); })[0]; if (!v) return; u.voice = v; u.onend = function () { if (card === w) Sfx.unduck(); }; speechSynthesis.cancel(); speechSynthesis.speak(u); }, 320);
  }
  function act(a) {
    if (a === "next") { if (phase === "prompt") return; Reflection.answered({ id: card[0], light: phase === "right" ? ["h", 24, 0, .154] : ["l", 0, 0, 0] }); card = words[++at % words.length]; phase = "prompt"; $("#plate").classList.remove("warm", "dim"); mood(); draw(); moment(D.next(sec()), 1.2 + Math.random() * 3); return; }
    if (phase !== "prompt") return;
    if (a === "right") { momentum++; phase = "right"; draw(); edge("warm"); Sfx.hit(momentum); var r = D.right(momentum, sec()), m = mood(); Halls.ease(m); if (r.eased) Halls.release(); Reflection.show(true, false, r); }
    else { momentum = 0; phase = "wrong"; draw(); var d = D.miss({ guess: a === "wrong", card: card[0] }, sec()); edge("dim"); mood(); Sfx.fall(); Reflection.show(false, true, d); moment(d.moment, .9); }
    say();
  }
  function heard() { Sfx.setVolume(S.sfx_volume); Sfx.setAround(amb); Reflection.options(S); $("#ownT").textContent = Math.round(S.sfx_volume * 100); $("#ambT").textContent = Math.round(amb * 100); if (D) { Sfx.ambience("halls"); if (amb) Halls.start({ horror: S.horror_effects }); else Halls.stop(); } }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return; if (b.dataset.a) act(b.dataset.a); if (b.dataset.k) Sfx.play(b.dataset.k); b.blur();
    if (b.dataset.v) { S.horror_effects = b.dataset.v; b.parentNode.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", x === b); }); Halls.stop(); Reflection.options(S); sitting(); setTimeout(heard, 400); }
    if (b.id === "door") { door = !door; b.setAttribute("aria-pressed", door); draw(); } if (b.id === "voice") { voice = !voice; b.setAttribute("aria-pressed", voice); }
  });
  document.addEventListener("keydown", function (e) { if (e.repeat || !D || /INPUT|BUTTON/.test(e.target.tagName)) return; var k = { "1": "right", "2": "wrong", "3": "none", Enter: phase === "prompt" ? "" : "next" }[e.key]; if (k) { e.preventDefault(); act(k); } });
  $("#own").addEventListener("input", function () { S.sfx_volume = this.value / 100; heard(); }); $("#amb").addEventListener("input", function () { amb = this.value / 100; heard(); });
  // pictures and sounds come in one file (build.py); whoever asks for one by its name gets it from there
  var pack = {}, real = window.fetch.bind(window), src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "src");
  function find(url) { return Object.keys(pack).filter(function (k) { return String(url).slice(-k.length) === k; })[0]; }
  window.fetch = function (url, o) { var k = find(url); return k ? Promise.resolve(new Response(pack[k].slice(0))) : real(url, o); };
  Object.defineProperty(HTMLImageElement.prototype, "src", { configurable: true, get: src.get, set: function (v) { var k = find(v); src.set.call(this, k ? URL.createObjectURL(new Blob([pack[k]], { type: "image/webp" })) : v); } });
  function unpack(say) {
    return real("pack.json").then(function (r) { if (!r.ok) throw new Error("pack.json"); var read = r.body.getReader(), parts = [], n = 0; return (function on() { return read.read().then(function (x) { if (x.done) return new Blob(parts).text(); parts.push(x.value); n += x.value.length; say(n / 1048576); return on(); }); })(); })
      .then(function (t) { var o = JSON.parse(t); Object.keys(o).forEach(function (k) { var s = atob(o[k]), b = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); pack[k] = b.buffer; }); });
  }

  // how smoothly the page runs, as a number to report
  var last = 0, ms = []; function pace(t) { requestAnimationFrame(pace); if (last && t - last < 500) ms.push(t - last); last = t; if (ms.length < 90) return; ms.sort(function (a, b) { return a - b; }); $("#pace").textContent = Math.round(1000 / ms[45]) + " frames a second, slowest " + Math.round(1000 / ms[88]) + (Reflection._look.scale < 1 ? ", picture " + Math.round(Reflection._look.scale * 100) + "%" : ""); ms = []; }
  $("#start").addEventListener("click", function () {
    var b = this; b.disabled = true; b.textContent = "Opening…"; if (window.speechSynthesis) speechSynthesis.getVoices(); Sfx.bus(); // the sound starts with this press
    unpack(function (mb) { b.textContent = "Loading, " + mb.toFixed(1) + " MB"; }).then(open, function () { $("#note").textContent = "The pictures and sounds didn’t load. Reload the page to try again."; b.hidden = true; });
    function open() {
    Sfx.setOverrides(TEST.sounds); Sfx.prepare();
    Reflection.init({ call: function () { return Promise.resolve(JSON.parse(JSON.stringify(TEST.mind))); }, report: function (e) { console.warn(e); }, clarity: function () { return 0; }, leave: function () {}, study: function () {} }); Reflection.options(S);
    Reflection.warm().then(function (up) { begin(up); }, function (e) { console.warn(e); begin(false); });
    }
    function begin(up) { $("#open").hidden = true; if (!up) { door = false; $("#door").setAttribute("aria-pressed", false); $("#door").disabled = true; $("#door").textContent = "No door: the browser can’t draw it"; } card = words[0]; sitting(); draw(); heard(); requestAnimationFrame(pace); }
  });
})();
