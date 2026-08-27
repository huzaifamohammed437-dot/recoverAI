import { useEffect, useState } from "react";
import { ShieldCheck, Download, Trash2, AlertTriangle } from "lucide-react";
import api from "../lib/api";
import { useAuth } from "../lib/auth";
import { useNavigate } from "react-router-dom";

export default function Settings() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [audit, setAudit] = useState(null);
  const [recent, setRecent] = useState([]);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get("/api/account/audit/verify").then((r) => setAudit(r.data));
    api.get("/api/account/audit/recent").then((r) => setRecent(r.data));
  }, []);

  const exportData = async () => {
    const res = await api.get("/api/account/export");
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "recoverai-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAccount = async () => {
    setBusy(true);
    try {
      await api.delete("/api/account");
      logout();
      navigate("/login");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-2xl">
      <div className="label-eyebrow mb-2">Workspace</div>
      <h1 className="font-display text-3xl text-paper mb-6">Settings</h1>

      <div className="card p-5 mb-5">
        <h2 className="font-display text-base text-paper mb-3">Account</h2>
        <div className="text-sm text-paper-muted mb-1">{user?.company_name}</div>
        <div className="text-sm text-paper-dim">{user?.email}</div>
      </div>

      <div className="card p-5 mb-5">
        <div className="flex items-center gap-2 mb-3">
          <ShieldCheck size={16} className="text-mint" />
          <h2 className="font-display text-base text-paper">Audit trail</h2>
        </div>
        {audit && (
          <div className="flex items-center gap-2 text-sm mb-4">
            {audit.valid ? (
              <span className="pill bg-mint/15 text-mint border border-mint/30">Chain verified · {audit.checked} entries</span>
            ) : (
              <span className="pill bg-coral/15 text-coral border border-coral/30">Chain broken at entry {audit.checked}</span>
            )}
          </div>
        )}
        <p className="text-xs text-paper-dim mb-4">
          Every AI draft, invoice change, and payment link is written to a hash-chained log —
          tamper with any historical row and the chain breaks from that point on.
        </p>
        <div className="space-y-1.5 max-h-48 overflow-y-auto">
          {recent.map((r, i) => (
            <div key={i} className="flex items-center justify-between text-xs text-paper-dim border-b border-ink-border last:border-0 pb-1.5 last:pb-0">
              <span>{r.action}</span>
              <span className="font-mono">{r.hash}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="card p-5 mb-5">
        <h2 className="font-display text-base text-paper mb-1">Export your data</h2>
        <p className="text-xs text-paper-dim mb-4">Download every client, proposal, invoice, and AI draft tied to your account as JSON.</p>
        <button onClick={exportData} className="btn-secondary flex items-center gap-1.5"><Download size={14} /> Export data</button>
      </div>

      <div className="card p-5 border-coral/30">
        <div className="flex items-center gap-2 mb-1">
          <AlertTriangle size={15} className="text-coral" />
          <h2 className="font-display text-base text-paper">Delete account</h2>
        </div>
        <p className="text-xs text-paper-dim mb-4">Permanently deletes your account and everything in it. This can't be undone.</p>
        {!confirmDelete ? (
          <button onClick={() => setConfirmDelete(true)} className="btn-secondary text-coral border-coral/30 flex items-center gap-1.5">
            <Trash2 size={14} /> Delete my account
          </button>
        ) : (
          <div className="flex items-center gap-2">
            <button onClick={deleteAccount} disabled={busy} className="bg-coral text-ink font-semibold rounded-lg px-4 py-2 text-sm hover:bg-coral-soft">
              {busy ? "Deleting…" : "Yes, permanently delete"}
            </button>
            <button onClick={() => setConfirmDelete(false)} className="btn-ghost">Cancel</button>
          </div>
        )}
      </div>
    </div>
  );
}
