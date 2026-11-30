// Browser counterpart of scripts/merge_variants.py. Members are in base-first order.
import { listLayouts, cloneInfo } from "./info.js";
import { findAsset, ASSET_SIZE_KEYS } from "./validate.js";

const layouts = tree => new Map(listLayouts(tree).map(({ path, layout }) => [JSON.stringify(path), layout]));
const normal = item => item?.asset?.normal;
const bytes = (m, name) => name && m.files[findAsset(Object.keys(m.files), name)] || null;
const sameBytes = (a, b) => a === b || !!(a && b && a.length === b.length && a.every((v, i) => v === b[i]));
const artNames = item => [
  ...Object.values(item?.asset || {}),
  ...Object.values(item?.assets || {}),
  ...Object.values(item?.states || {}).map(state => state?.image),
  item?.thumbstick?.name,
].filter(n => typeof n === "string" && n);

function equal(a, b) {
  if (a === b) return true;
  if (!a || !b || typeof a !== "object" || typeof b !== "object" || Array.isArray(a) !== Array.isArray(b)) return false;
  return Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => Object.hasOwn(b, k) && equal(a[k], b[k]));
}

function withoutNormal(item) {
  if (!item?.asset) return item;
  const copy = cloneInfo(item);
  delete copy.asset.normal;
  if (!Object.keys(copy.asset).length) delete copy.asset;
  return copy;
}

function differences(base, b, member, m, itemArt) {
  const keys = new Set([...Object.keys(b), ...Object.keys(m)]);
  keys.delete("assets");
  const result = [];
  if (itemArt) keys.delete("items");
  for (const k of keys) if (!equal(b[k] ?? null, m[k] ?? null)) result.push(`${k} differs`);
  const items = b.items || [], others = m.items || [];
  if (itemArt && items.length !== others.length) result.push("item count differs");
  items.forEach((item, i) => {
    const comparable = itemArt ? withoutNormal(item) : item;
    if (itemArt && !equal(comparable, withoutNormal(others[i]))) result.push(`item ${i} differs`);
    if (itemArt && bytes(base, normal(item)) && !bytes(member, normal(others[i]))) result.push(`item ${i} loses artwork`);
    for (const name of artNames(comparable)) {
      if (!sameBytes(bytes(base, name), bytes(member, name))) result.push(`item ${i} artwork ${name} differs`);
    }
  });
  return result;
}

export function classify(members, itemArt = false) {
  const blocked = reason => ({ kind: "split", reason, blocked: true, diffs: [] });
  if (members.length < 2) return blocked("Choose at least two members.");
  const [base, ...others] = members;
  if (others.some(m => m.info.gameTypeIdentifier !== base.info.gameTypeIdentifier)) return blocked("Members have different game types.");
  for (const m of members) {
    const carried = ["themes", "gameOverrides", "altRepresentations"].find(k => Object.keys(m.info[k] || {}).length);
    if (carried) return blocked(`${m.entry.name} already carries ${carried}.`);
  }
  const traits = layouts(base.info.representations), diffs = [];
  if (!traits.size) return blocked("The base has no layouts.");
  for (const member of others) {
    const theirs = layouts(member.info.representations);
    for (const key of theirs.keys()) {
      if (!traits.has(key)) return blocked(`The base lacks ${JSON.parse(key).join("/")}. Choose a different base.`);
    }
    for (const [key, layout] of traits) {
      const diff = theirs.has(key) ? differences(base, layout, member, theirs.get(key), itemArt) : ["missing layout"];
      if (diff.length) diffs.push(`${member.entry.name} · ${JSON.parse(key).join("/")}: ${diff.join(", ")}`);
    }
  }
  const kind = !diffs.length ? "themes" : members.length === 2 ? "alt" : "split";
  return { kind, reason: diffs[0] || "Layouts match. Each variant can use its own artwork.", diffs };
}

function uniqueName(files, path, prefix) {
  const at = path.lastIndexOf("/") + 1;
  const start = path.slice(0, at) + prefix, leaf = path.slice(at);
  const taken = new Set(["info.json", ...Object.keys(files).map(n => n.toLowerCase())]);
  let name = start + leaf;
  for (let n = 2; taken.has(name.toLowerCase()); n++) name = start + n + "_" + leaf;
  return name;
}

export function mergeFamily(members, { mode, titles = [], itemArt = false } = {}) {
  const verdict = classify(members, itemArt);
  const kind = mode || verdict.kind;
  if (kind === "split") return { ...verdict, info: null, files: {} };
  if (verdict.blocked || !["alt", "themes", "gameOverrides"].includes(kind) || (kind === "alt" && members.length !== 2)) {
    throw new Error(verdict.reason);
  }
  const [base, ...others] = members, info = cloneInfo(base.info);
  const files = Object.assign(Object.create(null), base.files);
  const { name, variantLabel } = base.entry;
  const trimLabel = variantLabel && name.length > variantLabel.length && name.toLowerCase().endsWith(variantLabel.toLowerCase());
  info.name = (trimLabel && name.slice(0, -variantLabel.length).replace(/[\s—:-]+$/, "") || name) + " (All variants)";
  info.identifier = (info.identifier || "") + ".allinone";
  const keys = titles.map(t => t.trim());
  if (kind === "gameOverrides") {
    if (keys.length !== members.length || keys.includes("") || new Set(keys.map(k => k.toLowerCase())).size !== keys.length) {
      throw new Error("Enter a distinct game title, filename or hash for each member.");
    }
    info.gameOverrides = Object.create(null);
    info.gameOverrides[keys[0]] = cloneInfo(info.representations);
  }
  if (kind === "themes") info.themes = [];
  const ids = new Set(), baseTraits = layouts(info.representations);
  others.forEach((member, i) => {
    const label = member.entry.variantLabel || member.entry.name;
    let id = (label || "").toLowerCase().replace(/[^\p{L}\p{N}_\s-]/gu, "").replace(/[\s_-]+/g, "-").replace(/^-|-$/g, "").slice(0, 64) || `variant-${i + 1}`;
    while (ids.has(id) || id === "alt") id += "-" + (i + 1);
    ids.add(id);
    const prefix = kind === "alt" ? "alt__" : id + "__", copied = new Map();
    function copy(name) {
      if (typeof name !== "string" || !name) return null;
      const found = findAsset(Object.keys(member.files), name);
      if (!found) return null;
      if (!copied.has(found)) {
        const target = uniqueName(files, found, prefix);
        files[target] = member.files[found];
        copied.set(found, target);
      }
      return copied.get(found);
    }
    const tree = cloneInfo(member.info.representations), assets = Object.create(null);
    for (const { path, layout } of listLayouts(tree)) {
      if (kind === "themes") {
        const changes = {};
        for (const size of ASSET_SIZE_KEYS) {
          const target = copy(layout.assets?.[size]);
          if (target) changes[size] = target;
        }
        if (itemArt) (layout.items || []).forEach((item, index) => {
          const old = baseTraits.get(JSON.stringify(path)).items?.[index];
          if (bytes(member, normal(item)) && !sameBytes(bytes(member, normal(item)), bytes(base, normal(old)))) {
            (changes.items ||= {})[index] = { resizable: copy(normal(item)) };
          }
        });
        if (Object.keys(changes).length && path.length) {
          let dest = assets;
          for (const k of path.slice(0, -1)) dest = dest[k] ||= Object.create(null);
          dest[path.at(-1)] = changes;
        }
      } else {
        const rename = obj => {
          for (const [k, v] of Object.entries(obj || {})) if (typeof v === "string") obj[k] = copy(v) || v;
        };
        rename(layout.assets);
        for (const item of layout.items || []) {
          rename(item?.asset);
          rename(item?.assets);
          for (const state of Object.values(item?.states || {})) {
            if (typeof state?.image === "string") state.image = copy(state.image) || state.image;
          }
          if (item?.thumbstick?.name) item.thumbstick.name = copy(item.thumbstick.name) || item.thumbstick.name;
        }
      }
    }
    if (kind === "themes") info.themes.push({ id, name: label || id, assets });
    if (kind === "alt") info.altRepresentations = tree;
    if (kind === "gameOverrides") info.gameOverrides[keys[i + 1]] = tree;
  });
  return { kind, info, files };
}

export function addToggle(result, placements, png) {
  const filename = uniqueName(result.files, "toggle-layout.png", "");
  for (const { trait, frame } of placements) {
    for (const tree of [result.info.representations, result.info.altRepresentations]) {
      const layout = layouts(tree).get(trait);
      if (!layout) continue;
      (layout.items ||= []).push({ inputs: ["toggleAltRepresentations"], frame: { ...frame }, asset: { normal: filename } });
      result.files[filename] = png;
    }
  }
}
