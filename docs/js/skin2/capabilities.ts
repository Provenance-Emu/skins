/* EmuSkins — skin format 2.0, capabilities, panels and semantic inputs (docs/js/skin2/).

   Port of SkinKit's Skin2Capabilities.swift, Skin2Panel.swift (constants) and Skin2SemanticInputs.swift. A
   capability is what the app and the running game can supply right now (a memory unit's picture, a wired coin
   input); it reaches a skin through the environment and the `has` condition. The registries are closed: a skin
   cannot invent a name. */

/** The pictures an app may supply to an accessory screen, by source name. */
export const PICTURE_SOURCES: readonly string[] = ["vmu.p1", "vmu.p2", "vmu.p3", "vmu.p4"];

/** Width / height of each picture source: an accessory screen without an `aspect` takes it. */
export const NATIVE_ASPECT: Readonly<Record<string, number>> = Object.fromEntries(PICTURE_SOURCES.map((s) => [s, 48 / 32]));

/** The most accessory screens a skin may have. */
export const MAX_ACCESSORY_SCREENS = 4;

/** The capability for a picture source: vmu.p1 → picture.vmu.p1. */
export const pictureCapability = (source: string): string => `picture.${source}`;
/** The capability for a semantic input: arcade.coin1 → input.arcade.coin1. */
export const inputCapability = (name: string): string => `input.${name}`;

export interface SemanticInput {
  name: string;
  kind: "momentary" | "twoPosition";
  /** English label, for a control that has none of its own. */
  label: string;
  /** The format feature a skin lists in `requires` (or `optional`) to use the name. */
  feature: string;
  /** A two-position input's English position names: the `on` position (the app reports `true`) and the other. */
  positions?: { on: string; off: string };
}

/** The feature of the first registry rows. */
export const SEMANTIC_FEATURE = "inputs.semantic";
/** The feature of the console keys added with the console switches (`console.pause`, `console.start`). */
export const SEMANTIC_FEATURE_21 = "inputs.semantic@2.1";

/** Inputs that are not controller buttons, by dotted name. A control with one is present only while the app has
    input.<name>. Two-position inputs go on a `switch` control, which draws the position the app reports. */
export const SEMANTIC_INPUTS: readonly SemanticInput[] = [
  { name: "arcade.coin1", kind: "momentary", label: "Coin 1", feature: SEMANTIC_FEATURE },
  { name: "arcade.coin2", kind: "momentary", label: "Coin 2", feature: SEMANTIC_FEATURE },
  { name: "arcade.service", kind: "momentary", label: "Service", feature: SEMANTIC_FEATURE },
  { name: "arcade.test", kind: "momentary", label: "Test", feature: SEMANTIC_FEATURE },
  { name: "console.reset", kind: "momentary", label: "Reset", feature: SEMANTIC_FEATURE },
  { name: "console.select", kind: "momentary", label: "Select", feature: SEMANTIC_FEATURE },
  { name: "console.pause", kind: "momentary", label: "Pause", feature: SEMANTIC_FEATURE_21 },
  { name: "console.start", kind: "momentary", label: "Start", feature: SEMANTIC_FEATURE_21 },
  { name: "console.difficulty.left", kind: "twoPosition", label: "Left Difficulty", feature: SEMANTIC_FEATURE, positions: { on: "A", off: "B" } },
  { name: "console.difficulty.right", kind: "twoPosition", label: "Right Difficulty", feature: SEMANTIC_FEATURE, positions: { on: "A", off: "B" } },
  { name: "console.tvType", kind: "twoPosition", label: "TV Type", feature: SEMANTIC_FEATURE, positions: { on: "Color", off: "Black and White" } },
  { name: "vmu.a", kind: "momentary", label: "Memory Unit A", feature: SEMANTIC_FEATURE },
  { name: "vmu.b", kind: "momentary", label: "Memory Unit B", feature: SEMANTIC_FEATURE },
  { name: "vmu.mode", kind: "momentary", label: "Memory Unit Mode", feature: SEMANTIC_FEATURE },
  { name: "vmu.sleep", kind: "momentary", label: "Memory Unit Sleep", feature: SEMANTIC_FEATURE },
  { name: "vmu.up", kind: "momentary", label: "Memory Unit Up", feature: SEMANTIC_FEATURE },
  { name: "vmu.down", kind: "momentary", label: "Memory Unit Down", feature: SEMANTIC_FEATURE },
  { name: "vmu.left", kind: "momentary", label: "Memory Unit Left", feature: SEMANTIC_FEATURE },
  { name: "vmu.right", kind: "momentary", label: "Memory Unit Right", feature: SEMANTIC_FEATURE },
];

export const semanticInput = (name: string): SemanticInput | undefined => SEMANTIC_INPUTS.find((e) => e.name === name);
/** A dotted name is a semantic input; classic input names have no dot. */
export const isSemanticInput = (input: string): boolean => input.includes(".");

export function isKnownCapability(capability: string): boolean {
  if (capability.startsWith("picture.")) return PICTURE_SOURCES.includes(capability.slice("picture.".length));
  if (capability.startsWith("input.")) return semanticInput(capability.slice("input.".length)) !== undefined;
  return false;
}

// ── Panels ───────────────────────────────────────────────────────────────

export const MAX_PANELS = 6;
export const MAX_PANEL_NAME_LENGTH = 64;
/** A panel name sits inside a flag (panel.<name>.open), so it has no dots. */
export const PANEL_NAME_PATTERN = /^[A-Za-z_][A-Za-z0-9_-]*$/;
export const PANEL_HANDLE_PATTERN = /^#[A-Za-z_][A-Za-z0-9_.-]*$/;
/** Flags with this prefix belong to the skin view; an app may not supply them. */
export const PANEL_FLAG_PREFIX = "panel.";
/** The app action a shelf's handle sends. The skin view takes it; it never reaches the app. */
export const TOGGLE_PANEL_INPUT = "togglePanel";
/** The flag that is on while the shelf named `name` is open. */
export const panelOpenFlag = (name: string): string => `${PANEL_FLAG_PREFIX}${name}.open`;
