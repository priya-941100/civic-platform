import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { complaintsApi } from "../services/api";

export default function SubmitComplaint() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ title: "", description: "", address: "", ward: "" });
  const [coords, setCoords] = useState(null);
  const [photo, setPhoto] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [aiResult, setAiResult] = useState(null);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const detectLocation = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not available in this browser — enter an address manually.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
      () => setError("Could not read your location — enter an address manually.")
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    setAiResult(null);
    try {
      const data = new FormData();
      data.append("title", form.title);
      data.append("description", form.description);
      data.append("address", form.address);
      data.append("ward", form.ward);
      if (coords) {
        data.append("latitude", coords.latitude);
        data.append("longitude", coords.longitude);
      }
      if (photo) data.append("photo", photo);

      const { data: res } = await complaintsApi.create(data);
      setAiResult(res.ai_analysis);
      setTimeout(() => navigate("/my-complaints"), 2200);
    } catch (err) {
      setError(err.response?.data?.error || "Could not submit complaint");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="eyebrow">Citizen Voice</div>
      <h1 className="page-title">Report a civic issue</h1>
      <p className="page-sub">
        AI reads your description, classifies the issue, estimates cost/time, and routes it to the right
        department automatically — no need to know who to call.
      </p>

      <div className="grid cols-2">
        <div className="panel">
          {error && <div className="error-banner" style={{ marginBottom: 14 }}>{error}</div>}
          <form className="stack" onSubmit={handleSubmit}>
            <div>
              <label>Title</label>
              <input required value={form.title} onChange={update("title")} placeholder="Large pothole near bus stand" />
            </div>
            <div>
              <label>Description</label>
              <textarea
                required
                value={form.description}
                onChange={update("description")}
                placeholder="Describe what's wrong, where, and why it matters — urgency keywords like 'dangerous' or 'children' help AI prioritize."
              />
            </div>
            <div className="grid cols-2">
              <div>
                <label>Address (optional)</label>
                <input value={form.address} onChange={update("address")} />
              </div>
              <div>
                <label>Ward</label>
                <input value={form.ward} onChange={update("ward")} placeholder="e.g. Anna Nagar" />
              </div>
            </div>
            <div>
              <label>Location</label>
              <button type="button" className="btn ghost" onClick={detectLocation}>
                {coords ? `📍 ${coords.latitude.toFixed(4)}, ${coords.longitude.toFixed(4)}` : "Use my current location"}
              </button>
            </div>
            <div>
              <label>Photo (optional)</label>
              <input type="file" accept="image/png,image/jpeg" onChange={(e) => setPhoto(e.target.files?.[0] || null)} />
            </div>
            <button className="btn" type="submit" disabled={loading}>
              {loading ? "Submitting…" : "Submit complaint"}
            </button>
          </form>
        </div>

        <div className="panel">
          <div className="eyebrow">AI Analysis Preview</div>
          {!aiResult && <p style={{ color: "var(--fog)" }}>Submit the form to see how AI classified your complaint.</p>}
          {aiResult && (
            <div className="grid cols-2">
              <div className="stat"><div className="num">{aiResult.issue_type}</div><div className="label">Issue type</div></div>
              <div className="stat"><div className="num">{aiResult.department}</div><div className="label">Department</div></div>
              <div className="stat"><div className="num">{aiResult.severity}</div><div className="label">Severity</div></div>
              <div className="stat"><div className="num">₹{aiResult.estimated_cost}</div><div className="label">Est. cost</div></div>
              <div className="stat"><div className="num">{aiResult.estimated_time_hours}h</div><div className="label">Est. time</div></div>
              <div className="stat"><div className="num">{aiResult.deadline_hours}h</div><div className="label">Deadline</div></div>
            </div>
          )}
          {aiResult && <p style={{ color: "var(--signal-green)", marginTop: 14 }}>Redirecting to My Complaints…</p>}
        </div>
      </div>
    </div>
  );
}
