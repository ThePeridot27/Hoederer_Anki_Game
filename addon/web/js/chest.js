/* Small things from the medic's shelf (D76), drawn where they are used: the ribbon down a page, the sandglass by its header
 * and one page of Ilse's textbook with what she wrote beside it. Pure string builders. The stall is stores.js (D86). */
(function () {
  "use strict";
  var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function f(v) { return v.toFixed(1); }

  // ---------- pieces that turn up elsewhere ----------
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

  /** One page of The Mind and Its Ailments, with what she wrote beside it. */
  function page(note) {
    return '<section class="ch-page"><div class="chp-run">The Mind and Its Ailments</div><h2>' + esc(note.title) + '</h2><p class="chp-print">' + esc(note.book) + '</p><p class="chp-ink">' + esc(note.note) + "</p></section>";
  }

  window.Chest = { ribbon: ribbon, glass: glass, page: page };
})();
