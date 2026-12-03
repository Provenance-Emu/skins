import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { aliases, nativeSize } from "../../tools/skin2/native-size.mjs";

const registry = JSON.parse(readFileSync(new URL("../../tools/skin2/system-native-resolutions.json", import.meta.url), "utf8"));

test("GameCube identifiers all resolve to the GameCube native size", () => {
  for (const gameType of ["com.provenance.gamecube", "public.aoshuang.game.ngc", "gc", "gcn", "GameCube"]) {
    assert.deepEqual(nativeSize(gameType), { width: 640, height: 480 }, gameType);
  }
});

test("every alias names a system the registry has", () => {
  for (const [alias, target] of aliases) {
    assert.ok(Object.hasOwn(registry, target), `${alias} -> ${target}`);
    assert.deepEqual(nativeSize(alias), registry[target], alias);
  }
});

test("registry keys match whatever their case, and unknown systems have no size", () => {
  assert.deepEqual(nativeSize("com.provenance.threeds"), registry.threeDS);
  assert.deepEqual(nativeSize("com.rileytestut.delta.game.gb"), registry.gb);
  assert.equal(nativeSize("com.provenance.dreamcast"), undefined);
  assert.equal(nativeSize("_comment"), undefined);
});
