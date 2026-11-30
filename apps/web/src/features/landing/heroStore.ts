// Shared state between the hero's WebGL scene and its DOM overlay (tooltip, panel, legend, labels).
import { create } from "zustand";

import type { QualityProfile } from "../../lib/capabilities";
import type { HeroObjectId } from "./heroData";
import type { HeroPhase } from "./heroTimeline";

export interface HoverState {
  id: HeroObjectId;
  clientX: number;
  clientY: number;
  at?: { x: number; y: number }; // engine coordinates (m) of the picked point, when the object has a surface
}

export type HeroCommand = "reset" | "zoomIn" | "zoomOut";

interface HeroStore {
  hover: HoverState | null;
  highlight: HeroObjectId | null; // from the legend (mouse or keyboard focus)
  selected: HeroObjectId | null;
  selectedAt: { x: number; y: number } | null;
  paused: boolean;
  phase: HeroPhase;
  quality: QualityProfile | null; // null until the landing sets the initial profile
  command: { type: HeroCommand; seq: number } | null;
  setHover: (h: HoverState | null) => void;
  setHighlight: (id: HeroObjectId | null) => void;
  select: (id: HeroObjectId | null, at?: { x: number; y: number } | null) => void;
  setPaused: (paused: boolean) => void;
  setPhase: (phase: HeroPhase) => void;
  setQuality: (q: QualityProfile) => void;
  send: (type: HeroCommand) => void;
  reset: (init: { paused: boolean; quality: QualityProfile; phase: HeroPhase }) => void;
}

export const useHero = create<HeroStore>((set) => ({
  hover: null,
  highlight: null,
  selected: null,
  selectedAt: null,
  paused: false,
  phase: "arrival",
  quality: null,
  command: null,
  setHover: (hover) => set({ hover }),
  setHighlight: (highlight) => set({ highlight }),
  select: (selected, at = null) => set({ selected, selectedAt: at ?? null }),
  setPaused: (paused) => set({ paused }),
  setPhase: (phase) => set({ phase }),
  setQuality: (quality) => set({ quality }),
  send: (type) => set((s) => ({ command: { type, seq: (s.command?.seq ?? 0) + 1 } })),
  reset: ({ paused, quality, phase }) =>
    set({ hover: null, highlight: null, selected: null, selectedAt: null, paused, quality, phase, command: null }),
}));

/** DOM label elements keyed by anchor (registered by the overlay, positioned by the frame loop). */
export class LabelRegistry {
  private readonly map = new Map<string, HTMLElement>();
  register(key: string, el: HTMLElement | null) {
    if (el) this.map.set(key, el);
    else this.map.delete(key);
  }
  get(key: string): HTMLElement | undefined {
    return this.map.get(key);
  }
}
