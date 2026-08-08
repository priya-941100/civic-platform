import { useEffect, useState } from "react";
import { dashboardApi } from "../services/api";

export default function CommandCenter() {
  const [snapshot, setSnapshot] = useState(null);
  const [flags, setFlags] = useState([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [{ data: cc }, { data: fl }] = await Promise.all([
        dashboardApi.commandCenter(),
        dashboardApi.corruptionFlags(),
      ]);
      setSnapshot(cc);
      setFlags(fl);
    } catch (err) {
      setError(err.response?.data?.error || "Could not load command center");
    }
  };

  useEffect(() => { load(); }, []);

  const ask = async (e) => {
    e.preventDefault();
    setAsking(true);
    try {
      const { data } = await dashboardApi.ask(question);
      setAnswer(data);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div>
      <div className="eyebrow">Officials only</div>
      <h1 className="page-title">AI command center</h1>
      <p className="page-sub">A live snapshot of teams, budgets, and risk — plus an assistant for quick operational questions.</p>

      {error && <div className="error-banner">{error}</div>}

      {snapshot && (
        <div className="grid cols-4" style={{ marginBottom: 24 }}>
          <div className="stat"><div className="num">{snapshot.teams_working}</div><div className="label">Teams working</div></div>
          <div className="stat"><div className="num">{snapshot.active_complaints}</div><div className="label">Active complaints</div></div>
          <div className="stat"><div className="num">{snapshot.pending_budget_approvals}</div><div className="label">Pending approvals</div></div>
          <div className="stat"><div className="num" style={{ color: snapshot.overdue_complaints ? "var(--signal-red)" : undefined }}>{snapshot.overdue_complaints}</div><div className="label">Overdue</div></div>
        </div>
      )}

      <div className="grid cols-2" style={{ alignItems: "start" }}>
        <div className="panel">
          <div className="eyebrow">Ask the AI decision assistant</div>
          <form className="stack" onSubmit={ask}>
            <input
              placeholder="e.g. Which wards need urgent attention?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button className="btn" type="submit" disabled={asking}>{asking ? "Thinking…" : "Ask"}</button>
          </form>
          {answer && (
            <pre style={{
              marginTop: 14, background: "var(--panel-raised)", padding: 12, borderRadius: 8,
              fontSize: "0.8rem", overflowX: "auto", border: "1px solid var(--line)",
            }}>
              {JSON.stringify(answer.answer, null, 2)}
            </pre>
          )}

          <div className="eyebrow" style={{ marginTop: 24 }}>High-risk wards</div>
          <table className="roster">
            <thead><tr><th>Ward</th><th>Open complaints</th></tr></thead>
            <tbody>
              {snapshot?.high_risk_wards.map((w) => (
                <tr key={w.ward}><td>{w.ward}</td><td>{w.open_complaints}</td></tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="panel">
          <div className="eyebrow">AI corruption / anomaly flags</div>
          {flags.length === 0 && <p style={{ color: "var(--fog)" }}>No anomalies detected right now.</p>}
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {flags.map((f, i) => (
              <div key={i} className="error-banner" style={{ background: "rgba(232,162,61,0.1)", borderColor: "var(--signal-amber)", color: "var(--signal-amber)" }}>
                <strong>{f.type.replace(/_/g, " ")}</strong>
                <div style={{ fontSize: "0.8rem", marginTop: 4 }}>{f.note || `Officer: ${f.officer_name}, avg resolution: ${f.avg_resolution_hours}h`}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
