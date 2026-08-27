import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Sparkles, Copy, Check, MessageCircle, Mail, RotateCw } from "lucide-react";
import api, { fmtINR } from "../lib/api";
import { StatusPill, Loading } from "../components/ui";
import { Breadcrumb } from "../components/Layout";

export default function ProposalDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [proposal, setProposal] = useState(null);
  const [history, setHistory] = useState([]);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState("");

  const load = () => {
    api.get(`/api/proposals/${id}`).then((r) => setProposal(r.data));
    api.get(`/api/ai/followup/${id}/history`).then((r) => setHistory(r.data));
  };
  useEffect(() => { load(); }, [id]);

  const generate = async () => {
    setGenerating(true);
    try {
      await api.post(`/api/ai/followup/${id}`);
      load();
    } finally {
      setGenerating(false);
    }
  };

  const markContacted = async () => {
    await api.post(`/api/proposals/${id}/touch`);
    load();
  };

  const copy = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopied(key);
    setTimeout(() => setCopied(""), 1500);
  };

  if (!proposal) return <Loading label="Loading proposal" />;

  const latest = history[0];

  return (
    <div>
      <Breadcrumb items={["Proposals", proposal.title]} />
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="font-display text-3xl text-paper mb-2">{proposal.title}</h1>
          <div className="flex items-center gap-3 text-sm text-paper-muted">
            <span>{proposal.client_name}</span>
            <span>·</span>
            <span className="font-mono text-paper">{fmtINR(proposal.value)}</span>
            <span>·</span>
            <StatusPill status={proposal.status} />
          </div>
        </div>
        <button onClick={markContacted} className="btn-secondary text-xs">Mark as contacted today</button>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="card p-4">
          <div className="text-xs text-paper-dim mb-1">Silent for</div>
          <div className="font-display text-2xl text-paper">{proposal.days_silent}d</div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-paper-dim mb-1">Close likelihood</div>
          <div className="font-display text-2xl text-paper">{Math.round(proposal.close_likelihood * 100)}%</div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-paper-dim mb-1">Stage</div>
          <div className="font-display text-2xl text-paper capitalize">{proposal.stage}</div>
        </div>
      </div>

      <div className="card p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Sparkles size={16} className="text-gold" />
            <h2 className="font-display text-lg text-paper">AI follow-up</h2>
          </div>
          <button onClick={generate} disabled={generating} className="btn-primary flex items-center gap-1.5 text-xs">
            {generating ? <RotateCw size={13} className="animate-spin" /> : <Sparkles size={13} />}
            {generating ? "Drafting…" : latest ? "Regenerate" : "Draft follow-up"}
          </button>
        </div>

        {!latest ? (
          <p className="text-sm text-paper-muted py-6 text-center">
            No draft yet — click "Draft follow-up" to have recoverAI write a WhatsApp message and an email based on this deal's context.
          </p>
        ) : (
          <div className="space-y-4">
            {latest.is_mock && (
              <div className="text-xs text-gold bg-gold/10 border border-gold/20 rounded-lg px-3 py-2">
                Running in mock mode — add an ANTHROPIC_API_KEY to generate with a real model.
              </div>
            )}

            <div className="bg-ink-raised rounded-xl p-4">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-1.5 text-xs text-paper-muted">
                  <MessageCircle size={13} /> WhatsApp draft
                </div>
                <button onClick={() => copy(latest.whatsapp_draft, "wa")} className="text-xs text-paper-dim hover:text-gold flex items-center gap-1">
                  {copied === "wa" ? <Check size={12} /> : <Copy size={12} />} {copied === "wa" ? "Copied" : "Copy"}
                </button>
              </div>
              <p className="text-sm text-paper whitespace-pre-wrap">{latest.whatsapp_draft}</p>
            </div>

            <div className="bg-ink-raised rounded-xl p-4">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-1.5 text-xs text-paper-muted">
                  <Mail size={13} /> Email draft
                </div>
                <button onClick={() => copy(`${latest.email_subject}\n\n${latest.email_draft}`, "em")} className="text-xs text-paper-dim hover:text-gold flex items-center gap-1">
                  {copied === "em" ? <Check size={12} /> : <Copy size={12} />} {copied === "em" ? "Copied" : "Copy"}
                </button>
              </div>
              <div className="text-sm text-paper font-medium mb-1.5">{latest.email_subject}</div>
              <p className="text-sm text-paper-muted whitespace-pre-wrap">{latest.email_draft}</p>
            </div>

            <div className="flex items-center gap-3 text-[11px] text-paper-dim font-mono pt-1">
              <span>{latest.model_name}</span>
              <span>·</span>
              <span>{latest.prompt_version}</span>
              <span>·</span>
              <span>{latest.latency_ms}ms</span>
              <span>·</span>
              <span>{Math.round(latest.confidence * 100)}% confidence</span>
            </div>
          </div>
        )}
      </div>

      {history.length > 1 && (
        <div className="card p-6">
          <h3 className="font-display text-base text-paper mb-3">Draft history</h3>
          <div className="space-y-2">
            {history.slice(1).map((h) => (
              <div key={h.id} className="text-xs text-paper-dim border-b border-ink-border last:border-0 pb-2 last:pb-0">
                {new Date(h.created_at).toLocaleString()} · {h.model_name} · {Math.round(h.confidence * 100)}% confidence
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
