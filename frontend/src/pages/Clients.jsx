import { useEffect, useState } from "react";
import { Plus, X, Mail, Phone } from "lucide-react";
import api from "../lib/api";
import { Loading, EmptyState } from "../components/ui";

export default function Clients() {
  const [clients, setClients] = useState(null);
  const [showNew, setShowNew] = useState(false);

  const load = () => api.get("/api/clients").then((r) => setClients(r.data));
  useEffect(() => { load(); }, []);

  if (!clients) return <Loading label="Loading clients" />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <div className="label-eyebrow mb-2">Relationships</div>
          <h1 className="font-display text-3xl text-paper">Clients</h1>
        </div>
        <button onClick={() => setShowNew(true)} className="btn-primary flex items-center gap-1.5">
          <Plus size={15} /> New client
        </button>
      </div>

      {clients.length === 0 ? (
        <EmptyState title="No clients yet" body="Add your first client, or import a spreadsheet of your pipeline." />
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {clients.map((c) => (
            <div key={c.id} className="card p-5">
              <div className="font-display text-lg text-paper mb-1">{c.name}</div>
              {c.contact_name && <div className="text-sm text-paper-muted mb-3">{c.contact_name}</div>}
              <div className="space-y-1 text-xs text-paper-dim">
                {c.email && <div className="flex items-center gap-1.5"><Mail size={11} /> {c.email}</div>}
                {c.phone && <div className="flex items-center gap-1.5"><Phone size={11} /> {c.phone}</div>}
              </div>
            </div>
          ))}
        </div>
      )}

      {showNew && <NewClientModal onClose={() => setShowNew(false)} onCreated={load} />}
    </div>
  );
}

function NewClientModal({ onClose, onCreated }) {
  const [form, setForm] = useState({ name: "", contact_name: "", email: "", phone: "" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await api.post("/api/clients", form);
      onCreated();
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't save that client.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="card w-full max-w-md p-6">
        <div className="flex items-center justify-between mb-5">
          <h2 className="font-display text-xl text-paper">New client</h2>
          <button onClick={onClose} className="text-paper-dim hover:text-paper"><X size={18} /></button>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Company name</label>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full" />
          </div>
          <div>
            <label className="text-xs text-paper-muted mb-1.5 block">Contact name</label>
            <input value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} className="w-full" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Email</label>
              <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Phone</label>
              <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full" />
            </div>
          </div>
          {error && <p className="text-sm text-coral">{error}</p>}
          <button type="submit" disabled={saving} className="btn-primary w-full">{saving ? "Saving…" : "Add client"}</button>
        </form>
      </div>
    </div>
  );
}
