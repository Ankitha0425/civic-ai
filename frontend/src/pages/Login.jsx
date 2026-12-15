import { GoogleLogin } from "@react-oauth/google";
import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { homeFor, useAuth } from "../auth.jsx";
import { Alert } from "../ui.jsx";

export default function Login() {
  const {
  user,
  login,
  logout,
  googleLogin,
  requestPhoneOTP,
  verifyPhoneOTP,
} = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const officerMode = loc.pathname.startsWith("/officer");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [message, setMessage] = useState("");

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
  async function sendPhoneOTP() {
    setError("");
    setMessage("");
    setBusy(true);

    try {
      const result = await requestPhoneOTP(phone);
      setOtpSent(true);
      setMessage(result.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function verifyPhone() {
    setError("");
    setBusy(true);

    try {
      const u = await verifyPhoneOTP(phone, otp);

      if (u.role !== "citizen") {
        logout();
        setError("Phone login is available only for citizens.");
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
        {!officerMode && (
          <p className="muted">
            <Link to="/forgot-password">Forgot password?</Link>
          </p>
        )}
        <Alert>{error}</Alert>
        <button className="btn primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        {!officerMode && (
  <>
    <div className="muted" style={{ textAlign: "center", margin: "16px 0" }}>
      OR
    </div>
    <div style={{ display: "flex", justifyContent: "center" }}>
      <GoogleLogin
        onSuccess={async (response) => {
          setError("");
          setBusy(true);
          try {
            const u = await googleLogin(response.credential);
            nav(homeFor(u), { replace: true });
          } catch (err) {
            setError(err.message);
          } finally {
            setBusy(false);
          }
        }}
        onError={() => setError("Google sign-in failed. Please try again.")}
      />
    </div>
  </>
)}
      </form>
            {!officerMode && (
        <div style={{ marginTop: "20px" }}>
          <div className="muted" style={{ textAlign: "center", marginBottom: "16px" }}>
            OR SIGN IN WITH PHONE
          </div>

          <label>Phone number
            <input
              type="tel"
              placeholder="Enter 10-digit mobile number"
              value={phone}
              maxLength={13}
              onChange={(e) => {
                setPhone(e.target.value);
                setOtpSent(false);
                setOtp("");
                setMessage("");
              }}
            />
          </label>

          {!otpSent ? (
            <button
              type="button"
              className="btn primary"
              disabled={busy || !/^(?:\+91)?[6-9]\d{9}$/.test(phone.replace(/[\s-]/g, ""))}
              onClick={sendPhoneOTP}
            >
              {busy ? "Sending..." : "Send OTP"}
            </button>
          ) : (
            <>
              <label>Enter OTP
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  placeholder="Enter 6-digit OTP"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                />
              </label>

              <button
                type="button"
                className="btn primary"
                disabled={busy || otp.length !== 6}
                onClick={verifyPhone}
              >
                {busy ? "Verifying..." : "Verify OTP & Sign in"}
              </button>
            </>
          )}

          {message && <p className="muted">{message}</p>}
        </div>
      )}
      {!officerMode && <p className="muted">New here? <Link to="/register">Create a citizen account</Link></p>}
      {officerMode && <p className="muted">Officer accounts are issued by the municipal office. They cannot be self-registered.</p>}
    </div>
  );
}
