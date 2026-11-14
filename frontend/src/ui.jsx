import { useEffect, useState } from "react";
import { apiBlobUrl } from "./api.js";

export const fmt = (iso) =>
  new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

export const ago = (iso) => {
  const d = (Date.now() - new Date(iso).getTime()) / 86400000;
  if (d < 1 / 24) return "just now";
  if (d < 1) return `${Math.floor(d * 24)}h ago`;
  return `${Math.floor(d)}d ago`;
};

export function PriorityBadge({ level, label }) {
  return <span className={`badge prio-${level}`}>{label}</span>;
}

export function StatusChip({ status, label }) {
  return <span className={`chip st-${status}`}>{label}</span>;
}

const STEPS = [
  ["submitted", "Submitted"],
  ["approved", "Approved"],
  ["in_progress", "In progress"],
  ["resolved", "Done"],
];

export function ProgressSteps({ status, progress }) {
  if (status === "rejected") {
    return <div className="rejected-bar">Rejected: this issue was closed without work</div>;
  }
  const idx = STEPS.findIndex(([k]) => k === status);
  return (
    <div className="progress-wrap" aria-label={`Progress ${progress}%`}>
      <div className="bar"><div className={`fill ${status === "resolved" ? "done" : ""}`} style={{ width: `${progress}%` }} /></div>
      <ol className="steps">
        {STEPS.map(([k, label], i) => (
          <li key={k} className={i <= idx ? "on" : ""}>{label}</li>
        ))}
      </ol>
      <div className="pct">{progress}% complete</div>
    </div>
  );
}

export function Timeline({ events }) {
  if (!events?.length) return null;
  return (
    <ol className="timeline">
      {events.map((e, i) => (
        <li key={i}>
          <div><StatusChip status={e.status} label={e.status_label} /> <small className="muted">{fmt(e.created_at)}</small></div>
          {e.note && <p>{e.note}</p>}
          <small className="muted">by {e.actor}</small>
        </li>
      ))}
    </ol>
  );
}

export function Photo({ id }) {
  const [url, setUrl] = useState(null);
  const [state, setState] = useState("loading");
  useEffect(() => {
    let alive = true;
    let obj = null;
    apiBlobUrl(`/complaints/${id}/photo`).then((u) => {
      if (!alive) return;
      obj = u;
      setUrl(u);
      setState(u ? "ok" : "none");
    });
    return () => {
      alive = false;
      if (obj) URL.revokeObjectURL(obj);
    };
  }, [id]);
  if (state === "loading") return <div className="muted">Loading photo…</div>;
  if (!url) return null;
  return <img className="photo" src={url} alt="Photo attached to the issue" />;
}

export function Alert({ kind = "error", children }) {
  if (!children) return null;
  return <div className={`alert ${kind}`} role={kind === "error" ? "alert" : "status"}>{children}</div>;
}
