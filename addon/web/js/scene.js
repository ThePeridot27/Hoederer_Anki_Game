/* A Spared Life — scene player.
 * Runs one Ink knot as a visual-novel scene: speaker portraits, furigana, woven
 * words, translations on demand, choices, a log, and a few restrained effects.
 * Also exports Portrait, the shared portrait-frame builder used by the camp and Customize.
 */
(function () {
  "use strict";

  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function kbd(k) { return '<span class="kbd">' + esc(k) + "</span>"; }
  var $ = function (sel, root) { return (root || document).querySelector(sel); };

  // ---------- portraits (shared) ----------
  var Portrait = {
    frameHtml: function (entry, extraCls) {
      if (!entry || !entry.url) return "";
      var f = entry.frame || {}, z = Number(f.zoom) || 1, x = f.x == null ? 50 : Number(f.x), y = f.y == null ? 15 : Number(f.y);
      return '<div class="pframe bd-' + esc(f.backdrop || "dark") + " " + (extraCls || "") + '">' +
        '<div class="pzoom" style="transform:scale(' + z + ");transform-origin:" + x + "% " + y + '%">' +
        '<img src="' + esc(entry.url) + '" alt="" draggable="false" style="object-position:' + x + "% " + y + '%"></div></div>';
    },
    silhouette: function (who) {
      var meta = CAST[who] || {};
      return '<div class="pframe bd-dark silhouette" style="--tint:' + (meta.color || "#8d8178") + '">' +
        '<svg viewBox="0 0 200 250"><use href="#' + (meta.horned === false ? "i-bust" : "i-bust-horned") + '"/></svg>' +
        '<span class="initial">' + esc((meta.label || who || "?").charAt(0)) + "</span></div>";
    },
  };

  var CAST = {
    Hoederer: { slot: "hoederer", label: "Hoederer", color: "#b9533a", expr: true },
    Ilse: { slot: "ilse", label: "Ilse", color: "#6f9aa0" },
    Hugo: { slot: "hugo", label: "Hugo", color: "#b39552" },
    Marthe: { slot: "marthe", label: "Marthe", color: "#c4834f" },
    Pim: { slot: "pim", label: "Pim", color: "#a8865a" },
    Dagmar: { slot: "dagmar", label: "Dagmar", color: "#93927f" },
    Erich: { slot: "erich", label: "Erich", color: "#8a6767" },
    Wenzel: { slot: "wenzel", label: "Wenzel", color: "#9d8b73" },
    Mirka: { slot: "mirka", label: "Mirka", color: "#6c8c76" },
    Rolf: { slot: "rolf", label: "Rolf", color: "#878c95" },
    Benno: { slot: "benno", label: "Benno", color: "#8a7f6c" },
    Mercer: { slot: "mercer", label: "Mercer", color: "#8a94ad", horned: false },
    Halloran: { slot: "halloran", label: "Halloran", color: "#7d8596", horned: false },
    Stoke: { slot: "stoke", label: "Stoke", color: "#a08c5e", horned: false },
    Jory: { slot: "jory", label: "Jory", color: "#8c8a72", horned: false },
    Luke: { slot: "luke", label: "Luke", player: true, horned: false, color: "#a7a39a" },
    Voice: { voice: true },
  };
  var META_TAGS = { title: 1, part: 1, trigger: 1, pace: 1, after: 1, stage: 1, rev: 1, leg: 1, cost: 1, count: 1, map: 1, camp: 1 };
  var SPEED = { slow: 28, normal: 55, fast: 120, instant: 0 };
  var TOKEN = /«([^/»]+)\/([^/»]+)\/([^»]+)»|｜?([一-鿿々〆ヵヶ]+)《([^》]+)》|\*([^*]+)\*/g;
  var JP = /[぀-ヿ一-鿿]/;

  var story = null, varNames = [];
  var S = null; // the running scene

  function layer() { return $("#scene"); }

  function load(json, names) {
    story = new inkjs.Story(json);
    varNames = names || [];
  }

  // ---------- text ----------
  function parseLine(raw) {
    // tiered lines: the vocab gate picks the version the player can read (tiers.js)
    var tiered = window.Tiers ? Tiers.resolve(raw, S ? S.known : {}, S ? S.stage : 1) : { text: raw, tier: null };
    var text = tiered.text.replace(/\s+$/, "");
    var who = null, m = /^([A-Z][A-Za-z]+):\s(.*)$/.exec(text);
    if (m && CAST[m[1]]) { who = m[1]; text = m[2]; }
    var tr = [];
    text = text.replace(/⟨([^⟩]*)⟩/g, function (_, t) { tr.push(t); return ""; }).trim();
    return { who: who, text: text, tr: tr.join(" "), jp: tr.length > 0 && JP.test(text), tier: tiered.tier };
  }

  // Splits a line into typewriter units: one per plain character, one per ruby/woven word.
  // In a Full-tier line, furigana shows only on words the player hasn't learned.
  function knownBase(base) {
    if (!S) return false;
    for (var w in S.known) if (w === base || w.indexOf(base) === 0) return true;
    return false;
  }
  function units(text, tier) {
    var out = [], last = 0, m;
    TOKEN.lastIndex = 0;
    function plain(s) { for (var i = 0; i < s.length; i++) out.push(esc(s.charAt(i))); }
    while ((m = TOKEN.exec(text))) {
      plain(text.slice(last, m.index));
      if (m[1]) {
        if (S && S.known[m[1]]) out.push('<span class="woven" title="' + esc(m[3]) + '"><ruby>' + esc(m[1]) + "<rt>" + esc(m[2]) + "</rt></ruby></span>");
        else out.push('<span class="woven-gloss">' + esc(m[3]) + "</span>");
      } else if (m[4]) {
        if (tier === "F" && knownBase(m[4])) out.push(esc(m[4]));
        else out.push("<ruby>" + esc(m[4]) + "<rt>" + esc(m[5]) + "</rt></ruby>");
      } else if (m[6]) {
        for (var i = 0; i < m[6].length; i++) out.push("<em>" + esc(m[6].charAt(i)) + "</em>");
      }
      last = TOKEN.lastIndex;
    }
    plain(text.slice(last));
    return out;
  }
  function richHtml(text, tier) { return units(text, tier).join(""); }

  function displayName(who) {
    if (who === "Luke") return (S && S.player && S.player.name) || "Luke";
    return (CAST[who] && CAST[who].label) || who;
  }

  // ---------- portraits ----------
  function portraitFor(who) {
    var meta = CAST[who];
    if (!meta || meta.voice) return null;
    var ps = (S && S.portraits) || {};
    if (meta.expr) {
      var e = S.expr[who] || "neutral";
      var entry = e !== "neutral" && ps[meta.slot + "_" + e] ? ps[meta.slot + "_" + e] : ps[meta.slot];
      return entry ? Portrait.frameHtml(entry) : Portrait.silhouette(who);
    }
    if (meta.slot && ps[meta.slot]) return Portrait.frameHtml(ps[meta.slot]);
    if (meta.player) return null; // no portrait for the player unless they set one
    return Portrait.silhouette(who);
  }
  function showPortrait(who, force) {
    var box = $(".sc-portrait", layer());
    if (!box) return;
    var key = who ? who + ":" + (S.expr[who] || "neutral") : "";
    if (who) {
      if (key !== S.portraitKey || force) {
        var html = portraitFor(who);
        if (html) {
          box.innerHTML = html + '<div class="sc-nameplate">' + esc(displayName(who)) + "</div>";
          box.classList.remove("gone"); box.classList.add("swap");
          setTimeout(function () { box.classList.remove("swap"); }, 30);
          S.portraitKey = key; S.portraitWho = who;
        } else {
          box.classList.add("gone"); S.portraitKey = ""; S.portraitWho = null;
        }
      }
      box.classList.remove("dim");
    } else {
      box.classList.add("dim");
    }
  }

  // ---------- effects ----------
  /** The backdrop: a place of the camp at the scene's own hour and weather where there is a picture of it (camp.js), else the painted silhouette. */
  function setBg(name, hour, sky, fire) {
    var el = layer(), art = ((window.CAMP_ART || {}).stages || {}), stage = (art[S.ground] || {})[name] || (art["*"] || {})[name], mine = S.bg = { name: name }, there = stage && ((window.CAMP_ART || {}).places || {})[stage.place], outdoors = there ? !there.indoors : /^(snow|gate|town|row)$/.test((stage && stage.flat) || name);
    if (hour) S.hour = hour; if (sky) S.sky = sky;
    el.classList.remove("fx-cold", "fx-dim");
    if (window.Camp && name !== "black") Camp.backdrop($(".sc-bg", el), S.ground, { bg: name, hour: S.hour, sky: S.sky, fire: fire }).then(function (ok) { if (S && S.bg === mine) { el.classList.toggle("staged", !!ok); if (window.Embers) Embers.hide(!!ok && !S.sparks); // a place has its own snow and sparks
      el.setAttribute("data-bg", (stage && stage.flat) || name); } });
    else { el.classList.remove("staged"); if (window.Camp) Camp.unstage(); if (window.Embers) Embers.hide(false); }
    el.setAttribute("data-bg", el.classList.contains("staged") ? el.getAttribute("data-bg") : (stage && stage.flat) || name);
    if (window.Embers) Embers.setMode(outdoors ? (S.snow ? "snow" : "embers") : "embers");
  }
  function effect(name) {
    var el = layer(), reduce = S.settings.reduce_motion || S.settings.quick_mode;
    if (name === "shake" && !reduce) { el.classList.remove("fx-shake"); void el.offsetWidth; el.classList.add("fx-shake"); setTimeout(function () { el.classList.remove("fx-shake"); }, 650); }
    else if (name === "flash") { var f = $(".sc-flash", el); f.classList.remove("go"); void f.offsetWidth; f.classList.add(reduce ? "soft" : "go"); setTimeout(function () { f.classList.remove("go", "soft"); }, 900); }
    else if (name === "cold") { el.classList.add("fx-cold"); if (window.Camp) Camp.mood({ cold: 1 }); }
    else if (name === "dim") { el.classList.add("fx-dim"); if (window.Camp) Camp.mood({ dim: 1 }); }
    else if (name === "snow") { S.snow = true; if (window.Camp) Camp.mood({ sign: "snow" }); if (window.Embers) Embers.setMode("snow"); }
    else if (name === "embers") { S.snow = false; if (window.Embers) { S.sparks = true; Embers.hide(false); Embers.setMode("embers"); Embers.setIntensity(14); } }
  }

  // ---------- flow ----------
  function play(opts) {
    return new Promise(function (resolve) {
      S = {
        id: opts.id, resolve: resolve, settings: opts.settings || {}, portraits: opts.portraits || {}, player: opts.player || {},
        known: {}, expr: {}, met: {}, log: [], stage: Number(opts.stage || 1), showTr: false, typing: null, waiting: false, choices: null,
        portraitKey: "", portraitWho: null, snow: false, menu: false, ground: opts.ground || "", hour: "", sky: "", bg: null, ended: false, title: opts.title || "", replay: !!opts.replay,
      };
      (opts.known || []).forEach(function (w) { S.known[w] = 1; });
      story.ResetState();
      var vars = opts.vars || {};
      varNames.forEach(function (n) { if (Object.prototype.hasOwnProperty.call(vars, n)) { try { story.variablesState[n] = vars[n]; } catch (e) { /* type mismatch: keep default */ } } });
      var p = S.player;
      try {
        story.variablesState.pname = p.name || "Luke";
        story.variablesState.pname_jp = p.name_jp || "ルーク";
        story.variablesState.kept = Number(opts.kept || 0);
        story.variablesState.lost = Number(opts.lost || 0);
      } catch (e) { /* older story without these */ }
      story.ChoosePathString(opts.id);
      var el = layer();
      el.className = "scene-layer ts-" + (S.settings.text_size || "m") + (S.settings.furigana_woven === "always" ? " fg-always" : "");
      el.setAttribute("data-bg", "black");
      el.innerHTML =
        '<div class="sc-bg"><div class="sc-glow"></div><svg class="sc-ridge" viewBox="0 0 1600 400" preserveAspectRatio="none"><use href="#bg-ridge"/></svg>' +
        '<svg class="sc-pines" viewBox="0 0 1600 400" preserveAspectRatio="none"><use href="#bg-pines"/></svg>' +
        '<svg class="sc-town" viewBox="0 0 1600 400" preserveAspectRatio="none"><use href="#bg-town"/></svg>' +
        '<svg class="sc-row" viewBox="0 0 1600 400" preserveAspectRatio="none"><use href="#bg-row"/></svg><div class="sc-lamp"></div></div>' +
        '<div class="sc-flash"></div>' +
        '<div class="sc-top"><span class="sc-title">' + esc(S.title) + '</span><span class="sc-help">' + kbd("Enter") + "next " + kbd("T") + "translate " + kbd("L") + "log " + kbd("Esc") + "menu</span></div>" +
        '<div class="sc-portrait gone"></div>' +
        '<div class="sc-box"><div class="sc-name"></div><div class="sc-text"></div><div class="sc-tr"></div><div class="sc-choices"></div>' +
        '<div class="sc-more" aria-hidden="true">▾</div></div>' +
        '<div class="sc-card" hidden></div><div class="sc-side" hidden></div>';
      var cv = document.getElementById("embers");
      if (cv) { S.canvasHome = [cv.parentNode, cv.nextSibling]; $(".sc-bg", el).insertAdjacentElement("afterend", cv); cv.classList.add("in-scene"); }
      el.hidden = false;
      document.body.classList.add("in-scene");
      el.onclick = onClick;
      requestAnimationFrame(function () { el.classList.add("in"); });
      step();
    });
  }

  function step() {
    if (!S || S.ended) return;
    if (story.canContinue) {
      var raw = story.Continue();
      var tags = story.currentTags || [];
      handle(raw, tags);
      return;
    }
    if (story.currentChoices.length) { showChoices(); return; }
    end(false);
  }

  function handle(raw, tags) {
    var fx = [], pause = false, whisper = false, card = false, expr = null, bg = null, hour = "", sky = "", fire = null;
    tags.forEach(function (t) {
      var i = t.indexOf(":"), k = (i < 0 ? t : t.slice(0, i)).trim(), v = i < 0 ? "" : t.slice(i + 1).trim();
      if (META_TAGS[k]) return;
      if (k === "bg") bg = v;
      else if (k === "hour") hour = v;
      else if (k === "sky") sky = v;
      else if (k === "fire") fire = Number(v);
      else if (k === "fx") { if (v === "pause") pause = true; else if (v === "whisper") whisper = true; else fx.push(v); }
      else if (k === "meet") S.met[v] = 1;
      else if (k === "expr") expr = v;
      else if (k === "title_card") card = true;
    });
    if (bg || ((hour || sky || fire != null) && S.bg)) setBg(bg || S.bg.name, hour, sky, fire);
    var line = parseLine(raw);
    if (expr && line.who) S.expr[line.who] = expr;
    if (!line.text && !line.tr) { fx.forEach(effect); setTimeout(step, pause ? 700 : 0); return; }
    var show = function () {
      fx.forEach(effect);
      if (card) { titleCard(line.text); return; }
      render(line, whisper);
    };
    if (pause) { clearText(); setTimeout(show, 900); } else show();
  }

  function clearText() {
    $(".sc-text", layer()).innerHTML = "";
    $(".sc-tr", layer()).textContent = "";
    $(".sc-name", layer()).textContent = "";
  }

  function render(line, whisper) {
    var el = layer();
    var nameEl = $(".sc-name", el), textEl = $(".sc-text", el), trEl = $(".sc-tr", el);
    $(".sc-choices", el).innerHTML = "";
    var who = line.who;
    var voice = who && CAST[who] && CAST[who].voice;
    nameEl.textContent = who && !voice ? displayName(who) : "";
    nameEl.style.color = who && CAST[who] && CAST[who].color ? CAST[who].color : "";
    showPortrait(voice ? null : who);
    var parts = units(line.text, line.tier);
    textEl.className = "sc-text" + (who ? " spoken" : " narration") + (line.jp ? " jp" : "") + (whisper || voice ? " whisper" : "") + (who === "Luke" ? " you" : "");
    textEl.innerHTML = parts.map(function (u) { return '<span class="u">' + u + "</span>"; }).join("");
    trEl.textContent = line.tr || "";
    trEl.classList.toggle("on", !!(line.tr && S.showTr));
    $(".sc-box", el).classList.toggle("has-tr", !!line.tr);
    S.log.push({ who: who && !voice ? displayName(who) : voice ? "…" : "", html: richHtml(line.text, line.tier), tr: line.tr || "", jp: line.jp });
    typeOut(textEl);
  }

  function typeOut(textEl) {
    var us = textEl.querySelectorAll(".u"), cps = SPEED[S.settings.text_speed || "normal"];
    if (S.settings.quick_mode) cps = 0;
    S.waiting = false;
    layer().classList.remove("can-advance");
    if (!cps) { for (var i = 0; i < us.length; i++) us[i].classList.add("on"); doneTyping(); return; }
    var n = 0;
    clearInterval(S.typing);
    S.typing = setInterval(function () {
      var burst = Math.max(1, Math.round(cps / 40));
      for (var b = 0; b < burst && n < us.length; b++) us[n++].classList.add("on");
      if (n >= us.length) { clearInterval(S.typing); S.typing = null; doneTyping(); }
    }, 25);
  }
  function finishTyping() {
    clearInterval(S.typing); S.typing = null;
    var us = layer().querySelectorAll(".sc-text .u");
    for (var i = 0; i < us.length; i++) us[i].classList.add("on");
    doneTyping();
  }
  function doneTyping() { S.waiting = true; layer().classList.add("can-advance"); }

  function showChoices() {
    var el = layer();
    el.classList.remove("can-advance");
    S.waiting = false;
    var box = $(".sc-choices", el);
    S.choices = story.currentChoices.slice();
    box.innerHTML = S.choices.map(function (c, i) {
      var p = parseLine(c.text);
      return '<button class="sc-choice' + (p.jp ? " jp" : "") + '" data-choice="' + i + '">' + kbd(String(i + 1)) +
        '<span class="ct">' + richHtml(p.text, p.tier) + "</span>" + (p.tr ? '<span class="ctr' + (S.showTr ? " on" : "") + '">' + esc(p.tr) + "</span>" : "") + "</button>";
    }).join("");
    $(".sc-box", el).classList.add("choosing");
  }

  function choose(i) {
    if (!S.choices || i < 0 || i >= S.choices.length) return;
    var p = parseLine(S.choices[i].text);
    S.log.push({ who: "›", html: richHtml(p.text, p.tier), tr: p.tr, jp: p.jp, choice: true });
    S.choices = null;
    $(".sc-choices", layer()).innerHTML = "";
    $(".sc-box", layer()).classList.remove("choosing");
    try { if (window.Sfx) Sfx.click(); } catch (e) { /* optional */ }
    story.ChooseChoiceIndex(i);
    step();
  }

  function titleCard(text) {
    var card = $(".sc-card", layer());
    card.innerHTML = '<div class="sc-card-in"><svg class="sigil"><use href="#i-sigil"/></svg><div>' + esc(text) + "</div></div>";
    card.hidden = false;
    S.waiting = false;
    setTimeout(function () { S.waiting = true; layer().classList.add("can-advance"); }, 1400);
    S.cardOpen = true;
  }

  function advance() {
    if (!S || S.ended || S.menu) return;
    if (S.cardOpen) { if (!S.waiting) return; S.cardOpen = false; $(".sc-card", layer()).hidden = true; step(); return; }
    if (S.choices) return;
    if (S.typing) { finishTyping(); return; }
    if (S.waiting) step();
  }

  function toggleTr() {
    S.showTr = !S.showTr;
    var el = layer();
    $(".sc-tr", el).classList.toggle("on", S.showTr && !!$(".sc-tr", el).textContent);
    el.querySelectorAll(".ctr").forEach(function (c) { c.classList.toggle("on", S.showTr); });
  }

  // ---------- side panels: log and menu ----------
  function openLog() {
    var side = $(".sc-side", layer());
    S.menu = "log";
    side.innerHTML = '<div class="sc-panel"><div class="eyebrow">Log</div><div class="sc-log">' + S.log.map(function (e) {
      return '<div class="lg' + (e.choice ? " choice" : "") + '"><b>' + esc(e.who) + '</b><span class="' + (e.jp ? "jp" : "") + '">' + e.html + "</span>" +
        (e.tr ? '<i>' + esc(e.tr) + "</i>" : "") + "</div>";
    }).join("") + '</div><div class="row"><button class="btn primary" data-sc="close-side">' + kbd("L") + "<span>Back</span></button></div></div>";
    side.hidden = false;
    var lg = $(".sc-log", side); lg.scrollTop = lg.scrollHeight;
  }
  function openMenu() {
    var side = $(".sc-side", layer());
    S.menu = "menu";
    var speed = S.settings.text_speed || "normal";
    side.innerHTML = '<div class="sc-panel small"><div class="eyebrow">Scene</div><h2>' + esc(S.title || "Paused") + "</h2>" +
      '<div class="row col"><button class="btn primary" data-sc="close-side">' + kbd("Esc") + "<span>Resume</span></button>" +
      '<button class="btn" data-sc="log">' + kbd("L") + "<span>Log</span></button>" +
      '<button class="btn" data-sc="speed"><span>Text speed: ' + esc(speed) + "</span></button>" +
      '<button class="btn ghost" data-sc="leave"><span>Leave the scene (it plays again later)</span></button></div></div>';
    side.hidden = false;
  }
  function closeSide() { var side = $(".sc-side", layer()); side.hidden = true; side.innerHTML = ""; S.menu = false; }

  function cycleSpeed() {
    var order = ["slow", "normal", "fast", "instant"];
    var cur = S.settings.text_speed || "normal";
    S.settings.text_speed = order[(order.indexOf(cur) + 1) % order.length];
    if (S.onSetting) S.onSetting("text_speed", S.settings.text_speed);
    openMenu();
  }

  function onClick(e) {
    var sc = e.target.closest("[data-sc]");
    if (sc) {
      e.preventDefault(); e.stopPropagation();
      var a = sc.dataset.sc;
      if (a === "close-side") closeSide();
      else if (a === "log") openLog();
      else if (a === "speed") cycleSpeed();
      else if (a === "leave") end(true);
      return;
    }
    var ch = e.target.closest("[data-choice]");
    if (ch) { e.preventDefault(); e.stopPropagation(); choose(Number(ch.dataset.choice)); return; }
    if (S && S.menu) return;
    if (e.target.closest(".woven")) return;
    advance();
  }

  function onKey(e) {
    if (!S || S.ended) return false;
    var k = e.key, lower = k.length === 1 ? k.toLowerCase() : k;
    e.preventDefault(); e.stopPropagation();
    if (e.repeat && !S.replay) return true; // a held key must not run through a scene nobody has read yet
    if (k === "Escape") { if (S.menu) closeSide(); else openMenu(); return true; }
    if (S.menu === "log") { if (lower === "l" || k === "Enter") closeSide(); return true; }
    if (S.menu) return true;
    if (lower === "l") { openLog(); return true; }
    if (lower === "t") { toggleTr(); return true; }
    if (S.choices && /^[1-9]$/.test(k)) { choose(Number(k) - 1); return true; }
    if (k === "Enter" || k === " " || k === "ArrowRight") { advance(); return true; }
    return true;
  }

  function end(aborted) {
    if (!S || S.ended) return;
    S.ended = true;
    clearInterval(S.typing);
    var vars = {};
    varNames.forEach(function (n) { try { vars[n] = story.variablesState[n]; } catch (e) { /* skip */ } });
    var result = { id: S.id, aborted: !!aborted, vars: vars, met: Object.keys(S.met) };
    var el = layer();
    el.classList.remove("in");
    el.classList.add("out");
    if (window.Embers) { Embers.setMode("embers"); Embers.setIntensity(0); } S.bg = null;
    var resolve = S.resolve, home = S.canvasHome;
    setTimeout(function () {
      var cv = document.getElementById("embers");
      if (cv && home) { home[0].insertBefore(cv, home[1]); cv.classList.remove("in-scene"); }
      el.hidden = true; el.innerHTML = ""; el.className = "scene-layer";
      document.body.classList.remove("in-scene"); if (window.Camp) Camp.unstage();
      S = null;
      resolve(result);
    }, 420);
  }

  window.Portrait = Portrait;
  window.Scene = {
    load: load,
    loaded: function () { return !!story; },
    play: function (opts) {
      var p = play(opts);
      if (S) S.onSetting = opts.onSetting;
      return p;
    },
    active: function () { return !!S; },
    onKey: onKey,
    cast: CAST,
  };
})();
