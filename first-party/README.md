# First-party skins

Skins Provenance Emu publishes itself. Each folder holds the Format 2 source
(`skin.json`) and the archive the catalog entry downloads.

| Skin | System | Catalog entry |
|---|---|---|
| [Indigo](gamecube/indigo/) | GameCube | `skins/gamecube/indigo.json` |

## Rebuild an archive

The archive is the TypeScript baker's output for the `skin.json` beside it.
`link_health.py` re-bakes the source and hides the entry when `info.json`
differs, so rebuild after every edit to `skin.json`.

```sh
npm ci --prefix tools/skin2
out=$(mktemp -d)
node tools/skin2/bake.mjs first-party/gamecube/indigo/skin.json "$out"
cp "$out/skin-1.deltaskin" first-party/gamecube/indigo/indigo.deltaskin
```

Then set `fileSize` in the catalog entry to the new archive's size.
