import { corsFriendly } from "../skin/source.js";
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

function renderPicker(panel, previews) {
  const layout = panel.querySelector("select");
  const output = panel.querySelector("[data-preview-output]");
  function show() {
    const canvas = previews.get(layout.value);
    if (!canvas) return;
    const name = layouts.find(([key]) => key === layout.value)[1];
    canvas.dataset.layout = layout.value;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", name + " controller layout");
    canvas.style.cssText = "display:block;width:auto;max-width:100%;height:auto;max-height:68vh;margin:1rem auto;object-fit:contain";
    output.replaceChildren(canvas);
  }
  layout.replaceChildren(...layouts.map(([key, name]) => new Option(name, key)));
  layout.onchange = show;
  layout.closest("label").hidden = false;
  show();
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
      renderPicker(panel, previews);
      status.textContent = "";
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
  const response = await fetch(url, { mode: "cors", credentials: "omit" });
  if (!response.ok) throw new Error(`The skin URL returned HTTP ${response.status}.`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) {
    return renderArchivePreviews(await readPreviewArchive(bytes), renderOptions);
  }
  const origin = webURL(response.url || url.href, url);
  return renderFormat2Previews(new TextDecoder().decode(bytes), {
    ...renderOptions,
    readAsset: async (name) => {
      const assets = new URL("./assets/", origin);
      const asset = new URL(name.split("/").map(encodeURIComponent).join("/"), assets);
      if (asset.origin !== assets.origin || !asset.pathname.startsWith(assets.pathname)) return null;
      const result = await fetch(asset, { mode: "cors", credentials: "omit" });
      return result.ok ? new Uint8Array(await result.arrayBuffer()) : null;
    },
  });
}

const page = document.querySelector("[data-shareable-preview]");
if (page) {
  const form = page.querySelector("form");
  const input = form.querySelector("input[name=skin]");
  const file = page.querySelector("input[type=file]");
  const status = page.querySelector("[role=status]");
  const source = new URLSearchParams(location.search).get("skin");
  let request = 0;
  async function open(load) {
    const ticket = ++request;
    page.querySelector("select").closest("label").hidden = true;
    page.querySelector("[data-preview-output]").replaceChildren();
    status.textContent = "Loading skin…";
    try {
      const previews = await load();
      if (ticket !== request) return;
      renderPicker(page, previews);
      status.textContent = "";
    } catch (error) {
      if (ticket !== request) return;
      status.textContent = error instanceof TypeError
        ? "Could not read the URL. Download the skin and choose the file below."
        : (error.message || "Could not draw this skin.");
    }
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const value = input.value.trim();
    if (!value) return;
    history.replaceState(null, "", previewURL(value));
    void open(() => renderURL(value));
  });
  file.addEventListener("change", () => {
    const selected = file.files?.[0];
    if (!selected) return;
    history.replaceState(null, "", previewURL("").pathname);
    input.value = "";
    void open(async () => renderArchivePreviews(await readPreviewArchive(selected), renderOptions));
  });
  if (source) {
    input.value = source;
    void open(() => renderURL(source));
  }
}
