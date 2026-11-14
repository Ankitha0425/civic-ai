"""Fetch Bengaluru hospitals/clinics and schools/colleges from OpenStreetMap (Overpass API) into app/data/pois.json.

Data (c) OpenStreetMap contributors, ODbL 1.0: https://www.openstreetmap.org/copyright
Used only for the "near a school or hospital" term of the priority score.
Usage (from backend/): python scripts/fetch_pois.py
"""
import json
import time
from pathlib import Path

import httpx

OUT = Path(__file__).resolve().parents[1] / "app" / "data" / "pois.json"
QUERY = """
[out:json][timeout:120];
area["name"="Bengaluru"]["boundary"="administrative"]->.a;
(
  nwr(area.a)["amenity"~"^(hospital|clinic)$"];
  nwr(area.a)["amenity"~"^(school|college)$"];
);
out center tags;
"""


def main() -> None:
    elements = None
    for attempt in range(4):
        r = httpx.post("https://overpass-api.de/api/interpreter", data={"data": QUERY}, timeout=180,
                       headers={"User-Agent": "civicmind-student-project"})
        if r.status_code == 200:
            elements = r.json()["elements"]
            break
        time.sleep(10 * (attempt + 1))
    if elements is None:
        raise SystemExit(f"Overpass failed (last status {r.status_code})")
    pois = []
    for e in elements:
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        a = (e.get("tags") or {}).get("amenity")
        if lat is None or lon is None or a is None:
            continue
        pois.append([round(lat, 6), round(lon, 6), "hospital" if a in ("hospital", "clinic") else "school"])
    OUT.write_text(json.dumps({"source": "OpenStreetMap contributors, ODbL 1.0", "fetched": time.strftime("%Y-%m-%d"),
                               "pois": pois}), encoding="utf-8")
    kinds = {k: sum(1 for p in pois if p[2] == k) for k in ("hospital", "school")}
    print(f"wrote {len(pois)} POIs {kinds} to {OUT}")


if __name__ == "__main__":
    main()
