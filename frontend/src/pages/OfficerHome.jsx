import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { MapView } from "../maps.jsx";
import { Alert, PriorityBadge, StatusChip, ago } from "../ui.jsx";
import Copilot from "./Copilot.jsx";

const STATUS_OPTS = [["active", "Open (not closed)"], ["", "All"], ["submitted", "Submitted"], ["approved", "Approved"], ["in_progress", "In progress"], ["resolved", "Done"], ["rejected", "Rejected"]];
const PRIO_OPTS = [["", "All priorities"], ["critical", "Fix immediately"], ["high", "High"], ["medium", "Medium"], ["low", "Low"]];

export default function OfficerHome() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [cats, setCats] = useState([]);
  const [wards, setWards] = useState([]);
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const [f, setF] = useState({ category: "", ward_id: "", status: "active", priority: "", q: "", sort: "priority" });
  const [view, setView] = useState("list");
  const set = (k) => (e) => setF((p) => ({ ...p, [k]: e.target.value }));

  useEffect(() => {
    Promise.all([api("/officer/categories"), api("/officer/wards")])
      .then(([c, w]) => { setCats(c); setWards(w); })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    const qs = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => v && qs.set(k, v));
    const t = setTimeout(() => {
      api(`/officer/complaints?${qs}`).then((r) => { setItems(r); setError(""); }).catch((e) => setError(e.message));
    }, f.q ? 250 : 0);
    return () => clearTimeout(t);
  }, [f]);

  const pick = useCallback((c) => nav(`/officer/issue/${c.id}`), [nav]);
  const wardOptions = useMemo(() => [...wards].sort((a, b) => (a.ward_name || "").localeCompare(b.ward_name || "")), [wards]);
  const dept = user.department_label || "All departments";

  return (
    <div>
      <div className="page-head">
        <h1>Issues dashboard</h1>
        <span className="muted">{user.full_name} · {dept}</span>
      </div>
      <Alert>{error}</Alert>

      <Copilot />

      <h2>Categories</h2>
      <div className="tiles">
        {cats.map((c) => (
          <button key={c.category} className={`tile ${f.category === c.category ? "active" : ""}`}
            onClick={() => setF((p) => ({ ...p, category: p.category === c.category ? "" : c.category }))}>
            <strong>{c.label}</strong>
            <span className="big">{c.active}</span>
            <small>open · {c.total} total</small>
            {c.fix_immediately > 0 && <small className="urgent">{c.fix_immediately} fix immediately</small>}
          </button>
        ))}
        {!cats.length && <span className="muted">No issues in your area yet.</span>}
      </div>

      {wards.length > 0 && (
        <>
          <h2>Hotspot wards</h2>
          <div className="tiles small">
            {wards.slice(0, 8).map((w) => (
              <button key={w.ward_id || "none"} className={`tile ${f.ward_id === w.ward_id ? "active" : ""}`}
                onClick={() => setF((p) => ({ ...p, ward_id: p.ward_id === w.ward_id ? "" : w.ward_id || "" }))}>
                <strong>{w.ward_name || "Unassigned"}</strong>
                <small>{w.open_issues} open</small>
                <PriorityBadge level={w.top_priority_level} label={w.top_priority_label} />
              </button>
            ))}
          </div>
        </>
      )}

      <h2>Issues</h2>
      <div className="filters card">
        <input placeholder="Search title, text, ward…" value={f.q} onChange={set("q")} />
        <select value={f.category} onChange={set("category")} aria-label="Category">
          <option value="">All categories</option>
          {cats.map((c) => <option key={c.category} value={c.category}>{c.label}</option>)}
        </select>
        <select value={f.ward_id} onChange={set("ward_id")} aria-label="Ward">
          <option value="">All wards</option>
          {wardOptions.map((w) => <option key={w.ward_id || "none"} value={w.ward_id || ""}>{w.ward_name || "Unassigned"} ({w.open_issues})</option>)}
        </select>
        <select value={f.status} onChange={set("status")} aria-label="Status">
          {STATUS_OPTS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <select value={f.priority} onChange={set("priority")} aria-label="Priority">
          {PRIO_OPTS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <select value={f.sort} onChange={set("sort")} aria-label="Sort">
          <option value="priority">Most urgent first</option>
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
        </select>
        <div className="seg">
          <button className={view === "list" ? "active" : ""} onClick={() => setView("list")}>List</button>
          <button className={view === "map" ? "active" : ""} onClick={() => setView("map")}>Map</button>
        </div>
      </div>

      {!items ? <p className="muted">Loading…</p> : (
        <>
          <p className="muted">{items.length} {items.length === 500 ? "+ " : ""}issue{items.length === 1 ? "" : "s"}</p>
          {view === "map" ? <MapView items={items} onPick={pick} /> : (
            <div className="table-wrap">
              <table className="issues">
                <thead><tr><th>Priority</th><th>Issue</th><th>Category</th><th>Ward</th><th>Reports</th><th>Status</th><th>Age</th></tr></thead>
                <tbody>
                  {items.map((c) => (
                    <tr key={c.id} onClick={() => pick(c)} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && pick(c)}>
                      <td><PriorityBadge level={c.priority_level} label={c.priority_label} /></td>
                      <td><strong>#{c.id}</strong> {c.title}</td>
                      <td>{c.category_label}</td>
                      <td>{c.ward_name || "-"}</td>
                      <td>{c.report_count}</td>
                      <td><StatusChip status={c.status} label={c.status_label} /></td>
                      <td>{ago(c.created_at)}</td>
                    </tr>
                  ))}
                  {!items.length && <tr><td colSpan="7" className="muted">No issues match these filters.</td></tr>}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
