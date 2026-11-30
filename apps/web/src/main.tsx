import "./styles/tokens.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { lazy, StrictMode, Suspense, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Link, redirect, RouterProvider } from "react-router";

import { AppShell } from "./app/AppShell";
import { Skeleton } from "./components/ui";
import Landing from "./routes/Landing";

// Route-level code splitting: the VTK.js workspace and charts load only when needed (ADR-004, B-3D-07).
const Overview = lazy(() => import("./routes/Overview"));
const Scenarios = lazy(() => import("./routes/Scenarios"));
const Optimization = lazy(() => import("./routes/Optimization"));
const Compare = lazy(() => import("./routes/Compare"));
const Aquifer = lazy(() => import("./routes/Aquifer"));

function Lazy({ children }: { children: ReactNode }) {
  return <Suspense fallback={<Skeleton className="h-64" />}>{children}</Suspense>;
}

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
  { path: "/", element: <Landing /> },
  {
    path: "/app",
    element: <AppShell />,
    children: [
      { index: true, loader: () => redirect("/app/overview") },
      { path: "overview", element: <Lazy><Overview /></Lazy> },
      { path: "scenarios", element: <Lazy><Scenarios /></Lazy> },
      { path: "optimization", element: <Lazy><Optimization /></Lazy> },
      { path: "compare", element: <Lazy><Compare /></Lazy> },
      { path: "aquifer", element: <Lazy><Aquifer /></Lazy> },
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
