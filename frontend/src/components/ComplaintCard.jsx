const LADDER_LEVELS = 5; // matches Config.ESCALATION_LADDER length

export default function ComplaintCard({ complaint, children }) {
  const c = complaint;
  const deadline = c.deadline ? new Date(c.deadline) : null;
  const overdue = deadline && deadline < new Date() && c.status !== "closed";

  return (
    <div className="complaint-card">
      <div className="top-row">
        <div>
          <h3>{c.title}</h3>
          <p style={{ margin: "4px 0 0", color: "var(--fog)", fontSize: "0.88rem" }}>{c.description}</p>
        </div>
        <span className={`pill ${c.priority || "medium"}`}>{c.priority}</span>
      </div>

      <div className="meta-row">
        <span>#{c.id}</span>
        <span>{c.issue_type?.replace("_", " ")}</span>
        <span>{c.department}</span>
        <span>{c.ward || "ward n/a"}</span>
        <span>status: {c.status?.replace(/_/g, " ")}</span>
        <span>support: {c.support_count}</span>
        {overdue && <span style={{ color: "var(--signal-red)" }}>OVERDUE</span>}
      </div>

      <div className="ladder" title={`Escalation level ${c.current_escalation_level || 0}`}>
        {Array.from({ length: LADDER_LEVELS }).map((_, i) => (
          <div key={i} className={`rung ${i < (c.current_escalation_level || 0) ? "filled" : ""}`} />
        ))}
      </div>

      {children}
    </div>
  );
}
