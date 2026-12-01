// Route-level code splitting (ADR-004, B-3D-07): the VTK.js workspace and charts load only when needed. One retryable
// loader per screen, shared by the router and by the landing's ENTER KUAN prefetch.
import { retryable } from "../app/retryableImport";

export const loadOverview = retryable(() => import("./Overview"));
export const loadScenarios = retryable(() => import("./Scenarios"));
export const loadOptimization = retryable(() => import("./Optimization"));
export const loadCompare = retryable(() => import("./Compare"));
export const loadAquifer = retryable(() => import("./Aquifer"));
export const loadEvidence = retryable(() => import("./Evidence"));
