"""Normalise a ward-boundary GeoJSON or KML file into app/data/wards.geojson.

Usage (from backend/):
  python scripts/import_wards.py SOURCE.geojson|SOURCE.kml --list-keys          # show property names, then pick them
  python scripts/import_wards.py SOURCE --id-key KGISWardNo --name-key KGISWardName [--out app/data/wards.geojson]

Keys can combine properties with '+': --id-key Corporation+ward_id (-> "North-2", unique when numbers restart per corporation)
and --name-key ward_name+Corporation (-> "Aerocity Ward (North)").
KML: use `name` for the Placemark name, or any ExtendedData field name. Checks: polygons only, valid geometry, unique ids,
coordinates plausibly in India (warns if lon/lat look swapped). Files from the internet are untrusted: KML with a DOCTYPE or
ENTITY declaration is rejected (XML entity-expansion attacks).
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon, mapping, shape


def _ring(text: str) -> list[tuple[float, float]]:
    pts = []
    for tok in text.split():
        parts = tok.split(",")
        if len(parts) >= 2:
            pts.append((float(parts[0]), float(parts[1])))
    return pts


def _strip(tag: str) -> str:
    return tag.split("}", 1)[-1]  # drop the XML namespace


def load_kml(path: Path) -> list[tuple[dict, object]]:
    raw = path.read_bytes()
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise SystemExit("refusing KML with DOCTYPE/ENTITY declarations")
    root = ET.fromstring(raw)
    out = []
    for pm in (e for e in root.iter() if _strip(e.tag) == "Placemark"):
        props, polys = {}, []
        for e in pm.iter():
            tag = _strip(e.tag)
            if tag == "name" and e.text and "name" not in props:
                props["name"] = e.text.strip()
            elif tag in ("SimpleData", "Data") and e.get("name"):
                val = e.text if tag == "SimpleData" else next((c.text for c in e if _strip(c.tag) == "value"), None)
                props[e.get("name")] = (val or "").strip()
            elif tag == "Polygon":
                outer = next((c for c in e.iter() if _strip(c.tag) == "outerBoundaryIs"), None)
                if outer is None:
                    continue
                shell = _ring(next(c.text for c in outer.iter() if _strip(c.tag) == "coordinates"))
                holes = [_ring(next(c.text for c in h.iter() if _strip(c.tag) == "coordinates"))
                         for h in e.iter() if _strip(h.tag) == "innerBoundaryIs"]
                if len(shell) >= 4:
                    polys.append(Polygon(shell, [h for h in holes if len(h) >= 4]))
        if polys:
            out.append((props, polys[0] if len(polys) == 1 else MultiPolygon(polys)))
    return out


def load_geojson(path: Path) -> list[tuple[dict, object]]:
    src = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for i, f in enumerate(src.get("features", [])):
        geom = f.get("geometry")
        if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
            print(f"skip feature {i}: not a polygon", file=sys.stderr)
            continue
        out.append((f.get("properties") or {}, shape(geom)))
    return out


def _val(props: dict, key: str, sep: str) -> str:
    """`key` may be several property names joined by '+', e.g. Corporation+ward_id. Parts are joined with `sep`."""
    return sep.join(str(props.get(k, "")).strip() for k in key.split("+")).strip()


def _name(props: dict, key: str, wid: str) -> str:
    parts = [str(props.get(k, "")).strip() for k in key.split("+")]
    if not parts[0]:
        return wid
    return parts[0] + (f" ({' '.join(parts[1:])})" if len(parts) > 1 and any(parts[1:]) else "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--id-key")
    ap.add_argument("--name-key")
    ap.add_argument("--list-keys", action="store_true")
    ap.add_argument("--out", default="app/data/wards.geojson")
    a = ap.parse_args()

    src = Path(a.source)
    feats_in = load_kml(src) if src.suffix.lower() == ".kml" else load_geojson(src)
    if a.list_keys:
        print(f"{len(feats_in)} polygon features; first feature properties:")
        # ascii-escaped: Kannada names crash a cp1252 Windows console
        print(json.dumps(feats_in[0][0], indent=2) if feats_in else "(none)")
        return 0
    if not a.id_key or not a.name_key:
        ap.error("--id-key and --name-key are required (use --list-keys to see them)")

    feats, seen = [], set()
    for i, (props, g) in enumerate(feats_in):
        if g.is_empty:
            print(f"skip feature {i}: empty", file=sys.stderr)
            continue
        if not g.is_valid:
            g = g.buffer(0)
        wid = _val(props, a.id_key, "-")
        if not wid or wid in seen:
            print(f"skip feature {i}: missing/duplicate id {wid!r}", file=sys.stderr)
            continue
        seen.add(wid)
        minx, miny, _maxx, _maxy = g.bounds
        if not (60 < minx < 100 and 5 < miny < 40):
            print(f"warning: ward {wid} bounds {g.bounds} outside India (lon/lat swapped?)", file=sys.stderr)
        feats.append({
            "type": "Feature",
            "properties": {"ward_id": wid, "ward_name": _name(props, a.name_key, wid)},
            "geometry": json.loads(json.dumps(mapping(g))),
        })
    if not feats:
        print("no usable wards found", file=sys.stderr)
        return 1
    Path(a.out).write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    print(f"wrote {len(feats)} wards to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
