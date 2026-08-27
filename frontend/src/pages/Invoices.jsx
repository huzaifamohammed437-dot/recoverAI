import { useEffect, useState } from "react";
import { Plus, X, Link2, Check } from "lucide-react";
import api, { fmtINR } from "../lib/api";
import { StatusPill, Loading, EmptyState } from "../components/ui";

export default function Invoices() {
  const [invoices, setInvoices] = useState(null);
  const [showNew, setShowNew] = useState(false);
  const [linkLoading, setLinkLoading] = useState("");

  const load = () => api.get("/api/invoices").then((r) => setInvoices(r.data));
  useEffect(() => { load(); }, []);

  const markPaid = async (id) => {
    await api.post(`/api/invoices/${id}/mark-paid`);
    load();
  };

  const genLink = async (id) => {
    setLinkLoading(id);
    try {
      await api.post(`/api/razorpay/payment-link/${id}`);
      load();
    } finally {
      setLinkLoading("");
    }
  };

  if (!invoices) return <Loading label="Loading invoices" />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <div className="label-eyebrow mb-2">Receivables</div>
          <h1 className="font-display text-3xl text-paper">Invoices</h1>
        </div>
        <button onClick={() => setShowNew(true)} className="btn-primary flex items-center gap-1.5">
          <Plus size={15} /> New invoice
        </button>
      </div>

      {invoices.length === 0 ? (
        <EmptyState title="No invoices yet" body="Add an invoice, or import your pipeline from a spreadsheet." />
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-paper-dim border-b border-ink-border">
                <th className="font-normal px-5 py-3">Invoice</th>
                <th className="font-normal px-5 py-3">Client</th>
                <th className="font-normal px-5 py-3">Amount</th>
                <th className="font-normal px-5 py-3">Due date</th>
                <th className="font-normal px-5 py-3">Status</th>
                <th className="font-normal px-5 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((i) => (
                <tr key={i.id} className="border-b border-ink-border last:border-0 hover:bg-ink-raised/50">
                  <td className="px-5 py-3.5 text-paper">{i.invoice_number || i.id.slice(0, 8)}</td>
                  <td className="px-5 py-3.5 text-paper-muted">{i.client_name}</td>
                  <td className="px-5 py-3.5 font-mono text-paper">{fmtINR(i.amount)}</td>
                  <td className="px-5 py-3.5 text-paper-muted">
                    {i.due_date} {i.status === "overdue" && <span className="text-coral">({i.days_overdue}d overdue)</span>}
                  </td>
                  <td className="px-5 py-3.5"><StatusPill status={i.status} /></td>
                  <td className="px-5 py-3.5">
                    {i.status !== "paid" && (
                      <div className="flex items-center gap-2">
                        <button onClick={() => markPaid(i.id)} className="text-xs text-mint hover:underline flex items-center gap-1">
                          <Check size={12} /> Mark paid
                        </button>
                        {i.payment_link ? (
                          <a href={i.payment_link} target="_blank" rel="noreferrer" className="text-xs text-gold hover:underline flex items-center gap-1">
                            <Link2 size={12} /> Link
                          </a>
                        ) : (
                          <button onClick={() => genLink(i.id)} disabled={linkLoading === i.id} className="text-xs text-paper-dim hover:text-gold flex items-center gap-1">
                            <Link2 size={12} /> {linkLoading === i.id ? "Generating…" : "Get payment link"}
                          </button>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showNew && <NewInvoiceModal onClose={() => setShowNew(false)} onCreated={load} />}
    </div>
  );
}

function NewInvoiceModal({ onClose, onCreated }) {
  const [clients, setClients] = useState([]);
  const [form, setForm] = useState({ client_id: "", invoice_number: "", amount: "", due_date: "" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => { api.get("/api/clients").then((r) => setClients(r.data)); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.client_id) { setError("Pick a client first."); return; }
    setSaving(true);
    try {
      await api.post("/api/invoices", { ...form, amount: Number(form.amount) || 0, due_date: form.due_date || undefined });
      onCreated();
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't save that invoice.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="card w-full max-w-md p-6">
        <div className="flex items-center justify-between mb-5">
          <h2 className="font-display text-xl text-paper">New invoice</h2>
          <button onClick={onClose} className="text-paper-dim hover:text-paper"><X size={18} /></button>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Client</label>
            <select required value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="w-full">
              <option value="">Select a client…</option>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Invoice number</label>
            <input value={form.invoice_number} onChange={(e) => setForm({ ...form, invoice_number: e.target.value })} placeholder="INV-1042" className="w-full" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Amount (₹)</label>
              <input type="number" min="0" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} placeholder="75000" className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Due date</label>
              <input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} className="w-full" />
            </div>
          </div>
          {error && <p className="text-sm text-coral">{error}</p>}
          <button type="submit" disabled={saving} className="btn-primary w-full">{saving ? "Saving…" : "Create invoice"}</button>
        </form>
      </div>
    </div>
  );
}
