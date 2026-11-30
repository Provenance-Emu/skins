// Exercise the catalog → game titles → editor → downloaded archive path offline.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium, webkit } = require("playwright");
const { zipSync, unzipSync, strFromU8 } = require("fflate");
const root = path.resolve(__dirname, "../..");
const dir = path.join(root, "fixtures/variants/sample-split-family");
const groupId = "sample:split-family-gba";
const originals = JSON.parse(fs.readFileSync(path.join(root, "docs/catalog.min.json"))).skins
  .filter(s => s.groupId === groupId && !s.mergedFrom).sort((a, b) => a.groupOrder - b.groupOrder);
const titles = ["Metroid Fusion", "Golden Sun", "Advance Wars"];

async function run(engine) {
  const browser = await engine.launch();
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    // The page's pinned JSZip, supplied by the test package.
    await page.route("**/jszip.min.js", route => route.fulfill({ path: require.resolve("jszip/dist/jszip.min.js") }));
    for (const skin of originals) {
      await page.route(skin.downloadURL, route => route.fulfill({ path: path.join(dir, path.basename(skin.downloadURL)) }));
    }
    await page.goto((process.env.BASE_URL || "http://localhost:8765") + "/edit.html");
    await page.click("#ed-merge-slot summary");
    await page.selectOption("#merge-family", groupId);
    await page.selectOption("#merge-mode", "gameOverrides");
    const inputs = page.locator("#merge-settings input");
    assert.equal(await inputs.count(), 3);
    await page.click("#merge-open");
    assert.match(await page.locator("#merge-status").innerText(), /distinct game title/);
    for (const [i, title] of titles.entries()) await inputs.nth(i).fill(title);
    await page.click("#merge-open");
    await page.locator("#ed-workspace").waitFor();
    const [download] = await Promise.all([page.waitForEvent("download"), page.click("#ed-download")]);
    const files = unzipSync(fs.readFileSync(await download.path()));
    const info = JSON.parse(strFromU8(files["info.json"]));
    assert.deepEqual(Object.keys(info.gameOverrides), titles);
    for (const [i, skin] of originals.entries()) {
      const input = unzipSync(fs.readFileSync(path.join(dir, path.basename(skin.downloadURL))));
      const original = JSON.parse(strFromU8(input["info.json"]));
      if (!i) assert.deepEqual(info.representations, original.representations);
      for (const [device, displays] of Object.entries(original.representations))
        for (const [display, orientations] of Object.entries(displays))
          for (const [orientation, layout] of Object.entries(orientations)) {
            const merged = info.gameOverrides[titles[i]][device][display][orientation];
            for (const [size, asset] of Object.entries(layout.assets)) {
              assert.deepEqual(files[merged.assets[size]], input[asset]);
            }
          }
    }
    // Load loose fixture files, swap bases, preview a forced theme, then place a toggle.
    const altDir = path.join(root, "fixtures/merge/alt-two-layouts/members");
    const local = fs.readdirSync(altDir).sort().map(folder => {
      const dir = path.join(altDir, folder);
      const entries = Object.fromEntries(fs.readdirSync(dir).map(n => [n, fs.readFileSync(path.join(dir, n))]));
      return { name: folder + ".deltaskin", mimeType: "application/zip", buffer: Buffer.from(zipSync(entries)) };
    });
    await page.setInputFiles("#merge-files", local);
    await page.selectOption("#merge-base", { label: "Merge Test — Red" });
    await page.selectOption("#merge-mode", "themes");
    assert.match(await page.locator("#merge-settings").innerText(), /items differs/);
    await page.selectOption("#merge-mode", "alt");
    await page.check("#merge-settings input");
    const canvas = page.locator("#merge-settings canvas").first();
    await canvas.click({ position: { x: 80, y: 90 } });
    await canvas.press("ArrowRight");
    const expectedX = await canvas.evaluate(c => {
      const w = c.getBoundingClientRect().width;
      return Math.round(80 / w * 100 - 5) + 1;
    });
    await page.click("#merge-open");
    await page.waitForFunction(() => document.querySelector('[data-fid="skin.name"]').value === "Merge Test (All variants)");
    const [altDownload] = await Promise.all([page.waitForEvent("download"), page.click("#ed-download")]);
    const altFiles = unzipSync(fs.readFileSync(await altDownload.path()));
    const altInfo = JSON.parse(strFromU8(altFiles["info.json"]));
    assert.match(altInfo.identifier, /red\.allinone$/);
    for (const tree of [altInfo.representations, altInfo.altRepresentations]) {
      const toggle = tree.iphone.edgeToEdge.portrait.items.at(-1);
      assert.deepEqual(toggle.inputs, ["toggleAltRepresentations"]);
      assert.equal(toggle.frame.x, expectedX);
      assert.deepEqual([...altFiles[toggle.asset.normal].slice(0, 4)], [137, 80, 78, 71]);
    }
    assert.deepEqual(errors, []);
    console.log(engine.name() + ": three-title and placed-toggle exports passed");
  } finally { await browser.close(); }
}
(async () => { for (const engine of [chromium, webkit]) await run(engine); })().catch(e => { console.error(e); process.exitCode = 1; });
