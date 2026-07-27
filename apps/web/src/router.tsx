import { Navigate, createRootRoute, createRoute, createRouter } from "@tanstack/react-router";
import { AppShell } from "./AppShell";
import { GridPage } from "./GridPage";

const rootRoute = createRootRoute({ component: AppShell });
const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: () => <Navigate to={window.matchMedia("(max-width: 768px)").matches ? "/overview" : "/timeline"} />,
});
const timelineRoute = createRoute({ getParentRoute: () => rootRoute, path: "/timeline", component: () => <GridPage orientation="timeline" /> });
const overviewRoute = createRoute({ getParentRoute: () => rootRoute, path: "/overview", component: () => <GridPage orientation="overview" /> });
const dashboardRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/dashboard",
  component: () => <section className="placeholder-panel"><p className="eyebrow">Milestone 2</p><h1>Dashboard</h1><p>Statistics and charts will build on the same server-backed entries.</p></section>,
});

const routeTree = rootRoute.addChildren([indexRoute, timelineRoute, overviewRoute, dashboardRoute]);
export const router = createRouter({ routeTree });

declare module "@tanstack/react-router" {
  interface Register { router: typeof router }
}
