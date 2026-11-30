import { readSkin, readEntry } from "../skin/zip.js";
import { urlSource } from "../skin/source.js";
import { mergeFamily, classify, addToggle } from "../skin/merge.js";
import { placeToggles, togglePng } from "./toggle.js";

const modeNames = { themes: "Themes", alt: "Alternate layout", gameOverrides: "Per-game layouts", split: "Keep split" };
async function readMember(data, entry) {
  const skin = await readSkin(data);
  if (skin.alternates.length) throw new Error("Choose individual skin archives.");
  const files = Object.create(null);
  for (const n of skin.entries) if (n !== "info.json") files[n] = await readEntry(skin, n);
  const name = skin.info.name || data.name;
  const label = name.match(/ (?:—|-) (.+)$/);
  return { info: skin.info, files, entry: entry || { name, variantLabel: label?.[1] } };
}

export function mountMerge(openSkin) {
  const el = key => document.getElementById("merge-" + key);
  const families = new Map(), family = el("family"), base = el("base"), mode = el("mode"), settings = el("settings");
  let members = [], placements = [], generation = 0;
  const ordered = () => [members[base.selectedIndex], ...members.filter((_, i) => i !== base.selectedIndex)];
  document.getElementById("ed-merge-slot").addEventListener("toggle", async function () {
    if (!this.open || family.dataset.loaded) return;
    family.dataset.loaded = "loading";
    try {
      const res = await fetch("catalog.min.json");
      if (!res.ok) throw new Error("Catalog unavailable.");
      for (const s of (await res.json()).skins) {
        if (!s.groupId || s.mergedFrom || s.source === "emuskins-merge") continue;
        if (!families.has(s.groupId)) families.set(s.groupId, []);
        families.get(s.groupId).push(s);
      }
      for (const [id, group] of families) {
        if (group.length < 2) continue;
        group.sort((a, b) => (a.groupOrder ?? Infinity) - (b.groupOrder ?? Infinity));
        family.add(new Option(group[0].name + " (" + group.length + " members)", id));
      }
    } catch {
      delete family.dataset.loaded;
      el("status").textContent = "Catalog unavailable. Choose local files or reopen to retry.";
    }
  });
  async function load(read) {
    const version = ++generation;
    el("options").hidden = true;
    el("downloads").replaceChildren();
    el("status").textContent = "Reading family…";
    try {
      const result = await read();
      if (version !== generation) return;
      if (result.length < 2) throw new Error("Choose at least two skins.");
      members = result;
      base.replaceChildren(...members.map((m, i) => new Option(m.entry.name, i)));
      el("options").hidden = false;
      el("status").textContent = "";
      classifySelection();
    } catch (err) {
      if (version !== generation) return;
      el("status").textContent = err.message;
      for (const entry of err.downloads || []) {
        const link = document.createElement("a");
        link.href = entry.downloadURL;
        link.textContent = entry.name;
        el("downloads").append(link, document.createElement("br"));
      }
    }
  }
  family.onchange = () => {
    const group = families.get(family.value) || [];
    load(async () => {
      const result = [];
      for (const entry of group) {
        const source = await urlSource(entry.downloadURL, entry.name);
        if (!source.ok) {
          const error = new Error("Download the family members below, then choose their files together.");
          error.downloads = group;
          throw error;
        }
        result.push(await readMember(source.data, entry));
      }
      return result;
    });
  };
  function local(files) {
    family.value = "";
    load(() => Promise.all(Array.from(files, file => readMember(file))));
  }
  el("files").onchange = e => { local(e.target.files); e.target.value = ""; };
  el("drop").ondragover = e => e.preventDefault();
  el("drop").ondrop = e => { e.preventDefault(); local(e.dataTransfer.files); };
  let verdict;
  function classifySelection() {
    verdict = classify(ordered(), el("item-art").checked);
    el("verdict").textContent = modeNames[verdict.kind] + " — " + verdict.reason;
    const modes = verdict.blocked ? ["split"] : ["themes", ...(members.length === 2 ? ["alt"] : []), "gameOverrides"];
    if (!verdict.blocked && verdict.kind === "split") modes.unshift("split");
    mode.replaceChildren(...modes.map(k => new Option(modeNames[k], k)));
    mode.value = verdict.kind;
    configure();
  }
  function configure() {
    settings.replaceChildren(); placements = [];
    el("open").disabled = mode.value === "split";
    if (mode.value === "themes" && verdict.diffs.length) {
      const p = document.createElement("p");
      p.textContent = "Forcing themes keeps the base layout. These differences will be lost.";
      settings.append(p);
      const ul = document.createElement("ul");
      for (const d of verdict.diffs) { const li = document.createElement("li"); li.textContent = d; ul.append(li); }
      settings.append(ul);
    }
    if (mode.value === "gameOverrides") {
      settings.append("Enter a game title, ROM filename, CRC or MD5 for each layout.");
      for (const m of ordered()) {
        const label = document.createElement("label"), input = document.createElement("input");
        label.append(m.entry.name, input);
        settings.append(label);
      }
    }
    if (mode.value === "alt") {
      const label = document.createElement("label"), check = document.createElement("input"), panel = document.createElement("div");
      check.type = "checkbox";
      label.append(check, " Add a layout toggle to both sets");
      settings.append(label, panel);
      check.onchange = () => {
        panel.replaceChildren(); placements = [];
        if (check.checked) {
          panel.append("Drag the toggle or use the arrow keys to position it in each layout.");
          placements = placeToggles(panel, ordered());
        }
      };
    }
  }
  base.onchange = el("item-art").onchange = classifySelection;
  mode.onchange = configure;
  el("open").onclick = async () => {
    try {
      const result = mergeFamily(ordered(), { mode: mode.value, itemArt: el("item-art").checked,
        titles: [...settings.querySelectorAll("input:not([type=checkbox])")].map(i => i.value) });
      if (placements.length) addToggle(result, placements, await togglePng());
      await openSkin({ ...result, label: result.info.name });
      el("status").textContent = "Merged skin opened in the editor.";
    } catch (err) { el("status").textContent = err.message; }
  };
}
