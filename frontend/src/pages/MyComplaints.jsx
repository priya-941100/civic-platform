import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { complaintsApi } from "../services/api";
import ComplaintCard from "../components/ComplaintCard.jsx";

export default function MyComplaints() {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await complaintsApi.list();
      setComplaints(data);
    } catch (err) {
      setError(err.response?.data?.error || "Could not load complaints");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const confirm = async (id, resolved) => {
    await complaintsApi.citizenConfirm(id, resolved);
    load();
  };

  return (
    <div>
      <div className="eyebrow">Your reports</div>
      <h1 className="page-title">My complaints</h1>
      <p className="page-sub">
        Track every step from report to closure. <Link to="/report">Report a new issue →</Link>
      </p>

      {error && <div className="error-banner">{error}</div>}
      {loading && <p style={{ color: "var(--fog)" }}>Loading…</p>}
      {!loading && complaints.length === 0 && <p style={{ color: "var(--fog)" }}>No complaints yet.</p>}

      <div className="grid">
        {complaints.map((c) => (
          <ComplaintCard key={c.id} complaint={c}>
            {c.status === "work_verified" && (
              <div style={{ display: "flex", gap: 10, marginTop: 6 }}>
                <span style={{ fontSize: "0.85rem", color: "var(--fog)" }}>Field team says it's fixed — is it?</span>
                <button className="btn" onClick={() => confirm(c.id, true)}>Yes, resolved</button>
                <button className="btn ghost" onClick={() => confirm(c.id, false)}>No, reopen</button>
              </div>
            )}
          </ComplaintCard>
        ))}
      </div>
    </div>
  );
}
