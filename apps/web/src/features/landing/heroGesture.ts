// Pointer gesture helpers for the landing hero. Kept free of three.js so the landing route's initial bundle stays small
// (three.js loads only with the lazy 3D chunk).
export const DRAG_THRESHOLD_PX = 5;

export function isDrag(dx: number, dy: number, threshold = DRAG_THRESHOLD_PX): boolean {
  return Math.hypot(dx, dy) > threshold;
}
