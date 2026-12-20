const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const { chromium, webkit } = require("playwright");

const base = process.env.BASE_URL || "http://localhost:8765";

async function run(engine) {
  const browser = await engine.launch();
  try {
    const page = await browser.newPage({ serviceWorkers: "block" });
    const requestedImages = [];
    await page.route("https://**/*", route => {
      if (route.request().resourceType() === "image") requestedImages.push(route.request().url());
      return route.abort();
    });
    const visit = path => page.goto(base + path);
    const follows = () => page.evaluate(() => JSON.parse(localStorage.getItem("prov-follows") || "[]"));
    const externalAvatar = "https://example.com/creator-profile.png";
    const mirroredAvatar = "https://github.com/fork/skins/releases/download/creators/aphaits-avatar.png";
    await page.route("**/creators.json", route => route.fulfill({
      json: {imageRepository: "fork/skins", creators: [
        {slug: "litritt", avatarURL: externalAvatar}, {slug: "aphaits", avatarURL: mirroredAvatar}
      ]}
    }));
    await visit("/authors/litritt.html");
    await page.locator(".hero .follow-toggle").click();
    assert.deepEqual(await follows(), ["litritt"]);
    await page.locator(".skin-card:not(.line-card)").first().click();
    const modalAvatar = page.locator("#modal-content img.author-avatar");
    await modalAvatar.waitFor();
    await page.waitForFunction(() => typeof creatorAvatars !== "undefined" && creatorAvatars !== null);
    assert.equal(await page.evaluate(() => creatorAvatars.aphaits), mirroredAvatar);
    assert.match(await modalAvatar.getAttribute("src"), /^data:image\/svg\+xml/);
    assert.ok(!requestedImages.includes(externalAvatar));
    assert.ok(!requestedImages.some(url => /^https:\/\/github\.com\/[^/]+\.png\?size=64$/.test(url)));
    const modalToggle = page.locator("#skin-modal .follow-toggle");
    assert.equal(await modalToggle.textContent(), "Following");
    await modalToggle.click();
    assert.deepEqual(await follows(), []);
    await modalToggle.click();

    await visit("/");
    const summary = page.locator("#follow-heading");
    const shelf = page.locator("#follow-shelf");
    await summary.waitFor();
    assert.ok((await shelf.boundingBox()).height <= 48);
    assert.equal(await page.locator("#follow-skins").isVisible(), false);
    await summary.press("Enter");
    await page.locator("#follow-skins a").first().waitFor();
    assert.match(await page.locator("#follow-skins").innerText(), /LitRitt/i);
    page.once("dialog", dialog => dialog.dismiss());
    await visit("/?follow=aphaits,litritt");
    await page.locator("#skin-grid .skin-card").first().waitFor();
    assert.deepEqual(await follows(), ["litritt"]);

    page.once("dialog", dialog => dialog.accept());
    await visit("/?follow=aphaits,litritt,aphaits,unknown-creator");
    await page.locator("#skin-grid .skin-card").first().waitFor();
    assert.deepEqual(await follows(), ["aphaits", "litritt"]);
    await summary.click();
    await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {
      value: {writeText: async value => { window.copiedFollowLink = value; }}
    }));
    await page.getByRole("button", { name: "Copy follow link" }).click();
    const shared = await page.evaluate(() => window.copiedFollowLink);
    assert.equal(shared, "https://emuskins.com/?follow=aphaits,litritt");

    const downloadEvent = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export feeds as OPML" }).click();
    const download = await downloadEvent;
    const xml = await fs.readFile(await download.path(), "utf8");
    const urls = await page.evaluate(xml => [...new DOMParser().parseFromString(xml, "application/xml")
      .querySelectorAll("opml > body > outline")].map(node => node.getAttribute("xmlUrl")), xml);
    assert.deepEqual(urls, ["aphaits", "litritt"].map(slug => "https://emuskins.com/authors/" + slug + ".xml"));
    await page.evaluate(() => localStorage.removeItem("prov-follows"));
    page.once("dialog", dialog => dialog.accept());
    await page.setViewportSize({width: 360, height: 740});
    await visit("/" + new URL(shared).search);
    await summary.waitFor();
    assert.ok((await shelf.boundingBox()).height <= 48);
    await summary.click();
    assert.ok(await shelf.evaluate(el => el.scrollWidth <= el.clientWidth));
    await page.locator("#follow-skins a").first().waitFor();
    assert.deepEqual(await follows(), ["aphaits", "litritt"]);
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const engine of [chromium, webkit]) await run(engine);
})().catch(error => { console.error(error); process.exitCode = 1; });
