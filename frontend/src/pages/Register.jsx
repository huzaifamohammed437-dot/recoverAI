import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { HeartPulse } from "lucide-react";
import { useAuth } from "../lib/auth";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(email, password, company);
      navigate("/upload");
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't create your account. Try a different email.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-2.5 justify-center mb-8">
          <div className="w-9 h-9 rounded-lg bg-gold/15 border border-gold/30 flex items-center justify-center">
            <HeartPulse size={18} className="text-gold" />
          </div>
          <span className="font-display text-2xl text-paper">recoverAI</span>
        </div>

        <div className="card p-7">
          <div className="label-eyebrow mb-2">Get started</div>
          <h1 className="font-display text-2xl text-paper mb-6">Start recovering revenue</h1>

          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Company name</label>
              <input required value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Acme Studio" className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Work email</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" className="w-full" />
            </div>
            <div>
              <label className="text-xs text-paper-muted mb-1.5 block">Password</label>
              <input type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 6 characters" className="w-full" />
            </div>
            {error && <p className="text-sm text-coral">{error}</p>}
            <button type="submit" disabled={loading} className="btn-primary w-full">
              {loading ? "Creating account…" : "Create account"}
            </button>
          </form>
        </div>

        <p className="text-sm text-paper-muted text-center mt-5">
          Already have an account? <Link to="/login" className="text-gold hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
