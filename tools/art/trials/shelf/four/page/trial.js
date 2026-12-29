/* The page round the shelf: a few cards, a day that can be turned, a slider. None of this goes into the add-on. */
(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); }, S = window.Shelf, Sound = window.Sound, Q = new URLSearchParams(location.search);
  var NAME = { sky: "The sky over the camp", garden: "The winter garden", wagon: "The book wagon", records: "The records room" }, SHORT = { sky: "Sky", garden: "Garden", wagon: "Wagon", records: "Records" }, TONE = { sky: "#5f7fc4", garden: "#6f9a4a", wagon: "#c98a3a", records: "#a89a7c" };
  var CARDS = [
    { t: 2, topic: "03 Teoretski pristopi", s: 3, q: "Katere so štiri življenjske pozicije v transakcijski analizi?", a: [["Jaz sem OK, ti si OK", "zdrava pozicija: spoštujem sebe in tebe, tudi ko se ne strinjava"], ["Jaz nisem OK, ti si OK", "podrejenost, strah pred zavrnitvijo"], ["Jaz sem OK, ti nisi OK", "obsojanje, nezaupanje, vzvišenost"], ["Jaz nisem OK, ti nisi OK", "brezup, nič nima smisla"]], w: "Svetovalec naj bo večino časa v poziciji »jaz sem OK, ti si OK«." },
    { t: 1, topic: "02 Svetovalni odnos", s: 3, q: "Kateri trije pogoji so po Rogersu jedro svetovalnega odnosa?", a: [["Empatija", "razumeti klientov svet, kot da bi bil tvoj, in ne pozabiti na »kot da«"], ["Brezpogojno sprejemanje", "klienta ceniš takšnega, kot je"], ["Skladnost", "si to, kar si; ne igraš vloge"]], w: "Klient mora te tri stvari tudi zaznati, vsaj malo." },
    { t: 0, topic: "01 Uvod in osnove", s: 1, q: "Kaj je parafraziranje?", a: [["Kaj", "s svojimi besedami na kratko poveš, kar je povedal klient"], ["Zakaj", "pokažeš, da poslušaš, in preveriš, ali si prav razumel"]], w: "" },
    { t: 4, topic: "05 Vedenjsko-kognitivni pristop", s: 2, q: "Kaj pomenijo črke v modelu ABC (Ellis)?", a: [["A", "dogodek, ki nekaj sproži"], ["B", "prepričanje, kaj ta dogodek pomeni"], ["C", "posledica: čustvo in vedenje"]], w: "Na C bolj vpliva B kot A." },
    { t: 3, topic: "04 Proces svetovanja", s: 2, q: "Katere stopnje sprememb ločita Prochaska in DiClemente?", a: [["Pred razmislekom", "o spremembi še ne razmišlja"], ["Razmislek", "omahuje med za in proti"], ["Priprava", "odloči se in načrtuje"], ["Dejanje", "spreminja vedenje"], ["Vzdrževanje", "varuje, kar je dosegel"]], w: "" }
  ];
  if (Q.get("long")) CARDS[0] = { t: 2, topic: "03 Teoretski pristopi", s: 3, q: CARDS[0].q, a: CARDS[0].a.concat(CARDS[1].a, CARDS[4].a, CARDS[3].a), w: CARDS[0].w };
  // the topics of the deck: how many cards each has, and how much of it he already knew this morning
  var TOPICS = [["01 Uvod in osnove", 18, .86], ["02 Svetovalni odnos", 24, .30], ["03 Teoretski pristopi", 20, .52], ["04 Proces svetovanja", 16, 0], ["05 Vedenjsko-kognitivni pristop", 22, .10], ["06 Skupinsko svetovanje", 12, 0], ["07 Etika v svetovanju", 14, .18]], order = [0, 1, 2, 4, 3, 6, 5];
  var DAY = 86400000, day = Math.floor(Date.UTC(2026, 11, 28) / DAY), theme, done = 0, goal = 12, p = 0, n = 0, open = false, turn = 0, vol = .5, snd = true, odd = 2, fin = "stay";
  try { var K = JSON.parse(localStorage.getItem("shelf-trial") || "null"); if (K && !Q.get("still") && !Q.get("fresh")) { day = K.day || day; done = K.done || 0; goal = K.goal || 12; n = K.n || 0; vol = K.vol == null ? .5 : K.vol; snd = K.snd !== false; odd = K.odd == null ? 2 : K.odd; fin = K.fin || fin; } } catch (e) { /* nothing kept */ }
  function keep() { try { localStorage.setItem("shelf-trial", JSON.stringify({ day: day, done: done, goal: goal, n: n, vol: vol, snd: snd, odd: odd, fin: fin })); } catch (e) { /* then not */ } }
  /** How much of each topic is held once p of the day is done: what was learned before today, then one after the other. */
  function topics(p) { return TOPICS.map(function (t, i) { var a = order.indexOf(i) * .115, x = Math.min(1, Math.max(0, (p - a) / .30)); return { name: t[0], all: t[1], have: Math.round(t[1] * (t[2] + (1 - t[2]) * x * x * (3 - 2 * x)) * 10) / 10 }; }); }
  var SPRIG = '<img class="slip" src="art/sprig.webp" alt="" width="420" height="600">';
  var ST = "M0-5.200L1.500-1.700L5.200-1.500L2.400.900L3.300 4.600L0 2.600L-3.300 4.600L-2.400.900L-5.200-1.500L-1.500-1.700Z", three = function (x, y, dx, k, bow) { return [-1, 0, 1].map(function (i) { return '<path transform="translate(' + (x + i * dx) + " " + (y + (i ? bow || 0 : 0)) + ") scale(" + k + ')" d="' + ST + '"/>'; }).join(""); };
  // a card with three stars carries something red at its upper right corner, whatever the place: a seal, a label on a sprig, a ribbon, a flag in the folder
  var MARK = {
    sky: (function () {
      // three stars as the old atlases draw them: eight points, one side of each ray in the light
      var ray = function (R, r, a, A, B) { var p = function (q, b) { return (q * Math.sin(b)).toFixed(2) + " " + (-q * Math.cos(b)).toFixed(2); }, w = Math.PI / 4; return '<path d="M0 0L' + p(r, a - w) + "L" + p(R, a) + 'Z" fill="' + A + '"/><path d="M0 0L' + p(r, a + w) + "L" + p(R, a) + 'Z" fill="' + B + '"/>'; };
      var star = function (x, y, R, tilt) { var h = "", i; for (i = 0; i < 4; i++) h += ray(R * .66, R * .24, Math.PI / 4 + i * Math.PI / 2, "#f3c766", "#b67c24"); for (i = 0; i < 4; i++) h += ray(R, R * .27, i * Math.PI / 2, "#dc4a30", "#8c1a10"); return '<g transform="translate(' + x + " " + y + ") rotate(" + tilt + ')"><circle r="' + R * .80 + '" fill="url(#sg)"/>' + '<g stroke="#4a0d07" stroke-width=".7" stroke-linejoin="round">' + h + '</g><circle r="' + R * .13 + '" fill="#ffe9b0" stroke="#7a1a0e" stroke-width=".8"/></g>'; };
      return '<svg class="mark" aria-hidden="true" viewBox="0 0 168 92"><defs><radialGradient id="sg"><stop offset="0" stop-color="#ffe2a0" stop-opacity=".85"/><stop offset=".55" stop-color="#ffcf7a" stop-opacity=".28"/><stop offset="1" stop-color="#ffcf7a" stop-opacity="0"/></radialGradient></defs>' + star(29, 56, 27, 0) + star(84, 43, 40, 0) + star(139, 56, 27, 0) + "</svg>";
    })(),
    garden: '<svg class="mark tag" aria-hidden="true" viewBox="0 0 74 40"><path d="M12 5L69 5Q72 5 72 8L72 32Q72 35 69 35L12 35L2 20Z" fill="#a8281a"/><path d="M12 5L69 5Q72 5 72 8L72 9L12 9L4 20L2 20Z" fill="#d45a40" fill-opacity=".55"/><circle cx="11.500" cy="20" r="2.600" fill="#2c0906"/><g fill="#ffdf9a">' + three(43, 20, 16, 1.35) + "</g></svg>",
    wagon: '<svg class="mark" aria-hidden="true" viewBox="0 0 44 128"><defs><linearGradient id="rw" x1="0" x2="1"><stop offset="0" stop-color="#7d120c"/><stop offset=".45" stop-color="#b92b1d"/><stop offset="1" stop-color="#83150e"/></linearGradient></defs><path d="M3 0L41 0L41 124L22 109L3 124Z" fill="url(#rw)"/><path d="M6.500 0L6.500 116M37.500 0L37.500 116" stroke="#e9b765" stroke-opacity=".75" stroke-width="1.100" stroke-dasharray="4 2.400"/><g fill="#ffd98a">' + [30, 55, 80].map(function (y) { return '<path transform="translate(22 ' + y + ') scale(1.75)" d="' + ST + '"/>'; }).join("") + "</g></svg>",
    records: '<svg class="mark" aria-hidden="true" viewBox="0 0 104 52"><defs><linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cb3a28"/><stop offset="1" stop-color="#94190f"/></linearGradient></defs><path d="M6 52L6 8Q6 2 12 2L92 2Q98 2 98 8L98 52Z" fill="url(#fl)"/><path d="M8 8Q8 4 12 4L92 4Q96 4 96 8" fill="none" stroke="#ff9d84" stroke-opacity=".6" stroke-width="1.400"/><g fill="#ffdf9a">' + three(52, 25, 24, 1.85) + "</g></svg>"
  };
  function esc(s) { return s.replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; }); }
  function card(fresh) {
    var c = CARDS[n % CARDS.length], el = $("#card"), stars = '<span class="stars" role="img" aria-label="' + c.s + (c.s === 1 ? " star" : " stars") + '">' + [1, 2, 3].map(function (i) { return "<i" + (i <= c.s ? ' class="on"' : "") + "></i>"; }).join("") + "</span>";
    el.className = "card t-" + theme + (open ? " open" : "") + (c.s === 3 ? " three" : ""); if (fresh) { void el.offsetWidth; el.classList.add("in"); }
    var red = c.s === 3 ? (theme === "garden" ? SPRIG : "") + MARK[theme] : "";
    el.innerHTML = (theme === "records" ? '<div class="tab">' + esc(c.topic) + "</div>" + red : red) + '<div class="body">' +
      '<div class="top">' + (theme === "records" ? "" : "<span>" + esc(c.topic) + "</span>") + stars + "</div><h1>" + esc(c.q) + "</h1>" + (open ? '<div class="text" tabindex="-1"><dl>' + c.a.map(function (r) { return "<dt>" + esc(r[0]) + "</dt><dd>" + esc(r[1]) + "</dd>"; }).join("") + "</dl>" + (c.w ? '<p class="why">' + esc(c.w) + "</p>" : "") + "</div>" : n ? "" : '<p class="hint">Answer it in your head, then reveal</p>') + "</div>";
    $("#stage").className = "stage on-" + theme; $("#acts").innerHTML = open ? '<button type="button" data-a="miss">1 · Missed something</button><button type="button" class="main" data-a="got">Space · Got it</button>' : '<button type="button" class="main" data-a="reveal">Space · Reveal</button>';
    var tx = el.querySelector(".text"); if (tx) { el.classList.toggle("long", tx.scrollHeight > tx.clientHeight + 4); var fade = function () { tx.classList.toggle("more", tx.scrollTop + tx.clientHeight < tx.scrollHeight - 6); }; tx.addEventListener("scroll", fade); fade(); }
    $("#deck").textContent = "Psihološko svetovanje · trial cards"; count();
  }
  function count() { $("#count").textContent = Math.min(done, goal) + " of " + goal + " today"; }
  function far(v) { p = Math.min(1, Math.max(0, v)); $("#far").value = Math.round(p * 100); $("#farOut").textContent = Math.round(p * 100) + "%"; S.go(p, topics(p)); Sound.state({ p: p }); count(); }
  function act(a) {
    Sound.start(); if (a === "reveal") { open = true; card(); Sound.reveal(); return; }
    if (!open) return; if (a === "got") { done = Math.min(goal, done + 1); far(done / goal); S.flash(CARDS[n % CARDS.length].t); Sound.right(); } else { S.missed(); Sound.wrong(); } n++; open = false; keep(); card(true); S.turn();
  }
  function days() {
    var d = new Date(day * DAY), o = { timeZone: "UTC" }; $("#date").textContent = d.toLocaleDateString("en-GB", Object.assign({ weekday: "long", day: "numeric", month: "long" }, o)); $("#today").textContent = NAME[S.themeFor(day)];
    var h = ""; for (var i = 0; i < 14; i++) { var t = S.themeFor(day + i); h += '<li style="--tone:' + TONE[t] + '"' + (i ? "" : ' class="now" aria-current="date"') + "><span>" + new Date((day + i) * DAY).toLocaleDateString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric" }) + "</span><b>" + SHORT[t] + "</b></li>"; } $("#fortnight").innerHTML = h;
  }
  window.trialTopics = topics;
  var MORE = { sky: [["fall", "Shooting star"], ["deal", "Another sky"]], garden: [], wagon: [["road", "Another journey"]], records: [["some", "Something small"]] };
  function show(t, quiet) {
    theme = t; $("#other").textContent = t === S.themeFor(day) ? "" : "You are looking at: " + NAME[t]; document.querySelectorAll(".picks .btn").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.t === t)); }); $("#sky").hidden = t !== "sky"; $("#more").innerHTML = MORE[t].map(function (m) { return '<button type="button" class="btn quiet" data-m="' + m[0] + '">' + m[1] + "</button>"; }).join(""); open = false; card(true); var w = $("#wait");
    return S.show(t, p, { day: day, turn: turn, seed: Number(Q.get("seed")) || 0, topics: topics(p) }).then(function () { w.classList.add("gone"); far(p); card(); }, function (e) { w.classList.remove("gone"); w.textContent = "This picture did not load. Reload the page to try again."; if (window.console) console.error(e); });
  }
  function extra(m) { if (m === "fall") S.shower(); else if (m === "deal") S.newSky(); else if (m === "road") { turn++; show("wagon"); } else if (m === "some") { window.Room.some(); } }
  $(".picks").innerHTML = S.names.map(function (t) { return '<button type="button" class="btn" data-t="' + t + '" aria-pressed="false">' + SHORT[t] + "</button>"; }).join("");
  document.addEventListener("click", function (e) {
    Sound.start(); var a = e.target.closest("[data-a]"), t = e.target.closest("[data-t]"), m = e.target.closest("[data-m]"); if (e.detail) { var bt = e.target.closest("button"); if (bt) bt.blur(); }
    if (a) act(a.dataset.a); else if (t) show(t.dataset.t); else if (m) extra(m.dataset.m); else if (e.target.id === "next") { day++; done = 0; p = 0; turn = 0; keep(); days(); n++; show(S.themeFor(day)); } else if (e.target.id === "back") { var st = $("#stage"); st.classList.add("away"); setTimeout(function () { show(theme).then(function () { st.classList.remove("away"); }); }, 700); }
  });
  document.addEventListener("keydown", function (e) { if (/^(far|goal|vol|odd|fin)$/.test(e.target.id) || e.ctrlKey || e.metaKey || e.altKey) return; var inBench = e.target.closest && e.target.closest(".bench"); if (e.key === " " && !inBench) { e.preventDefault(); if (!e.repeat) act(open ? "got" : "reveal"); } else if (e.key === "1" && open) act("miss"); else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && open && !inBench) { var tx = $("#card .text"); if (tx) { e.preventDefault(); tx.scrollBy({ top: e.key === "ArrowDown" ? 70 : -70 }); } } });
  $("#far").addEventListener("input", function (e) { p = e.target.value / 100; done = Math.round(p * goal); far(p); keep(); });
  $("#goal").addEventListener("change", function (e) { goal = Math.min(500, Math.max(1, Math.round(Number(e.target.value)) || 12)); e.target.value = goal; done = Math.min(done, goal); far(done / goal); keep(); });
  $("#vol").addEventListener("input", function (e) { vol = e.target.value / 100; snd = vol > 0; Sound.start(); Sound.set(vol, snd); keep(); });
  $("#odd").addEventListener("change", function (e) { odd = Number(e.target.value); S.strange(odd); keep(); if (theme === "records") show(theme); });
  $("#fin").addEventListener("change", function (e) { fin = e.target.value; S.finished(fin); keep(); });
  // the sky says what it is when one points at it
  var st = $("#stage"), away = null;
  function point(e, sec) { var r = $("#view").getBoundingClientRect(), on = e.target.closest && e.target.closest(".card, .acts"), x = (e.clientX - r.left) / r.width * 1280, y = (e.clientY - r.top) / r.height * 680; clearTimeout(away); S.hover(on || y > 680 ? null : S.at(x, y)); if (sec) away = setTimeout(function () { S.hover(null); }, sec * 1000); }
  st.addEventListener("pointermove", function (e) { if (e.pointerType !== "touch") point(e); }); st.addEventListener("pointerdown", function (e) { if (e.pointerType === "touch") point(e, 4); }); st.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") S.hover(null); });
  S.on(function (k, v) {
    if (k === "show") Sound.state({ theme: v, stage: S.state.stage, road: v === "wagon" ? S.road().at : null, roll: false }); else if (k === "stage") Sound.state({ stage: v }); else if (k === "road") Sound.state({ road: v }); else if (k === "roll") { Sound.state({ roll: true }); if (!S.state.calm) Sound.play("roll", { g: .55, same: 1 }); setTimeout(function () { Sound.state({ roll: false }); }, 6200); } else if (k === "snd") { if (v[1] === "hush") Sound.hush(v[2]); else Sound.play(v[1], v[2]); }
  });
  $("#goal").value = goal; $("#vol").value = Math.round((snd ? vol : 0) * 100); $("#odd").value = String(odd); Sound.set(vol, snd); S.strange(odd); $("#fin").value = fin; S.finished(fin);
  p = Q.get("p") != null ? Number(Q.get("p")) : done / goal; if (Q.get("p") != null) done = Math.round(p * goal); if (Q.get("n")) n = Number(Q.get("n")); if (Q.get("turn")) turn = Number(Q.get("turn"));
  days(); S.start($("#view"), $("#over")).then(function () { return show(Q.get("theme") || S.themeFor(day)); }).then(function () { if (Q.get("open")) { open = true; card(); } if (Q.get("still")) S.still(Number(Q.get("still"))); document.documentElement.dataset.ready = "1"; }, function (e) { var w = $("#wait"); w.classList.remove("gone"); w.textContent = "This browser could not draw the scene (it needs WebGL 2)."; if (window.console) console.error(e); });
})();
