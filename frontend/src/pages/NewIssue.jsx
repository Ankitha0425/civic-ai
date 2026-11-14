import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { LocationPicker } from "../maps.jsx";
import { Alert, PriorityBadge } from "../ui.jsx";

export default function NewIssue() {
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [address, setAddress] = useState("");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loc, setLoc] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!file) return setPreview(null);
    const u = URL.createObjectURL(file);
    setPreview(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  function useMyLocation() {
    setError("");
    if (!navigator.geolocation) return setError("This browser cannot share your location. Tap the map instead.");
    navigator.geolocation.getCurrentPosition(
      (p) => setLoc({ lat: p.coords.latitude, lon: p.coords.longitude }),
      () => setError("Could not get your location. Allow location access, or tap the map to place the pin."),
      { enableHighAccuracy: true, timeout: 15000 }
    );
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (!loc) return setError("Place the pin on the map, or use your location.");
    if (!file && text.trim().length < 10) return setError("Describe the issue (at least 10 characters) or attach a photo.");
    const form = new FormData();
    form.append("title", title);
    form.append("text", text);
    form.append("lat", loc.lat);
    form.append("lon", loc.lon);
    form.append("address_text", address);
    if (file) form.append("photo", file);
    setBusy(true);
    try {
      setResult(await api("/complaints", { method: "POST", form }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    const c = result.complaint;
    return (
      <div className="card success">
        <h1>Issue sent</h1>
        <Alert kind="success">{result.message}</Alert>
        <p>
          <strong>#{c.id} {c.title}</strong><br />
          {c.category_label} · {c.ward_name || "ward not identified"} · <PriorityBadge level={c.priority_level} label={c.priority_label} />
        </p>
        <div className="row">
          <Link className="btn primary" to={`/app/issue/${c.id}`}>Track this issue</Link>
          <Link className="btn" to="/app">All my issues</Link>
        </div>
      </div>
    );
  }

  return (
    <form className="card" onSubmit={submit}>
      <h1>Report an issue</h1>
      <p className="muted">Describe it in words, add a photo, or both. We will route it to the right department.</p>
      <label>Short title
        <input required minLength={3} maxLength={120} placeholder="e.g. Deep pothole near the bus stop" value={title} onChange={(e) => setTitle(e.target.value)} />
      </label>
      <label>What is wrong? <small className="muted">(optional if you add a photo)</small>
        <textarea rows={4} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      <label>Photo <small className="muted">(optional if you describe it)</small>
        <input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={(e) => setFile(e.target.files[0] || null)} />
      </label>
      {preview && <img className="photo preview" src={preview} alt="Selected" />}
      <div className="loc-head">
        <strong>Location</strong>
        <button type="button" className="btn" onClick={useMyLocation}>Use my location</button>
      </div>
      <LocationPicker value={loc} onChange={setLoc} />
      <small className="muted">{loc ? `Pin set at ${loc.lat.toFixed(5)}, ${loc.lon.toFixed(5)}` : "Tap the map to drop a pin on the problem."}</small>
      <label>Landmark or address <small className="muted">(optional)</small>
        <input maxLength={200} value={address} onChange={(e) => setAddress(e.target.value)} />
      </label>
      <Alert>{error}</Alert>
      <button className="btn primary" disabled={busy}>{busy ? "Sending… (analysing your report)" : "Send issue"}</button>
    </form>
  );
}
