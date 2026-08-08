import { Routes, Route, Link, useNavigate, useLocation, Navigate } from "react-router-dom";
import { useAuth } from "./context/AuthContext.jsx";

import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import SubmitComplaint from "./pages/SubmitComplaint.jsx";
import MyComplaints from "./pages/MyComplaints.jsx";
import OfficerDashboard from "./pages/OfficerDashboard.jsx";
import PublicDashboard from "./pages/PublicDashboard.jsx";
import CommandCenter from "./pages/CommandCenter.jsx";

function Protected({ children }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
  return children;
}

function Topbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <header className="topbar">
      <Link to="/" className="brand">
        <span className="brand-mark" />
        <span className="brand-name">Civic Grid</span>
        <span className="brand-sub">Complaint &amp; Escalation OS</span>
      </Link>
      <nav className="topnav">
        <Link to="/dashboard">Transparency</Link>
        {user?.role === "citizen" && <Link to="/report">Report Issue</Link>}
        {user?.role === "citizen" && <Link to="/my-complaints">My Complaints</Link>}
        {user && user.role !== "citizen" && <Link to="/officer">Officer Console</Link>}
        {user && user.role !== "citizen" && <Link to="/command-center">Command Center</Link>}
        {user ? (
          <button onClick={() => { logout(); navigate("/login"); }}>Log out ({user.name})</button>
        ) : (
          <Link to="/login">Log in</Link>
        )}
      </nav>
    </header>
  );
}

export default function App() {
  return (
    <div className="app-shell">
      <Topbar />
      <main className="content">
        <Routes>
          <Route path="/" element={<PublicDashboard />} />
          <Route path="/dashboard" element={<PublicDashboard />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/report"
            element={
              <Protected>
                <SubmitComplaint />
              </Protected>
            }
          />
          <Route
            path="/my-complaints"
            element={
              <Protected>
                <MyComplaints />
              </Protected>
            }
          />
          <Route
            path="/officer"
            element={
              <Protected>
                <OfficerDashboard />
              </Protected>
            }
          />
          <Route
            path="/command-center"
            element={
              <Protected>
                <CommandCenter />
              </Protected>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
