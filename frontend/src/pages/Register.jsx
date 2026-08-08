import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", phone: "", ward: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register({ ...form, role: "citizen" });
      navigate("/my-complaints", { replace: true });
    } catch (err) {
      setError(err.response?.data?.error || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel center-form">
      <div className="eyebrow">Create account</div>
      <h1 className="page-title">Register as citizen</h1>
      <p className="page-sub">Officer and admin accounts are provisioned by the district (see seed.py).</p>

      {error && <div className="error-banner" style={{ marginBottom: 14 }}>{error}</div>}

      <form className="stack" onSubmit={handleSubmit}>
        <div>
          <label>Full name</label>
          <input required value={form.name} onChange={update("name")} />
        </div>
        <div>
          <label>Email</label>
          <input type="email" required value={form.email} onChange={update("email")} />
        </div>
        <div>
          <label>Phone</label>
          <input value={form.phone} onChange={update("phone")} />
        </div>
        <div>
          <label>Ward</label>
          <input value={form.ward} onChange={update("ward")} placeholder="e.g. Anna Nagar" />
        </div>
        <div>
          <label>Password</label>
          <input type="password" required minLength={6} value={form.password} onChange={update("password")} />
        </div>
        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Creating…" : "Create account"}
        </button>
      </form>

      <p style={{ marginTop: 18, fontSize: "0.85rem", color: "var(--fog)" }}>
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
