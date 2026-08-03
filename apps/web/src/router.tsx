import { Navigate, createRootRoute, createRoute, createRouter } from "@tanstack/react-router";
import { lazy, Suspense } from "react";
import { AppShell } from "./AppShell";
import { GridPage } from "./GridPage";
import { NotFound } from "./NotFound";
import { TodayPage } from "./TodayPage";

const DashboardPage = lazy(() => import("./DashboardPage").then((module) => ({ default: module.DashboardPage })));

const rootRoute = createRootRoute({ component: AppShell, notFoundComponent: NotFound });
const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: () => <Navigate to={window.matchMedia("(max-width: 768px)").matches ? "/today" : "/timeline"} />,
});
const todayRoute = createRoute({ getParentRoute: () => rootRoute, path: "/today", component: TodayPage });
const timelineRoute = createRoute({ getParentRoute: () => rootRoute, path: "/timeline", component: () => <GridPage orientation="timeline" /> });
const overviewRoute = createRoute({ getParentRoute: () => rootRoute, path: "/overview", component: () => <GridPage orientation="overview" /> });
const dashboardRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/dashboard",
  component: () => <Suspense fallback={<div className="loading-panel" role="status">Building insights…</div>}><DashboardPage /></Suspense>,
});

const routeTree = rootRoute.addChildren([indexRoute, todayRoute, timelineRoute, overviewRoute, dashboardRoute]);
export const router = createRouter({ routeTree });

declare module "@tanstack/react-router" {
  interface Register { router: typeof router }
}
