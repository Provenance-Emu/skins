// pull-request.js: which skins a pull request holds, where each is read from, and every way the lookup can fail.

import { test } from "node:test";
import assert from "node:assert/strict";

import { CATALOG_REPO, MAX_PULL_SKINS, atHead, loadPull, pullNumber, pullParams } from "../../../docs/js/skin/pull-request.js";

const sha = "0123456789abcdef0123456789abcdef01234567";
const api = `https://api.github.com/repos/${CATALOG_REPO}/pulls/7`;
const head = `https://raw.githubusercontent.com/creator/skins/${sha}`;

function pullData(extra = {}) {
  return {
    title: "Add Indigo",
    state: "open",
    merged_at: null,
    user: { login: "creator" },
    base: { ref: "main" },
    head: { sha, repo: { full_name: "creator/skins" } },
    ...extra,
  };
}

/** A fetch that answers from a URL → body table and records what was asked. */
function fakeFetch(table, calls = []) {
  return async (url, opts) => {
    calls.push([url, opts]);
    if (!(url in table)) return { ok: false, status: 404, json: async () => ({}) };
    const body = table[url];
    if (typeof body === "number") return { ok: false, status: body, json: async () => ({}) };
    return { ok: true, status: 200, json: async () => (typeof body === "string" ? JSON.parse(body) : body) };
  };
}

test("a pull request is named by its number, #number or its URL in the catalog repo", () => {
  assert.equal(pullNumber("12"), 12);
  assert.equal(pullNumber(" #12 "), 12);
  assert.equal(pullNumber("https://github.com/Provenance-Emu/skins/pull/12"), 12);
  assert.equal(pullNumber("https://github.com/provenance-emu/skins/pull/12/files#diff-1"), 12);
  for (const value of [null, "", "0", "-3", "1.5", "12abc", "https://example.com/skin.json",
    "https://github.com/someone/else/pull/12", "https://github.com/Provenance-Emu/skins/pull/12abc", "12345678"]) {
    assert.equal(pullNumber(value), null, String(value));
  }
  assert.deepEqual(pullParams("?pr=12&file=skins%2Fgba%2Fa.json"), { pr: 12, file: "skins/gba/a.json" });
  assert.deepEqual(pullParams("?skin=https%3A%2F%2Fexample.com%2Fa.json"), { pr: null, file: null });
});

test("a download on the base branch that the pull request adds is read from the head commit", () => {
  const pull = { baseRepo: CATALOG_REPO, baseRef: "main", headRepo: "creator/skins", sha, paths: new Set(["first-party/gc/in digo.deltaskin"]) };
  const moved = `${head}/first-party/gc/in%20digo.deltaskin`;
  assert.equal(atHead("https://raw.githubusercontent.com/Provenance-Emu/skins/main/first-party/gc/in%20digo.deltaskin", pull), moved);
  assert.equal(atHead("https://raw.githubusercontent.com/provenance-emu/skins/refs/heads/main/first-party/gc/in%20digo.deltaskin", pull), moved);
  assert.equal(atHead("https://github.com/Provenance-Emu/skins/raw/main/first-party/gc/in%20digo.deltaskin", pull), moved);
  // Already on main, another repo, another branch, or not a GitHub file: left alone.
  for (const url of ["https://raw.githubusercontent.com/Provenance-Emu/skins/main/first-party/gc/other.deltaskin",
    "https://raw.githubusercontent.com/someone/skins/main/first-party/gc/in%20digo.deltaskin",
    "https://raw.githubusercontent.com/Provenance-Emu/skins/dev/first-party/gc/in%20digo.deltaskin",
    "https://raw.githubusercontent.com/Provenance-Emu/skins/main/first-party/%E0%A4%A.deltaskin",
    "https://example.com/a.deltaskin"]) assert.equal(atHead(url, pull), url);
});

test("entries, committed archives and loose Format 2 sources are listed at the head commit", async () => {
  const calls = [];
  const fetch = fakeFetch({
    [api]: pullData(),
    [`${api}/files?per_page=100`]: [
      { filename: "skins/gamecube/indigo.json", status: "added" },
      { filename: "skins/gba/hosted.json", status: "modified" },
      { filename: "skins/gba/gone.json", status: "removed" },
      { filename: "first-party/gamecube/indigo/indigo.deltaskin", status: "added" },
      { filename: "first-party/gamecube/indigo/skin.json", status: "added" },
      { filename: "first-party/gba/extra/Extra.manicskin", status: "added" },
      { filename: "first-party/n64/draft/skin.json", status: "added" },
      { filename: "variants.json", status: "modified" },
    ],
    [`${head}/skins/gamecube/indigo.json`]: {
      name: " Indigo ", author: "Provenance Emu", systems: ["gamecube", 3], tags: ["mature"],
      downloadURL: "https://raw.githubusercontent.com/Provenance-Emu/skins/main/first-party/gamecube/indigo/indigo.deltaskin",
    },
    [`${head}/skins/gba/hosted.json`]: { name: "Hosted", downloadURL: "https://deltastyles.com/files/skins/1/hosted.deltaskin" },
  }, calls);
  const result = await loadPull(7, { fetch });
  assert.equal(result.ok, true);
  assert.deepEqual(result.pull, { number: 7, title: "Add Indigo", url: "https://github.com/Provenance-Emu/skins/pull/7", state: "open", author: "creator" });
  assert.deepEqual(result.items, [
    { kind: "entry", path: "skins/gamecube/indigo.json", name: "Indigo", author: "Provenance Emu", systems: ["gamecube"], mature: true,
      source: `${head}/first-party/gamecube/indigo/indigo.deltaskin` },
    { kind: "entry", path: "skins/gba/hosted.json", name: "Hosted", author: "", systems: [], mature: false,
      source: "https://deltastyles.com/files/skins/1/hosted.deltaskin" },
    // The pull request has a mature entry, so its loose files carry the warning too.
    { kind: "archive", path: "first-party/gba/extra/Extra.manicskin", name: "Extra.manicskin", mature: true, source: `${head}/first-party/gba/extra/Extra.manicskin` },
    { kind: "source", path: "first-party/n64/draft/skin.json", name: "draft", mature: true, source: `${head}/first-party/n64/draft/skin.json` },
  ]);
  assert.equal(result.total, 4);
  assert.equal(result.truncated, false);
  // Two API calls with no credentials, then one read per listed entry; the removed entry is never asked for.
  assert.deepEqual(calls.map(([url]) => url).sort(), [api, `${api}/files?per_page=100`,
    `${head}/skins/gamecube/indigo.json`, `${head}/skins/gba/hosted.json`].sort());
  for (const [, opts] of calls) assert.equal(opts.credentials, "omit");
});

test("loose files carry the mature warning only beside a mature entry", async () => {
  const files = [
    { filename: "skins/gba/a.json", status: "added" },
    { filename: "first-party/gba/copy/Copy.deltaskin", status: "added" },
    { filename: "first-party/gba/draft/skin.json", status: "added" },
  ];
  const load = tags => loadPull(7, { fetch: fakeFetch({
    [api]: pullData(), [`${api}/files?per_page=100`]: files,
    [`${head}/skins/gba/a.json`]: { name: "A", tags, downloadURL: "https://example.com/a.deltaskin" },
  }) });
  const loose = result => result.items.filter(item => item.kind !== "entry").map(item => [item.kind, item.mature]);
  assert.deepEqual(loose(await load(["mature"])), [["archive", true], ["source", true]]);
  assert.deepEqual(loose(await load(["dark"])), [["archive", false], ["source", false]]);
});

test("merged and closed pull requests say so, and a deleted fork is read through the base repo", async () => {
  const files = { [`${api}/files?per_page=100`]: [{ filename: "skins/gba/a.json", status: "added" }] };
  const entry = { name: "A", downloadURL: "https://example.com/a.deltaskin" };
  const base = `https://raw.githubusercontent.com/${CATALOG_REPO}/${sha}/skins/gba/a.json`;
  const merged = await loadPull(7, { fetch: fakeFetch({ ...files, [api]: pullData({ state: "closed", merged_at: "2026-12-01T00:00:00Z", head: { sha, repo: null } }), [base]: entry }) });
  assert.equal(merged.pull.state, "merged");
  assert.equal(merged.items[0].name, "A");
  const closed = await loadPull(7, { fetch: fakeFetch({ ...files, [api]: pullData({ state: "closed", head: { sha, repo: { full_name: "bad repo/../x" } } }), [base]: entry }) });
  assert.equal(closed.pull.state, "closed");
  assert.equal(closed.items[0].source, "https://example.com/a.deltaskin");
});

test("an entry that cannot be read is listed by its file name with an error", async () => {
  const fetch = fakeFetch({
    [api]: pullData(),
    [`${api}/files?per_page=100`]: [{ filename: "skins/gba/broken.json", status: "added" }, { filename: "skins/gba/empty.json", status: "added" }],
    [`${head}/skins/gba/broken.json`]: "not json",
    [`${head}/skins/gba/empty.json`]: { name: "No download" },
  });
  const result = await loadPull(7, { fetch });
  assert.deepEqual(result.items, [
    { kind: "entry", path: "skins/gba/broken.json", name: "broken", error: "unreadable" },
    { kind: "entry", path: "skins/gba/empty.json", name: "empty", error: "unreadable" },
  ]);
});

test("a large pull request lists the first skins and says there are more", async () => {
  const names = Array.from({ length: MAX_PULL_SKINS + 5 }, (_, i) => `skins/gba/s${i}.json`);
  const table = { [api]: pullData(), [`${api}/files?per_page=100`]: names.map(filename => ({ filename, status: "added" })) };
  for (const [i, path] of names.entries()) table[`${head}/${path}`] = { name: `Skin ${i}`, downloadURL: `https://example.com/${i}.deltaskin` };
  const calls = [];
  const result = await loadPull(7, { fetch: fakeFetch(table, calls) });
  assert.equal(result.items.length, MAX_PULL_SKINS);
  assert.equal(result.total, MAX_PULL_SKINS + 5);
  assert.equal(result.truncated, true);
  assert.equal(calls.length, 2 + MAX_PULL_SKINS);
});

test("a missing pull request, a rate limit, an outage and a bad answer are different results", async () => {
  const files = { [`${api}/files?per_page=100`]: [] };
  assert.deepEqual(await loadPull(7, { fetch: fakeFetch({}) }), { ok: false, reason: "not_found", status: 404 });
  assert.deepEqual(await loadPull(7, { fetch: fakeFetch({ ...files, [api]: 403 }) }), { ok: false, reason: "rate_limited", status: 403 });
  assert.deepEqual(await loadPull(7, { fetch: fakeFetch({ [api]: pullData(), [`${api}/files?per_page=100`]: 429 }) }), { ok: false, reason: "rate_limited", status: 429 });
  assert.deepEqual(await loadPull(7, { fetch: fakeFetch({ ...files, [api]: 500 }) }), { ok: false, reason: "http", status: 500 });
  assert.deepEqual(await loadPull(7, { fetch: async () => { throw new TypeError("Failed to fetch"); } }), { ok: false, reason: "network" });
  assert.deepEqual(await loadPull(7, { fetch: fakeFetch({ ...files, [api]: pullData({ head: { sha: "main" } }) }) }), { ok: false, reason: "http", status: 200 });
  const empty = await loadPull(7, { fetch: fakeFetch({ ...files, [api]: pullData() }) });
  assert.deepEqual([empty.ok, empty.items, empty.total], [true, [], 0]);
});
