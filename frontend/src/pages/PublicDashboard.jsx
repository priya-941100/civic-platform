import { useEffect, useState } from "react";
import api from "../services/api";

export default function PublicDashboard() {
  const [stats, setStats] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [showOverdueOnly, setShowOverdueOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async (overdue) => {
    setLoading(true);
    const [{ data: s }, { data: c }, { data: lb }] = await Promise.all([
      api.get("/public/stats"),
      api.get("/public/complaints", { params: overdue ? { overdue: "true" } : {} }),
      api.get("/public/officer-leaderboard"),
    ]);
    setStats(s);
    setComplaints(c);
    setLeaderboard(lb);
    setLoading(false);
  };

  useEffect(() => { load(showOverdueOnly); }, [showOverdueOnly]);

  return (
    <div>
      <div className="eyebrow">Public · No login required</div>
      <h1 className="page-title">Transparency dashboard</h1>
      <p className="page-sub">
        Every complaint, its deadline, and how far it's been escalated — visible to any citizen. This is
        what keeps overdue work from disappearing quietly.
      </p>

      {stats && (
        <div className="grid cols-4" style={{ marginBottom: 24 }}>
          <div className="stat"><div className="num">{stats.total_complaints}</div><div className="label">Total complaints</div></div>
          <div className="stat"><div className="num">{stats.resolved}</div><div className="label">Resolved</div></div>
          <div className="stat"><div className="num" style={{ color: stats.overdue ? "var(--signal-red)" : undefined }}>{stats.overdue}</div><div className="label">Overdue right now</div></div>
          <div className="stat"><div className="num">{stats.escalated_to_state_or_public}</div><div className="label">Escalated to top</div></div>
        </div>
      )}

      <div className="grid cols-2" style={{ alignItems: "start" }}>
        <div className="panel">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <div className="eyebrow" style={{ margin: 0 }}>Recent complaints</div>
            <button className="btn ghost" onClick={() => setShowOverdueOnly(!showOverdueOnly)}>
              {showOverdueOnly ? "Show all" : "Show overdue only"}
            </button>
          </div>
          {loading && <p style={{ color: "var(--fog)" }}>Loading…</p>}
          <div style={{ display: "flex", flexDirection: "column", gap: 10, maxHeight: 480, overflowY: "auto" }}>
            {complaints.map((c) => (
              <div key={c.id} style={{ borderBottom: "1px solid var(--line)", paddingBottom: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <strong style={{ fontFamily: "var(--font-display)" }}>{c.title}</strong>
                  <span className={`pill ${c.priority || "medium"}`}>{c.priority}</span>
                </div>
                <div className="meta-row">
                  <span>{c.ward || "ward n/a"}</span>
                  <span>{c.status?.replace(/_/g, " ")}</span>
                  <span>support: {c.support_count}</span>
                  {c.overdue && <span style={{ color: "var(--signal-red)" }}>OVERDUE — escalation level {c.current_escalation_level}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="panel">
          <div className="eyebrow">By category</div>
          <table className="roster">
            <thead><tr><th>Issue type</th><th>Count</th></tr></thead>
            <tbody>
              {stats?.by_category.map((row) => (
                <tr key={row.issue_type}><td>{row.issue_type}</td><td>{row.count}</td></tr>
              ))}
            </tbody>
          </table>

          <div className="eyebrow" style={{ marginTop: 22 }}>Officer accountability</div>
          <table className="roster">
            <thead><tr><th>Officer</th><th>Dept</th><th>Score</th></tr></thead>
            <tbody>
              {leaderboard.map((o) => (
                <tr key={o.name}>
                  <td>{o.name}</td>
                  <td>{o.department}</td>
                  <td>{o.accountability_score?.toFixed?.(0) ?? o.accountability_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
