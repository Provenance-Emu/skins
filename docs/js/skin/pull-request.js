/* EmuSkins — the skins a pull request adds or changes, for /preview/?pr=<number>.

   A pull request to the catalog repo is not on the site until it merges, so its
   skins have no page to share. This reads the pull request through GitHub's
   public REST API (api.github.com and raw.githubusercontent.com both send CORS
   headers) and lists what a visitor can preview:
     - catalog entries      skins/<system>/<slug>.json, with their name, author and download
     - skin archives        any .deltaskin / .manicskin the pull request commits
     - Format 2 sources     any skin.json outside skins/ with no archive beside it

   Every file is read at the head commit, never the branch, so a link keeps
   showing the same skin while the page is open. A download URL that names a
   file on the base branch which the pull request itself adds is not there
   until the merge, so it is read from the head commit too.

   Everything a pull request holds is unreviewed and written by anyone: callers
   show these values as text, and check `source` is a web URL before fetching it.
   No DOM here: the preview page renders the result.
*/

import { corsFriendly } from "./source.js";

export const CATALOG_REPO = "Provenance-Emu/skins";

/** A pull request can change thousands of files (a migration); the page lists this many skins. */
export const MAX_PULL_SKINS = 25;

/** GitHub's largest page of changed files. One page is read. */
const FILES_PER_PAGE = 100;

const ENTRY = /^skins\/[^/]+\/[^/]+\.json$/;
const ARCHIVE = /\.(deltaskin|manicskin)$/i;
const SOURCE = /(^|\/)skin\.json$/;
const REPO = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;

/** The pull request number in "12", "#12" or the pull request's github.com URL, else null. */
export function pullNumber(value, repo = CATALOG_REPO) {
  const text = String(value ?? "").trim();
  const prefix = `https://github.com/${repo}/pull/`.toLowerCase();
  const digits = text.toLowerCase().startsWith(prefix)
    ? text.slice(prefix.length).match(/^(\d{1,7})(?:[/?#].*)?$/)
    : text.match(/^#?(\d{1,7})$/);
  const number = digits ? Number(digits[1]) : 0;
  return number > 0 ? number : null;
}

function rawURL(repo, ref, path) {
  return `https://raw.githubusercontent.com/${repo}/${ref}/${path.split("/").map(encodeURIComponent).join("/")}`;
}

/** `url`, or the same file at the pull request's head commit when `url` names a
    path on the base branch that the pull request adds or changes.
    pull: { baseRepo, baseRef, headRepo, sha, paths: Set of changed paths } */
export function atHead(url, pull) {
  const match = corsFriendly(String(url)).match(/^https:\/\/raw\.githubusercontent\.com\/([^/]+\/[^/]+)\/([^?#]+)/);
  if (!match || match[1].toLowerCase() !== pull.baseRepo.toLowerCase()) return url;
  for (const ref of [`refs/heads/${pull.baseRef}`, pull.baseRef]) {
    if (!match[2].startsWith(ref + "/")) continue;
    let path;
    try {
      path = decodeURIComponent(match[2].slice(ref.length + 1));
    } catch (e) {
      return url;
    }
    if (pull.paths.has(path)) return rawURL(pull.headRepo, pull.sha, path);
  }
  return url;
}

const text = (value) => (typeof value === "string" ? value.trim() : "");
const baseName = (path) => path.split("/").pop();

function entryItem(path, entry, pull) {
  const fallback = { kind: "entry", path, name: baseName(path).replace(/\.json$/, "") };
  const name = text(entry?.name);
  const downloadURL = text(entry?.downloadURL);
  if (!name || !downloadURL) return { ...fallback, error: "unreadable" };
  return {
    kind: "entry",
    path,
    name,
    author: text(entry.author),
    systems: Array.isArray(entry.systems) ? entry.systems.filter(s => typeof s === "string") : [],
    mature: Array.isArray(entry.tags) && entry.tags.includes("mature"),
    source: atHead(downloadURL, pull),
  };
}

/**
 * Read a pull request and list its skins.
 *   opts.fetch  fetch implementation (default globalThis.fetch)
 *   opts.repo   "owner/name" (default CATALOG_REPO)
 * Returns
 *   { ok: true, pull: { number, title, url, state: "open" | "merged" | "closed", author },
 *     items: [{ kind: "entry" | "archive" | "source", path, name, source, author?, systems?, mature? }
 *             | { kind: "entry", path, name, error: "unreadable" }],
 *     total,       skins found in the files that were read
 *     truncated }  true when the pull request has more skins or files than are listed
 *   { ok: false, reason: "not_found" | "rate_limited" | "network" | "http", status? }
 */
export async function loadPull(number, opts = {}) {
  const doFetch = opts.fetch || globalThis.fetch;
  const repo = opts.repo || CATALOG_REPO;
  const api = `https://api.github.com/repos/${repo}/pulls/${number}`;
  const request = { mode: "cors", credentials: "omit" };

  async function github(url) {
    let res;
    try {
      res = await doFetch(url, { ...request, headers: { Accept: "application/vnd.github+json" } });
    } catch (e) {
      return { ok: false, reason: "network" };
    }
    if (res.status === 404) return { ok: false, reason: "not_found", status: 404 };
    if (res.status === 403 || res.status === 429) return { ok: false, reason: "rate_limited", status: res.status };
    if (!res.ok) return { ok: false, reason: "http", status: res.status };
    try {
      return { ok: true, data: await res.json() };
    } catch (e) {
      return { ok: false, reason: "http", status: res.status };
    }
  }

  const [info, list] = await Promise.all([github(api), github(`${api}/files?per_page=${FILES_PER_PAGE}`)]);
  if (!info.ok) return info;
  if (!list.ok) return list;
  const data = info.data || {};
  const sha = text(data.head?.sha);
  if (!/^[0-9a-f]{40}$/.test(sha) || !Array.isArray(list.data)) return { ok: false, reason: "http", status: 200 };
  const headRepo = text(data.head?.repo?.full_name);
  const changed = list.data
    .filter(file => typeof file?.filename === "string" && file.status !== "removed")
    .map(file => file.filename);
  const pull = {
    baseRepo: repo,
    baseRef: text(data.base?.ref) || "main",
    // A deleted fork leaves no head repo; its commits stay readable through the base repo.
    headRepo: REPO.test(headRepo) ? headRepo : repo,
    sha,
    paths: new Set(changed),
  };

  const entryPaths = changed.filter(path => ENTRY.test(path));
  const archivePaths = changed.filter(path => ARCHIVE.test(path));
  const archiveFolders = new Set(archivePaths.map(path => path.slice(0, path.lastIndexOf("/") + 1)));
  const sourcePaths = changed.filter(path => SOURCE.test(path) && !ENTRY.test(path)
    && !archiveFolders.has(path.slice(0, path.lastIndexOf("/") + 1)));

  const entries = await Promise.all(entryPaths.slice(0, MAX_PULL_SKINS).map(async (path) => {
    try {
      const res = await doFetch(rawURL(pull.headRepo, sha, path), request);
      return entryItem(path, res.ok ? await res.json() : null, pull);
    } catch (e) {
      return entryItem(path, null, pull);
    }
  }));
  // An archive an entry already downloads is that entry's skin, not a second one.
  const listed = new Set(entries.map(item => item.source));
  // A loose file has no tags to read. Beside a mature entry it may be a second copy
  // of that skin, so every loose file of such a pull request gets the warning too.
  const mature = entries.some(item => item.mature);
  const archives = archivePaths
    .map(path => ({ kind: "archive", path, name: baseName(path), mature, source: rawURL(pull.headRepo, sha, path) }))
    .filter(item => !listed.has(item.source));
  const sources = sourcePaths.map(path => ({
    kind: "source", path, name: path.split("/").slice(-2, -1)[0] || "skin.json", mature, source: rawURL(pull.headRepo, sha, path),
  }));

  const total = entryPaths.length + archives.length + sources.length;
  const items = [...entries, ...archives, ...sources].slice(0, MAX_PULL_SKINS);
  return {
    ok: true,
    pull: {
      number,
      title: text(data.title),
      url: `https://github.com/${repo}/pull/${number}`,
      state: data.merged_at ? "merged" : data.state === "closed" ? "closed" : "open",
      author: text(data.user?.login),
    },
    items,
    total,
    truncated: total > items.length || list.data.length >= FILES_PER_PAGE,
  };
}

/** The pull request and file ?pr= / ?file= ask for: { pr: number | null, file: string | null }. */
export function pullParams(search) {
  const params = new URLSearchParams(search);
  return { pr: pullNumber(params.get("pr")), file: params.get("file") || null };
}
