import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Alert, Photo, PriorityBadge, ProgressSteps, StatusChip, Timeline, fmt } from "../ui.jsx";

const NEXT = {
  submitted: [["approved", "Approve", "primary"], ["rejected", "Reject", "danger"]],
  approved: [["in_progress", "Start work", "primary"], ["rejected", "Reject", "danger"]],
  in_progress: [["resolved", "Mark as done", "primary"]],
};
const CATS = [["road", "Roads & Potholes"], ["streetlight", "Street Lighting"], ["water_supply", "Water Supply"], ["drainage", "Drainage & Sewage"], ["garbage", "Solid Waste"], ["other", "General"]];

export default function IssueDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const isOfficer = user.role !== "citizen";
  const back = isOfficer ? "/officer" : "/app";
  const [c, setC] = useState(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => api(`/complaints/${id}`).then(setC).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  async function act(status) {
    setError("");
    setBusy(true);
    try {
      setC(await api(`/officer/complaints/${c.id}/transition`, { method: "POST", body: { status, note } }));
      setNote("");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function recategorise(category) {
    setError("");
    try {
      setC(await api(`/officer/complaints/${c.id}/category`, { method: "PATCH", body: { category } }));
    } catch (e) {
      setError(e.message);
    }
  }

  if (error && !c) return <><Link to={back}>← Back</Link><Alert>{error}</Alert></>;
  if (!c) return <p className="muted">Loading…</p>;

  const actions = NEXT[c.status] || [];
  const target = c.duplicate_of ?? c.id;

  return (
    <div>
      <Link to={back}>← Back</Link>
      <div className="card">
        <div className="issue-top">
          <h1>#{c.id} {c.title}</h1>
          <StatusChip status={c.status} label={c.status_label} />
        </div>
        <div className="meta">
          {c.category_label} · {c.ward_name || "Ward not identified"} · reported {fmt(c.created_at)}
          {c.reporter && ` · by ${c.reporter}`}
        </div>
        {c.duplicate_of && <Alert kind="info">This report is linked to issue #{target}, which was reported earlier by someone nearby. Progress shown is for that shared issue.</Alert>}
        <ProgressSteps status={c.status} progress={c.progress} />
        {c.note && <p className="quote">{c.note}</p>}
        {c.address_text && <p className="muted">Landmark: {c.address_text}</p>}
        {c.has_photo && <Photo id={c.id} />}
        <p>
          <PriorityBadge level={c.priority_level} label={c.priority_label} />{" "}
          <small className="muted">{c.report_count} {c.report_count === 1 ? "report" : "reports"} · severity {c.severity}/5</small>
        </p>
      </div>

      {isOfficer && (
        <div className="card">
          <h2>Why this priority</h2>
          <p className="muted">Score {c.priority_score}/100. Terms add up to the score; the label also requires severity 4+ for "Fix immediately".</p>
          <table className="plain">
            <tbody>{Object.entries(c.priority_explain).map(([k, v]) => <tr key={k}><td>{k.replaceAll("_", " ")}</td><td>{v}</td></tr>)}</tbody>
          </table>
          <h2>AI triage</h2>
          <p>{c.description || "-"} <small className="muted">(confidence {Math.round(c.confidence * 100)}%)</small></p>
        </div>
      )}

      {isOfficer && (
        <div className="card">
          <h2>Update this issue</h2>
          {actions.length ? (
            <>
              <label>Note to the citizen <small className="muted">(required when rejecting)</small>
                <textarea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
              </label>
              <div className="row">
                {actions.map(([st, label, kind]) => (
                  <button key={st} className={`btn ${kind}`} disabled={busy} onClick={() => act(st)}>{label}</button>
                ))}
              </div>
            </>
          ) : <p className="muted">This issue is closed.</p>}
          {user.role === "commissioner" && (
            <label>Re-route to another department
              <select value={c.category === "unclear" ? "" : c.category} onChange={(e) => e.target.value && recategorise(e.target.value)}>
                <option value="">Choose…</option>
                {CATS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
              </select>
            </label>
          )}
          <Alert>{error}</Alert>
        </div>
      )}

      <div className="card">
        <h2>Progress history</h2>
        <Timeline events={c.events} />
      </div>
    </div>
  );
}
