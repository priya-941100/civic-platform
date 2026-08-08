import { useState } from "react";
import { useNavigate, Link, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(email, password);
      const dest = location.state?.from?.pathname || (user.role === "citizen" ? "/my-complaints" : "/officer");
      navigate(dest, { replace: true });
    } catch (err) {
      setError(err.response?.data?.error || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel center-form">
      <div className="eyebrow">Sign in</div>
      <h1 className="page-title">Welcome back</h1>
      <p className="page-sub">Seed accounts: citizen@example.com / ravi.roads@example.com / admin@example.com, password "password123".</p>

      {error && <div className="error-banner" style={{ marginBottom: 14 }}>{error}</div>}

      <form className="stack" onSubmit={handleSubmit}>
        <div>
          <label>Email</label>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label>Password</label>
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p style={{ marginTop: 18, fontSize: "0.85rem", color: "var(--fog)" }}>
        New citizen? <Link to="/register">Register here</Link>
      </p>
    </div>
  );
}
