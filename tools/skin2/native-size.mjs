import { readFile } from "node:fs/promises";
import { normalizeGameType } from "../../docs/js/skin2/features.js";

const registry = JSON.parse(await readFile(new URL("./system-native-resolutions.json", import.meta.url), "utf8"));
const keys = new Map(Object.keys(registry).filter((key) => !key.startsWith("_")).map((key) => [key.toLowerCase(), key]));
/** Other names a game type's last segment goes by, each mapped to a registry key. */
export const aliases = new Map(Object.entries({
  ds: "nds", ps1: "psx", md: "genesis", megadrive: "genesis",
  gc: "gamecube", ngc: "gamecube", gcn: "gamecube", sfc: "snes",
}));

export function nativeSize(gameType) {
  const key = normalizeGameType(gameType);
  // Aliases go through `keys` as well, so a target is matched whatever its case in the registry.
  return registry[keys.get((aliases.get(key) ?? key).toLowerCase())];
}
