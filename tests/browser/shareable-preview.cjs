const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { chromium, webkit } = require("playwright");
const { zipSync, strToU8 } = require("fflate");
const { PNG } = require("pngjs");

const base = process.env.BASE_URL || "http://localhost:8765";
const fixture = `${__dirname}/../../fixtures/format2/gamecube-icube`;
const source = readFileSync(fixture + "/skin.json");
const jsonURL = "https://skins.test.invalid/skin.json";
const archiveURL = "https://skins.test.invalid/controller.deltaskin";
const layouts = [
  ["iphone.edgeToEdge/portrait", 786, 1704],
  ["iphone.edgeToEdge/landscape", 1704, 786],
  ["ipad.standard/portrait", 1668, 2388],
  ["ipad.standard/landscape", 2388, 1668],
];
const info = JSON.stringify({
  name: "GameCube preview",
  identifier: "test.gamecube.preview",
  gameTypeIdentifier: "com.provenance.gamecube",
  format2: { source: "skin.json" },
  representations: {},
});
const archive = Buffer.from(zipSync({ "info.json": strToU8(info), "skin.json": source }));
const upload = { name: "controller.deltaskin", mimeType: "application/zip", buffer: archive };

async function renderAll(page, selector, pixelmatch) {
  const preview = page.locator(selector);
  const canvas = preview.locator("canvas");
  try {
    await canvas.waitFor({ timeout: 15000 });
  } catch (error) {
    console.error(selector, await preview.evaluate((node) => ({ open: node.open, text: node.textContent })));
    throw error;
  }
  for (const [key, width, height] of layouts) {
    await preview.locator("select").selectOption(key);
    assert.equal(await canvas.getAttribute("data-layout"), key);
    assert.equal(await canvas.getAttribute("width"), String(width));
    assert.equal(await canvas.getAttribute("height"), String(height));
    if (pixelmatch) {
      const data = await canvas.evaluate(c => c.toDataURL());
      const actual = PNG.sync.read(Buffer.from(data.split(",")[1], "base64"));
      const expected = PNG.sync.read(readFileSync(`${fixture}/expected/${key.replace(/[./]/g, "-")}@2x.png`));
      const fraction = pixelmatch(actual.data, expected.data, null, width, height,
        { threshold: 0.1, includeAA: true }) / (width * height);
      assert.ok(fraction <= 0.0025, `${key}: ${fraction * 100}% pixels differ from Swift`);
    }
  }
}

async function run(engine, pixelmatch) {
  const browser = await engine.launch();
  try {
    const context = await browser.newContext({ serviceWorkers: "block" });
    for (const [url, body] of [[jsonURL, source], [archiveURL, archive]]) {
      await context.route(url, route => route.fulfill({
        body, headers: { "access-control-allow-origin": "*" },
      }));
    }
    const page = await context.newPage();
    await page.goto(`${base}/preview/?skin=${encodeURIComponent(jsonURL)}`);
    await renderAll(page, "[data-shareable-preview]", pixelmatch);
    await page.reload();
    await page.getByRole("img", { name: "iPhone portrait controller layout" }).waitFor();
    for (const [tool, selector] of [["edit", "#ed-format2-preview"], ["retroarch", "#ra-format2-preview"]]) {
      await page.goto(`${base}/${tool}.html?url=${encodeURIComponent(archiveURL)}`);
      const panel = page.locator(selector);
      await panel.locator("summary").click();
      await renderAll(page, selector);
      const share = panel.getByRole("link", { name: "Open shareable preview" });
      assert.equal(new URL(await share.getAttribute("href")).searchParams.get("skin"), archiveURL);
      await share.click();
      await page.getByRole("img", { name: "iPhone portrait controller layout" }).waitFor();
    }
    await page.goto(`${base}/preview/?skin=${encodeURIComponent("javascript:alert(1)")}`);
    await page.getByText("Enter an HTTP or HTTPS skin URL.").waitFor();
    await page.locator("input[type=file]").setInputFiles(upload);
    await renderAll(page, "[data-shareable-preview]");
    assert.equal(new URL(page.url()).search, "");
  } finally {
    await browser.close();
  }
}

(async () => {
  const { default: pixelmatch } = await import("pixelmatch");
  for (const engine of [chromium, webkit]) {
    await run(engine, pixelmatch);
    console.log(`Shareable Format 2 preview passed in ${engine.name()}`);
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
