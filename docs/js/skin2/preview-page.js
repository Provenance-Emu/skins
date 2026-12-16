import { listLayouts } from "../skin/info.js";
import { loadPull, pullNumber, pullParams } from "../skin/pull-request.js";
import { blocksCrossSite, corsFriendly } from "../skin/source.js";
import { readEntry } from "../skin/zip.js";
import { renderClassicSkin } from "../skin-renderer.js";
import { readPreviewArchive, renderArchivePreviews, renderFormat2Previews } from "./catalog-preview.js";

export { readPreviewArchive };

const layouts = [
  ["iphone.edgeToEdge/portrait", "iPhone portrait"],
  ["iphone.edgeToEdge/landscape", "iPhone landscape"],
  ["ipad.standard/portrait", "iPad portrait"],
  ["ipad.standard/landscape", "iPad landscape"],
];
const renderOptions = { families: ["iphone.edgeToEdge", "ipad.standard"], scale: 2 };

export function previewURL(source) {
  const url = new URL("../../preview/", import.meta.url);
  url.searchParams.set("skin", source);
  return url;
}

/** A link to this page for a pull request, and one of its skins when `file` is given. */
export function pullPreviewURL(number, file) {
  const url = new URL("../../preview/", import.meta.url);
  url.searchParams.set("pr", number);
  if (file) url.searchParams.set("file", file);
  return url;
}

/** Fills the layout picker and draws the first layout. `previews` maps a layout
    key to its canvas, or to a function that draws it when the layout is picked.
    Resolves to false when the first layout could not be drawn: the picker stays,
    with the reason in the status line, so another layout can still be picked.
    Also false when another layout was picked before the first one finished: the
    status line then belongs to that layout, and the caller leaves it alone. */
async function renderPicker(panel, previews, names = layouts, first = names[0]?.[0]) {
  const layout = panel.querySelector("select");
  const output = panel.querySelector("[data-preview-output]");
  const status = panel.querySelector("[role=status]");
  let drawing = 0;
  async function show() {
    const key = layout.value;
    const preview = previews.get(key);
    if (!preview) return true;
    const ticket = ++drawing;
    // A draw that ends after another layout was picked, or after the picker was
    // handed to another skin, leaves the page alone whether it worked or failed.
    const current = () => ticket === drawing && layout.onchange === change;
    try {
      const canvas = typeof preview === "function" ? await preview() : preview;
      if (!current()) return false;
      const name = names.find(([name]) => name === key)[1];
      canvas.dataset.layout = key;
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", name + " controller layout");
      canvas.style.cssText = "display:block;width:auto;max-width:100%;height:auto;max-height:68vh;margin:1rem auto;object-fit:contain";
      output.replaceChildren(canvas);
      return true;
    } catch (error) {
      if (current()) {
        output.replaceChildren();
        status.textContent = error.message || "Could not draw this layout.";
      }
      return false;
    }
  }
  const change = () => {
    status.textContent = "";
    void show();
  };
  layout.replaceChildren(...names.map(([key, name]) => new Option(name, key)));
  layout.value = first;
  layout.onchange = change;
  layout.closest("label").hidden = false;
  return show();
}

const classicWords = { iphone: "iPhone", ipad: "iPad", tv: "TV", edgeToEdge: "edge-to-edge", splitView: "Split View", stageManager: "Stage Manager" };
const classicFirst = ["iphone/edgeToEdge/portrait", "iphone/standard/portrait", "ipad/standard/portrait"];

/** A Delta or Manic archive with no Format 2 source: one preview per layout it
    declares, each drawn when picked (a layout's artwork can be a large PDF). */
function classicPreviews(archive) {
  const rows = listLayouts(archive.info.representations);
  if (!rows.length) throw new Error("This skin has no layouts to draw.");
  const previews = new Map();
  const names = [];
  for (const { path } of rows) {
    const key = path.join("/");
    let drawn;
    names.push([key, path.map(word => classicWords[word] ?? word).join(" ")]);
    previews.set(key, () => {
      drawn ??= renderClassicSkin(archive, { path, maxDimension: 1400 }).then(result => result.canvas);
      // A failed draw is tried again the next time the layout is picked.
      drawn.catch(() => { drawn = undefined; });
      return drawn;
    });
  }
  return { previews, names, first: classicFirst.find(key => previews.has(key)) };
}

async function archivePreviews(archive) {
  if (archive.info.format2 || await readEntry(archive, "skin.json", "string")) {
    return { previews: await renderArchivePreviews(archive, renderOptions) };
  }
  return classicPreviews(archive);
}

export function attachToolPreview(panel, { read, source }) {
  const usable = Boolean(read);
  panel.hidden = !usable;
  panel.open = false;
  panel.querySelector("select").closest("label").hidden = true;
  panel.querySelector("[role=status]").textContent = "";
  panel.querySelector("[data-preview-output]").replaceChildren();
  const link = panel.querySelector("a");
  link.hidden = !source;
  if (source) link.href = previewURL(source);
  let started = false;
  const status = panel.querySelector("[role=status]");
  const toggle = async () => {
    if (!usable || !panel.open || started) return;
    started = true;
    status.textContent = "Drawing preview…";
    try {
      const previews = await renderArchivePreviews(await read(), renderOptions);
      if (panel.ontoggle !== toggle) return;
      const drawn = await renderPicker(panel, previews);
      if (drawn && panel.ontoggle === toggle) status.textContent = "";
    } catch (error) {
      if (panel.ontoggle === toggle) {
        status.textContent = error.message || "Could not draw this skin.";
        started = false;
      }
    }
  };
  panel.ontoggle = toggle;
}

function webURL(source, base) {
  const url = new URL(source, base);
  if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) {
    throw new Error("Enter an HTTP or HTTPS skin URL.");
  }
  return new URL(corsFriendly(url.href));
}

async function renderURL(source) {
  const url = webURL(source, location.href);
  // These hosts never let a page read their files: skip the request and offer the file picker.
  if (blocksCrossSite(url.href)) throw new TypeError("The skin's host blocks other sites.");
  const response = await fetch(url, { mode: "cors", credentials: "omit" });
  if (!response.ok) throw new Error(`The skin URL returned HTTP ${response.status}.`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) return archivePreviews(await readPreviewArchive(bytes));
  const origin = webURL(response.url || url.href, url);
  const previews = await renderFormat2Previews(new TextDecoder().decode(bytes), {
    ...renderOptions,
    readAsset: async (name) => {
      const assets = new URL("./assets/", origin);
      const asset = new URL(name.split("/").map(encodeURIComponent).join("/"), assets);
      if (asset.origin !== assets.origin || !asset.pathname.startsWith(assets.pathname)) return null;
      const result = await fetch(asset, { mode: "cors", credentials: "omit" });
      return result.ok ? new Uint8Array(await result.arrayBuffer()) : null;
    },
  });
  return { previews };
}

const pullErrors = {
  not_found: (number) => `Pull request #${number} was not found.`,
  rate_limited: () => "GitHub is limiting requests from your network. Try again in a few minutes.",
  network: () => "Could not reach GitHub. Check your connection and try again.",
  http: () => "GitHub could not show this pull request. Try again in a few minutes.",
};
const pullStates = {
  open: "Not reviewed or in the catalog yet.",
  merged: "Merged. Its skins join the catalog when the site next rebuilds.",
  closed: "Closed without merging.",
};
const MATURE_PREF = "prov-show-mature";

function matureAllowed() {
  try {
    return localStorage.getItem(MATURE_PREF) === "1";
  } catch (error) {
    return false;
  }
}

function webLink(href, text) {
  const link = document.createElement("a");
  link.href = webURL(href, location.href).href;
  link.textContent = text;
  link.target = "_blank";
  link.rel = "noopener";
  return link;
}

const page = document.querySelector("[data-shareable-preview]");
if (page) {
  const form = page.querySelector("form");
  const input = form.querySelector("input[name=skin]");
  const file = page.querySelector("input[type=file]");
  const status = page.querySelector("[role=status]");
  const pullPanel = page.querySelector("[data-pull]");
  const pullNote = pullPanel.querySelector("[data-pull-note]");
  const pullSkins = pullPanel.querySelector("[data-pull-skins]");
  const pullSkin = pullPanel.querySelector("[data-pull-skin]");
  const reveal = pullPanel.querySelector("[data-pull-reveal]");
  const copy = pullPanel.querySelector("[data-pull-copy]");
  const title = document.title;
  let request = 0;
  let pullOpen = false;

  function clearPreview() {
    page.querySelector("select").closest("label").hidden = true;
    page.querySelector("select").onchange = null;
    page.querySelector("[data-preview-output]").replaceChildren();
  }

  function closePull() {
    pullOpen = false;
    pullPanel.hidden = true;
    reveal.hidden = true;
    document.title = title;
    document.querySelector("meta[name=robots]")?.remove();
  }

  async function open(load) {
    const ticket = ++request;
    clearPreview();
    status.textContent = "Loading skin…";
    try {
      const { previews, names, first } = await load();
      if (ticket !== request) return;
      const drawn = await renderPicker(page, previews, names, first);
      if (drawn && ticket === request) status.textContent = "";
    } catch (error) {
      if (ticket !== request) return;
      clearPreview();
      status.textContent = error instanceof TypeError
        ? "Could not read the URL. Download the skin and choose the file below."
        : (error.message || "Could not draw this skin.");
    }
  }

  function showPullSkin(pull, items, item) {
    for (const button of pullSkins.children) button.setAttribute("aria-pressed", String(button.dataset.path === item.path));
    // The first skin is the pull request's own link; any other is named in the address.
    history.replaceState(null, "", pullPreviewURL(pull.number, item === items[0] ? null : item.path));
    document.title = `${item.name} · Pull request #${pull.number} · EmuSkins`;
    const name = document.createElement("strong");
    name.textContent = item.name;
    const facts = [item.author && `by ${item.author}`, item.systems?.join(", ")].filter(Boolean).join(" · ");
    pullSkin.replaceChildren(name, facts ? ` ${facts}` : "");
    reveal.hidden = true;
    request += 1;
    clearPreview();
    let source;
    try {
      if (item.error) throw new Error("unreadable");
      source = webURL(item.source, location.href).href;
    } catch (error) {
      status.textContent = "This skin's catalog entry could not be read. Open the pull request to see the file.";
      return;
    }
    pullSkin.append(" · ", webLink(source, "Download"));
    if (item.mature && !matureAllowed()) {
      status.textContent = "This skin is marked mature and may contain adult content.";
      reveal.hidden = false;
      reveal.onclick = () => {
        reveal.hidden = true;
        void open(() => renderURL(source));
      };
      return;
    }
    void open(() => renderURL(source));
  }

  async function openPull(number, wanted) {
    const ticket = ++request;
    closePull();
    clearPreview();
    input.value = "";
    status.textContent = `Loading pull request #${number}…`;
    const result = await loadPull(number);
    if (ticket !== request) return;
    if (!result.ok) {
      status.textContent = pullErrors[result.reason](number);
      return;
    }
    const { pull, items } = result;
    // Unreviewed submissions stay out of search results.
    const robots = document.createElement("meta");
    robots.name = "robots";
    robots.content = "noindex";
    document.head.append(robots);
    const heading = document.createElement("strong");
    heading.textContent = `Pull request #${pull.number}${pull.title ? `: ${pull.title}` : ""}`;
    pullNote.replaceChildren(heading, ` ${pullStates[pull.state]} `, webLink(pull.url, "View on GitHub"));
    pullSkins.replaceChildren(...items.map((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn btn-outline btn-sm";
      button.dataset.path = item.path;
      button.textContent = item.name;
      button.onclick = () => showPullSkin(pull, items, item);
      return button;
    }));
    pullSkins.hidden = items.length < 2;
    pullSkin.replaceChildren();
    pullPanel.querySelector("[data-pull-more]").hidden = !result.truncated;
    pullPanel.hidden = false;
    pullOpen = true;
    if (!items.length) {
      status.textContent = "This pull request adds or changes no skins.";
      return;
    }
    showPullSkin(pull, items, items.find(item => item.path === wanted) ?? items[0]);
  }

  copy.hidden = !navigator.clipboard;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      copy.textContent = "Link copied";
    } catch (error) {
      copy.textContent = "Copy the address above";
    }
    setTimeout(() => { copy.textContent = "Copy link"; }, 2000);
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const value = input.value.trim();
    if (!value) return;
    const number = pullNumber(value);
    if (number) {
      history.replaceState(null, "", pullPreviewURL(number));
      void openPull(number);
      return;
    }
    closePull();
    history.replaceState(null, "", previewURL(value));
    void open(() => renderURL(value));
  });
  file.addEventListener("change", () => {
    const selected = file.files?.[0];
    if (!selected) return;
    // A file picked while a pull request is open is that skin, downloaded: the link stays the pull request's.
    if (pullOpen) {
      reveal.hidden = true;
    } else {
      history.replaceState(null, "", previewURL("").pathname);
      input.value = "";
    }
    void open(async () => archivePreviews(await readPreviewArchive(selected)));
  });
  const query = new URLSearchParams(location.search);
  const source = query.get("skin");
  const pull = pullParams(location.search);
  if (pull.pr) {
    void openPull(pull.pr, pull.file);
  } else if (query.has("pr")) {
    status.textContent = "Enter a pull request number, like 123.";
  } else if (source) {
    input.value = source;
    void open(() => renderURL(source));
  }
}
