/* Walks every episode of the story many times, with random choices and with every earlier choice set
 * every way it can be, and checks that no path breaks: no Ink error, no dead end, no unknown speaker,
 * no leftover markup. Prints counts and scene ids only, never story text. */
"use strict";
var fs = require("fs"), path = require("path"), zlib = require("zlib");
var ROOT = path.join(__dirname, "..");
var inkjs = require(path.join(ROOT, "addon", "web", "vendor", "ink.js"));
inkjs = inkjs.Story ? inkjs : inkjs.default || globalThis.inkjs;

var raw = fs.readFileSync(path.join(ROOT, "addon", "story", "story.sealed"), "utf8").trim().split("\n").slice(1).join("");  // the first line is the seal's header
var data = JSON.parse(zlib.inflateSync(Buffer.from(raw, "base64")).toString("utf8"));
var cast = {};
fs.readFileSync(path.join(ROOT, "addon", "web", "js", "scene.js"), "utf8").replace(/^ {4}([A-Z][a-z]+): \{ (?:slot|voice):/gm, function (_, n) { cast[n] = 1; return _; });

// every value a variable is ever given in the story, so the walker can start from any past
var json = typeof data.story === "string" ? data.story : JSON.stringify(data.story);
var names = Array.isArray(data.vars) ? data.vars : Object.keys(data.vars);
var values = {};
names.forEach(function (n) {
  values[n] = {};
  var re = new RegExp('(?:"\\^([^"]*)",)?(?:"/str",)?("?[^",\\[]*"?),?"/ev",\\{"VAR=":"' + n + '"', "g"), m;
  while ((m = re.exec(json))) values[n][m[1] !== undefined ? "s:" + m[1] : "v:" + m[2]] = 1;
});
var seed = 20261222;
function rnd(n) { seed = (seed * 1103515245 + 12345) % 2147483648; return Math.floor((seed / 2147483648) * n); }

var walks = 0, steps = 0, bad = {};
function fail(id, why) { bad[id + ": " + why] = (bad[id + ": " + why] || 0) + 1; }
data.scenes.forEach(function (sc) {
  for (var i = 0; i < 120; i++) {
    var story = new inkjs.Story(json);
    names.forEach(function (n) {
      var keys = Object.keys(values[n]);
      if (["pname", "pname_jp", "kept", "lost"].indexOf(n) >= 0 || rnd(4) === 0 || !keys.length) return;
      var k = keys[rnd(keys.length)], cur = story.variablesState[n];
      if (typeof cur === "boolean") story.variablesState[n] = rnd(2) === 1;
      else if (typeof cur === "string" && k[0] === "s") story.variablesState[n] = k.slice(2);
      else if (typeof cur === "number" && /^v:\d+$/.test(k)) story.variablesState[n] = Number(k.slice(2));
    });
    story.onError = function () { fail(sc.id, "ink error"); };
    try {
      story.ChoosePathString(sc.id);
      for (var turn = 0; turn < 400; turn++) {
        while (story.canContinue) {
          var t = story.Continue(), said = t.replace(/⟨[^⟩]*⟩/g, "").trim(), who = /^([A-Z][A-Za-z]+):\s/.exec(said);
          steps++;
          if (who && !cast[who[1]]) fail(sc.id, "unknown speaker");
          if (/[{}]|\*\[|undefined|null/.test(t)) fail(sc.id, "leftover markup");
          if (who && !said.slice(who[0].length).trim()) fail(sc.id, "empty line");
        }
        if (!story.currentChoices.length) break;
        story.ChooseChoiceIndex(rnd(story.currentChoices.length));
      }
      if (story.canContinue || story.currentChoices.length) fail(sc.id, "never ends");
    } catch (e) { fail(sc.id, "threw"); }
    walks++;
  }
});
var list = Object.keys(bad);
if (list.length) { list.forEach(function (k) { console.log("FAIL " + k + " (" + bad[k] + ")"); }); process.exit(1); }
console.log("story paths: " + data.scenes.length + " episodes, " + walks + " walks, " + steps + " lines, all clean");
