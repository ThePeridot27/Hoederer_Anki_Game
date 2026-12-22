/* The medic's chest (D76): what the shelf's supplies and the days spent there build up.
 *
 * Draws the open chest in the same iron-gall ink as the map and the ledgers. What the player has is inked
 * and coloured; what Dagmar still has is a faint pencil outline; Ilse's margin notes stand in the chest as
 * bound pages, one more every few shelf days. Also draws the small pieces that turn up elsewhere once they are
 * owned: the ribbon down a page, the sandglass by its header, the herbs over the shelf.
 * Pure string builders: app.js owns the state, the keys and the bridge calls.
 */
(function () {
  "use strict";
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function f(v) { return v.toFixed(1); }

  // ---------- pieces: each is drawn once, and styled as ink (owned) or pencil (not yet) by its group's class ----------
  var DRAW = {
    herbs: function () {
      var out = "";
      [[222, 0.94], [262, 1.08], [304, 0.9]].forEach(function (b, n) {
        var x = b[0], k = b[1];
        out += '<path class="st" d="M' + x + ' 66 v16"/>';
        for (var i = -3; i <= 3; i++) {
          var x1 = x + i * 7 * k, y1 = 146 * k - Math.abs(i) * 7 + 4;
          out += '<path class="st" d="M' + x + " 82 Q" + f(x + i * 2.5) + " " + f(104) + " " + f(x1) + " " + f(y1) + '"/>';
          for (var j = 1; j <= 4; j++) {
            var t = 0.36 + j * 0.15, px = x + (x1 - x) * t * t + i * 1.2, py = 82 + (y1 - 82) * t, s = i % 2 ? 1 : -1;
            out += '<path class="leaf l' + n + '" d="M' + f(px) + " " + f(py) + " q" + f(5 * s) + " -1 " + f(7 * s) + " 6 q" + f(-6 * s) + " 1 " + f(-7 * s) + ' -6z"/>';
          }
        }
        out += '<path class="tie" d="M' + (x - 5) + " 84 h10 M" + (x - 5) + ' 87.5 h10"/>';
      });
      return out;
    },
    bell: function () {
      return '<path class="st" d="M150 64 v14"/><path class="brass" d="M150 78 c-13 0 -15 14 -17 27 c-1 6 -4 8 -7 11 h48 c-3 -3 -6 -5 -7 -11 c-2 -13 -4 -27 -17 -27z"/>' +
        '<path class="st" d="M129 111 h42"/><circle class="brass" cx="150" cy="120" r="4.5"/><path class="st hi" d="M141 88 q-4 8 -4 17"/>';
    },
    wax: function () {
      return '<path class="red" d="M388 78 l52 -7 l1.6 11 l-52 7z"/><path class="st" d="M428 72.6 l1.6 11"/>' +
        '<path class="wood" d="M456 104 q-5 -16 4 -24 q10 -5 14 5 q3 10 -3 20z"/><path class="brass" d="M451 104 h26 v8 h-26z"/>' +
        '<path class="red" d="M396 108 q8 -7 17 -2 q9 2 7 10 q0 9 -11 8 q-10 3 -14 -5 q-4 -6 1 -11z"/><circle class="st" cx="407" cy="115" r="5"/>';
    },
    lamp: function () {
      return '<path class="brass" d="M446 262 q-6 -22 8 -26 h36 q14 4 8 26z"/><path class="brass" d="M458 236 v-10 h28 v10z"/>' +
        '<path class="glass" d="M461 226 q-13 -22 2 -42 q3 -6 2 -24 h14 q-1 18 2 24 q15 20 2 42z"/><path class="flame" d="M472 220 q-10 -10 -1 -22 q0 8 5 9 q1 -5 -1 -10 q13 12 3 23z"/>' +
        '<path class="st" d="M465 160 h14 M463 157 h18"/><path class="st" d="M497 244 q16 -2 13 12 q-3 8 -13 6"/>';
    },
    glass: function () {
      return '<path class="wood" d="M204 176 h36 v6 h-36z M204 250 h36 v6 h-36z"/><path class="glass" d="M209 182 h26 q0 22 -10 34 q10 12 10 34 h-26 q0 -22 10 -34 q-10 -12 -10 -34z"/>' +
        '<path class="sand" d="M212 196 h20 q-3 12 -10 19 q-7 -7 -10 -19z M211 250 q3 -14 11 -17 q8 3 11 17z"/><path class="st" d="M222 215 v18 M207 182 v68 M237 182 v68"/>';
    },
    kettle: function () {
      return '<path class="iron" d="M108 262 q-10 -44 26 -50 h22 q36 6 26 50z"/><path class="iron" d="M180 230 q12 -2 16 -20 l8 2 q-2 26 -22 32z"/>' +
        '<path class="iron" d="M126 211 q19 -12 38 0z"/><circle class="iron" cx="145" cy="202" r="4"/><path class="st" d="M116 216 q-8 -34 29 -36 q37 2 29 36"/>' +
        '<path class="st hi" d="M118 236 q0 -12 8 -16"/><path class="steam" d="M204 202 q-7 -9 1 -17 q7 -8 0 -17 M213 204 q-5 -7 1 -13"/>';
    },
    ribbon: function () {
      return '<path class="red" d="M344 262 q-3 16 1 34 q3 20 -1 42 l7 -6 l8 7 q2 -24 -1 -43 q-3 -18 0 -34z"/><path class="st hi" d="M351 266 q-3 30 1 62"/>';
    },
  };
  var ORDER = ["herbs", "bell", "wax", "kettle", "glass", "lamp"]; // the ribbon hangs over the front, so it is drawn last

  // Ilse's pages: spines standing in the middle of the chest
  function spines(chest) {
    var out = "", total = chest.total || 0, x0 = 252, w = Math.min(15, 178 / Math.max(1, total)), open = (chest.notes || []).length;
    var TINT = ["#8a3b22", "#5b6b4a", "#7a5a32", "#46586a", "#6a3340", "#8c6f3a"];
    for (var i = 0; i < total; i++) {
      var x = x0 + i * w, h = 62 + ((i * 37) % 17), y = 262 - h, n = (chest.notes || [])[i];
      if (i < open) {
        out += '<g class="spine' + (n.read ? "" : " unread") + '" data-action="chest-read" data-id="' + esc(n.id) + '"><title>' + esc(n.title) + "</title>" +
          '<path class="bk" fill="' + TINT[i % TINT.length] + '" d="M' + f(x + 0.8) + " 266 V" + f(y + 2) + " q" + f(w / 2 - 0.8) + " -4 " + f(w - 1.6) + " 0 V266z" + '"/>' +
          '<path class="st" d="M' + f(x + 2) + " " + f(y + 10) + " h" + f(w - 4) + " M" + f(x + 2) + " " + f(y + 13.5) + " h" + f(w - 4) + " M" + f(x + 2) + " " + f(y + h - 20) + " h" + f(w - 4) + '"/>' +
          (n.read ? "" : '<path class="slip" d="M' + f(x + w / 2 - 2.5) + " " + f(y + 2) + ' v-13 h5 v13z"/>') + "</g>";
      } else {
        out += '<path class="ghost-bk" d="M' + f(x + 1) + " 266 V" + f(y + 2) + " h" + f(w - 2) + ' V266"/>';
      }
    }
    return out;
  }

  /** The whole drawing. opts: {selected: item id, mini: true for the small one at camp}. */
  function svg(chest, opts) {
    opts = opts || {};
    var id = opts.mini ? "chM" : "chL", own = {}, has = {};
    (chest.items || []).forEach(function (i) { own[i.id] = i.owned; has[i.id] = i; });
    function piece(k) {
      return '<g class="pc ' + (own[k] ? "ink" : "pencil") + (opts.selected === k ? " sel" : "") + " pc-" + k + '"' + (opts.mini ? "" : ' data-action="chest-pick" data-id="' + k + '"') + ">" +
        (opts.mini || !has[k] ? "" : "<title>" + esc(has[k].name) + "</title>") + DRAW[k]() + "</g>";
    }
    var planks = "";
    for (var y = 296; y < 384; y += 30) planks += "M84 " + y + " H536 ";
    var grain = "";
    for (var g = 0; g < 26; g++) { var gx = 96 + ((g * 83) % 420), gy = 276 + ((g * 47) % 104), gl = 18 + ((g * 29) % 46); grain += "M" + gx + " " + gy + " q" + f(gl / 2) + " " + (g % 2 ? 2 : -2) + " " + gl + " 0 "; }
    return '<svg class="chest-svg" viewBox="0 0 620 430" role="img" aria-label="The medic\'s chest, drawn in ink">' +
      '<defs><filter id="' + id + 'w" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/></filter>' +
      '<filter id="' + id + 'g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 0.33  0 0 0 0 0.22  0 0 0 0 0.11  0 0 0 0.6 0"/></filter>' +
      '<radialGradient id="' + id + 'v" cx="50%" cy="46%" r="72%"><stop offset=".55" stop-color="#3a2410" stop-opacity="0"/><stop offset="1" stop-color="#3a2410" stop-opacity=".38"/></radialGradient>' +
      '<radialGradient id="' + id + 'l" cx="472" cy="206" r="190" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffbf62" stop-opacity=".62"/><stop offset=".45" stop-color="#f3a24a" stop-opacity=".2"/><stop offset="1" stop-color="#f3a24a" stop-opacity="0"/></radialGradient></defs>' +
      '<rect class="ch-paper" width="620" height="430" rx="3"/><rect width="620" height="430" filter="url(#' + id + 'g)" opacity=".4"/>' +
      '<g filter="url(#' + id + 'w)">' +
      '<path class="ch-floor" d="M30 398 H590 M52 406 H560 M96 413 H500"/>' +
      '<path class="ch-lidback" d="M104 44 H516 L530 214 H90 Z"/><path class="ch-lid" d="M118 58 H502 L514 206 H106 Z"/>' +
      '<path class="ch-line" d="M118 58 L106 206 M502 58 L514 206 M112 130 H508"/><path class="ch-strap" d="M116 63 H504"/>' +
      '<path class="ch-inside" d="M90 214 H530 L536 268 H84 Z"/>' +
      (own.lamp ? '<rect x="250" y="20" width="370" height="380" fill="url(#' + id + 'l)" class="ch-light"/>' : "") +
      ORDER.map(piece).join("") + spines(chest) +
      '<path class="ch-front" d="M80 262 H540 L532 394 H88 Z"/><path class="ch-grain" d="' + grain + '"/><path class="ch-planks" d="' + planks + '"/>' +
      '<path class="ch-iron" d="M80 262 h30 l2 132 h-24z M540 262 h-30 l-2 132 h24z M80 262 H540 v9 H80z M284 262 h52 v36 q-26 16 -52 0z"/>' +
      '<circle class="ch-nail" cx="94" cy="284" r="2"/><circle class="ch-nail" cx="96" cy="330" r="2"/><circle class="ch-nail" cx="98" cy="376" r="2"/>' +
      '<circle class="ch-nail" cx="526" cy="284" r="2"/><circle class="ch-nail" cx="524" cy="330" r="2"/><circle class="ch-nail" cx="522" cy="376" r="2"/>' +
      '<path class="ch-key" d="M310 280 a5 5 0 1 1 0.1 0 l3 12 h-6z"/>' + piece("ribbon") + "</g>" +
      '<rect width="620" height="430" fill="url(#' + id + 'v)" rx="3" pointer-events="none"/></svg>';
  }

  // ---------- pieces that turn up elsewhere ----------
  /** Hung over the shelf's panel at camp. */
  function garland() {
    var out = "", cols = ["#7f8f5d", "#94884e", "#6f7f66"];
    for (var i = 0; i < 6; i++) {
      var x = 22 + i * 40, y = 9 + Math.sin(i * 1.4 + 0.6) * 3.4, k = 0.82 + ((i * 31) % 7) / 18, col = cols[i % 3];
      out += '<path d="M' + x + " " + f(y) + ' v7" stroke="#8a7a62" stroke-width="1"/>';
      for (var j = -2; j <= 2; j++) out += '<path d="M' + x + " " + f(y + 7) + " q" + f(j * 2) + " " + f(12 * k) + " " + f(j * 5 * k) + " " + f((27 - Math.abs(j) * 3) * k) + '" stroke="' + col + '" stroke-width="' + f(3.6 - Math.abs(j) * 0.5) + '" stroke-opacity=".85"/>';
      out += '<path d="M' + (x - 3.5) + " " + f(y + 8) + ' h7" stroke="#b4532c" stroke-width="2"/>';
    }
    return '<svg class="garland" viewBox="0 0 250 46" aria-hidden="true"><g fill="none" stroke-linecap="round"><path d="M2 4 Q62 15 125 9 T248 5" stroke="#8a7a62" stroke-width="1.2"/>' + out + "</g></svg>";
  }

  /** Down the edge of a page: how far this crate has come. */
  function ribbon(done, size) {
    var part = Math.max(0, Math.min(1, done / (size || 10)));
    return '<div class="page-ribbon" style="--run:' + f(12 + part * 80) + '%" title="' + done + " of " + size + ' cards into the next crate"></div>';
  }

  /** The day's half hour, by the page's header. */
  function glass(minutes, needed, done) {
    var p = done ? 1 : Math.max(0, Math.min(1, minutes / (needed || 30))), top = 11 * (1 - p), bot = 11 * p;
    return '<svg class="sandglass' + (done || p >= 1 ? " run" : "") + '" viewBox="0 0 22 32" aria-hidden="true"><title>' + minutes + " of " + needed + " minutes today</title>" +
      '<path class="gw" d="M3 2.5 h16 M3 29.5 h16"/><path class="gg" d="M5 4 h12 q0 8 -4.6 12 q4.6 4 4.6 12 h-12 q0 -8 4.6 -12 q-4.6 -4 -4.6 -12z"/>' +
      '<clipPath id="sgT"><path d="M5.6 4 h10.8 q0 7.6 -5.4 11.6 q-5.4 -4 -5.4 -11.6z"/></clipPath><clipPath id="sgB"><path d="M5.6 28 h10.8 q0 -7.6 -5.4 -11.6 q-5.4 4 -5.4 11.6z"/></clipPath>' +
      '<rect class="gs" clip-path="url(#sgT)" x="4" y="' + f(15.6 - top) + '" width="14" height="' + f(top) + '"/><rect class="gs" clip-path="url(#sgB)" x="4" y="' + f(28 - bot) + '" width="14" height="' + f(bot) + '"/>' +
      (p > 0 && p < 1 ? '<path class="gf" d="M11 15.6 V28"/>' : "") + "</svg>";
  }

  // ---------- the camp's strip and the chest's own screen ----------
  function plural(n, one, many) { return n + " " + (n === 1 ? one : many || one + "s"); }

  function strip(chest, button) {
    var owned = (chest.items || []).filter(function (i) { return i.owned; }).length, notes = (chest.notes || []).length;
    var can = !chest.traded_today && (chest.items || []).some(function (i) { return !i.owned && i.afford; });
    var news = chest.unread ? '<b class="hot">' + plural(chest.unread, "new page") + " to read</b>" : can ? "<b>Dagmar has something you can afford</b>" :
      notes < chest.total ? "Next page in " + plural(chest.next_in, "shelf day") : "Every page is open";
    return '<section class="panel chest-strip" data-action="chest-open">' + svg(chest, { mini: true }) + '<div class="cs-text"><div class="eyebrow">The medic\'s shelf</div><h2 class="panel-title">The medic\'s chest</h2>' +
      '<div class="cs-line">' + owned + " of " + (chest.items || []).length + " things · " + notes + " of " + chest.total + " pages · " + news + "</div></div>" + button + "</section>";
  }

  function itemList(chest, sel) {
    return (chest.items || []).map(function (i) {
      return '<button class="ch-row' + (i.owned ? " owned" : i.afford ? "" : " far") + (sel === i.id ? " on" : "") + '" data-action="chest-pick" data-id="' + i.id + '"><span>' + esc(i.name) + "</span><em>" +
        (i.owned ? "yours" : i.price) + "</em></button>";
    }).join("");
  }
  function noteList(chest) {
    var out = (chest.notes || []).map(function (n, k) {
      return '<button class="ch-row note' + (n.read ? "" : " fresh") + '" data-action="chest-read" data-id="' + esc(n.id) + '"><span>' + esc(n.title) + "</span><em>" + (n.read ? "read" : "new") + "</em></button>";
    }).join("");
    var left = (chest.total || 0) - (chest.notes || []).length;
    if (left > 0) out += '<div class="ch-ahead">' + plural(left, "page") + " still shut. The next opens in " + plural(chest.next_in, "shelf day") + ".</div>";
    return out || '<div class="ch-ahead">Nothing here yet.</div>';
  }

  /** opts: {tab: "stores" | "margins", selected, supplies, button(label, key, cls, action)} */
  function screen(chest, opts) {
    var items = chest.items || [], sel = items.filter(function (i) { return i.id === opts.selected; })[0] || items.filter(function (i) { return !i.owned; })[0] || items[0];
    var stores = opts.tab !== "margins", detail;
    if (stores && sel) {
      var why = sel.owned ? "" : chest.traded_today ? "Dagmar trades once a day. Come back tomorrow." : !sel.afford ? "You have " + opts.supplies + ". It costs " + sel.price + "." : "";
      detail = '<div class="ch-detail"><h3>' + esc(sel.name) + "</h3><p>" + esc(sel.effect) + '</p><p class="ch-said"><b>Dagmar</b> ' + esc(sel.line) + "</p>" +
        '<div class="row">' + (sel.owned ? '<span class="ch-have">In the chest</span>' : why ? '<span class="ch-why">' + esc(why) + "</span>" : opts.button("Trade " + sel.price, "Enter", "primary", "chest-trade")) + "</div></div>";
    } else {
      detail = '<div class="ch-detail"><p>Ilse argues with her textbook in its margins, and leaves it open where you will find it. One more page every ' +
        "three days that you work through a crate or more at the shelf. Grades don't matter, and missed days take nothing away.</p>" +
        '<p class="muted small">Shelf days so far: ' + chest.days + "</p></div>";
    }
    return '<div class="chest-screen"><section class="panel ch-draw">' + svg(chest, { selected: stores && sel ? sel.id : "" }) + "</section>" +
      '<aside class="panel ch-side"><div class="ch-tabs"><button class="' + (stores ? "on" : "") + '" data-action="chest-tab" data-tab="stores">From the stores</button><button class="' + (stores ? "" : "on") +
      '" data-action="chest-tab" data-tab="margins">In the margins' + (chest.unread ? " · " + chest.unread : "") + "</button></div>" +
      '<div class="ch-list">' + (stores ? itemList(chest, sel && sel.id) : noteList(chest)) + "</div>" + detail + "</aside></div>";
  }

  /** One page of The Mind and Its Ailments, with what she wrote beside it. */
  function page(note) {
    return '<section class="ch-page"><div class="chp-run">The Mind and Its Ailments</div><h2>' + esc(note.title) + '</h2><p class="chp-print">' + esc(note.book) + '</p><p class="chp-ink">' + esc(note.note) + "</p></section>";
  }

  window.Chest = { svg: svg, garland: garland, ribbon: ribbon, glass: glass, strip: strip, screen: screen, page: page };
})();
