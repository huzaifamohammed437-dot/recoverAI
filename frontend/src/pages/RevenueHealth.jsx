import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import api, { fmtINR } from "../lib/api";
import { Loading } from "../components/ui";
import Pulse from "../components/Pulse";

export default function RevenueHealth() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.get("/api/dashboard/revenue-health").then((r) => setHealth(r.data));
  }, []);

  if (!health) return <Loading label="Scoring your pipeline" />;

  const color = health.score > 65 ? "#4ADE9B" : health.score > 40 ? "#E8A33D" : "#E85D4E";
  const colorClass = health.score > 65 ? "text-mint" : health.score > 40 ? "text-gold" : "text-coral";

  return (
    <div>
      <div className="label-eyebrow mb-2">Revenue health</div>
      <h1 className="font-display text-3xl text-paper mb-6">How healthy is your pipeline, really</h1>

      <div className="card p-8 mb-6 text-center">
        <div className={`font-display text-7xl ${colorClass} mb-1`}>{health.score}</div>
        <div className="text-paper-muted mb-6">{health.label}</div>
        <Pulse score={health.score} height={90} className="w-full max-w-lg mx-auto" stroke={color} />
        <p className="text-xs text-paper-dim mt-4 max-w-md mx-auto">
          Calculated from how much pipeline value has gone cold or dead, and what share of
          invoiced revenue is overdue. Rule-based and explainable — not a black box.
        </p>
      </div>

      <h2 className="font-display text-lg text-paper mb-3">Do these today</h2>
      {health.actions.length === 0 ? (
        <div className="card p-8 text-center text-paper-muted text-sm">
          Nothing urgent right now — your pipeline is in good shape.
        </div>
      ) : (
        <div className="space-y-2">
          {health.actions.map((a, i) => (
            <Link
              key={i}
              to={a.entity_type === "proposal" ? `/proposals/${a.entity_id}` : `/invoices`}
              className="card p-4 flex items-center justify-between hover:border-gold/40 group"
            >
              <div className="flex items-center gap-4 min-w-0">
                <div className="w-7 h-7 rounded-full bg-ink-raised flex items-center justify-center text-xs font-mono text-paper-dim shrink-0">
                  {i + 1}
                </div>
                <div className="min-w-0">
                  <div className="text-sm text-paper truncate">{a.title}</div>
                  <div className="text-xs text-paper-dim">{a.reason}</div>
                </div>
              </div>
              <div className="flex items-center gap-4 shrink-0 ml-4">
                <div className="text-right">
                  <div className="text-sm text-mint font-mono">{fmtINR(a.estimated_recovery)}</div>
                  <div className="text-[11px] text-paper-dim">~{a.minutes_to_close} min</div>
                </div>
                <ArrowRight size={15} className="text-paper-dim group-hover:text-gold transition-colors" />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
