// Place the same toggle in both layouts, in coordinates shared by their mapping sizes.
import { listLayouts } from "../skin/info.js";

function glyph(ctx, x, y, size) {
  ctx.fillStyle = "#253449";
  ctx.fillRect(x, y, size, size);
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = size / 13;
  for (const offset of [.18, .38]) ctx.strokeRect(x + size * offset, y + size * offset, size * .44, size * .44);
}

export async function togglePng() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  glyph(canvas.getContext("2d"), 0, 0, 64);
  const blob = await new Promise(resolve => canvas.toBlob(resolve));
  return new Uint8Array(await blob.arrayBuffer());
}

export function placeToggles(container, members) {
  const placements = [];
  const alt = new Map(listLayouts(members[1].info.representations).map(l => [JSON.stringify(l.path), l.layout]));
  for (const { path, layout } of listLayouts(members[0].info.representations)) {
    const trait = JSON.stringify(path), pair = [layout, alt.get(trait)];
    const width = Math.min(...pair.map(l => l?.mappingSize?.width));
    const height = Math.min(...pair.map(l => l?.mappingSize?.height));
    const occupied = pair.flatMap(l => [l?.gameScreenFrame, ...(l?.screens || []).map(s => s.outputFrame), ...(l?.items || []).map(i => i.frame)]).filter(Boolean);
    const size = Math.min(36, Math.max(8, Math.round(Math.min(width, height) / 10)));
    const title = document.createElement("p");
    title.textContent = path.join(" / ");
    container.append(title);
    // The topmost/rightmost clear square touches a boundary or an occupied frame.
    const xs = [width - size, ...occupied.map(r => r.x - size)].sort((a, b) => b - a);
    const ys = [0, ...occupied.map(r => r.y + r.height)].sort((a, b) => a - b);
    let frame;
    for (const y of ys) {
      const x = xs.find(x => x >= 0 && x + size <= width && y >= 0 && y + size <= height &&
        occupied.every(r => x + size <= r.x || x >= r.x + r.width || y + size <= r.y || y >= r.y + r.height));
      if (x !== undefined) { frame = { x, y, width: size, height: size }; break; }
    }
    if (!frame) { title.append(" — skipped (no clear space shared by both layouts)."); continue; }
    placements.push({ trait, frame });
    const canvas = document.createElement("canvas");
    canvas.width = 260;
    canvas.height = Math.max(1, Math.min(400, Math.round(260 * height / width)));
    canvas.style.maxWidth = "100%";
    canvas.style.touchAction = "none";
    canvas.tabIndex = 0;
    canvas.setAttribute("aria-label", path.join(" / ") + " toggle position. Drag or use arrow keys.");
    container.append(canvas);
    const ctx = canvas.getContext("2d");
    ctx.scale(canvas.width / width, canvas.height / height);
    function draw() {
      ctx.fillStyle = "#18202b"; ctx.fillRect(0, 0, width, height);
      ctx.fillStyle = "#657384";
      for (const r of occupied) ctx.fillRect(r.x, r.y, r.width, r.height);
      glyph(ctx, frame.x, frame.y, size);
    }
    function move(x, y) {
      frame.x = Math.max(0, Math.min(width - size, Math.round(x)));
      frame.y = Math.max(0, Math.min(height - size, Math.round(y)));
      draw();
    }
    function point(e) {
      const rect = canvas.getBoundingClientRect();
      move((e.clientX - rect.left) / rect.width * width - size / 2, (e.clientY - rect.top) / rect.height * height - size / 2);
    }
    canvas.onpointerdown = e => { canvas.setPointerCapture(e.pointerId); point(e); };
    canvas.onpointermove = e => { if (canvas.hasPointerCapture(e.pointerId)) point(e); };
    canvas.onkeydown = e => {
      const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
      if (delta) { e.preventDefault(); move(frame.x + delta[0], frame.y + delta[1]); }
    };
    draw();
  }
  return placements;
}
