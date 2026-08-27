import { useRef, useState } from "react";
import { UploadCloud, ArrowRight, Check, FileSpreadsheet } from "lucide-react";
import api, { fmtINR } from "../lib/api";

const FIELD_LABELS = {
  client_name: "Client name", contact_name: "Contact name", email: "Email", phone: "Phone",
  proposal_title: "Proposal title", value: "Deal value", stage: "Stage",
  sent_date: "Sent date", last_contact_date: "Last contact date",
  invoice_number: "Invoice number", due_date: "Due date",
};

export default function UploadPage() {
  const [preview, setPreview] = useState(null);
  const [mapping, setMapping] = useState({});
  const [entity, setEntity] = useState("proposals");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const inputRef = useRef();

  const onFile = async (file) => {
    if (!file) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await api.post("/api/upload/preview", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setPreview(res.data);
      const m = {};
      res.data.suggested_mapping.forEach((s) => { if (s.source_column) m[s.target_field] = s.source_column; });
      setMapping(m);
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't read that file. Try a CSV or XLSX export.");
    } finally {
      setLoading(false);
    }
  };

  const commit = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.post("/api/upload/commit", { upload_id: preview.upload_id, mapping, entity });
      setResult(res.data.created);
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't import that file.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="label-eyebrow mb-2">Import</div>
      <h1 className="font-display text-3xl text-paper mb-1">Bring in your pipeline</h1>
      <p className="text-paper-muted mb-6 max-w-xl">
        Drop in a CSV or Excel export from wherever you track deals — recoverAI matches
        the columns automatically, and you confirm before anything's saved.
      </p>

      {!preview && (
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => { e.preventDefault(); onFile(e.dataTransfer.files?.[0]); }}
          onClick={() => inputRef.current?.click()}
          className="card border-dashed p-14 flex flex-col items-center text-center cursor-pointer hover:border-gold/40"
        >
          <div className="w-12 h-12 rounded-full bg-gold/15 border border-gold/30 flex items-center justify-center mb-4">
            <UploadCloud size={20} className="text-gold" />
          </div>
          <div className="font-display text-lg text-paper mb-1">{loading ? "Reading your file…" : "Drop a CSV or XLSX file"}</div>
          <p className="text-sm text-paper-dim">or click to browse</p>
          <input ref={inputRef} type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={(e) => onFile(e.target.files?.[0])} />
        </div>
      )}

      {error && <p className="text-sm text-coral mt-3">{error}</p>}

      {preview && !result && (
        <div className="space-y-5">
          <div className="grid grid-cols-3 gap-4">
            <div className="card p-4">
              <div className="text-xs text-paper-dim mb-1">Rows found</div>
              <div className="font-display text-2xl text-paper">{preview.row_count}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-paper-dim mb-1">Detected pipeline value</div>
              <div className="font-display text-2xl text-gold">{fmtINR(preview.detected_pipeline_value)}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-paper-dim mb-1">Already-silent deals</div>
              <div className="font-display text-2xl text-coral">{preview.detected_silent_deals}</div>
            </div>
          </div>

          <div className="card p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <FileSpreadsheet size={15} className="text-paper-dim" />
                <h2 className="font-display text-base text-paper">Confirm column mapping</h2>
              </div>
              <select value={entity} onChange={(e) => setEntity(e.target.value)} className="text-xs">
                <option value="proposals">Import as proposals</option>
                <option value="invoices">Import as invoices</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-x-6 gap-y-3">
              {Object.entries(FIELD_LABELS).map(([field, label]) => (
                <div key={field} className="flex items-center gap-3">
                  <label className="text-xs text-paper-muted w-32 shrink-0">{label}</label>
                  <select
                    value={mapping[field] || ""}
                    onChange={(e) => setMapping({ ...mapping, [field]: e.target.value || undefined })}
                    className="flex-1 text-xs"
                  >
                    <option value="">— not mapped —</option>
                    {preview.columns.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
              ))}
            </div>
          </div>

          <div className="card p-5 overflow-x-auto">
            <div className="text-xs text-paper-dim mb-3">Preview (first {preview.sample_rows.length} rows)</div>
            <table className="text-xs w-full">
              <thead>
                <tr className="text-paper-dim text-left">
                  {preview.columns.map((c) => <th key={c} className="pr-4 pb-2 font-normal whitespace-nowrap">{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {preview.sample_rows.map((row, i) => (
                  <tr key={i} className="text-paper-muted border-t border-ink-border">
                    {preview.columns.map((c) => <td key={c} className="pr-4 py-1.5 whitespace-nowrap">{row[c]}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center gap-3">
            <button onClick={commit} disabled={loading} className="btn-primary flex items-center gap-1.5">
              {loading ? "Importing…" : "Import now"} <ArrowRight size={14} />
            </button>
            <button onClick={() => setPreview(null)} className="btn-ghost">Start over</button>
          </div>
        </div>
      )}

      {result && (
        <div className="card p-8 text-center">
          <div className="w-11 h-11 rounded-full bg-mint/15 border border-mint/30 flex items-center justify-center mx-auto mb-4">
            <Check size={18} className="text-mint" />
          </div>
          <div className="font-display text-xl text-paper mb-2">Imported</div>
          <p className="text-sm text-paper-muted mb-1">
            {result.clients} client(s), {result.proposals} proposal(s), {result.invoices} invoice(s) added.
          </p>
          <div className="flex items-center gap-3 justify-center mt-5">
            <a href="/proposals" className="btn-primary">View proposals</a>
            <button onClick={() => { setPreview(null); setResult(null); }} className="btn-secondary">Import another file</button>
          </div>
        </div>
      )}
    </div>
  );
}
