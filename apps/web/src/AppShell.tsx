import { Link, Outlet } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { lazy, Suspense, useEffect, useState, useSyncExternalStore } from "react";
import { api } from "./api";

function subscribeOnline(callback: () => void) {
  window.addEventListener("online", callback);
  window.addEventListener("offline", callback);
  return () => {
    window.removeEventListener("online", callback);
    window.removeEventListener("offline", callback);
  };
}

function useOnline() {
  return useSyncExternalStore(
    subscribeOnline,
    () => navigator.onLine,
    () => true,
  );
}

const HabitManager = lazy(() => import("./HabitManager").then((module) => ({ default: module.HabitManager })));
const SettingsPanel = lazy(() => import("./SettingsPanel").then((module) => ({ default: module.SettingsPanel })));

const destinations = [
  { to: "/today", label: "Today", mark: "✓" },
  { to: "/overview", label: "Overview", mark: "O" },
  { to: "/timeline", label: "Timeline", mark: "T" },
  { to: "/dashboard", label: "Dashboard", mark: "D" },
] as const;

function Navigation({ mobile = false }: { mobile?: boolean }) {
  return (
    <nav className={mobile ? "bottom-nav" : "top-nav"} aria-label="Primary navigation">
      {destinations.map((destination) => (
        <Link
          key={destination.to}
          to={destination.to}
          activeProps={{ className: "active" }}
          className="nav-link"
        >
          <span aria-hidden="true" className="nav-mark">
            {destination.mark}
          </span>
          <span>{destination.label}</span>
        </Link>
      ))}
    </nav>
  );
}

export function AppShell() {
  const [managerOpen, setManagerOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context });
  const online = useOnline();
  const connected = online && !contextQuery.isError;
  useEffect(() => {
    document.documentElement.dataset.theme = contextQuery.data?.profile.theme ?? "system";
  }, [contextQuery.data?.profile.theme]);
  return (
    <div className="app-shell">
      <header className="app-header">
        <Link to="/" className="brand" aria-label="Tala home">
          <span className="brand-mark" aria-hidden="true">T</span>
          <span>Tala</span>
        </Link>
        <Navigation />
        <div className="header-actions"><button type="button" className="header-button" onClick={() => setManagerOpen(true)}>Habits</button><button type="button" className="icon-button" aria-label="Open settings" onClick={() => setSettingsOpen(true)}>⚙</button><div className={`sync-status${connected ? "" : " is-offline"}`} role="status"><span aria-hidden="true">●</span> {connected ? "Connected" : online ? "API error" : "Offline"}</div></div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
      <Navigation mobile />
      {managerOpen && <Suspense fallback={null}><HabitManager open onOpenChange={setManagerOpen} /></Suspense>}
      {settingsOpen && <Suspense fallback={null}><SettingsPanel open onOpenChange={setSettingsOpen} /></Suspense>}
    </div>
  );
}
