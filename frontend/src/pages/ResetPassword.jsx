import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { Alert } from "../ui.jsx";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setMessage("");

    if (!token) {
      setError("Password reset link is missing its token.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);

    try {
      const result = await api("/auth/reset-password", {
        method: "POST",
        body: { token, new_password: password },
        auth: false,
      });

      setMessage(result.message);
      setPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card card">
      <h1>Reset your password</h1>
      <p className="muted">Choose a new password for your account.</p>

      <form onSubmit={submit}>
        <label>
          New password
          <input
            type="password"
            required
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 8 characters"
          />
        </label>

        <label>
          Confirm new password
          <input
            type="password"
            required
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Enter password again"
          />
        </label>

        <Alert kind="error">{error}</Alert>
        <Alert kind="success">{message}</Alert>

        <button className="btn primary" disabled={busy || !token}>
          {busy ? "Updating..." : "Reset password"}
        </button>
      </form>

      <p className="muted">
        <Link to="/login">Back to sign in</Link>
      </p>
    </div>
  );
}
