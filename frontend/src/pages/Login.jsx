import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { HeartPulse } from "lucide-react";
import { useAuth } from "../lib/auth";
import Pulse from "../components/Pulse";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("founder@recoverai.dev");
  const [password, setPassword] = useState("recoverAI@2026");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't sign you in. Check your details and try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 relative overflow-hidden">
      <div className="absolute inset-x-0 top-1/3 opacity-30 pointer-events-none">
        <Pulse score={62} height={120} className="w-full" />
      </div>

      <div className="w-full max-w-sm relative">
        <div className="flex items-center gap-2.5 justify-center mb-8">
          <div className="w-9 h-9 rounded-lg bg-gold/15 border border-gold/30 flex items-center justify-center">
            <HeartPulse size={18} className="text-gold" />
          </div>
          <span className="font-display text-2xl text-paper">recoverAI</span>
        </div>

        <div className="card p-7">
          <div className="label-eyebrow mb-2">Welcome back</div>
          <h1 className="font-display text-2xl text-paper mb-6">Sign in to your ledger</h1>

          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Email</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Password</label>
              <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="w-full" />
            </div>
            {error && <p className="text-sm text-coral">{error}</p>}
            <button type="submit" disabled={loading} className="btn-primary w-full">
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </form>

          <p className="text-xs text-paper-dim mt-4 text-center">
            Demo account is pre-filled — just hit Sign in.
          </p>
        </div>

        <p className="text-sm text-paper-muted text-center mt-5">
          New here? <Link to="/register" className="text-gold hover:underline">Create an account</Link>
        </p>
      </div>
    </div>
  );
}
