import { Inbox } from "lucide-react";

export function StatusPill({ status }) {
  const map = {
    active: "bg-mint/15 text-mint border border-mint/30",
    cold: "bg-gold/15 text-gold border border-gold/30",
    dead: "bg-coral/15 text-coral border border-coral/30",
    pending: "bg-mint/15 text-mint border border-mint/30",
    overdue: "bg-coral/15 text-coral border border-coral/30",
    paid: "bg-paper/10 text-paper-muted border border-ink-border",
    draft: "bg-paper/10 text-paper-muted border border-ink-border",
    sent: "bg-mint/15 text-mint border border-mint/30",
    negotiation: "bg-gold/15 text-gold border border-gold/30",
    won: "bg-mint/15 text-mint border border-mint/30",
    lost: "bg-coral/15 text-coral border border-coral/30",
  };
  return <span className={`pill ${map[status] || "bg-paper/10 text-paper-muted border border-ink-border"}`}>{status}</span>;
}

export function StatCard({ label, value, sub, accent = "text-paper", icon: Icon }) {
  return (
    <div className="card p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="label-eyebrow">{label}</span>
        {Icon && <Icon size={15} className="text-paper-dim" />}
      </div>
      <div className={`font-display text-3xl ${accent}`}>{value}</div>
      {sub && <div className="text-xs text-paper-dim mt-1.5">{sub}</div>}
    </div>
  );
}

export function EmptyState({ title, body, action }) {
  return (
    <div className="card p-12 flex flex-col items-center text-center">
      <div className="w-11 h-11 rounded-full bg-ink-raised flex items-center justify-center mb-4">
        <Inbox size={18} className="text-paper-dim" />
      </div>
      <div className="font-display text-lg text-paper mb-1.5">{title}</div>
      <p className="text-sm text-paper-muted max-w-sm mb-5">{body}</p>
      {action}
    </div>
  );
}

export function Loading({ label = "Loading" }) {
  return (
    <div className="flex items-center gap-2 text-sm text-paper-dim py-10 justify-center">
      <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse" />
      {label}…
    </div>
  );
}
