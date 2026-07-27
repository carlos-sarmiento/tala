import { Link, Outlet } from "@tanstack/react-router";

const destinations = [
  { to: "/overview", label: "Overview" },
  { to: "/timeline", label: "Timeline" },
  { to: "/dashboard", label: "Dashboard" },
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
            {destination.label.slice(0, 1)}
          </span>
          <span>{destination.label}</span>
        </Link>
      ))}
    </nav>
  );
}

export function AppShell() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <Link to="/" className="brand" aria-label="Tala home">
          <span className="brand-mark" aria-hidden="true">T</span>
          <span>Tala</span>
        </Link>
        <Navigation />
        <div className="sync-status"><span aria-hidden="true">●</span> Connected</div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
      <Navigation mobile />
    </div>
  );
}
