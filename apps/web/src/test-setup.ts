// Vitest setup: jsdom lacks matchMedia and WebGL; tests that need them stub explicitly.
// jsdom does not implement media playback; the landing's ambient background calls these.
for (const [name, value] of [
  ["play", () => Promise.resolve()],
  ["pause", () => undefined],
  ["load", () => undefined],
] as const) {
  Object.defineProperty(HTMLMediaElement.prototype, name, { configurable: true, writable: true, value });
}
if (!window.matchMedia) {
  window.matchMedia = ((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => undefined,
    removeListener: () => undefined,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
}
