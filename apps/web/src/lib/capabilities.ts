// Device capability detection for the 3D quality profiles (docs/3D_SIMULATION_SPECIFICATION.md §9).
export type QualityProfile = "low" | "balanced" | "high";

export function hasWebGL2(): boolean {
  try {
    const c = document.createElement("canvas");
    const gl = c.getContext("webgl2");
    const ok = !!gl;
    gl?.getExtension("WEBGL_lose_context")?.loseContext();
    return ok;
  } catch {
    return false;
  }
}

export function initialProfile(): QualityProfile {
  const nav = navigator as Navigator & { deviceMemory?: number };
  const mem = nav.deviceMemory ?? 8;
  const cores = navigator.hardwareConcurrency ?? 8;
  return mem <= 4 || cores <= 4 ? "low" : "balanced";
}

export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;
}

export const PROFILE_SETTINGS: Record<QualityProfile, { pixelRatioCap: number; label: string }> = {
  low: { pixelRatioCap: 1.0, label: "Low-power" },
  balanced: { pixelRatioCap: 1.5, label: "Balanced" },
  high: { pixelRatioCap: 2.0, label: "High" },
};
