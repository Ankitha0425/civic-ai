import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { homeFor, useAuth } from "../auth.jsx";
import { Alert } from "../ui.jsx";

export default function Login() {
  const { user, login, logout } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const officerMode = loc.pathname.startsWith("/officer");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={homeFor(user)} replace />;

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const u = await login(email, password);
      const isOfficer = u.role !== "citizen";
      if (officerMode !== isOfficer) {
        logout();
        setError(officerMode ? "This is not an officer account. Use the citizen login." : "This is an officer account. Use the officer login.");
        return;
      }
      nav(homeFor(u), { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card card">
      <div className="tabs">
        <Link className={!officerMode ? "active" : ""} to="/login">Citizen</Link>
        <Link className={officerMode ? "active" : ""} to="/officer/login">Officer</Link>
      </div>
      <h1>{officerMode ? "Officer sign in" : "Sign in to report and track issues"}</h1>
      <form onSubmit={submit}>
        <label>Email
          <input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>Password
          <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <Alert>{error}</Alert>
        <button className="btn primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
      {!officerMode && <p className="muted">New here? <Link to="/register">Create a citizen account</Link></p>}
      {officerMode && <p className="muted">Officer accounts are issued by the municipal office. They cannot be self-registered.</p>}
    </div>
  );
}
