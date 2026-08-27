import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { TrendingDown, TrendingUp, Receipt, ShieldCheck, Sparkles } from "lucide-react";
import api, { fmtINR } from "../lib/api";
import { useAuth } from "../lib/auth";
import { StatCard, Loading } from "../components/ui";
import Pulse from "../components/Pulse";

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.get("/api/dashboard").then((r) => setData(r.data));
    api.get("/api/dashboard/revenue-health").then((r) => setHealth(r.data));
  }, []);

  if (!data) return <Loading label="Reading your ledger" />;

  const firstName = user?.company_name?.split(" ")[0] || "there";

  return (
    <div>
      <div className="label-eyebrow mb-2">Good to see you, {firstName}</div>
      <h1 className="font-display text-3xl text-paper mb-1">Today's revenue pulse</h1>
      <p className="text-paper-muted mb-6 max-w-2xl">{data.morning_brief}</p>

      {health && (
        <div className="card p-5 mb-6 flex items-center gap-6">
          <div className="shrink-0">
            <div className="text-xs text-paper-dim mb-1">Revenue health</div>
            <div className="font-display text-4xl text-paper">{health.score}<span className="text-lg text-paper-dim">/100</span></div>
            <div className="text-xs text-gold mt-0.5">{health.label}</div>
          </div>
          <div className="flex-1 h-16">
            <Pulse score={health.score} height={64} className="w-full" stroke={health.score > 65 ? "#4ADE9B" : health.score > 40 ? "#E8A33D" : "#E85D4E"} />
          </div>
          <Link to="/revenue-health" className="btn-secondary shrink-0">View breakdown</Link>
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <StatCard label="Total pipeline" value={fmtINR(data.total_pipeline)} icon={TrendingUp} />
        <StatCard label="Revenue at risk" value={fmtINR(data.revenue_at_risk)} accent="text-coral" icon={TrendingDown}
          sub={`${data.cold_count} cold · ${data.dead_count} dead`} />
        <StatCard label="Overdue invoices" value={data.overdue_invoices_count} accent="text-coral" icon={Receipt}
          sub={fmtINR(data.overdue_invoices_amount)} />
        <StatCard label="Protected this week" value={fmtINR(data.protected_this_week)} accent="text-mint" icon={ShieldCheck} />
      </div>

      <div className="card p-5 mb-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-gold/15 border border-gold/30 flex items-center justify-center">
            <Sparkles size={16} className="text-gold" />
          </div>
          <div>
            <div className="text-sm text-paper">Estimated recoverable this month</div>
            <div className="text-xs text-paper-dim">Based on close likelihood across active pipeline + overdue invoices</div>
          </div>
        </div>
        <div className="font-display text-2xl text-gold">{fmtINR(data.estimated_recoverable)}</div>
      </div>

      {health?.actions?.length > 0 && (
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-lg text-paper">Do these today</h2>
            <Link to="/revenue-health" className="text-xs text-gold hover:underline">See all</Link>
          </div>
          <div className="space-y-2">
            {health.actions.slice(0, 3).map((a, i) => (
              <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-ink-raised">
                <div className="min-w-0">
                  <div className="text-sm text-paper truncate">{a.title}</div>
                  <div className="text-xs text-paper-dim">{a.reason}</div>
                </div>
                <div className="text-sm text-mint font-mono shrink-0 ml-4">{fmtINR(a.estimated_recovery)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
