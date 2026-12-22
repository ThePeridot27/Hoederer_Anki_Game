/* Dagmar's stall and everything it sells (D86): the stall's own screen, the satchel, and what the things do in a sitting.
 *
 * The stall is a rendered picture (tools/art/stall.py) with the goods standing on it as pictures of their own, so what is
 * bought leaves the shelf. Four tabs: the day's goods, the road the pair can take, what the player has, and Ilse's margin
 * notes. In a sitting: the strip by the supplies, the satchel (Tab), a rest by the fire, pinned notes, question slips, the
 * interpreter's index and the copying board. The rules live in stores.py and effects.py; this file only shows and asks.
 */
(function () {
  "use strict";
  var A = null, esc, fmt, btn, kbd; // lent by app.js
  var V = { tab: "goods", sel: null, road: "woods", pack: [], own: null, note: null };
  var URL = (function () { var s = document.currentScript && document.currentScript.src; return s ? s.replace(/js\/stores\.js.*$/, "img/stall/") : "img/stall/"; })();
  var TABS = [["goods", "The stall"], ["road", "The road"], ["yours", "Your things"], ["margins", "In the margins"]];
  var SHELF_Y = 266, COUNTER_Y = 503;

  function plural(n, one) { return fmt(n) + " " + one + (n === 1 ? "" : "s"); }
  function S() { return A.G.camp && A.G.camp.stores; }

  /** A thing's picture, standing on the point (0, 0) of its holder. */
  function pic(name, s) {
    var a = (window.STALL_ART || {})[name];
    if (!a) return "";
    s = s || 1;
    return '<img class="s-pic" src="' + URL + name + '.webp" alt="" draggable="false" style="left:' + (a[0] * s).toFixed(1) + "px;top:" + (a[1] * s).toFixed(1) + "px;width:" + (a[2] * s).toFixed(1) + "px;height:" + (a[3] * s).toFixed(1) + 'px">';
  }
  /** The same picture small, taking only the room of the thing itself; its shadow falls outside. */
  function icon(name, size) {
    var a = (window.STALL_ART || {})[name];
    if (!a) return "";
    var k = size / Math.max(a[6], a[7]), px = function (v) { return (v * k).toFixed(1) + "px"; };
    return '<span class="s-icon" style="width:' + px(a[6]) + ";height:" + px(a[7]) + '"><img src="' + URL + name + '.webp" alt="" draggable="false" style="left:' + px(-a[4]) + ";top:" + px(-a[5]) + ";width:" + px(a[2]) + ";height:" + px(a[3]) + '"></span>';
  }
  function spread(n, i, from, to) { return n < 2 ? (from + to) / 2 : from + ((to - from) * i) / (n - 1); }
  function stand(id, x, y, s, cls, attrs, under) {
    var a = (window.STALL_ART || {})[id] || [-60, -140, 120, 140];
    return '<div class="s-item ' + cls + '" style="left:' + x.toFixed(0) + "px;top:" + y + 'px"' + attrs + ">" + pic(id, s) +
      '<span class="s-hit" style="left:' + Math.max(-86, a[0] * s).toFixed(0) + "px;top:" + (a[1] * s).toFixed(0) + "px;width:" + Math.min(172, a[2] * s).toFixed(0) + "px;height:" + (-a[1] * s + 12).toFixed(0) + 'px"></span>' + (under || "") + "</div>";
  }

  // ---------- the day's goods ----------
  function tag(o) {
    return '<span class="s-tag' + (o.sold ? " sold" : o.afford ? "" : " far") + '">' + (o.sold ? "sold" : (o.price < o.full ? "<s>" + o.full + "</s><b>" + o.price + "</b>" : "<b>" + o.price + "</b>")) + "</span>" +
      '<span class="s-name">' + esc(o.name) + (o.aside && !o.sold ? "<i>kept for you</i>" : "") + "</span>";
  }
  function goods(s) {
    var top = s.goods.filter(function (o) { return o.kind !== "provision"; }), low = s.goods.filter(function (o) { return o.kind === "provision"; });
    function row(list, y, from, to, size) {
      return list.map(function (o, i) {
        return stand(o.id, spread(list.length, i, from, to), y, size, (o.sold ? "gone " : "") + (V.sel === o.id ? "on " : "") + (list.length > 3 ? "five " : "") + "k-" + o.kind, ' data-action="st-pick" data-id="' + o.id + '"', tag(o));
      }).join("");
    }
    var n = low.length;
    return row(top, SHELF_Y, top.length > 2 ? 190 : 270, top.length > 2 ? 700 : 610, 1) + row(low, COUNTER_Y, n > 3 ? 110 : 180, n > 3 ? 780 : 690, n > 4 ? 0.86 : 1) +
      '<div class="s-foot">' + satchelStrip(s) + (s.shuffle.done ? '<span class="s-quiet">Different goods tomorrow</span>' : btn("What else is there · " + s.shuffle.price, "R", s.shuffle.afford ? "ghost" : "ghost dim", "st-shuffle")) + "</div>";
  }
  function satchelStrip(s) {
    var out = "", held = [];
    s.satchel.items.forEach(function (i) { for (var k = 0; k < i.n; k++) held.push(i); });
    for (var k = 0; k < Math.max(s.satchel.places, held.length); k++) out += '<span class="s-slot' + (held[k] ? "" : " none") + '"' + (held[k] ? ' title="' + esc(held[k].name) + '"' : "") + ">" + (held[k] ? icon(held[k].id, 36) : "") + "</span>";
    return '<button class="s-bag" data-action="satchel" title="Open the satchel"><span>Your satchel ' + kbd("Tab") + "</span>" + out + "</button>";
  }
  var KIND = { provision: "Used once", tool: "Lasts", comfort: "Lasts, for comfort" };
  function goodsSheet(s) {
    var o = s.goods.filter(function (g) { return g.id === V.sel; })[0] || s.goods.filter(function (g) { return !g.sold; })[0];
    if (!o) return '<h2 class="t-h">Sold out</h2><p class="t-text">Come back tomorrow.</p>';
    var why = o.sold ? (o.kind === "provision" ? "It's in your satchel." : "It's yours.") : !o.afford ? "You have " + fmt(A.G.supplies) + "." : o.full_bag ? "Your satchel is full. Use something first." : "";
    return '<div class="t-eye">' + KIND[o.kind] + (o.have ? " · you carry " + o.have : "") + '</div><h2 class="t-h">' + esc(o.name) + '</h2><p class="t-text">' + esc(o.effect) + "</p>" + said(o.line) +
      '<div class="s-buy">' + (why ? '<span class="s-why">' + esc(why) + "</span>" : btn("Trade " + o.price, "Enter", "primary", "st-buy")) +
      (o.kind !== "provision" && !o.sold ? btn(o.aside ? "Let it go" : "Keep it back", "A", "ghost", "st-aside") : "") + "</div>" +
      (o.aside && !o.sold ? '<p class="t-line faint">She keeps it for you, at this price, until you want it.</p>' : o.kind !== "provision" && !o.sold ? '<p class="t-line faint">She will keep one thing back for you, for as long as you like.</p>' : "");
  }
  function said(line) { return '<p class="s-said">' + esc(line) + "<span>Dagmar</span></p>"; }

  // ---------- the road ----------
  var LOOK = { lantern: "lamp" };
  function road(s) {
    var r = s.road;
    if (r.news || r.out || !r.march) return "";
    var out = '<p class="s-sky">' + esc(r.sign) + "</p>";
    out += r.roads.map(function (x, i) {
      return '<button class="s-road t-paper' + (V.road === x.id ? " on" : "") + '" style="left:' + (28 + i * 276) + 'px" data-action="st-road" data-id="' + x.id + '"><b>' + esc(x.name) + "</b><span>" + esc(x.about) + "</span><em>" + plural(x.nights, "night") + " · " + x.price + "</em></button>";
    }).join("");
    out += r.things.map(function (t, i) {
      return stand(LOOK[t.id] || t.id, spread(5, i, 112, 768), COUNTER_Y, 0.82, "five k-pack" + (V.pack.indexOf(t.id) >= 0 ? " on packed" : ""), ' data-action="st-pack" data-id="' + t.id + '"',
        '<span class="s-tag">' + kbd("QWERT"[i]) + "<b>" + r.thing_price + '</b></span><span class="s-name">' + esc(t.name) + "<i>" + esc(V.pack.indexOf(t.id) >= 0 ? "packed" : t.why) + "</i></span>");
    }).join("");
    return out;
  }
  function roadSheet(s) {
    var r = s.road, n = r.news;
    if (n) {
      return '<div class="t-eye">' + esc(n.place) + '</div><h2 class="t-h">They\'re back</h2><p class="t-text">' + esc(n.text) + "</p>" +
        (n.find ? '<div class="s-found"><div class="s-photo">' + icon(n.find.id, 96) + '</div><div><b>' + esc(n.find.name) + "</b><p>" + esc(n.find.text) + "</p></div></div>" : "") +
        (n.goods.length ? '<p class="t-line">Into your satchel: <b>' + n.goods.map(function (g) { return esc(g.name.toLowerCase()); }).join("</b> and <b>") + "</b></p>" : "") +
        (n.tier !== "good" ? '<p class="t-line faint">What the night wanted: ' + n.wanted.map(function (w) { return esc(w.toLowerCase()); }).join(" and ") + ".</p>" : "") +
        '<div class="s-buy">' + btn("Good", "Enter", "primary", "st-news") + "</div>";
    }
    if (r.out) return '<div class="t-eye">' + esc(r.out.place) + '</div><h2 class="t-h">The pair is out</h2><p class="t-text">Back ' + (r.out.days === 1 ? "tomorrow" : "in " + r.out.days + " days") + ". They come back whether you look or not, and what they bring waits for you.</p>";
    if (!r.march) return '<h2 class="t-h">The road</h2><p class="t-text">' + esc(r.shut) + " Once the company is on the march, a pair can go out for a night and see what lies about.</p>";
    var x = r.roads.filter(function (q) { return q.id === V.road; })[0] || r.roads[0], cost = x.price + V.pack.length * r.thing_price;
    var names = r.things.filter(function (t) { return V.pack.indexOf(t.id) >= 0; }).map(function (t) { return esc(t.name.toLowerCase()); });
    return '<div class="t-eye">Send out a pair</div><h2 class="t-h">' + esc(x.name) + '</h2><p class="t-text">Two of them go, and two come back. They can carry two things. One is for the road and one is for the weather: read both.</p>' +
      '<p class="t-line">Packed: ' + (names.length ? "<b>" + names.join("</b> and <b>") + "</b>" : "nothing yet") + '</p><p class="t-line faint">Pack well and they always find something worth keeping. Pack badly and they still come home with a little.</p>' +
      '<div class="s-buy">' + (r.shut ? '<span class="s-why">' + esc(r.shut) + "</span>" : cost > A.G.supplies ? '<span class="s-why">It costs ' + cost + ". You have " + fmt(A.G.supplies) + ".</span>" : btn("Send them · " + cost, "Enter", "primary", "st-send")) + "</div>";
  }

  // ---------- what the player has ----------
  function yours(s) {
    var own = s.yours, out = "", n = Math.max(own.length, 1), size = n > 14 ? 0.34 : n > 11 ? 0.4 : n > 7 ? 0.5 : 0.62;
    out += own.map(function (i, k) { return stand(i.id, spread(own.length, k, 60, 800), SHELF_Y, size, "k-own" + (V.own === i.id ? " on" : "") + (i.on ? "" : " away"), ' data-action="st-own" data-id="' + i.id + '" title="' + esc(i.name) + '"'); }).join("");
    if (!own.length) out += '<p class="s-empty" style="top:200px">Nothing on the shelf yet. What lasts will stand here.</p>';
    out += s.finds.map(function (f, k) { return stand(f.id, spread(s.finds_total, k, 60, 800), COUNTER_Y, 0.5, "k-own" + (V.own === f.id ? " on" : ""), ' data-action="st-own" data-id="' + f.id + '" title="' + esc(f.name) + '"'); }).join("");
    if (!s.finds.length) out += '<p class="s-empty" style="top:436px">Nothing found yet. The pair you send out bring things home.</p>';
    return out + '<p class="s-count" style="top:300px">' + own.length + " of " + s.lasting + ' things that last</p><p class="s-count" style="top:542px">' + s.finds.length + " of " + s.finds_total + " found on the road</p>";
  }
  function yoursSheet(s) {
    var i = s.yours.concat(s.finds).filter(function (x) { return x.id === V.own; })[0] || s.yours[0] || s.finds[0];
    if (!i) return '<h2 class="t-h">Your things</h2><p class="t-text">Whatever you trade for or find is kept here. Nothing is ever lost.</p>';
    if (i.text) return '<div class="t-eye">Found on the road</div><h2 class="t-h">' + esc(i.name) + '</h2><p class="t-text">' + esc(i.text) + "</p>";
    var extra = i.id === "almanac" && i.on ? almanac() : i.id === "pins" ? '<p class="t-line faint">On a card whose answer shows: ' + kbd("N") + " to pin a note.</p>" : "";
    return '<div class="t-eye">' + (i.tool ? "At work" + (i.on ? "" : " · put away") : "For comfort") + '</div><h2 class="t-h">' + esc(i.name) + '</h2><p class="t-text">' + esc(i.effect) + "</p>" + extra +
      (i.tool ? '<div class="s-buy">' + btn(i.on ? "Put it away" : "Take it out again", "Enter", i.on ? "ghost" : "primary", "st-toggle") + "</div>" : "");
  }
  function almanac() {
    if (!V.days) {
      if (V.days !== false) { V.days = false; A.call("stores.almanac").then(function (r) { V.days = r.days; if (A.G.screen === "stores") show(); }, function () { V.days = null; }); }
      return '<p class="t-line faint">Reading ahead…</p>';
    }
    var max = Math.max.apply(null, V.days.map(function (d) { return d.kanji + d.studies; }).concat([1])), now = new Date();
    return '<div class="s-alm">' + V.days.map(function (d) {
      var day = new Date(now.getFullYear(), now.getMonth(), now.getDate() + d["in"]).toLocaleDateString("en-GB", { weekday: "short" });
      return '<div title="' + d.studies + " from the shelf, " + d.kanji + ' kanji"><em>' + (d.kanji + d.studies) + '</em><i class="k" style="height:' + ((74 * d.kanji) / max).toFixed(1) + 'px"></i><i class="s" style="height:' + ((74 * d.studies) / max).toFixed(1) + 'px"></i><span>' + day + "</span></div>";
    }).join("") + '</div><p class="t-line"><i class="key s"></i>The shelf <i class="key k"></i>Kanji</p>';
  }

  // ---------- Ilse's margins ----------
  var TINT = ["#7a3420", "#4f5f42", "#6c4f2c", "#3e5062", "#5e2d39", "#7c6233"];
  function margins(ch) {
    var out = "", total = ch.total || 0, w = Math.min(46, 640 / Math.max(1, total)), x0 = 430 - (total * w) / 2;
    for (var i = 0; i < total; i++) {
      var n = ch.notes[i], h = 132 + ((i * 37) % 31), at = "left:" + (x0 + i * w).toFixed(0) + "px;top:" + (COUNTER_Y - h) + "px;width:" + (w - 3).toFixed(0) + "px;height:" + h + "px";
      out += n ? '<button class="s-spine' + (n.read ? "" : " fresh") + (V.note === n.id ? " on" : "") + '" style="' + at + ";--c:" + TINT[i % 6] + '" data-action="st-note" data-id="' + esc(n.id) + '" title="' + esc(n.title) + '"><b></b></button>' : '<span class="s-spine shut" style="' + at + '"></span>';
    }
    return out;
  }
  function marginsSheet(ch) {
    var left = (ch.total || 0) - ch.notes.length;
    return '<div class="t-eye">The Mind and Its Ailments</div><h2 class="t-h">In the margins</h2><div class="s-notes">' + (ch.notes.map(function (n) {
      return '<button class="s-note' + (V.note === n.id ? " on" : "") + (n.read ? "" : " fresh") + '" data-action="st-note" data-id="' + esc(n.id) + '">' + esc(n.title) + (n.read ? "" : "<em>new</em>") + "</button>";
    }).join("") || '<p class="t-text">Ilse argues with her textbook in its margins, and leaves it open where you will find it.</p>') + "</div>" +
      (left > 0 ? '<p class="t-line faint">' + plural(left, "page") + " still shut. The next opens in " + plural(ch.next_in, "day") + " with ten or more cards on the shelf.</p>" : "");
  }

  // ---------- the screen ----------
  function face() {
    var p = A.G.camp.portraits && A.G.camp.portraits.dagmar;
    return p && window.Portrait ? '<span class="s-face">' + Portrait.frameHtml(p, "s-frame") + "</span>" : "";
  }
  function html() {
    var s = S(), ch = A.G.camp.chest, news = { road: !!s.road.news, margins: ch.unread };
    var left = { goods: goods, road: road, yours: yours, margins: function () { return margins(ch); } }[V.tab](s);
    var right = { goods: goodsSheet, road: roadSheet, yours: yoursSheet, margins: function () { return marginsSheet(ch); } }[V.tab](s);
    return '<div class="table stall tab-' + V.tab + '"><div class="t-back">' + pic("stall") + '<span class="s-dark"></span><span class="t-flame s-lamp"></span></div>' +
      '<nav class="s-tabs">' + TABS.map(function (t, i) { return '<button class="' + (V.tab === t[0] ? "on" : "") + (news[t[0]] ? " fresh" : "") + '" data-action="st-tab" data-tab="' + t[0] + '">' + kbd(i + 1) + " " + t[1] + "</button>"; }).join("") + '<button class="s-leave" data-action="st-leave">' + kbd("C") + " Back</button></nav>" +
      (V.tab === "goods" ? '<p class="s-patter">' + face() + "<span>" + esc(s.patter) + "</span></p>" : "") + left +
      '<section class="s-sheet t-paper">' + A.art("bill") + '<div class="t-in">' + right + "</div></section></div>";
  }
  function show() {
    A.G.screen = "stores";
    A.draw(html(), "stores");
    A.hotkeys([]); // every key is printed on the thing it works
  }
  function open(tab) {
    var s = S();
    if (!s || !A.G.camp.chest) return;
    A.leave("Dagmar's stall");
    V.days = null;
    V.tab = tab || (s.road.news ? "road" : "goods");
    if (!s.goods.some(function (g) { return g.id === V.sel && !g.sold; })) V.sel = (s.goods.filter(function (g) { return !g.sold; })[0] || {}).id;
    if (!V.own || !s.yours.concat(s.finds).some(function (i) { return i.id === V.own; })) V.own = (s.yours[0] || s.finds[0] || {}).id;
    A.sfx("chest");
    show();
  }

  // ---------- doing things ----------
  function act(cmd, args, after) {
    if (A.G.busy) return Promise.resolve();
    A.G.busy = true;
    return A.call("stores." + cmd, args || {}).then(function (r) {
      A.G.busy = false;
      A.take(r);
      if (after) after(r);
      if (A.G.screen === "stores") show();
      hud();
    }, function (e) { A.G.busy = false; A.error(e); });
  }
  function picked() { return S().goods.filter(function (g) { return g.id === V.sel; })[0]; }
  function buy() {
    var o = picked();
    if (!o || o.sold || !o.afford || o.full_bag) { if (o && !o.sold) A.sfx("deny"); return; }
    act("buy", { item: o.id }, function () { A.sfx(o.id === "bell" ? "bell" : "coin"); A.toast((o.kind === "provision" ? "Into your satchel: " : "Yours: ") + esc(o.name.toLowerCase()) + ". −" + o.price); });
  }
  function aside() { var o = picked(); if (o && o.kind !== "provision" && !o.sold) act("aside", { item: o.id }, function () { A.sfx("paper"); }); }
  function shuffle() { var s = S().shuffle; if (!s.done && s.afford) act("shuffle", {}, function () { V.sel = (S().goods.filter(function (g) { return !g.sold; })[0] || {}).id; A.sfx("crate"); }); }
  function packThing(id) {
    var at = V.pack.indexOf(id);
    if (at >= 0) V.pack.splice(at, 1); else { if (V.pack.length > 1) V.pack.shift(); V.pack.push(id); }
    A.sfx("click"); show();
  }
  function send() {
    var r = S().road;
    if (r.shut || r.out || r.news) return;
    act("send", { road: V.road, things: V.pack.slice() }, function () { V.pack = []; A.sfx("boots"); });
  }
  function news() { act("news", {}, function () { A.sfx("paper"); }); }
  function toggle() { var i = S().yours.filter(function (x) { return x.id === V.own; })[0]; if (i && i.tool) act("toggle", { item: i.id }, function () { A.sfx("click"); }); }
  function read(id) {
    var ch = A.G.camp.chest, n = ch.notes.filter(function (x) { return x.id === id; })[0];
    if (!n) return;
    V.note = id; show();
    A.overlay(Chest.page(n) + '<div class="row chp-row">' + btn("Close the book", "Enter", "primary", "close-overlay") + "</div>", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); A.close(); } });
    A.sfx("paper");
    if (!n.read) A.call("chest.read", { id: id }).then(function (r) { A.G.camp.chest = r.chest; if (A.G.screen === "stores") show(); }, A.error);
  }

  // ---------- the satchel, wherever the player is ----------
  function hudHtml(p) {
    if (!p) return "";
    var out = "", n = Object.keys(p.satchel || {}).reduce(function (a, k) { return a + p.satchel[k]; }, 0);
    if (p.candle) out += '<span title="The candle: ' + p.candle.left + " minutes of cards left, then +" + p.candle.pay + '">' + icon("candle", 24) + p.candle.left + "′</span>";
    if (p.sledge) out += '<span title="The sledge: +' + p.sledge.pay + ' on each crate and bundle today">' + icon("sledge", 28) + p.sledge.units + "/" + p.sledge.of + "</span>";
    if (p.rested) out += '<span title="Rested: the next crate or bundle pays ' + p.rested + ' more">' + icon("tea", 21) + "+" + p.rested + "</span>";
    if (p.order) out += '<span title="' + esc(p.order.text) + " Pays " + p.order.pay + '.">' + icon("order", 23) + p.order.done + "/" + p.order.need + "</span>";
    if (n) out += '<span title="The satchel (Tab)">' + icon("satchel", 21) + n + "</span>";
    return out;
  }
  function hud(p) {
    var box = document.getElementById("pack"), s = S();
    if (p && s) s.pack = p;
    if (!box) return;
    var inner = s ? hudHtml(s.pack) : "";
    box.hidden = !inner;
    if (box.innerHTML !== inner) box.innerHTML = inner;
  }
  function satchel(quietly) {
    var s = S();
    if (!s) return;
    var p = s.pack, work = [], items = Object.keys(p.satchel).length ? s.satchel.items.filter(function (i) { return p.satchel[i.id]; }) : [];
    items.forEach(function (i) { i.n = p.satchel[i.id]; });
    if (p.order) work.push('<div class="sb-order"><div class="t-eye">The order you opened</div><p>' + esc(p.order.text) + '</p><div class="t-rule"><i class="kept" style="width:' + (100 * p.order.done) / p.order.need + '%"></i></div><p class="t-line"><b>' + p.order.done + "</b> of " + p.order.need + " " + esc(p.order.unit) + " · pays <b>" + p.order.pay + "</b></p></div>");
    if (p.candle) work.push('<p class="t-line">The candle has <b>' + p.candle.left + "</b> minutes of cards left. It pays <b>" + p.candle.pay + "</b> when it goes out.</p>");
    if (p.sledge) work.push('<p class="t-line">On the sledge today: <b>' + p.sledge.units + "</b> of " + p.sledge.of + ", <b>+" + p.sledge.pay + "</b> each.</p>");
    if (p.rested) work.push('<p class="t-line">You\'re rested. The next crate or bundle pays <b>' + p.rested + "</b> more.</p>");
    var list = items.map(function (i, k) {
      var burning = (i.id === "candle" && p.candle) || (i.id === "sledge" && p.sledge) || (i.id === "order" && p.order) || (i.id === "tea" && A.G.screen !== "encounter");
      return '<div class="sb-item"><div class="sb-pic">' + icon(i.id, 72) + (i.n > 1 ? "<b>×" + i.n + "</b>" : "") + "</div><div><h3>" + esc(i.name) + "</h3><p>" + esc(i.effect) + "</p></div>" +
        (i.use && !burning ? btn(i.use, k + 1, "", "satchel-use", ' data-id="' + i.id + '"') : '<span class="t-line faint">' + (i.id === "shield" ? "Carried" : i.id === "tea" ? "For the middle of a sitting" : "One at a time") + "</span>") + "</div>";
    }).join("");
    A.overlay('<section class="satchel-box t-paper"><h2 class="t-h">Your satchel</h2>' + (work.length ? '<div class="sb-work">' + work.join("") + "</div>" : "") +
      (list || '<p class="t-text">Empty. Dagmar sells what goes in it: candles, tea, orders, a place on the sledge.</p>') + '<div class="t-row">' + btn("Close", "Tab", "ghost", "close-overlay") + "</div></section>", function (e) {
      if (e.key === "Tab" || e.key === "Enter") { e.preventDefault(); A.close(); return; }
      var i = items[Number(e.key) - 1];
      if (i) { var b = document.querySelector('.satchel-box [data-id="' + i.id + '"]'); if (b) { e.preventDefault(); useIt(i.id); } }
    });
    if (quietly !== true) A.sfx("satchel");
  }
  function useIt(id) {
    if (id === "letter") { writeLetter(); return; }
    act("use", { item: id }, function () {
      if (id === "tea") { A.close(); rest(); return; }
      A.sfx(id === "candle" ? "match" : id === "order" ? "seal" : "crate");
      satchel(true);
    });
  }
  function writeLetter() {
    A.overlay('<section class="satchel-box t-paper"><h2 class="t-h">To yourself, tomorrow</h2><p class="t-text">One line. Where to begin, or what you kept mixing up.</p><textarea id="letterText" class="s-write" maxlength="200" rows="3"></textarea><div class="t-row">' +
      btn("Fold it", "Ctrl+Enter", "primary", "letter-send") + btn("Not now", "Esc", "ghost", "close-overlay") + "</div></section>", function () {});
    var t = document.getElementById("letterText");
    t.focus();
    t.addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); sendLetter(); } });
  }
  function sendLetter() {
    var t = document.getElementById("letterText");
    if (!t || !t.value.trim()) return;
    act("use", { item: "letter", text: t.value }, function () { A.close(); A.sfx("seal"); A.toast("Folded. It comes to you the next day you're here."); });
  }
  /** On coming to camp: a letter the player wrote themselves. Returns true if one was shown. */
  function letter() {
    var s = S();
    if (!s || !s.letter || A.G.overlay) return false;
    A.overlay('<section class="satchel-box t-paper own-letter"><div class="t-eye">A letter, in your own hand</div><p class="s-hand">' + esc(s.letter) + '</p><div class="t-row">' + btn("Fold it away", "Enter", "primary", "letter-read") + "</div></section>",
      function (e) { if (e.key === "Enter") { e.preventDefault(); letterRead(); } });
    A.sfx("paper");
    return true;
  }
  function letterRead() { act("letter", {}, function () { A.close(); }); }

  // ---------- five minutes by the fire ----------
  var REST = 300, timer = 0;
  function rest() {
    var began = performance.now();
    function left() { return Math.max(0, REST - Math.floor((performance.now() - began) / 1000)); }
    function clock(n) { return Math.floor(n / 60) + ":" + ("0" + (n % 60)).slice(-2); }
    clearInterval(timer);
    A.overlay('<section class="rest"><div class="rest-fire"><span class="rest-glow"></span><span class="s-item">' + pic("kettle", 1.25) + '</span></div><h2 id="restClock">' + clock(REST) + '</h2><p>Put the cards down. Look at something far away.</p><p class="muted">The card, the count and your streak are where you left them.</p>' +
      btn("Back to the books", "Enter", "ghost", "close-overlay") + "</section>", function (e) { if (e.key === "Enter") { e.preventDefault(); A.close(); } });
    A.G.overlay.onClose = function () { clearInterval(timer); A.G.shownAt += performance.now() - began; A.ambience(); }; // resting is not answering
    A.ambience("tent"); A.sfx("pour");
    timer = setInterval(function () {
      var c = document.getElementById("restClock"), n = left();
      if (!c) { clearInterval(timer); return; }
      c.textContent = n ? clock(n) : "The tea is finished.";
      if (!n) { clearInterval(timer); A.sfx("bell"); }
    }, 500);
  }

  // ---------- on a card ----------
  /** The player's own note, by the answer. */
  function pinHtml(c) { return c.pin ? '<div class="pin-note"><i></i>' + esc(c.pin).replace(/\n/g, "<br>") + "</div>" : ""; }
  function canPin() { var s = S(); return !!(s && s.pins); }
  function pinEdit() {
    var c = A.G.card;
    if (!c || !canPin()) return;
    A.overlay('<section class="satchel-box t-paper"><h2 class="t-h">Pin a note</h2><p class="t-text">Your own hook for this card: a picture, a joke, a case. It shows with the answer from now on. The card itself isn\'t changed.</p><textarea id="pinText" class="s-write" maxlength="300" rows="4">' + esc(c.pin || "") + '</textarea><div class="t-row">' +
      btn("Pin it", "Ctrl+Enter", "primary", "pin-save") + btn("Leave it", "Esc", "ghost", "close-overlay") + "</div></section>", function () {});
    var t = document.getElementById("pinText");
    t.focus(); t.setSelectionRange(t.value.length, t.value.length);
    t.addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); pinSave(); } });
  }
  function pinSave() {
    var t = document.getElementById("pinText"), c = A.G.card;
    if (!t || !c) return;
    A.call("stores.pin", { cid: c.cid, text: t.value }).then(function (r) { c.pin = r.pin; A.close(); A.sfx("click"); A.redraw(); }, A.error);
  }
  /** One question slip in every crate: which card gets it, and what it asks. */
  var slip = { crate: -1, at: 0, text: "", cid: 0, last: -1 };
  function slipFor(c, answered) {
    var s = S();
    if (!s || !s.slips || !s.slips.length) return "";
    var crate = Math.floor(answered / 10);
    if (slip.crate !== crate) {
      var n; do { n = Math.floor(Math.random() * s.slips.length); } while (s.slips.length > 1 && n === slip.last);
      slip = { crate: crate, at: answered % 10 + Math.floor(Math.random() * (10 - (answered % 10))), text: s.slips[n], cid: 0, last: n };
    }
    if (!slip.cid && answered % 10 >= slip.at) slip.cid = c.cid;
    return slip.cid === c.cid ? '<div class="slip-note"><b>A slip</b>' + esc(slip.text) + "</div>" : "";
  }
  /** A lost word: what it was mixed up with, and its family. */
  function kinAsk() {
    var s = S(), c = A.G.card, typed = (A.G.check || {}).typed || "";
    A.G.kin = null;
    if (!s || !s.index || !c) return;
    A.call("stores.kin", { cid: c.cid, typed: typed }).then(function (r) { if (A.G.card === c && A.G.phase === "wrong") { A.G.kin = r; A.redraw(); } }, function () {});
  }
  function kinHtml() {
    var k = A.G.kin;
    if (!k || !(k.mixed.length + k.family.length)) return "";
    function row(w) { return '<span class="kin"><b class="jp">' + esc(w.word) + '</b><i class="jp">' + esc(w.reading) + "</i> " + esc(w.meaning) + "</span>"; }
    return '<div class="kin-box">' + (k.mixed.length ? "<p><em>What you typed is</em>" + k.mixed.map(row).join("") + "</p>" : "") + (k.family.length ? "<p><em>You know its family</em>" + k.family.map(row).join("") + "</p>" : "") + "</div>";
  }

  // ---------- the copying board: what slipped in this sitting ----------
  function board() {
    var list = (A.G.session || {}).slipped || [], at = 0, open = false;
    if (!list.length) return;
    function draw() {
      var c = list[at], studies = c.mode === "studies";
      var q = studies ? A.studyFront(c) : '<div class="b-word jp">' + esc(c.word) + "</div>";
      var a = !open ? "" : studies ? '<div class="sa-wrap">' + A.studyAnswer(c) + "</div>" : '<div class="b-word jp">' + A.ruby(c) + '</div><p class="b-mean">' + (c.meaning || "") + "</p>" + (c.sentence_furigana ? '<p class="jp">' + c.sentence_furigana + "</p>" : "") + (c.sentence_english ? '<p class="muted">' + c.sentence_english + "</p>" : "");
      A.overlay('<section class="board-box page study-plate"><div class="enc-head"><span>What slipped</span><span class="spacer"></span><span>' + (at + 1) + " of " + list.length + '</span></div><div class="b-body">' + (open && !studies ? "" : q) + (open ? pinHtml(c) : "") + a + '</div><div class="row">' +
        (open ? btn(at + 1 < list.length ? "Next" : "Done", "Space", "primary", "board-next") : btn("Show it", "Space", "primary", "board-next")) + btn("Close", "Esc", "ghost", "close-overlay") + "</div></section>", key);
    }
    function next() { if (!open) { open = true; A.sfx("reveal"); } else { open = false; at += 1; A.sfx("paper"); if (at >= list.length) { A.close(); return; } } draw(); }
    function key(e) {
      if (e.key === " " || e.key === "Enter" || e.key === "ArrowRight") { e.preventDefault(); next(); }
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); document.querySelector(".b-body").scrollBy({ top: e.key === "ArrowDown" ? 90 : -90, behavior: "smooth" }); }
      else if (e.key === "ArrowLeft" && (open || at)) { e.preventDefault(); if (open) open = false; else { at -= 1; open = true; } draw(); }
    }
    api.boardNext = next;
    draw();
  }

  // ---------- keys and clicks ----------
  function key(e) {
    var k = e.key, low = k.length === 1 ? k.toLowerCase() : k, s = S(), done = true;
    if (low === "c") A.camp();
    else if (/^[1-4]$/.test(k)) { V.tab = TABS[Number(k) - 1][0]; A.sfx("click"); show(); }
    else if (k === "Tab") satchel();
    else if (V.tab === "goods") {
      var ids = s.goods.map(function (g) { return g.id; }), at = ids.indexOf(V.sel);
      if (/^Arrow/.test(k)) {
        var step = k === "ArrowRight" ? 1 : k === "ArrowLeft" ? -1 : 0, top = s.goods.filter(function (g) { return g.kind !== "provision"; }).length;
        if (step) at = (at + step + ids.length) % ids.length;
        else if (k === "ArrowDown" && at < top) at = Math.min(ids.length - 1, top + at); else if (k === "ArrowUp" && at >= top && top) at = Math.min(top - 1, at - top);
        V.sel = ids[at]; A.sfx("click"); show();
      } else if (k === "Enter") buy(); else if (low === "a") aside(); else if (low === "r") shuffle(); else done = false;
    } else if (V.tab === "road") {
      var r = s.road, roads = r.roads.map(function (x) { return x.id; });
      if (r.news) { if (k === "Enter" || k === " ") news(); else done = false; }
      else if (k === "ArrowRight" || k === "ArrowLeft") { V.road = roads[(roads.indexOf(V.road) + (k === "ArrowRight" ? 1 : 2)) % 3]; A.sfx("click"); show(); }
      else if ("qwert".indexOf(low) >= 0 && low.length === 1 && r.march && !r.out) packThing(r.things["qwert".indexOf(low)].id);
      else if (k === "Enter") send(); else done = false;
    } else if (V.tab === "yours") {
      var all = s.yours.concat(s.finds).map(function (i) { return i.id; });
      if (/^Arrow/.test(k) && all.length) { V.own = all[(all.indexOf(V.own) + (k === "ArrowRight" || k === "ArrowDown" ? 1 : -1) + all.length) % all.length]; A.sfx("click"); show(); }
      else if (k === "Enter") toggle(); else done = false;
    } else {
      var notes = A.G.camp.chest.notes.map(function (n) { return n.id; }), i = notes.indexOf(V.note);
      if (/^Arrow/.test(k) && notes.length) { V.note = notes[Math.max(0, Math.min(notes.length - 1, i < 0 ? 0 : i + (k === "ArrowDown" || k === "ArrowRight" ? 1 : -1)))]; show(); }
      else if (k === "Enter" && notes.length) { var f = A.G.camp.chest.notes.filter(function (n) { return !n.read; })[0]; read(i >= 0 ? V.note : f ? f.id : notes[0]); }
      else done = false;
    }
    if (done) e.preventDefault();
  }
  var CLICKS = {
    "st-tab": function (el) { V.tab = el.dataset.tab; A.sfx("click"); show(); },
    "st-pick": function (el) { V.sel = el.dataset.id; A.sfx("click"); show(); },
    "st-buy": buy, "st-leave": function () { A.camp(); }, "st-aside": aside, "st-shuffle": shuffle, "st-send": send, "st-news": news, "st-toggle": toggle,
    "st-road": function (el) { V.road = el.dataset.id; A.sfx("click"); show(); }, "st-pack": function (el) { packThing(el.dataset.id); },
    "st-own": function (el) { V.own = el.dataset.id; A.sfx("click"); show(); }, "st-note": function (el) { read(el.dataset.id); },
    "satchel": satchel, "satchel-use": function (el) { useIt(el.dataset.id); }, "letter-send": sendLetter, "letter-read": letterRead,
    "pin-save": pinSave, "pin-edit": pinEdit, "board": board, "board-next": function () { api.boardNext(); },
  };
  function click(action, el) { if (!CLICKS[action]) return false; CLICKS[action](el); return true; }

  var api = window.Stores = {
    use: function (a) { A = a; esc = a.esc; fmt = a.fmt; btn = a.btn; kbd = a.kbd; },
    open: open, show: show, key: key, click: click, hud: hud, satchel: satchel, letter: letter, icon: icon,
    pinHtml: pinHtml, canPin: canPin, pinEdit: pinEdit, slip: slipFor, kinAsk: kinAsk, kinHtml: kinHtml, board: board, boardNext: function () {}, view: V, rest: rest,
  };
})();
