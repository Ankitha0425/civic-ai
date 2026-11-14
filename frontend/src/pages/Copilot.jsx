import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Alert, ago } from "../ui.jsx";

const KIND = { escalate: "Escalate", reroute: "Re-route" };

function ResultTable({ result }) {
  if (!result || !result.rows?.length) return null;
  const idCol = result.columns.indexOf("Issue");
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{result.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>
          {result.rows.slice(0, 12).map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{j === idCol && typeof v === "number" ? <Link to={`/officer/issue/${v}`}>#{v}</Link> : String(v)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Copilot() {
  const { user } = useAuth();
  const [open, setOpen] = useState(true);
  const [briefing, setBriefing] = useState(null);
  const [examples, setExamples] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState(null);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [showAll, setShowAll] = useState(false);

  const loadProposals = () => api("/officer/copilot/proposals").then(setProposals).catch((e) => setError(e.message));

  useEffect(() => {
    api("/officer/copilot/briefing").then(setBriefing).catch((e) => setError(e.message));
    api("/officer/copilot/examples").then((r) => setExamples(r.examples)).catch(() => {});
    loadProposals();
  }, []);

  async function ask(text) {
    const question = (text ?? q).trim();
    if (question.length < 3) { setError("Type a question first."); return; }
    setBusy(true); setError(""); setInfo("");
    try {
      setAnswer(await api("/officer/copilot/ask", { method: "POST", body: { question } }));
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function generate() {
    setBusy(true); setError(""); setInfo("");
    try {
      const r = await api("/officer/copilot/proposals/generate", { method: "POST" });
      setInfo(r.created ? `${r.created} new suggestion(s) added.` : "No new suggestions right now.");
      await loadProposals();
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function decide(p, approve) {
    setBusy(true); setError(""); setInfo("");
    try {
      await api(`/officer/copilot/proposals/${p.id}/decision`, { method: "POST", body: { approve, note: "" } });
      setInfo(approve ? "Done. The change was applied and logged on the issue." : "Dismissed.");
      await loadProposals();
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  const canApprove = (p) => p.kind === "escalate" || user.role === "commissioner";

  return (
    <section className="card copilot" aria-label="Copilot">
      <div className="issue-top">
        <h2 style={{ margin: 0 }}>Copilot</h2>
        <button className="btn" onClick={() => setOpen(!open)} aria-expanded={open}>{open ? "Hide" : "Show"}</button>
      </div>
      {open && (
        <>
          <Alert>{error}</Alert>
          {info && <Alert kind="success">{info}</Alert>}
          {briefing && (
            <div className="briefing">
              <strong>Today</strong>
              <p>{briefing.text}</p>
            </div>
          )}

          <form className="ask" onSubmit={(e) => { e.preventDefault(); ask(); }}>
            <label htmlFor="copilot-q" className="sr-only">Ask about your issues</label>
            <input id="copilot-q" value={q} maxLength={400} onChange={(e) => setQ(e.target.value)} placeholder="Ask about your issues, wards or priorities…" />
            <button className="btn primary" disabled={busy}>{busy ? "Working…" : "Ask"}</button>
          </form>
          <div className="chips" aria-label="Example questions">
            {examples.map((x) => <button key={x} type="button" className="chip-btn" onClick={() => { setQ(x); ask(x); }}>{x}</button>)}
          </div>

          {answer && (
            <div className={`answer ${answer.abstained ? "abstained" : ""}`} role="status">
              <p><strong>{answer.abstained ? "I can't answer that from the data. " : ""}</strong>{answer.answer}</p>
              <ResultTable result={answer.result} />
              {answer.result?.sources?.length > 0 && (
                <small className="muted">
                  Based on: {answer.result.sources.slice(0, 8).map((s) => (s.type === "complaint" ? `issue #${s.id}` : s.type === "ward" ? s.name : s.id)).join(", ")}
                  {answer.result.note ? ` · ${answer.result.note}` : ""}
                </small>
              )}
              <small className="muted"> · {answer.mode === "rules" ? "answered with fixed rules" : "question understood by AI, numbers checked against your data"}</small>
            </div>
          )}

          <div className="issue-top" style={{ marginTop: 16 }}>
            <h3 style={{ margin: 0 }}>Suggestions for you <span className="count">{proposals.length}</span></h3>
            <button className="btn" onClick={generate} disabled={busy}>Check for suggestions</button>
          </div>
          <p className="muted">The Copilot only suggests. Nothing changes until you approve it.</p>
          {(showAll ? proposals : proposals.slice(0, 8)).map((p) => (
            <div key={p.id} className="proposal">
              <div>
                <span className="chip">{KIND[p.kind] || p.kind}</span>{" "}
                <Link to={`/officer/issue/${p.complaint_id}`}><strong>#{p.complaint_id}</strong> {p.title}</Link>
                <div className="meta">{p.category_label} · {p.ward_name || "-"} · suggested {ago(p.created_at)}</div>
                <div>{p.reason}</div>
              </div>
              <div className="row" style={{ gap: 8, flex: "0 0 auto" }}>
                {canApprove(p) && <button className="btn primary" disabled={busy} onClick={() => decide(p, true)}>Approve</button>}
                <button className="btn" disabled={busy} onClick={() => decide(p, false)}>Dismiss</button>
              </div>
            </div>
          ))}
          {proposals.length > 8 && <button className="btn" onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer" : `Show all ${proposals.length}`}</button>}
          {!proposals.length && <p className="muted">No suggestions waiting.</p>}
        </>
      )}
    </section>
  );
}
