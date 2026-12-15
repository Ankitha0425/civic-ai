import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Alert } from "../ui.jsx";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [resetLink, setResetLink] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setMessage("");
    setResetLink("");
    setBusy(true);

    try {
      const result = await api("/auth/forgot-password", {
        method: "POST",
        body: { email },
        auth: false,
      });

      setMessage(result.message);

      if (result.development_reset_token) {
        setResetLink(
          `/reset-password?token=${encodeURIComponent(result.development_reset_token)}`
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card card">
      <h1>Forgot password?</h1>
      <p className="muted">
        Enter your registered email address to request a password reset.
      </p>

      <form onSubmit={submit}>
        <label>
          Email
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Enter your email"
          />
        </label>

        <Alert kind="error">{error}</Alert>
        <Alert kind="success">{message}</Alert>

        {resetLink && (
          <p>
            <Link to={resetLink}>Open local password reset page</Link>
          </p>
        )}

        <button className="btn primary" disabled={busy}>
          {busy ? "Please wait..." : "Continue"}
        </button>
      </form>

      <p className="muted">
        Remembered your password? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
