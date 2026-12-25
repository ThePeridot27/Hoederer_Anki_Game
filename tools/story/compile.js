// Compile Ink sources into one story JSON plus a scene index.
// Usage: node tools/story/compile.js <in.ink> <out.json>
// Writes {story, scenes:[{id,title,part,trigger,pace,order}], woven:[...], vars:[...]} and exits 1 on errors.
const fs = require("fs");
const path = require("path");
const ink = require(path.join(__dirname, "..", "vendor", "ink-full.js"));

const [, , inPath, outPath] = process.argv;
const source = fs.readFileSync(inPath, "utf8");
const compiler = new ink.Compiler(source);
let story;
try {
  story = compiler.Compile();
} catch (e) {
  console.error((compiler.errors || []).join("\n") || e.message.slice(0, 400));
  process.exit(1);
}
if (compiler.warnings && compiler.warnings.length) console.error(compiler.warnings.join("\n"));

const META = ["title", "part", "trigger", "pace", "after", "stage", "rev", "leg", "cost", "count", "map", "camp"];
const json = story.ToJson();
const scenes = [];
let order = 0;
for (const name of story.mainContentContainer.namedContent.keys()) {
  if (name.startsWith("global ")) continue;
  const tags = story.TagsForContentAtPath(name) || [];
  const meta = { id: name, order: order++ };
  for (const t of tags) {
    const i = t.indexOf(":");
    const key = (i < 0 ? t : t.slice(0, i)).trim();
    if (META.includes(key)) meta[key] = i < 0 ? true : t.slice(i + 1).trim();
  }
  if (!meta.title || !meta.trigger) {
    console.error(`knot ${name}: needs # title and # trigger`);
    process.exit(1);
  }
  scenes.push(meta);
}
const woven = new Set();
const code = source.split("\n").filter((l) => !l.trim().startsWith("//")).join("\n");
for (const m of code.matchAll(/«([^/»]+)\/([^/»]+)\/([^»]+)»/g)) woven.add(m[1]);
// tiered lines: the deck words each Japanese tier needs (written in by build_story.py)
for (const m of code.matchAll(/⟦[SF]!?⦂([^⦂⟧]*)⦂/g)) m[1].split(",").filter(Boolean).forEach((w) => woven.add(w));
const vars = [];
for (const k of story.variablesState._globalVariables.keys()) vars.push(k);
fs.writeFileSync(outPath, JSON.stringify({ story: json, scenes, woven: [...woven], vars }));
console.log(`compiled ${scenes.length} scenes, ${woven.size} woven words, ${vars.length} variables`);
