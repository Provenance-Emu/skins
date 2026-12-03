/* EmuSkins — skin format 2.0, feature names and input tables (docs/js/skin2/).

   Port of SkinKit's Skin2Features.swift. Feature names (section 1) are the unit of detection: a skin lists what
   it uses in `requires`; a reader that lacks one renders the baked classic skin instead. */

import type { Condition, Document, Layout, Node, Paint, Patch, Visibility } from "./model.js";
import { isAccessoryScreen, preorder, semanticInputsOf } from "./model.js";
import { SEMANTIC_FEATURE, semanticInput, TOGGLE_PANEL_INPUT } from "./capabilities.js";
import type { JSONValue } from "./json.js";
import { isObject } from "./json.js";

export const ALL_FEATURES: string[] = [
  "layout.anchors", "layout.stack", "layout.grid", "layout.repeat",
  "shapes.parametric", "shapes.path",
  "paint.gradients", "paint.image",
  "effects.shadow", "effects.blur", "effects.blend", "effects.ci",
  "materials", "text",
  "parts", "tokens", "themes", "variants", "states",
  "controls.dpad", "controls.thumbstick", "controls.touchSurface",
  "parts.std@2.0",
  "capabilities", "screens.accessory", "panels", "inputs.semantic", "parts.std@2.1",
  "parts.std@2.2",
  "controls.switch", "inputs.semantic@2.1", "parts.std@2.3",
];

/** The standard parts added in 2.1: a skin that uses one lists parts.std@2.1. */
export const STD_PARTS_21: ReadonlySet<string> = new Set(["std.vmu"]);

/** The standard parts added in 2.2: a skin that uses one lists parts.std@2.2. */
export const STD_PARTS_22: ReadonlySet<string> = new Set(["std.arcadeService"]);

/** The standard parts added in 2.3: a skin that uses one lists parts.std@2.3. */
export const STD_PARTS_23: ReadonlySet<string> = new Set(["std.consoleSwitches"]);

/** The features this TypeScript renderer draws. `effects.ci` is not here: Core Image entries are skipped, so a
    skin that lists it falls back to its bake. */
export const SUPPORTED_FEATURES: ReadonlySet<string> = new Set([
  "layout.anchors", "layout.stack", "layout.grid", "layout.repeat",
  "shapes.parametric", "shapes.path",
  "paint.gradients", "paint.image",
  "effects.shadow", "effects.blur", "effects.blend",
  "materials", "text",
  "parts", "parts.std@2.0", "tokens", "themes", "variants", "states",
  "controls.dpad", "controls.thumbstick", "controls.touchSurface",
  "capabilities", "screens.accessory", "panels", "inputs.semantic", "parts.std@2.1",
  "parts.std@2.2",
  "controls.switch", "inputs.semantic@2.1", "parts.std@2.3",
]);

/** True when this renderer draws every feature in `requires`. */
export function supports(requires: string[]): boolean {
  return requires.every((r) => SUPPORTED_FEATURES.has(r));
}

/** The features `source` uses. `documents` are its decoded forms (the base and each theme and variant), whose
    content may differ; the source supplies tokens, themes, parts and variants, which decoding removes. */
export function usedFeatures(source: JSONValue, documents: Document[]): Set<string> {
  const used = new Set<string>();
  if (isObject(source)) {
    for (const key of ["tokens", "themes", "variants"] as const) {
      const v = source[key];
      if (isObject(v) && Object.keys(v).length > 0) used.add(key);
    }
  }
  scanUses(source, used);
  for (const doc of documents) preorder(doc.root, (n) => scanNode(n, used));
  return used;
}

function scanUses(v: JSONValue, used: Set<string>): void {
  if (isObject(v)) {
    if (typeof v.use === "string") {
      used.add("parts");
      if (STD_PARTS_21.has(v.use)) used.add("parts.std@2.1");
      else if (STD_PARTS_22.has(v.use)) used.add("parts.std@2.2");
      else if (STD_PARTS_23.has(v.use)) used.add("parts.std@2.3");
      else if (v.use.startsWith("std.")) used.add("parts.std@2.0");
    }
    for (const value of Object.values(v)) scanUses(value, used);
  } else if (Array.isArray(v)) {
    for (const value of v) scanUses(value, used);
  }
}

function scanLayout(l: Layout | undefined, used: Set<string>): void {
  if (l?.anchor !== undefined || l?.offset !== undefined) used.add("layout.anchors");
}

function scanPaints(paints: Paint[], used: Set<string>): void {
  for (const p of paints) {
    if (p.type === "linear" || p.type === "radial" || p.type === "angular") used.add("paint.gradients");
    else if (p.type === "image") used.add("paint.image");
  }
}

function scanCondition(c: Condition | undefined, used: Set<string>): void {
  if (c?.has !== undefined) used.add("capabilities");
}

function scanVisibility(v: Visibility | undefined, used: Set<string>): void {
  if (v !== undefined && typeof v !== "boolean") scanCondition(v, used);
}

function scanPatch(p: Patch, used: Set<string>): void {
  scanVisibility(p.visible, used);
  scanLayout(p.layout, used);
  scanPaints(p.fills ?? [], used);
}

function scanNode(n: Node, used: Set<string>): void {
  scanLayout(n.layout, used);
  scanVisibility(n.visible, used);
  for (const w of n.when) { scanCondition(w.condition, used); scanPatch(w.patch, used); }
  if (n.stack) used.add("layout.stack");
  if (n.grid) used.add("layout.grid");
  if (n.repeat) used.add("layout.repeat");
  if (n.shape) used.add(n.shape.kind === "path" ? "shapes.path" : "shapes.parametric");
  scanPaints(n.fills, used);
  for (const e of n.effects) {
    used.add(({ shadow: "effects.shadow", blur: "effects.blur", blend: "effects.blend", ci: "effects.ci" } as const)[e.type]);
  }
  if (n.material) used.add("materials");
  if (n.type === "text") used.add("text");
  if (isAccessoryScreen(n)) used.add("screens.accessory");
  for (const name of semanticInputsOf(n)) used.add(semanticInput(name)?.feature ?? SEMANTIC_FEATURE);
  if (n.panel) {
    used.add("panels");
    if (n.panel.needs.length > 0) used.add("capabilities");
  }
  if (Object.keys(n.states).length > 0) {
    used.add("states");
    for (const s of Object.values(n.states)) for (const p of s.patch) scanPatch(p, used);
  }
  if (n.kind === "dpad") used.add("controls.dpad");
  else if (n.kind === "thumbstick") used.add("controls.thumbstick");
  else if (n.kind === "touchSurface") used.add("controls.touchSurface");
  else if (n.kind === "switch") used.add("controls.switch");
}

// ── Inputs per game type (6.1) ───────────────────────────────────────────

/** Inputs every game type accepts: directions, start/select. */
export const COMMON_INPUTS: ReadonlySet<string> = new Set(["up", "down", "left", "right", "start", "select"]);

/** `action` control inputs (the Provenance OverlayAction list that Delta understands, plus Provenance's own). */
export const ACTION_INPUTS: ReadonlySet<string> = new Set([
  "menu", "quickSave", "quickLoad", "fastForward", "toggleFastForward", "toggleAltRepresentations",
  "toggleKeyboard", "screenshot", "rewind", "pause", "reset", "restart", "keypad", "service",
  TOGGLE_PANEL_INPUT,
]);

/** `touchSurface` inputs. */
export const TOUCH_SURFACE_INPUTS: ReadonlySet<string> = new Set(["touchScreen", "pointer", "lightGun", "trackpad"]);

const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];

const SYSTEM_TABLE: Array<[string[], string[]]> = [
  [["nes", "fds", "famicom"], ["a", "b"]],
  [["snes", "sfc"], ["a", "b", "x", "y", "l", "r"]],
  [["gb", "gbc"], ["a", "b"]],
  [["gba"], ["a", "b", "l", "r"]],
  [["n64"], ["a", "b", "l", "r", "z", "cUp", "cDown", "cLeft", "cRight", "leftThumbstick", "analogStick"]],
  [["ds", "nds"], ["a", "b", "x", "y", "l", "r", "touchScreen"]],
  [["3ds"], ["a", "b", "x", "y", "l", "r", "zl", "zr", "home", "leftThumbstick", "rightThumbstick", "cStick", "touchScreen"]],
  [["genesis", "md", "megadrive", "segacd", "mcd", "megacd", "32x", "sega32x"], ["a", "b", "c", "x", "y", "z", "mode"]],
  [["ms", "mastersystem", "gg", "gamegear", "sg1000"], ["a", "b"]],
  [["saturn", "ss"], ["a", "b", "c", "x", "y", "z", "l", "r"]],
  [["psx", "ps1"], ["cross", "circle", "square", "triangle", "l1", "l2", "r1", "r2", "l3", "r3", "leftThumbstick", "rightThumbstick", "analog"]],
  [["psp"], ["cross", "circle", "square", "triangle", "l", "r", "leftThumbstick"]],
  [["dc", "dreamcast"], ["a", "b", "x", "y", "l", "r", "leftThumbstick"]],
  [["gamecube", "gc", "ngc", "gcn"], ["a", "b", "x", "y", "z", "l", "r", "leftThumbstick", "rightThumbstick", "cStick", "mic"]],
  [["wii"], ["a", "b", "one", "two", "plus", "minus", "home", "c", "z", "nunchukStick", "pointer", "x", "y", "l", "r", "zl", "zr", "leftThumbstick", "rightThumbstick"]],
  [["intellivision"], [...DIGITS, "clear", "enter", "topAction", "bottomLeftAction", "bottomRightAction"]],
  [["colecovision", "coleco"], [...DIGITS, "*", "#", "leftAction", "rightAction"]],
  // Atari consoles, by the names Provenance's skins use. Console switches are semantic (`console.*`).
  [["atari2600", "a2600", "2600"], ["fire", "fire1", "a", "b"]],
  [["atari7800", "a7800", "7800"], ["fire1", "fire2", "a", "b"]],
  [["atari5200", "a5200", "5200"], [...DIGITS, "fire1", "fire2", "a", "b", "*", "#"]],
];

const SYSTEMS: Map<string, Set<string>> = new Map(SYSTEM_TABLE.flatMap(([names, inputs]) => names.map((n) => [n, new Set(inputs)] as const)));

/** com.rileytestut.delta.game.snes → snes. */
export function normalizeGameType(gameType: string): string {
  const parts = gameType.toLowerCase().split(".").filter((s) => s.length > 0);
  const last = parts.length > 0 ? parts[parts.length - 1] : gameType.toLowerCase();
  return last.replace(/[-_ ]/g, "");
}

/** The inputs a game type accepts besides COMMON_INPUTS and ACTION_INPUTS, or undefined when the table doesn't
    know it. */
export function inputsForGameType(gameType: string): ReadonlySet<string> | undefined {
  return SYSTEMS.get(normalizeGameType(gameType));
}
