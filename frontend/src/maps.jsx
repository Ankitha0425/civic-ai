import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const BENGALURU = [12.9716, 77.5946];
const COLORS = { critical: "#c0483f", high: "#e08a3c", medium: "#e3b83f", low: "#5fa874" };

function baseMap(el) {
  const map = L.map(el).setView(BENGALURU, 11);
  // The public OpenStreetMap server is for light use only. For a deployment set VITE_TILE_URL to a keyed provider (MapTiler, Stadia, ...).
  L.tileLayer(import.meta.env.VITE_TILE_URL || "https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: import.meta.env.VITE_TILE_ATTRIBUTION || "&copy; OpenStreetMap contributors",
  }).addTo(map);
  return map;
}

export function MapView({ items, onPick }) {
  const el = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);

  useEffect(() => {
    map.current = baseMap(el.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => map.current.remove();
  }, []);

  useEffect(() => {
    layer.current.clearLayers();
    const pts = items.map((c) => {
      L.circleMarker([c.lat, c.lon], {
        radius: 5 + c.priority_score / 15,
        color: COLORS[c.priority_level],
        fillOpacity: 0.6,
      })
        .bindTooltip(`#${c.id} ${c.title} · ${c.priority_label}`)
        .on("click", () => onPick(c))
        .addTo(layer.current);
      return [c.lat, c.lon];
    });
    if (pts.length) map.current.fitBounds(pts, { padding: [30, 30], maxZoom: 15 });
  }, [items, onPick]);

  return <div ref={el} className="map" />;
}

export function LocationPicker({ value, onChange }) {
  const el = useRef(null);
  const map = useRef(null);
  const marker = useRef(null);
  const cb = useRef(onChange);
  cb.current = onChange;

  useEffect(() => {
    map.current = baseMap(el.current);
    map.current.on("click", (e) => cb.current({ lat: e.latlng.lat, lon: e.latlng.lng }));
    return () => map.current.remove();
  }, []);

  useEffect(() => {
    if (!value) return;
    if (!marker.current) marker.current = L.circleMarker([value.lat, value.lon], { radius: 9, color: "#a6423a", fillOpacity: 0.5 }).addTo(map.current);
    else marker.current.setLatLng([value.lat, value.lon]);
    map.current.setView([value.lat, value.lon], Math.max(map.current.getZoom(), 16));
  }, [value]);

  return <div ref={el} className="map small" />;
}
