import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, Users, FileText, Receipt, HeartPulse, UploadCloud,
  Settings, LogOut, ChevronRight,
} from "lucide-react";
import { useAuth } from "../lib/auth";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/revenue-health", label: "Revenue Health", icon: HeartPulse },
  { to: "/proposals", label: "Proposals", icon: FileText },
  { to: "/invoices", label: "Invoices", icon: Receipt },
  { to: "/clients", label: "Clients", icon: Users },
  { to: "/upload", label: "Import Pipeline", icon: UploadCloud },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex">
      <aside className="w-64 shrink-0 border-r border-ink-border bg-ink-surface/60 flex flex-col">
        <div className="px-5 py-6 flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gold/15 border border-gold/30 flex items-center justify-center">
            <HeartPulse size={16} className="text-gold" />
          </div>
          <div>
            <div className="font-display text-lg leading-none text-paper">recoverAI</div>
            <div className="text-[10px] font-mono uppercase tracking-widest text-paper-dim mt-0.5">
              revenue recovery
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 space-y-0.5">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors group ${
                  isActive
                    ? "bg-gold/10 text-gold border border-gold/20"
                    : "text-paper-muted hover:text-paper hover:bg-ink-raised border border-transparent"
                }`
              }
            >
              <Icon size={16} />
              <span className="flex-1">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-ink-border">
          <div className="px-3 py-2 mb-1">
            <div className="text-sm text-paper truncate">{user?.company_name || "Your workspace"}</div>
            <div className="text-xs text-paper-dim truncate">{user?.email}</div>
          </div>
          <button
            onClick={() => { logout(); navigate("/login"); }}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-paper-muted hover:text-coral hover:bg-coral/10 transition-colors"
          >
            <LogOut size={15} /> Log out
          </button>
        </div>
      </aside>

      <main className="flex-1 min-w-0">
        <div className="max-w-6xl mx-auto px-8 py-8">{children}</div>
      </main>
    </div>
  );
}

export function Breadcrumb({ items }) {
  return (
    <div className="flex items-center gap-1.5 text-sm text-paper-dim mb-1">
      {items.map((item, i) => (
        <span key={i} className="flex items-center gap-1.5">
          {i > 0 && <ChevronRight size={12} />}
          <span className={i === items.length - 1 ? "text-paper-muted" : ""}>{item}</span>
        </span>
      ))}
    </div>
  );
}
