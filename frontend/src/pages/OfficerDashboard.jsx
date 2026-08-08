import { useEffect, useState } from "react";
import { officersApi, complaintsApi } from "../services/api";
import ComplaintCard from "../components/ComplaintCard.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const NEXT_STATUS = {
  assigned: { label: "Accept job", next: "accepted" },
  accepted: { label: "Start work", next: "work_started" },
};

export default function OfficerDashboard() {
  const { user } = useAuth();
  const [orders, setOrders] = useState([]);
  const [allComplaints, setAllComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [photoByComplaint, setPhotoByComplaint] = useState({});

  const load = async () => {
    setLoading(true);
    try {
      const [{ data: wo }, { data: all }] = await Promise.all([
        officersApi.myWorkOrders(),
        complaintsApi.list(),
      ]);
      setOrders(wo);
      setAllComplaints(all);
    } catch (err) {
      setError(err.response?.data?.error || "Could not load officer console");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const advance = async (complaintId, nextStatus) => {
    await complaintsApi.updateStatus(complaintId, nextStatus);
    load();
  };

  const submitAfterPhoto = async (complaintId) => {
    const file = photoByComplaint[complaintId];
    if (!file) return;
    const data = new FormData();
    data.append("photo", file);
    await complaintsApi.verifyRepair(complaintId, data);
    load();
  };

  const myComplaints = allComplaints.filter((c) =>
    orders.some((o) => o.complaint_id === c.id)
  );

  return (
    <div>
      <div className="eyebrow">Field console — {user?.department || "all departments"}</div>
      <h1 className="page-title">Officer work orders</h1>
      <p className="page-sub">Accept jobs, mark work started, and upload after-photos for AI verification.</p>

      {error && <div className="error-banner">{error}</div>}
      {loading && <p style={{ color: "var(--fog)" }}>Loading…</p>}
      {!loading && myComplaints.length === 0 && <p style={{ color: "var(--fog)" }}>No work orders assigned yet.</p>}

      <div className="grid">
        {myComplaints.map((c) => {
          const order = orders.find((o) => o.complaint_id === c.id);
          const action = NEXT_STATUS[c.status];
          return (
            <ComplaintCard key={c.id} complaint={c}>
              <div className="meta-row">
                <span>materials: {order?.materials_required}</span>
                <span>est. cost: ₹{order?.estimated_cost}</span>
                {order?.requires_budget_approval && (
                  <span style={{ color: order.budget_approved ? "var(--signal-green)" : "var(--signal-amber)" }}>
                    budget {order.budget_approved ? "approved" : "pending approval"}
                  </span>
                )}
              </div>

              <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginTop: 6 }}>
                {action && (
                  <button className="btn" onClick={() => advance(c.id, action.next)}>
                    {action.label}
                  </button>
                )}

                {c.status === "work_started" && (
                  <>
                    <input
                      type="file"
                      accept="image/png,image/jpeg"
                      onChange={(e) =>
                        setPhotoByComplaint({ ...photoByComplaint, [c.id]: e.target.files?.[0] || null })
                      }
                    />
                    <button className="btn" onClick={() => submitAfterPhoto(c.id)}>
                      Submit after-photo for AI verification
                    </button>
                  </>
                )}

                {c.status === "work_verified" && (
                  <span style={{ color: "var(--fog)", fontSize: "0.85rem" }}>
                    Waiting on citizen confirmation…
                  </span>
                )}
              </div>
            </ComplaintCard>
          );
        })}
      </div>
    </div>
  );
}
