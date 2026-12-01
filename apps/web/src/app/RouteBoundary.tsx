// Lazy application screens with a KUAN-styled error boundary and a Retry that really re-requests a failed chunk
// (see retryableImport.ts), plus the router-level error page for anything that escapes a screen.
import { lazy, Suspense, useState, type ComponentType } from "react";
import { Link, useRouteError } from "react-router";

import { Button, Callout, Skeleton } from "../components/ui";
import { ErrorBoundary } from "./ErrorBoundary";
import { isChunkLoadError } from "./retryableImport";

type ScreenModule = { default: ComponentType };

function detail(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export function ScreenError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const chunk = isChunkLoadError(error);
  return (
    <div className="mx-auto max-w-xl py-6" data-screen-error={chunk ? "chunk" : "runtime"}>
      <Callout tone="danger" title={chunk ? "This screen could not be loaded" : "This screen stopped because of an error"}>
        <p>
          {chunk
            ? "Part of the KUAN application did not download, for example because the connection or the local server was interrupted. Your plans and data are not affected."
            : "Nothing was saved or changed by this error. Retry the screen; if it happens again, reload the page."}
        </p>
        <p className="mt-2 break-words font-mono text-xs">{detail(error)}</p>
        <Button size="sm" className="mt-3" onClick={onRetry}>
          Retry
        </Button>
      </Callout>
    </div>
  );
}

/** A lazily loaded screen: Suspense skeleton, error boundary, and Retry (new lazy instance + cache-busted re-import). */
export function lazyScreen(load: () => Promise<ScreenModule>): ComponentType {
  function LazyScreen() {
    const [attempt, setAttempt] = useState(0);
    const [Screen, setScreen] = useState(() => lazy(load));
    const retry = () => {
      setScreen(() => lazy(load)); // React.lazy keeps a rejected load forever, so a retry needs a fresh instance
      setAttempt((a) => a + 1);
    };
    return (
      <ErrorBoundary key={attempt} fallback={(error) => <ScreenError error={error} onRetry={retry} />}>
        <Suspense fallback={<Skeleton className="h-64" />}>
          <Screen />
        </Suspense>
      </ErrorBoundary>
    );
  }
  return LazyScreen;
}

/** Router `errorElement`: errors outside a screen boundary (shell, loaders). Retry reloads the page. */
export function RouteErrorPage() {
  const error = useRouteError();
  return (
    <div className="bg-app text-main min-h-svh">
      <div className="mx-auto max-w-xl px-6 py-16">
        <p className="font-display text-3xl tracking-tight">KUAN</p>
        <div className="mt-8">
          <Callout tone="danger" title={isChunkLoadError(error) ? "KUAN could not load this page" : "KUAN stopped because of an error"}>
            <p>Nothing was saved or changed by this error.</p>
            <p className="mt-2 break-words font-mono text-xs">{detail(error)}</p>
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <Button size="sm" onClick={() => window.location.reload()}>
                Retry
              </Button>
              <Link to="/" className="text-sm text-accent underline-offset-4 hover:underline">
                Back to the start page
              </Link>
            </div>
          </Callout>
        </div>
      </div>
    </div>
  );
}
