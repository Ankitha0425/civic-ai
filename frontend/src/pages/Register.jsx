import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { homeFor, useAuth } from "../auth.jsx";
import { Alert } from "../ui.jsx";

const EMPTY = { full_name: "", email: "", phone: "", address: "", pincode: "", password: "", confirm: "" };

export default function Register() {
  const { user, register } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  if (user) return <Navigate to={homeFor(user)} replace />;

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (f.password !== f.confirm) return setError("Passwords do not match.");
    setBusy(true);
    try {
      const { confirm, ...body } = f; // eslint-disable-line no-unused-vars
      await register(body);
      nav("/app", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card card wide">
      <h1>Create your citizen account</h1>
      <p className="muted">Your details let the municipal office contact you about your reports.</p>
      <form onSubmit={submit}>
        <label>Full name
          <input required minLength={2} autoComplete="name" value={f.full_name} onChange={set("full_name")} />
        </label>
        <div className="row">
          <label>Email
            <input type="email" required autoComplete="email" value={f.email} onChange={set("email")} />
          </label>
          <label>Mobile number
            <input required inputMode="numeric" placeholder="10-digit mobile" autoComplete="tel" value={f.phone} onChange={set("phone")} />
          </label>
        </div>
        <label>Home address
          <input required minLength={5} autoComplete="street-address" value={f.address} onChange={set("address")} />
        </label>
        <label>Pincode
          <input required inputMode="numeric" maxLength={6} placeholder="560001" autoComplete="postal-code" value={f.pincode} onChange={set("pincode")} />
        </label>
        <div className="row">
          <label>Password (8+ characters)
            <input type="password" required minLength={8} autoComplete="new-password" value={f.password} onChange={set("password")} />
          </label>
          <label>Confirm password
            <input type="password" required autoComplete="new-password" value={f.confirm} onChange={set("confirm")} />
          </label>
        </div>
        <Alert>{error}</Alert>
        <button className="btn primary" disabled={busy}>{busy ? "Creating…" : "Create account"}</button>
      </form>
      <p className="muted">Already registered? <Link to="/login">Sign in</Link></p>
    </div>
  );
}
