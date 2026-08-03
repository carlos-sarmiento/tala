import { Link } from "@tanstack/react-router";

export function NotFound() {
  return (
    <section className="placeholder-panel" role="alert">
      <h1>Page not found</h1>
      <p>That page doesn't exist. Head back to your habits for today.</p>
      <Link to="/today" className="primary-button">Go to Today</Link>
    </section>
  );
}
