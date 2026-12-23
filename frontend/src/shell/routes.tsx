/**
 * Router — three sibling surfaces:
 *   • "/" (Ship Bridge): zero-scroll 5-station live command deck (with /bridge alias).
 *   • PublicLayout (marketing / public): /landing, /legal, /evidence, /company.
 *   • ShellLayout (deep-inspection catalog): /catalog + every nav surface at its
 *     existing URL so deep links and legacy bookmarks keep working.
 * Every page is lazy-loaded so each surface is its own chunk.
 */

import { Suspense, lazy } from "react";
import { createBrowserRouter, Navigate } from "react-router-dom";
import ShellLayout from "./ShellLayout";
import PublicLayout from "./PublicLayout";
import BridgeHome from "./BridgeHome";
import { PageSkeleton, RouteErrorBoundary } from "./Page";
import { AuthGate } from "@/components/AuthGate";
import { ALL_NAV_ITEMS } from "./nav";

const LandingPage = lazy(() => import("./pages/LandingPage"));
const LegalPage = lazy(() => import("./pages/LegalPage"));
const EvidencePage = lazy(() => import("./pages/EvidencePage"));
const CompanyPage = lazy(() => import("./pages/CompanyPage"));

const ROUTER_BASENAME =
  typeof window !== "undefined" &&
  (window.location.pathname === "/app" || window.location.pathname.startsWith("/app/"))
    ? "/app"
    : "/";

export const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <AuthGate>
        <RouteErrorBoundary name="Ship Bridge">
          <Suspense fallback={<PageSkeleton />}>
            <BridgeHome />
          </Suspense>
        </RouteErrorBoundary>
      </AuthGate>
    ),
  },
  {
    path: "/bridge",
    element: <Navigate to="/" replace />,
  },
  {
    element: <PublicLayout />,
    children: [
      { path: "landing", element: <LandingPage /> },
      { path: "legal", element: <LegalPage /> },
      { path: "evidence", element: <EvidencePage /> },
      { path: "company", element: <CompanyPage /> },
    ],
  },
  {
    // The catalog shell is auth-gated (a no-op unless VITE_REQUIRE_AUTH=1);
    // the public PublicLayout subtree above stays open in every build.
    element: (
      <AuthGate>
        <ShellLayout />
      </AuthGate>
    ),
    children: ALL_NAV_ITEMS.filter((item) => item.path !== "/").map((item) => ({
      path: item.path.replace(/^\//, ""),
      element: <item.Component />,
    })),
  },
  { path: "*", element: <Navigate to="/" replace /> },
], { basename: ROUTER_BASENAME });
