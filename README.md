# AI Civic Governance Platform — MVP

A working full-stack implementation of the autonomous complaint escalation
and transparency system: citizens report an issue, AI classifies it and
opens a digital work order, the nearest available team is auto-assigned,
progress is tracked through a full lifecycle, and anything left unresolved
escalates up a public deadline ladder automatically.

This is a **demo-grade MVP**, not the final SIH build — it proves every
piece of the architecture end-to-end so you can swap in real models
(YOLOv8, a proper NLP classifier, production auth) without re-architecting.

## Stack (as requested)

| Component      | Technology used here                                   | Notes |
|-----------------|----------------------------------------------------------|-------|
| Frontend        | React (Vite), HTML, CSS, JS                              | No CSS framework — custom design system in `src/index.css` |
| Backend         | Python, Flask                                             | Blueprint-per-domain structure |
| Database        | SQLite (dev)                                              | One-line swap to PostgreSQL — see below |
| AI              | Python, rule/keyword-based NLP + scoring                  | `backend/ai/` — swap in TensorFlow/YOLOv8 without touching callers |
| Maps / distance | `geopy` (haversine) for officer assignment                | Swap for Google Maps/OSM API when you need routing, not just distance |
| Auth            | JWT (`flask-jwt-extended`)                                | |
| Notifications   | Not wired up (stub point noted below)                     | Firebase Cloud Messaging goes here |
| Cloud           | Runs anywhere (AWS/Azure/GCP, or just a VM) — no cloud-specific code | |

## What's actually implemented

- **AI Smart Complaint Routing** — every complaint is auto-classified (issue
  type, department, severity) from its text (`ai/classifier.py`).
- **AI Escalation Engine** — a background scheduler (`APScheduler`) checks
  overdue complaints and walks them up the ladder in `config.py`
  (`ESCALATION_LADDER`), logging each escalation.
- **AI Accountability Score** — computed per officer from resolution time,
  pending load, and missed deadlines (`/api/dashboard/accountability`).
- **Smart Public Pressure System** — `/api/public/*` routes need **no
  login**, so overdue complaints are genuinely visible to anyone.
- **AI Complaint Voting / merging** — duplicate reports near an existing
  open complaint of the same type bump its `support_count` instead of
  creating noise (`ai/escalation.py::merge_or_vote`).
- **AI Officer Recommendation** — nearest + least-loaded + best-performing
  officer wins a weighted composite score (`ai/officer_assignment.py`).
- **AI Corruption Detection (heuristic)** — flags repeated repairs at the
  same spot and officers with unusually long average resolution time.
- **AI Government Decision Assistant** — a small keyword-routed Q&A
  endpoint (`/api/dashboard/ask`); swap for a real LLM call later (see the
  "Where real AI plugs in" section).
- **Full complaint lifecycle** — reported → verified/assigned → accepted →
  work_started → work_verified → citizen confirms → closed/reopened.
- **AI Command Center** — live counts of teams working, active complaints,
  pending budget approvals, overdue complaints, high-risk wards.

What's **stubbed** on purpose (clearly marked in code, so you can present
these as "next steps" without hiding the gap):
- Image-based issue detection / repair verification (`classify_image`,
  `verify_repair_image` in `ai/classifier.py`) — wire up a trained YOLOv8
  checkpoint here.
- Social media / news monitoring (steps 6–7 in the vision doc) — needs
  external API keys, deliberately out of scope for a demo.
- Push notifications (Firebase) — the lifecycle events that should trigger
  them are already there (status changes, escalations); just add the
  Firebase call at those points.

## Project layout

```
civic-platform/
├── backend/
│   ├── app.py                 # Flask app factory, registers blueprints, starts scheduler
│   ├── config.py               # DB URL, JWT secret, escalation ladder, deadlines
│   ├── models.py                # User, Complaint, WorkOrder, EscalationLog
│   ├── seed.py                  # Creates demo citizen/officers/complaint
│   ├── ai/
│   │   ├── classifier.py         # Text classification, severity, cost/time estimate
│   │   ├── officer_assignment.py # Nearest + best-fit officer scoring
│   │   └── escalation.py         # Deadline ladder + duplicate merge/voting
│   └── routes/
│       ├── auth.py               # register/login (JWT)
│       ├── complaints.py         # create/list/lifecycle transitions
│       ├── officers.py           # officer roster, work orders, budget approval
│       ├── dashboard.py          # command center, accountability, corruption flags, AI Q&A
│       └── public.py             # unauthenticated transparency endpoints
└── frontend/
    └── src/
        ├── pages/                 # Login, Register, SubmitComplaint, MyComplaints,
        │                          # OfficerDashboard, PublicDashboard, CommandCenter
        ├── components/ComplaintCard.jsx
        ├── context/AuthContext.jsx
        └── services/api.js         # axios client, one function per endpoint
```

## Running it locally

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows PowerShell: venv\Scripts\Activate.ps1
# source venv/bin/activate     # macOS/Linux
pip install -r requirements.txt

python seed.py                 # creates demo accounts + one sample complaint
python app.py                  # runs on http://localhost:5000
```

Seed logins (all password `password123`):
- Citizen: `citizen@example.com`
- Roads officer: `ravi.roads@example.com`
- Sanitation officer: `meena.sanitation@example.com`
- District admin: `admin@example.com`

### Frontend

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173, proxies /api to :5000
```

Open `http://localhost:5173`. The transparency dashboard (`/`) needs no
login; reporting an issue or the officer console requires signing in.

## Moving to production

- **Database**: set `DATABASE_URL=postgresql://user:pass@host:5432/civic_platform`
  as an environment variable — `config.py` already reads it, no code
  changes needed.
- **AI classification**: `classify_text()` is intentionally dependency-free
  (keyword + partial-overlap scoring) so the demo runs with zero setup.
  Swap it for a fine-tuned transformer or a TF-IDF/cosine-similarity model
  once you have labeled complaint data — same input/output shape.
- **Image AI**: `classify_image()` and `verify_repair_image()` are stubs
  with the exact spot to load a YOLOv8 checkpoint (`ultralytics`) and diff
  before/after detections.
- **Notifications**: hook Firebase Cloud Messaging into the status-change
  points in `routes/complaints.py` (`update_status`, `verify_repair`,
  `citizen_confirm`) and the escalation loop in `ai/escalation.py`.
- **Maps**: `officer_assignment.py` uses straight-line (geodesic) distance;
  swap in the Google Maps Distance Matrix API for real travel time/routing
  once you're past the "closest as the crow flies" approximation.
- **Deploy**: containerize `backend/` (gunicorn + the Flask app) and serve
  the built `frontend/dist` from any static host or the same container —
  no cloud-specific code was written, so AWS/Azure/GCP all work the same.
