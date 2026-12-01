// Retryable dynamic import for lazily loaded screens.
//
// Browsers keep a failed `import()` in the module map under its URL, so calling the same import again can reject at
// once without a new request: a screen whose chunk failed once would stay broken until a full page reload. After a
// failure, the next attempt therefore re-imports the failed module URL with an `attempt` query parameter. That is a new
// module-map key, which forces a real request; static servers and the Vite dev server ignore the parameter.

const MODULE_URL = /((?:https?:)?\/\/[^\s'"]+?\.(?:m?js|tsx?|jsx?)(?:\?[^\s'"]*)?)(?=[\s'"]|$)/;

/** The same-origin module URL named in a dynamic-import failure, or null (Safari's message names none). */
export function failedModuleUrl(error: unknown): string | null {
  const m = MODULE_URL.exec(error instanceof Error ? error.message : String(error));
  if (!m?.[1]) return null;
  try {
    const url = new URL(m[1], window.location.href);
    if (url.origin !== window.location.origin) return null; // never import code from another origin
    url.searchParams.delete("attempt");
    return url.href;
  } catch {
    return null;
  }
}

export function isChunkLoadError(error: unknown): boolean {
  const msg = error instanceof Error ? `${error.name} ${error.message}` : String(error);
  return /dynamically imported module|Importing a module script failed|error loading dynamically imported module|ChunkLoadError|Unable to preload CSS/i.test(msg);
}

/**
 * Wrap a module factory such as `() => import("./Screen")`. A successful load is reused; after a failure the next call
 * re-requests the module (cache-busted when the failed URL is known, otherwise by calling the factory again).
 */
export function retryable<T>(factory: () => Promise<T>): () => Promise<T> {
  let loaded: Promise<T> | null = null;
  let failedUrl: string | null = null;
  let attempt = 0;
  return () => {
    if (loaded) return loaded;
    let pending: Promise<T>;
    if (failedUrl) {
      const url = new URL(failedUrl);
      attempt += 1;
      url.searchParams.set("attempt", String(attempt));
      pending = import(/* @vite-ignore */ url.href) as Promise<T>;
    } else {
      pending = factory();
    }
    return pending.then(
      (mod) => {
        loaded = Promise.resolve(mod);
        return mod;
      },
      (error: unknown) => {
        failedUrl = failedModuleUrl(error) ?? failedUrl;
        throw error;
      },
    );
  };
}
