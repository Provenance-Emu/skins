# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Part of `personal-os`

This repo is a satellite of [`personal-os`](file:///Users/jmattiello/Workspace/personal-os) at `~/Workspace/personal-os`. A fresh agent session here should read `personal-os/AGENTS.md` first for shared conventions:

- **`VOICE.md`** — voice rules for any public-facing prose (skin descriptions, README copy).
- **`decisions/`** — cross-repo MADR-numbered ADRs.
- **`journal/`** — daily orchestration log; touch entries when shipping work in this repo.
- **`INBOX.md`** — things-to-act-on across all projects.
- **`wiki/projects-index.md`** — registry of every active repo and how it relates to this one.

Don't edit `personal-os/raw/` from a satellite — that's the central drop-zone, one-way.

## Project Overview

Community-maintained catalog of `.deltaskin` and `.manicskin` controller overlay skins for the Provenance Emulator. Skins are indexed as JSON metadata files under `skins/` and compiled into a master `catalog.json` that powers an in-app Skin Browser and a GitHub Pages static site.

## Key Commands

```bash
# Validate catalog integrity (no writes)
python3 scripts/build_catalog.py --check-only

# Build catalog.json from skins/**/*.json
python3 scripts/build_catalog.py

# Validate a single skin JSON file
python3 scripts/validate_skin.py skins/gba/example.json
python3 scripts/validate_skin.py --check-url skins/gba/example.json  # also verifies download URL

# Validate creator profile files (schema; CI adds the PR-author check)
python3 scripts/validate_creator.py creators/<slug>.json

# Add stats and badges to docs/creators.json (build-catalog.yml runs it after the catalog build)
python3 scripts/compute_creator_stats.py --dry-run   # print the distribution, write nothing
python3 scripts/compute_creator_stats.py

# Run full test suite
pytest tests/ -v

# Run a single test file
pytest tests/test_skin_schema.py -v

# Generate static pages (system + author pages, RSS, sitemap)
python3 scripts/generate_system_pages.py
python3 scripts/generate_author_pages.py
python3 scripts/generate_rss.py
python3 scripts/generate_sitemap.py
python3 scripts/generate_share_cards.py   # 1200x630 share cards → docs/cards/
python3 scripts/generate_skin_pages.py     # per-skin share pages → docs/s/

# Crawl external sources for new skins (dry run)
python3 scripts/crawl_sources.py --dry-run

# Generate thumbnails
python3 scripts/generate_thumbnails.py
python3 scripts/generate_thumbnails.py --promote --limit 100   # move repo-hosted thumbnail URLs onto the releases

# Report (dry run, the default) or delete (--apply) thumbnail release assets of skins that are gone
python3 scripts/prune_thumbnails.py

# Check every download the way the app installs it (updates link-health.json)
python3 scripts/link_health.py

# Extract skins from zip packs (dry run; --upload publishes to the `mirror` release)
python3 scripts/repack_skins.py --from-health

# Merge variant families into one "All variants" file (dry run; --upload publishes)
python3 scripts/merge_variants.py
```

**Python 3.11+** required. Key dependencies: Pillow (image processing), pytest (testing).

## Architecture

### Data Flow

1. **Skin JSON files** (`skins/{system}/{slug}.json`) — one file per skin, organized by system code
2. **`build_catalog.py`** — aggregates all skin JSON into `docs/catalog.json` (and root `catalog.json`)
3. **Static site generators** — produce system/author HTML pages, RSS feed, sitemap from catalog
4. **GitHub Pages** — serves `docs/` directory as the browsable website

### Critical Rule: Never Edit Generated Files Manually

- `docs/js/skin2/*.js` — compiled from the `.ts` beside each file by `tsc` (`cd tests/skin2 && npm run build`); edit the `.ts`, rebuild and commit both (CI fails when they differ)
- `fixtures/format2/` — vendored from SkinKit `Tests/Format2Fixtures` by `tests/skin2/vendor-fixtures.mjs`, which also writes `MANIFEST.json`; the Swift renderer records the expected images and layouts, never edit them here
- `catalog.json` (root and docs/) — built by `build_catalog.py`
- `docs/systems/*.html` — built by `generate_system_pages.py`
- `docs/authors/*.html` — built by `generate_author_pages.py`: one page per creator slug with a listed skin (claimed or not), plus a redirect stub for each alias slug; claimed profiles render from `creators/<slug>.json` (`creator_pages.py`, `creator_profile_html.py`)
- `docs/cards/authors/*.jpg` — built by `generate_share_cards.py` (claimed creators and creators with 3+ skins)
- `added-dates.json` — cache of each skin file's first-commit date (`addedAt`), written by `build_catalog.py` from full git history (`scripts/added_dates.py`)
- `docs/creators.json`, `docs/creators/*.json` — built by `build_catalog.py` from the hand-edited `creators/<slug>.json`
  (`compute_creator_stats.py` then adds each record's `stats` and `badges`)
- `badge-dates.json` — written by `compute_creator_stats.py`: the first build date each creator badge was true (`earnedAt`). `badges.json` (badge definitions) and `disputed.json` (skins excluded from creator stats) are hand-edited / bot-edited sources, not generated
- `docs/s/*.html` — built by `generate_skin_pages.py` (one per skin, so shared links preview that skin)
- `docs/l/*.html` — built by `generate_line_pages.py` (one per skin line)
- `docs/lines/*.json` — built by `build_catalog.py`: one line and its members, for the line page
- `docs/cards/**/*.jpg` — built by `generate_share_cards.py`
- `docs/cards/skins/*.jpg`, `docs/cards/families/*.jpg`, `docs/cards/lines/*.jpg` — the same script: one card per skin that stands alone, one per family (two or more listed skins sharing a `groupId`; every member's page uses it, the file is named by a hash of the `groupId`) and one per skin line. They are drawn from `thumbnails/` in the repo, never downloaded (release downloads count as views). A variant has no card of its own on purpose: one each would add about half a gigabyte to the site. `share_meta.skin_page_card()` picks a skin page's card; a page with no card keeps its small thumbnail preview, and a mature skin's page never names one
- `docs/feed.xml`, `docs/sitemap.xml`, `docs/llms.txt` — built by `generate_rss.py`, `generate_sitemap.py` (each URL's `lastmod` is its newest skin's `lastUpdated`/`addedAt`, never the build date) and `generate_llms.py`. `docs/robots.txt` and `docs/favicon.ico` are hand-maintained
- `thumbnails/*.png` — built by `generate_thumbnails.py`
- `link-health.json` — written by `link_health.py` and `repack_skins.py`

### Case-sensitive paths

`skins/{system}/` directories must match the system code's case exactly. Two paths that differ only by case (`virtualBoy/` vs `virtualboy/`) collide on macOS and Windows checkouts, so `build_catalog.py --check-only` rejects them.

### Skin JSON Schema

Required fields: `id`, `name`, `systems`, `downloadURL`, `source`

- **`id`**: 16-char lowercase hex, generated deterministically from `source + downloadURL` via `skin_schema.py:generate_id()`
- **`systems`**: array of system short codes (e.g., `["gba"]`). Valid codes defined in `SYSTEM_MAP` in `skin_schema.py`
- **`downloadURL`**: must end in `.deltaskin` or `.manicskin`
- Skins with unknown/multi-system mappings go under `skins/unofficial/`
- **`groupId` / `groupOrder` / `variantLabel`** (optional): entries sharing a `groupId` are variants of one release. `variantLabel` is the variant's own name inside its group ("Doom"), and it requires `groupId`. The crawler, `repack_skins.py`, `migrate_deltastyles.py` and `backfill_group_ids.py` set it; `scripts/backfill_variant_labels.py` fills the rest using the website's rule (text after " — " / " - ", else the name minus the group's base name, else unset)
- **`mergedFrom` / `mergedHash`** (optional, together): an "All variants" entry `merge_variants.py` built from its family's other members (`groupOrder` 0, `variantLabel` "All variants"). `mergedFrom` lists the member ids, base first; they must exist and share the entry's `groupId`. `mergedHash` is what the job compares to skip unchanged families. Never edit these entries by hand

- **`lineId` / `options`** (catalog only, never in `skins/**/*.json`): `build_catalog.py` sets them on the members of a skin line and lists the lines in the catalog's top-level `lines` (id, name, creator, axes with values, default, `memberCount`, `layoutCount`). An option is a value id, or a list when one file serves several values. `groupId` families are unchanged and sit inside a line

### Skin lines (`lines/`, `scripts/skin_lines.py`)

A line is one design in many configurations (TheMameKing's arcade set: 150 layouts in 22 colours). Design: `specs/2026-11-23-skin-lines-design.md`.

- `lines/<id>.json` (hand-edited) names a source repo and axes; each axis reads an entry's name (tokens, first match wins, whole words) or its `variantLabel`. `skin_lines.assign` gives matching entries options. Nothing is guessed: an entry with no value on an axis, with a word in its name that no token or `ignore` word accounts for, or whose options another member already has, stays out (so do `mature` and `sample` skins) and keeps showing as an ordinary family, with the rest of its family. `--check-only` fails when over 5% of a line's candidates fall out, and a line needs members from two families
- The site shows a line as one card ("150 layouts · 22 colours", never the word "line") linking to `docs/l/<id>.html`, whose picker (`docs/js/line-page.js`) resolves a selection to one file with `docs/js/lines.js`. That resolver is a classic script on `globalThis.emuskinsLines`, pinned by `fixtures/lines/resolve-cases.json` (`tests/js/lines/`), which SkinKit's Swift resolver must pass as well: change the cases and both together
- Author pages leave a line's members out of `CATALOG_OVERRIDE` and list their ids in `window.LINE_MEMBERS`, so an old `?skin=<id>` link is sent to the line page
- `process_optout.py` deletes a rules file whose lines all name the blocked repo

### Key Modules (`scripts/`)

- **`skin_schema.py`** — shared schema, `SYSTEM_MAP` (150+ system name variants → short codes), ID generation, validation logic. This is the single source of truth for valid systems and field validation.
- **`build_catalog.py`** — catalog builder with GitHub Releases download count fetching
- **`extract_metadata.py`** — extracts `info.json` from skin ZIP archives via HTTP range requests (≤4 requests, falls back to full download)
- **`process_submission.py`** — handles 4 submission types: direct skin URL, GitHub repo URL, GitHub release URL, JSON metadata URL
- **`crawl_sources.py`** — weekly crawler consuming `sources.json` to discover new skins from external repos and sites. Dedupes against `skins/**/*.json` (including `originalURL`), not just the catalog, because the catalog leaves out hidden skins
- **`link_health.py`** — checks each download the way Provenance installs it: 2xx status, a ZIP, `info.json` at the archive root, and artwork for its layouts. Artwork names resolve the way the app's `Archive.entry(matchingAssetNamed:)` does: exact path, then case-insensitive file name anywhere, then the same stem as `.pdf`/`.png`/`.svg`. Failing entries go in `link-health.json`. `build_catalog.py` hides an entry after 2 consecutive runs with a deterministic failure (404/410, not a zip, no root `info.json`, no artwork in any layout), and only while its `downloadURL` matches the URL that was checked. Network errors and 5xx never hide. Skins missing artwork for only some layouts stay listed and are recorded under `partialArtwork`. A run where more than 10% of skins newly fail writes nothing (circuit breaker)
- **`polite_http.py`** — the HTTP layer for deltastyles.com (SkinKit#16): at most 2 requests at once spaced 1s apart, one download per URL per run into a cache dir keyed by URL hash (`SKIN_CACHE_DIR`), `If-None-Match`/`If-Modified-Since` from the validators saved with each cached file, a User-Agent with the repo URL, and on 403/429 a back-off then `HostBlocked` for the rest of the run (never retries around a block). `link_health.py`, `crawl_sources.py`, `generate_thumbnails.py`, `extract_metadata.py` and `repack_skins.py` all go through it for polite hosts; link-health exports the archives of skins missing a thumbnail as the `skin-cache` artifact for `generate-thumbnails.yml`
- **`blocklist.py`** / **`process_optout.py`** — repo opt-out (SkinKit#34). `blocklist.json` (array, one entry per line) lists opted-out `owner/repo` or `owner/*`; `is_blocked(entry)` matches `source`, `downloadURL` and `originalURL`, and is enforced in `process_submission.py`, `crawl_sources.py` and `build_catalog.split_hidden`. `process_optout.py` verifies ownership (account match, org public member, or `.emuskins-optout` + `/verify`) and runs the cleanup; it takes `--dry-run`. Issue values reach it through `env:` only
- **`process_claim.py`** / **`github_ownership.py`** / **`mirror_creator_images.py`** — creator profile claims (SkinKit#57, design §3). `github_ownership.py` holds the GitHub API client, `lookup_repo`/`check_account`/`check_file` and the issue/commit helpers that `process_optout.py` and `process_claim.py` share. `process_claim.py` resolves the form's names to catalog `author` strings, verifies ownership (repo owner or public org member -> `source`; `.emuskins-creator` + `/verify` -> `file`; deltastyles.com skins whose uploader's DeltaStyles profile links to the issue (found through a `deltastyles:<id>` skin page, read through `polite_http` on open and `/verify`) -> `host`; any other host, or no link yet -> `needs-maintainer` and a CODEOWNERS member's `/approve`, with the claimant told how to self-verify, valid only for the request hash in the bot's last review comment), routes bios with a URL or a mature keyword to a maintainer, then mirrors images (`mirror_creator_images.py`: 256x256 avatar and 1200x400 banner PNGs as `<slug>-avatar.png`/`<slug>-banner.png` on the `creators` release), writes `creators/<slug>.json`, pushes and dispatches the build. It takes `--dry-run`; issue values reach it through `env:` only
- **`repack_skins.py`** — for zips holding one or more skins (or a skin one folder down), extracts each skin, checks it, uploads it to the `mirror` GitHub Release, and rewrites the entry. One skin keeps the entry's `id`; a pack becomes one entry per skin sharing a `groupId`. Rewritten entries record the source archive in `originalURL`
- **`merge_variants.py`** — for families (`groupId`) whose members link-health checked `ok`, classifies the original members (themes: only the background art differs; alt: exactly two that differ in layout; else split), builds one archive whose `representations` is the base's untouched plus `themes` or `altRepresentations` with renamed artwork, uploads it to `mirror`, and writes one extra entry with `mergedFrom`/`mergedHash`. Unchanged hashes are skipped; a family that turns split or drops below two visible members loses its merged entry. `link-health.yml` runs it with `--item-art-themes` and publishes on the weekly schedule; a manual run only reports unless started with `merge` on. Rules and fixtures: `fixtures/merge/` (`scripts/generate_merge_fixtures.py`); design: SkinKit `docs/specs/2026-11-03-skin-editing-tools-design.md` §3

- **`compute_creator_stats.py`** — creator `stats` and `badges` for `docs/creators.json` (SkinKit gamification design §2, §4). Counts releases (a family is one), files, variants, systems, dual-screen entries, dates and a coarse `reachTier` over visible entries, minus `sample`, `mergedFrom` and `disputed.json` ids. `RULES` maps each creator badge id in `badges.json` to a test; `build_catalog.py --check-only` fails when the two drift. `downloadCount` is thumbnail views, never installs: `build_catalog.apply_count_hygiene` drops counts under 50, never publishes a count below the previous one, and holds a count that rose over 10x since the last published catalog for one build (`count-holds.json`, written by the build and committed by the workflow, lets a jump that is still there next build publish itself)
- **`disputed.py`** — `disputed.json` and the `dispute.yml` workflow: a maintainer labelling a `content-report` issue `disputed` adds the skin id, `resolved` removes it, and the next build leaves it out of its creator's stats

### Shared client-side skin stack (`docs/js/skin/`)

ES modules with no build step, used by `retroarch.html`, `submit.html` and (next) the web editor and merge tool (SkinKit#72): `zip.js` (JSZip 3.10.1, a global on pages and `opts.JSZip` under Node: reads `info.json` at the root or one folder down, strips comments, writes archives), `info.js` (raw-dictionary round trip, `patchInfo`, `listLayouts`, `knownInputs`), `validate.js` (port of `link_health.py` `classify_archive`/`_has_artwork`/`find_asset`/`compute_variants`, plus findings in `DeltaSkinValidator`'s shape), `art.js` (PNG/PDF/SVG rasterizing, pdf.js 4.10.38 loaded on first PDF), `source.js` (file, `?skin=` catalog id or URL, with the CORS download-then-drop fallback) and `inputs.json` (known inputs per `gameTypeIdentifier`). `validate.js` and `link_health.py` are held to the same verdicts in `tests/fixtures/skin-stack/validate-cases.json` (`tests/test_skin_stack_validate.py` and `tests/js/skin-stack/validate.test.js`); change `link_health.py` rules, run `scripts/generate_skin_stack_cases.py` and update `validate.js` to match. Node tests: `cd tests/js && npm ci && npm test`.

### Skin editor (`docs/edit.html`, `docs/js/edit-page.js`, `docs/js/editor/`)

Client-side editor built on the skin stack (SkinKit#73; design: SkinKit `docs/specs/2026-11-03-skin-editing-tools-design.md` §1). Pure modules, tested under Node in `tests/js/editor/`: `doc.js` (the opened skin: info.json plus file overrides), `history.js` (undo/redo command stack that records the inverse `patchInfo` ops, with merge keys for drags and held arrow keys), `model.js` (traits, ops for each edit, export name, iPhone detection), `geometry.js` and `snap.js` (frame math, snapping), `artwork.js` ("Replace artwork" and reference renaming), `draft.js` (IndexedDB draft, never restored on its own). `surface.js` is the DOM canvas (positioned elements with `data-item`/`data-screen`, not painted shapes). Edits are patches on the raw info.json, so unknown keys survive. The page entry point `window.emuskinsEditor.openSkin({ info, files, label })` is the hook for the merge tool (SkinKit#77). The build gives the editor's imports of `docs/js/skin/` the skin hash (one URL per module) and its own files `EDIT_VER`. Browser flow: `tests/browser/editor.cjs`.

### Shareable preview page (`docs/preview/`, `docs/js/skin2/preview-page.js`)

`/preview/?skin=<url>` draws a hosted Format 2 source or a skin archive; `/preview/?pr=<number>` (and `&file=<path>` for one skin) draws the skins of a pull request to this repo before it merges. `docs/js/skin/pull-request.js` reads the pull request through GitHub's public REST API with no token (60 requests an hour per network) and lists catalog entries, committed archives and loose `skin.json` sources at the head commit; a `downloadURL` that names a base-branch file the pull request adds is read from the head commit. Pull request content is unreviewed: the page shows it as text only, marks itself `noindex`, and holds a `mature` skin behind a button. An archive with no Format 2 source is drawn one layout at a time with `renderClassicSkin`. Hosts in `blocksCrossSite` fall back to download-then-choose. Tests: `tests/js/skin-stack/pull-request.test.js` and `tests/browser/shareable-preview.cjs`.

### Skin format 2.0 renderer (`docs/js/skin2/`, `tests/skin2/`)

TypeScript port of SkinKit's Format 2.0 (SkinKit#93; design: SkinKit `docs/specs/2026-11-03-skin-format-2-design.md` §2–§9), ES modules loaded by no page yet (the `/preview/` page is a later decision). `model.ts` (lengths, paint, nodes, decoder), `preprocess.ts` (tokens, themes, typed part parameters, variants; `loadDocument`), `features.ts` (feature names, inputs per game type), `layout.ts` (the §4 resolver and the `layout.json` record), `validate.ts`, `render.ts` (Canvas 2D drawer: shadows through an offscreen separable Gaussian σ = radius/2, squircles with the shared cubic, text as opentype.js glyph outlines from the bundled Outfit in `fonts/`, image upscales weighted like Core Graphics), plus `shapes.ts`, `path.ts`, `svgpath.ts`, `text.ts`, `raster.ts`, `geometry.ts`, `json.ts`. `std-parts.ts` is the hook for SkinKit's `std.*` parts library (SkinKit#123): empty until it lands. The drawer takes decoded images and parsed fonts from the host (it imports neither opentype.js nor a canvas library) and a surface factory for offscreen canvases.

No bundler: `tsc` compiles in place and the `.js` is committed. Tests (`cd tests/skin2 && npm ci && npm test`, Node 22, `@napi-rs/canvas` headless): `fixtures.test.js` (hashes of `fixtures/format2/` against `MANIFEST.json`), `layout.test.js` (every fixture validates clean; `layout.json` per trait set, variant and theme matches exactly), `render.test.js` (every reference PNG at 2×, `pixelmatch` threshold 0.1, ≤ 0.25 % of pixels differ, 1.0 % for `effects`), `model.test.js`, `units.test.js`. `node tests/skin2/report.mjs [fixture]` prints the per-image differences; failing renders leave actual and diff PNGs in `$SKIN2_FAILURES`. To take a SkinKit change: record in Swift, run `tests/skin2/vendor-fixtures.mjs <SkinKit>/Tests/Format2Fixtures <commit>`, run the tests, open a PR.

### Format 2.0 documentation (`docs/format/`)

Overview, tutorial, examples, playground and the schema reference, under the site nav's "Create" link. `scripts/generate_format_reference.py` writes `reference.html` and owns the shared chrome (`page()`: site nav, the Format 2.0 tabs, footer); the other pages are hand-written with the same chrome, and `tests/test_format_pages.py` fails when one drifts. `preview.js` renders one trait of a source and holds the JSON printer, highlighter and JSON-pointer locator; `examples.js` turns each `<figure data-skin-example>` into a live preview with its source (`data-layout="split"` puts them side by side); `playground.js` is the editor (draft in `localStorage`, share links in the URL fragment, nothing uploaded). Every `examples/*.json` must validate clean and render: `tests/skin2/format-docs.test.js` checks them all, and `tests/browser/format-docs.cjs` drives the tutorial and the playground. `migration.html` and `hosts.html` (what an app supplies to a skin with panels) are for emulator developers and have no tab. `reference.html` opens with prose sections for capabilities, accessory screens, panels, semantic inputs and what a skin provides; `guide()` in the generator writes them and reads the registries from `docs/js/skin2/capabilities.ts`. A preview stands in for the app with a row of switches (`makeSwitches` in `preview.js`): one per capability the skin names, one per shelf; a memory unit's picture is the drawn still in `examples/pictures/`, captioned "sample frame". `examples/dreamcast-vmu.json` is the vendored fixture: `tests/skin2/vendor-fixtures.mjs` copies it, the schema and `std-parts.ts` from a SkinKit checkout.

### CI/CD Workflows (`.github/workflows/`)

- **build-catalog.yml** — rebuilds catalog + static pages on push to main; its `link-check` job runs `scripts/check_links.py` over the deployed artifact (every internal href/src/og:image must resolve; ~20 s for the whole site, where htmlproofer took 8+ minutes) and a failure opens the workflow-failure issue
- **process-submission.yml** — processes skin submissions from GitHub Issues
- **crawl-sources.yml** — weekly Monday 3am UTC crawl of external sources
- **dispute.yml** — on the `disputed`/`resolved` label of a `content-report` issue, runs `disputed.py`, pushes `disputed.json` and dispatches the catalog build
- **optout.yml** — runs `process_optout.py` for `repo-optout` issues and `/verify` comments
- **claim-profile.yml** — runs `process_claim.py` for `creator-claim` issues, the author's `/verify` and a maintainer's `/approve`
- **test.yml** — pytest on Python 3.11 & 3.12 (`-n auto`, so tests must not share state) when `scripts/` or `tests/` change, plus the Node and browser suites. Its jobs check out without `thumbnails/` (850 MB of the repo's 1.1 GB; pytest keeps the files named `00*`, which two tests open): a job that starts reading thumbnails needs its `sparse-checkout` widened
- **validate-pr.yml** — validates changed skin JSON files in PRs
- **generate-thumbnails.yml** — generates thumbnails, uploads to the GitHub Releases `thumbnails`, `thumbnails-2`, ... (an input promotes repo-hosted URLs)
- **link-health.yml** — weekly Tuesday 4am UTC: runs `link_health.py`, repacks zip packs to the `mirror` release, commits `link-health.json`, then dispatches the catalog and thumbnail builds

### Thumbnail System

Thumbnails are stored in GitHub Releases and referenced by `thumbnailURL` in skin JSON (the app uses the URL as given). GitHub caps a release at 1000 assets, so they live in a family of releases: `thumbnails`, `thumbnails-2`, `thumbnails-3`, ... (`scripts/thumbnail_shards.py`, SkinKit#128). Assets are named `{id}.png` and `{id}-landscape.png`, a name lives in exactly one release, and nothing is ever moved, so every URL already published keeps working.

- `generate_thumbnails.py` replaces an existing asset in the release it is in, and puts a new one in the first release below 950 assets; when all are full it creates the next `thumbnails-N`. A skin's portrait and landscape images upload together.
- When no release could take an upload, the skin gets a `raw.githubusercontent.com/.../main/thumbnails/` URL instead, and its views go uncounted. `generate_thumbnails.py --promote` uploads those files from `thumbnails/` and rewrites the URLs (the raw files stay, shipped catalogs use them).
- `build_catalog.fetch_release_download_counts` adds up every release of the family; one that can't be read leaves its skins on their published counts.
- `prune_thumbnails.py` (dry run unless `--apply`) deletes assets whose skin id is in neither `catalog.json` nor any `skins/**/*.json` (hidden skins come back) and that no skin file's URL points at. `process_optout.py` deletes a removed skin's assets from the release its own URLs name.
- The workflow uses smart rebasing to avoid merge conflicts on concurrent updates.

## Adding a New Skin

1. Create a JSON file at `skins/{system}/{slug}.json` with required fields
2. Generate the `id` using `skin_schema.generate_id(source, downloadURL)`
3. Run `python3 scripts/validate_skin.py skins/{system}/{slug}.json` to validate
4. The catalog and static pages are regenerated automatically on merge

### Share tags

Every page's title, description, canonical, Open Graph and Twitter tags come from `scripts/share_meta.py` (`head_meta()`); `docs/index.html` and `docs/submit.html` carry the same block by hand. `tests/test_share_meta.py` checks every page type: required tags, canonical == `og:url`, `twitter:image` == `og:image`, and the image's real size matching its tags. Cards keep their text inside the centre 630×630 (`SAFE_WIDTH`) so square crops (WhatsApp, iMessage) still read.
