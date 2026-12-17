import { useEffect, useState } from "react";
import { Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { homeFor, useAuth } from "./auth.jsx";
import IssueDetail from "./pages/IssueDetail.jsx";
import Login from "./pages/Login.jsx";
import ForgotPassword from "./pages/ForgotPassword.jsx";
import ResetPassword from "./pages/ResetPassword.jsx";
import MyIssues from "./pages/MyIssues.jsx";
import NewIssue from "./pages/NewIssue.jsx";
import OfficerHome from "./pages/OfficerHome.jsx";
import Register from "./pages/Register.jsx";
import { ago } from "./ui.jsx";
import ChangePassword from "./pages/ChangePassword.jsx";

function Bell() {
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const nav = useNavigate();
  const loc = useLocation();

  useEffect(() => {
    let alive = true;
    const load = () => api("/notifications").then((r) => alive && setItems(r)).catch(() => {});
    load();
    const t = setInterval(load, 20000);
    return () => { alive = false; clearInterval(t); };
  }, [loc.pathname]);

  const unread = items.filter((n) => !n.read).length;
  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && unread) {
      await api("/notifications/read-all", { method: "POST" }).catch(() => {});
      setItems((xs) => xs.map((n) => ({ ...n, read: true })));
    }
  }
  return (
    <div className="bell">
      <button className="btn" onClick={toggle} aria-label={`Notifications, ${unread} unread`}>
        Notifications{unread > 0 && <span className="count alert-count">{unread}</span>}
      </button>
      {open && (
        <div className="dropdown card">
          {!items.length && <p className="muted">No notifications yet.</p>}
          {items.map((n) => (
            <button key={n.id} className="note" onClick={() => { setOpen(false); n.complaint_id && nav(`/app/issue/${n.complaint_id}`); }}>
              <span>{n.message}</span><small className="muted">{ago(n.created_at)}</small>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Shell() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  return (
    <>
      <header className="top">
        <Link to={user ? homeFor(user) : "/login"} className="brand">CivicMind</Link>
        <nav>
          {user?.role === "citizen" && (
  <>
    <Link to="/app">My issues</Link>
    <Link to="/app/new">Report</Link>
    <Link to="/app/change-password">Change password</Link>
    <Bell />
  </>
)}
          {user && user.role !== "citizen" && <Link to="/officer">Dashboard</Link>}
          {user ? (
            <button className="btn" onClick={() => { logout(); nav("/login"); }}>Sign out ({user.full_name.split(" ")[0]})</button>
          ) : (
            <><Link to="/login">Sign in</Link><Link to="/register">Register</Link></>
          )}
        </nav>
      </header>
      <main><Outlet /></main>
    </>
  );
}

function Guard({ role }) {
  const { user } = useAuth();
  if (!user) return <Navigate to={role === "officer" ? "/officer/login" : "/login"} replace />;
  if ((role === "citizen") !== (user.role === "citizen")) return <Navigate to={homeFor(user)} replace />;
  return <Outlet />;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/login" element={<Login />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/officer/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route element={<Guard role="citizen" />}>
          <Route path="/app/change-password" element={<ChangePassword />} />
          <Route path="/app" element={<MyIssues />} />
          <Route path="/app" element={<MyIssues />} />
          <Route path="/app/new" element={<NewIssue />} />
          <Route path="/app/issue/:id" element={<IssueDetail />} />
        </Route>
        <Route element={<Guard role="officer" />}>
          <Route path="/officer" element={<OfficerHome />} />
          <Route path="/officer/issue/:id" element={<IssueDetail />} />
        </Route>
        <Route path="*" element={<Navigate to={user ? homeFor(user) : "/login"} replace />} />
      </Route>
    </Routes>
  );
}
