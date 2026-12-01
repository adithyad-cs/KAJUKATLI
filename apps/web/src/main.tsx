import "./styles/tokens.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Link, redirect, RouterProvider } from "react-router";

import { AppShell } from "./app/AppShell";
import { lazyScreen, RouteErrorPage } from "./app/RouteBoundary";
import Landing from "./routes/Landing";
import { loadAquifer, loadCompare, loadEvidence, loadOptimization, loadOverview, loadScenarios } from "./routes/loaders";

// Each screen has its own error boundary with a Retry that re-requests a failed chunk (app/RouteBoundary.tsx).
const Overview = lazyScreen(loadOverview);
const Scenarios = lazyScreen(loadScenarios);
const Optimization = lazyScreen(loadOptimization);
const Compare = lazyScreen(loadCompare);
const Aquifer = lazyScreen(loadAquifer);
const Evidence = lazyScreen(loadEvidence);

function NotFound() {
  return (
    <div className="mx-auto max-w-xl p-8">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2 text-muted">This route does not exist or belongs to a phase that is not implemented yet.</p>
      <Link to="/app/overview" className="mt-4 inline-block text-accent underline">
        Open the workspace overview
      </Link>
    </div>
  );
}

const router = createBrowserRouter([
  { path: "/", element: <Landing />, errorElement: <RouteErrorPage /> },
  {
    path: "/app",
    element: <AppShell />,
    errorElement: <RouteErrorPage />,
    children: [
      { index: true, loader: () => redirect("/app/overview") },
      { path: "overview", element: <Overview /> },
      { path: "scenarios", element: <Scenarios /> },
      { path: "optimization", element: <Optimization /> },
      { path: "compare", element: <Compare /> },
      { path: "aquifer", element: <Aquifer /> },
      { path: "evidence", element: <Evidence /> },
      { path: "*", element: <NotFound /> },
    ],
  },
  { path: "*", element: <NotFound /> },
]);

const queryClient = new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } } });

// Avoid layout shift from the display-font swap (CLS budget ≤ 0.1, AT-LP-09): render once the self-hosted fonts
// are available, but never wait longer than 800 ms.
const fontsReady = Promise.race([
  Promise.all([
    document.fonts.load('400 64px "Instrument Serif"'),
    document.fonts.load('italic 400 64px "Instrument Serif"'),
    document.fonts.load('400 16px "Instrument Sans Variable"'),
  ]),
  new Promise((resolve) => setTimeout(resolve, 800)),
]).catch(() => undefined);

void fontsReady.then(() =>
  createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </MotionConfig>
  </StrictMode>,
  ),
);
