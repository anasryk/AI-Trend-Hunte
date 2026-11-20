import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Activity, BookOpenText, ChartNoAxesCombined, Database, LayoutDashboard, Layers3, Menu, Search, Sparkles, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { api } from "../services/api";
import { useResource } from "../hooks/useResource";

const navigation: { to: string; label: string; icon: LucideIcon; end?: boolean }[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/explorer", label: "Research explorer", icon: Search },
  { to: "/topics", label: "AI topics", icon: Layers3 },
  { to: "/trends", label: "Trend analysis", icon: ChartNoAxesCombined },
  { to: "/opportunities", label: "Opportunity finder", icon: Sparkles },
  { to: "/methodology", label: "Methodology", icon: BookOpenText },
];

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const health = useResource((signal) => api.health(signal), []);
  const location = useLocation();

  useEffect(() => setMenuOpen(false), [location.pathname]);
  useEffect(() => {
    const timer = window.setInterval(health.retry, 30_000);
    return () => window.clearInterval(timer);
  }, [health.retry]);

  const sidebar = <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
    <div className="brand"><div className="brand-mark"><Activity size={21} /></div><div><strong>Trend Hunter</strong><span>RESEARCH INTELLIGENCE</span></div>{menuOpen && <button className="icon-button mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close navigation"><X size={19} /></button>}</div>
    <div className="workspace-label">WORKSPACE</div>
    <nav className="nav-list" aria-label="Main navigation">
      {navigation.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}><Icon size={18} /><span>{label}</span></NavLink>)}
    </nav>
    <div className="sidebar-bottom">
      <div className="dataset-mini"><Database size={16} /><div><strong>{health.data?.paper_count?.toLocaleString() ?? "—"} papers</strong><span>arXiv research sample</span></div></div>
      <div className="sidebar-foot">AI Trend Hunter <span>v{health.data?.version ?? "—"}</span></div>
    </div>
  </aside>;

  return <div className="app-shell">
    {sidebar}
    {menuOpen && <button className="mobile-backdrop" onClick={() => setMenuOpen(false)} aria-label="Close navigation overlay" />}
    <main className="main-shell">
      <header className="topbar"><button className="icon-button mobile-menu" onClick={() => setMenuOpen(true)} aria-label="Open navigation"><Menu size={20} /></button><div className="breadcrumbs">Research workspace <span>/</span> <strong>{navigation.find((item) => item.to === location.pathname)?.label ?? "Research"}</strong></div><div className="topbar-right">
        {health.loading ? <span className="api-status checking"><i />Checking API</span> : health.error ? <button className="api-status offline" onClick={health.retry} title={health.error}><i />API unavailable · retry</button> : <button className={`api-status ${health.data?.dataset_ready ? "online" : "offline"}`} onClick={health.retry} title={health.data?.warnings.join(" ") || "Click to check API status"}><i />{health.data?.dataset_ready ? "API connected" : "Data unavailable · retry"}</button>}
        <div className="avatar">TH</div>
      </div></header>
      <div className="content"><Outlet /></div>
    </main>
  </div>;
}
