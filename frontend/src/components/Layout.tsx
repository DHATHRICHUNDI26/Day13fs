import type { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const location = useLocation();

  return (
    <div className="app">
      <header className="app-header">
        <h1>SLA Tracking Dashboard</h1>
        <nav aria-label="Main navigation">
          <Link to="/tickets" aria-current={location.pathname.startsWith("/tickets") ? "page" : undefined}>
            Tickets
          </Link>
          <Link to="/dashboard" aria-current={location.pathname === "/dashboard" ? "page" : undefined}>
            Dashboard
          </Link>
        </nav>
      </header>
      <main>{children}</main>
    </div>
  );
}
