import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  BookOpenText,
  ChartNoAxesCombined,
  Compass,
  Database,
  LayoutDashboard,
  Layers3,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { api } from "../services/api";
import { useResource } from "../hooks/useResource";

const navigation: { to: string; label: string; icon: LucideIcon; end?: boolean }[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/career", label: "Career Intelligence", icon: Compass },
  { to: "/explorer", label: "Research Explorer", icon: Search },
  { to: "/topics", label: "AI Topics & Clusters", icon: Layers3 },
  { to: "/trends", label: "Trend Analysis", icon: ChartNoAxesCombined },
  { to: "/opportunities", label: "Opportunity Finder", icon: Sparkles },
  { to: "/methodology", label: "Methodology & Audits", icon: BookOpenText },
];

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem("ath_sidebar_collapsed") === "true";
    } catch {
      return false;
    }
  });

  const health = useResource((signal) => api.health(signal), []);
  const location = useLocation();

  useEffect(() => setMenuOpen(false), [location.pathname]);

  useEffect(() => {
    const timer = window.setInterval(health.retry, 30_000);
    return () => window.clearInterval(timer);
  }, [health.retry]);

  const toggleSidebar = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("ath_sidebar_collapsed", String(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  };

  const activeNav = navigation.find((item) =>
    item.end ? location.pathname === item.to : location.pathname.startsWith(item.to)
  );

  const sidebar = (
    <aside className={`sidebar ${collapsed ? "collapsed" : ""} ${menuOpen ? "open" : ""}`}>
      <div className="brand">
        <div className="brand-mark">
          <Activity size={22} />
        </div>
        <div className="brand-text">
          <strong>AI Trend Hunter</strong>
          <span>CAREER & RESEARCH AI</span>
        </div>
        <button
          className="sidebar-toggle-btn"
          onClick={toggleSidebar}
          title={collapsed ? "Expand sidebar (full view)" : "Collapse sidebar (compact view)"}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
        {menuOpen && (
          <button
            className="mobile-close"
            onClick={() => setMenuOpen(false)}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        )}
      </div>

      <div className="workspace-label">WORKSPACE</div>
      <nav className="nav-list" aria-label="Main navigation">
        {navigation.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            title={collapsed ? label : undefined}
            className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
          >
            <Icon size={19} className="flex-shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="dataset-mini" title="5,000 papers + 60 jobs">
          <Database size={18} className="flex-shrink-0" />
          <div>
            <strong>
              {health.data?.paper_count ? `${health.data.paper_count.toLocaleString()} Papers` : "5,000 Papers"}
            </strong>
            <span>arXiv + Job Market Pilot</span>
          </div>
        </div>
        <div className="sidebar-foot">
          <span>AI Trend Hunter v{health.data?.version ?? "1.0.0"}</span>
        </div>
      </div>
    </aside>
  );

  return (
    <div className="app-shell">
      {sidebar}
      {menuOpen && (
        <button
          className="mobile-backdrop"
          onClick={() => setMenuOpen(false)}
          aria-label="Close navigation overlay"
        />
      )}
      <main className={`main-shell ${collapsed ? "collapsed" : ""}`}>
        <header className="topbar">
          <div className="flex items-center gap-3">
            <button
              className="mobile-menu"
              onClick={() => setMenuOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </button>
            <div className="breadcrumbs">
              <span>Workspace</span>
              <span>/</span>
              <strong>{activeNav?.label ?? "Overview"}</strong>
            </div>
          </div>
          <div className="topbar-right">
            {health.loading ? (
              <span className="api-status checking">
                <i /> Checking API...
              </span>
            ) : health.error ? (
              <button className="api-status offline" onClick={health.retry} title={health.error}>
                <i /> API Disconnected · Click to Retry
              </button>
            ) : (
              <button
                className={`api-status ${health.data?.dataset_ready ? "online" : "offline"}`}
                onClick={health.retry}
                title={health.data?.warnings?.join(" ") || "Backend API connected"}
              >
                <i /> {health.data?.dataset_ready ? "API Connected · v1.0.0" : "Data Degraded · Retry"}
              </button>
            )}
            <div className="avatar" title="AI Trend Hunter User">
              TH
            </div>
          </div>
        </header>
        <div className="content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
