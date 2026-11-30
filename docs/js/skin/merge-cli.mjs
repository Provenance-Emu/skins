// node docs/js/skin/merge-cli.mjs fixtures/merge/<family> [--item-art-themes]
import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { createHash } from "node:crypto";
import { mergeFamily } from "./merge.js";
import { parseInfo } from "./info.js";

const root = process.argv[2];
const family = JSON.parse(await readFile(join(root, "family.json"), "utf8"));
const members = [];
for (const { entry, folder } of family.members) {
  const dir = join(root, "members", folder);
  const files = Object.create(null);
  async function readDir(sub = "") {
    for (const f of await readdir(join(dir, sub), { withFileTypes: true })) {
      const name = join(sub, f.name);
      if (f.isDirectory()) await readDir(name);
      else if (name !== "info.json") files[name] = await readFile(join(dir, name));
    }
  }
  await readDir();
  members.push({ entry, files, info: parseInfo(await readFile(join(dir, "info.json"), "utf8")) });
}
const { kind, info, files } = mergeFamily(members, { itemArt: process.argv.includes("--item-art-themes") });
const hashes = Object.fromEntries(Object.entries(files).map(([n, data]) => [n, createHash("sha256").update(data).digest("hex")]));
console.log(JSON.stringify({ kind, info, files: hashes }));
