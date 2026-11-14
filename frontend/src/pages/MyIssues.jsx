import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Alert, PriorityBadge, ProgressSteps, StatusChip, ago } from "../ui.jsx";

const TABS = [
  ["all", "All", () => true],
  ["active", "In progress", (c) => ["submitted", "approved", "in_progress"].includes(c.status)],
  ["done", "Done", (c) => c.status === "resolved"],
  ["rejected", "Rejected", (c) => c.status === "rejected"],
];

export default function MyIssues() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("all");

  useEffect(() => {
    api("/complaints/mine").then(setItems).catch((e) => setError(e.message));
  }, []);

  if (error) return <Alert>{error}</Alert>;
  if (!items) return <p className="muted">Loading…</p>;

  const counts = Object.fromEntries(TABS.map(([k, , fn]) => [k, items.filter(fn).length]));
  const shown = items.filter(TABS.find(([k]) => k === tab)[2]);

  return (
    <div>
      <div className="page-head">
        <h1>My issues</h1>
        <Link className="btn primary" to="/app/new">+ Report an issue</Link>
      </div>
      <div className="tabs">
        {TABS.map(([k, label]) => (
          <button key={k} className={tab === k ? "active" : ""} onClick={() => setTab(k)}>
            {label} <span className="count">{counts[k]}</span>
          </button>
        ))}
      </div>
      {!shown.length && (
        <div className="card empty">
          {items.length ? "Nothing here yet." : "You have not reported anything yet."}{" "}
          {!items.length && <Link to="/app/new">Report your first issue</Link>}
        </div>
      )}
      {shown.map((c) => (
        <Link key={c.id} to={`/app/issue/${c.id}`} className="card issue">
          <div className="issue-top">
            <strong>{c.title}</strong>
            <StatusChip status={c.status} label={c.status_label} />
          </div>
          <div className="meta">
            #{c.id} · {c.category_label} · {c.ward_name || "Ward not identified"} · {ago(c.created_at)}
            {c.duplicate_of && " · linked to an earlier report"}
          </div>
          <ProgressSteps status={c.status} progress={c.progress} />
          <div className="issue-foot"><PriorityBadge level={c.priority_level} label={c.priority_label} /> <small className="muted">{c.report_count} {c.report_count === 1 ? "report" : "reports"}</small></div>
        </Link>
      ))}
    </div>
  );
}
