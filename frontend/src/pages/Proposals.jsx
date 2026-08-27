import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, X } from "lucide-react";
import api, { fmtINR } from "../lib/api";
import { StatusPill, Loading, EmptyState } from "../components/ui";

export default function Proposals() {
  const [proposals, setProposals] = useState(null);
  const [filter, setFilter] = useState("all");
  const [showNew, setShowNew] = useState(false);

  const load = () => api.get("/api/proposals").then((r) => setProposals(r.data));
  useEffect(() => { load(); }, []);

  if (!proposals) return <Loading label="Loading proposals" />;

  const filtered = filter === "all" ? proposals : proposals.filter((p) => p.status === filter);
  const counts = {
    all: proposals.length,
    active: proposals.filter((p) => p.status === "active").length,
    cold: proposals.filter((p) => p.status === "cold").length,
    dead: proposals.filter((p) => p.status === "dead").length,
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <div className="label-eyebrow mb-2">Pipeline</div>
          <h1 className="font-display text-3xl text-paper">Proposals</h1>
        </div>
        <button onClick={() => setShowNew(true)} className="btn-primary flex items-center gap-1.5">
          <Plus size={15} /> New proposal
        </button>
      </div>

      <div className="flex gap-2 mb-5">
        {["all", "active", "cold", "dead"].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`pill capitalize border ${filter === f ? "bg-gold/15 text-gold border-gold/30" : "bg-transparent text-paper-muted border-ink-border hover:text-paper"}`}
          >
            {f} <span className="ml-1 font-mono opacity-70">{counts[f]}</span>
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No proposals here"
          body="Nothing matches this filter yet. Try another status, or add your first proposal."
          action={<button onClick={() => setShowNew(true)} className="btn-primary">Add a proposal</button>}
        />
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-paper-dim border-b border-ink-border">
                <th className="font-normal px-5 py-3">Proposal</th>
                <th className="font-normal px-5 py-3">Client</th>
                <th className="font-normal px-5 py-3">Value</th>
                <th className="font-normal px-5 py-3">Silent for</th>
                <th className="font-normal px-5 py-3">Status</th>
                <th className="font-normal px-5 py-3">Likelihood</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr key={p.id} className="border-b border-ink-border last:border-0 hover:bg-ink-raised/50">
                  <td className="px-5 py-3.5">
                    <Link to={`/proposals/${p.id}`} className="text-paper hover:text-gold">{p.title}</Link>
                  </td>
                  <td className="px-5 py-3.5 text-paper-muted">{p.client_name}</td>
                  <td className="px-5 py-3.5 font-mono text-paper">{fmtINR(p.value)}</td>
                  <td className="px-5 py-3.5 text-paper-muted">{p.days_silent}d</td>
                  <td className="px-5 py-3.5"><StatusPill status={p.status} /></td>
                  <td className="px-5 py-3.5 text-paper-muted">{Math.round(p.close_likelihood * 100)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showNew && <NewProposalModal onClose={() => setShowNew(false)} onCreated={load} />}
    </div>
  );
}

function NewProposalModal({ onClose, onCreated }) {
  const [clients, setClients] = useState([]);
  const [form, setForm] = useState({ client_id: "", title: "", value: "", stage: "sent" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => { api.get("/api/clients").then((r) => setClients(r.data)); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.client_id) { setError("Pick a client first."); return; }
    setSaving(true);
    try {
      await api.post("/api/proposals", { ...form, value: Number(form.value) || 0 });
      onCreated();
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't save that proposal.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="card w-full max-w-md p-6">
        <div className="flex items-center justify-between mb-5">
          <h2 className="font-display text-xl text-paper">New proposal</h2>
          <button onClick={onClose} className="text-paper-dim hover:text-paper"><X size={18} /></button>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Client</label>
            <select required value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="w-full">
              <option value="">Select a client…</option>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            {clients.length === 0 && <p className="text-xs text-paper-dim mt-1">No clients yet — add one from the Clients page first.</p>}
          </div>
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Proposal title</label>
            <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Website Redesign" className="w-full" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Value (₹)</label>
              <input type="number" min="0" value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} placeholder="150000" className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Stage</label>
              <select value={form.stage} onChange={(e) => setForm({ ...form, stage: e.target.value })} className="w-full">
                <option value="draft">Draft</option>
                <option value="sent">Sent</option>
                <option value="negotiation">Negotiation</option>
              </select>
            </div>
          </div>
          {error && <p className="text-sm text-coral">{error}</p>}
          <button type="submit" disabled={saving} className="btn-primary w-full">{saving ? "Saving…" : "Create proposal"}</button>
        </form>
      </div>
    </div>
  );
}
