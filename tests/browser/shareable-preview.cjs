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

// A pull request's skins, read through GitHub's API at the head commit: /preview/?pr=<number>.
const sha = "0123456789abcdef0123456789abcdef01234567";
const api = "https://api.github.com/repos/Provenance-Emu/skins/pulls/";
const head = `https://raw.githubusercontent.com/someone/skins/${sha}/`;
const classicPath = "hosted/classic/classic.deltaskin";
const classicLayout = (width, height) => ({ assets: { large: "bg.png" }, items: [], mappingSize: { width, height } });

const brokenPath = "hosted/broken/broken.deltaskin";
const slowPath = "hosted/slow/slow.deltaskin";
const missingArt = (width, height) => ({ ...classicLayout(width, height), assets: { large: "missing.png" } });

/** `portrait` and `landscape` replace a layout, for a skin with one that cannot be drawn. */
function classicArchive(portrait = classicLayout(390, 844), landscape = classicLayout(844, 390)) {
  const art = new PNG({ width: 39, height: 84 });
  art.data.fill(200);
  const classicInfo = JSON.stringify({
    name: "Classic preview",
    identifier: "test.classic.preview",
    gameTypeIdentifier: "com.rileytestut.delta.game.gbc",
    representations: { iphone: { edgeToEdge: { portrait, landscape } } },
  });
  return Buffer.from(zipSync({ "info.json": strToU8(classicInfo), "bg.png": new Uint8Array(PNG.sync.write(art)) }));
}

function pullFixture(number, title, files) {
  const pull = {
    number, title, state: "open", merged_at: null, user: { login: "someone" },
    head: { sha, repo: { full_name: "someone/skins" } },
    base: { ref: "main", repo: { full_name: "Provenance-Emu/skins" } },
  };
  return [[`${api}${number}`, JSON.stringify(pull)], [`${api}${number}/files?per_page=100`, JSON.stringify(files)]];
}

async function pullRequests(context, page) {
  const entry = (extra) => JSON.stringify({ name: "GameCube preview", author: "Tester", systems: ["gamecube"], ...extra });
  const bodies = new Map([
    ...pullFixture(901, "Add a GameCube skin", [
      { filename: "skins/gamecube/preview.json", status: "added" },
      { filename: "hosted/gamecube/controller.deltaskin", status: "added" },
      { filename: classicPath, status: "added" },
      { filename: "hosted/old/old.deltaskin", status: "removed" },
    ]),
    // The entry names the file on the base branch, where it is not until the merge.
    [`${head}skins/gamecube/preview.json`, entry({
      downloadURL: "https://raw.githubusercontent.com/Provenance-Emu/skins/main/hosted/gamecube/controller.deltaskin",
    })],
    [`${head}hosted/gamecube/controller.deltaskin`, archive],
    [`${head}${classicPath}`, classicArchive()],
    ...pullFixture(902, "Add a mature skin", [{ filename: "skins/gamecube/mature.json", status: "added" }]),
    ...pullFixture(904, "Add a skin with a broken layout", [{ filename: brokenPath, status: "added" }]),
    [`${head}${brokenPath}`, classicArchive(missingArt(390, 844))],
    ...pullFixture(905, "Add a skin with a broken second layout", [{ filename: slowPath, status: "added" }]),
    [`${head}${slowPath}`, classicArchive(undefined, missingArt(844, 390))],
    [`${head}skins/gamecube/mature.json`, entry({ tags: ["mature"], downloadURL: jsonURL })],
  ]);
  await context.route(/^https:\/\/(api\.github\.com|raw\.githubusercontent\.com)\//, (route) => {
    const body = bodies.get(route.request().url());
    return route.fulfill(body
      ? { body, headers: { "access-control-allow-origin": "*" } }
      : { status: 404, body: "{}", headers: { "access-control-allow-origin": "*" } });
  });
  const preview = page.locator("[data-shareable-preview]");
  const skins = preview.locator("[data-pull-skins] button");

  await page.goto(`${base}/preview/?pr=901`);
  await preview.getByText("Pull request #901: Add a GameCube skin").waitFor();
  await renderAll(page, "[data-shareable-preview]");
  assert.deepEqual(await skins.allTextContents(), ["GameCube preview", "classic.deltaskin"]);
  assert.equal(await skins.first().getAttribute("aria-pressed"), "true");
  assert.equal(await preview.getByRole("link", { name: "Download" }).getAttribute("href"),
    `${head}hosted/gamecube/controller.deltaskin`);
  assert.equal(await page.locator("meta[name=robots]").getAttribute("content"), "noindex");
  assert.equal(new URL(page.url()).search, "?pr=901");

  // A classic archive draws one layout at a time, and the address names the skin.
  await skins.nth(1).click();
  const canvas = preview.locator("canvas");
  await preview.locator('canvas[data-layout="iphone/edgeToEdge/portrait"]').waitFor();
  assert.deepEqual([await canvas.getAttribute("width"), await canvas.getAttribute("height")], ["390", "844"]);
  await preview.locator("select").selectOption("iphone/edgeToEdge/landscape");
  await preview.locator('canvas[data-layout="iphone/edgeToEdge/landscape"]').waitFor();
  assert.deepEqual([await canvas.getAttribute("width"), await canvas.getAttribute("height")], ["844", "390"]);
  assert.equal(new URL(page.url()).searchParams.get("file"), classicPath);
  await page.reload();
  await page.getByRole("img", { name: "iPhone edge-to-edge portrait controller layout" }).waitFor();
  assert.equal(await skins.nth(1).getAttribute("aria-pressed"), "true");

  // The URL field takes a pull request too.
  await preview.locator("input[name=skin]").fill("https://github.com/Provenance-Emu/skins/pull/902");
  await preview.locator("input[name=skin]").press("Enter");
  await preview.getByText("This skin is marked mature and may contain adult content.").waitFor();
  assert.equal(new URL(page.url()).search, "?pr=902");
  assert.equal(await canvas.count(), 0);
  await preview.getByRole("button", { name: "Show preview" }).click();
  await renderAll(page, "[data-shareable-preview]");

  // A first layout that cannot be drawn says why and leaves the picker up for the layouts that can.
  await page.goto(`${base}/preview/?pr=904`);
  await preview.getByText("The layout has no usable background.").waitFor();
  assert.equal(await preview.locator("select").isVisible(), true);
  assert.equal(await canvas.count(), 0);
  await preview.locator("select").selectOption("iphone/edgeToEdge/landscape");
  await preview.locator('canvas[data-layout="iphone/edgeToEdge/landscape"]').waitFor();
  assert.equal(await preview.getByText("The layout has no usable background.").count(), 0);

  // A first layout that finishes after another was picked leaves that layout's error up.
  // Artwork on this one page waits to decode until the test lets it.
  await page.addInitScript(() => {
    if (!location.search.includes("pr=905")) return;
    const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "src");
    let held = [];
    Object.defineProperty(HTMLImageElement.prototype, "src", {
      ...src,
      set(value) {
        // The page's own load handler is attached first, so this one runs after it.
        this.addEventListener("load", () => setTimeout(() => { window.artDrawn = true; }));
        if (held) held.push(() => src.set.call(this, value));
        else src.set.call(this, value);
      },
    });
    window.releaseArt = () => {
      const waiting = held;
      held = null;
      for (const set of waiting) set();
    };
  });
  await page.goto(`${base}/preview/?pr=905`);
  await preview.locator("select").waitFor();
  assert.equal(await canvas.count(), 0);
  await preview.locator("select").selectOption("iphone/edgeToEdge/landscape");
  await preview.getByText("The layout has no usable background.").waitFor();
  await page.evaluate(() => window.releaseArt());
  await page.waitForFunction(() => window.artDrawn);
  assert.equal(await preview.getByText("The layout has no usable background.").count(), 1);
  assert.equal(await canvas.count(), 0);
  assert.equal(await preview.locator("select").inputValue(), "iphone/edgeToEdge/landscape");

  await page.goto(`${base}/preview/?pr=903`);
  await preview.getByText("Pull request #903 was not found.").waitFor();
  await page.goto(`${base}/preview/?pr=latest`);
  await preview.getByText("Enter a pull request number, like 123.").waitFor();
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
    await pullRequests(context, page);
  } finally {
    await browser.close();
  }
}

(async () => {
  const { default: pixelmatch } = await import("pixelmatch");
  for (const engine of [chromium, webkit]) {
    await run(engine, pixelmatch);
    console.log(`Shareable preview passed in ${engine.name()}`);
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
