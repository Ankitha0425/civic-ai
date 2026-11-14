"""Load REAL BBMP grievance records (OpenCity, 2020-2025) and map them onto this app's categories and ward polygons.

Real fields kept: category/sub-category, ward name, status, record id, year. NOT in the source and therefore invented
by the seeder: coordinates (a random point inside the matched ward), citizen text, and timestamps (re-scattered into the
last weeks so priority ageing makes sense in a demo). Staff names are deliberately never read.

The grievances use the OLD ward names (2020-2025). Each name is matched to the 2022 polygons first (their centroid area
is then looked up in the current 369-ward map by the caller), then to the current names; unmatched rows are dropped.
"""
import csv
import json
import random
import re
from collections import defaultdict
from pathlib import Path

from shapely.geometry import Point, shape

DATA = Path(__file__).resolve().parents[2] / "data" / "raw" / "bangalore-extra" / "grievances"
OLD_WARDS = Path(__file__).resolve().parents[1] / "app" / "data" / "wards_243_bbmp2022.geojson"

SUB_TO_CAT = {
    "road side drains": "drainage", "water stagnation": "drainage", "maintenance of swd": "drainage",
    "sewerage water left in swd": "drainage", "garbage thrown in storm water drain": "drainage",
    "water related issue": "water_supply", "water leakage on road": "water_supply",
}
CAT_TO_CAT = {
    "electrical": "streetlight", "solid waste (garbage) related": "garbage", "water crisis": "water_supply",
    "road maintenance(engg)": "road", "road infrastructure": "road", "major roads": "road", "storm  water drain(swd)": "drainage",
}
SKIP_SUB = {"footpath encroachment", "debris removal / construction material", "unauthorised constructions", "others"}
TITLE = {
    "street light not working": "Streetlight not working", "potholes": "Pothole on the road", "garbage dump": "Garbage dump needs clearing",
    "garbage vehicle not arrived": "Garbage vehicle did not come", "road side drains": "Roadside drain blocked or overflowing",
    "water stagnation": "Stagnant water on the road", "road cutting": "Road cut left unrepaired", "footpath": "Damaged footpath",
    "sweeping not done": "Road sweeping not done", "dead animal(s)": "Dead animal on the road",
    "requirement for new street lights": "New streetlight needed", "street lights switched on during day time": "Streetlight on in the daytime",
    "burning of garbage in open space": "Garbage burning in the open", "water leakage on road": "Water pipe leaking on the road",
}
STATUS = {"closed": "resolved", "resolved": "resolved", "registered": "submitted", "in progress": "in_progress",
          "reopen": "approved", "long term solution": "in_progress", "rejected": "rejected", "non relevant": "rejected"}
OPEN = {"submitted", "approved", "in_progress"}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\bward\b", "", s.lower()))


def _old_polygons() -> dict[str, object]:
    out = {}
    for f in json.loads(OLD_WARDS.read_text(encoding="utf-8"))["features"]:
        out.setdefault(norm(f["properties"]["ward_name"]), shape(f["geometry"]))
    return out


def point_in(g, rng: random.Random):
    minx, miny, maxx, maxy = g.bounds
    for _ in range(60):
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if g.contains(p):
            return p
    return g.representative_point()


def load(new_index, years=(2024, 2025), seed=42) -> tuple[list[dict], dict]:
    """Return (records, stats). Each record: category, title, sub, status, ward (props of the CURRENT map), lat, lon, rid, year."""
    rng = random.Random(seed)
    old = _old_polygons()
    new_by_name = defaultdict(list)
    for g, p in zip(new_index._geoms, new_index._props, strict=True):
        new_by_name[norm(re.sub(r"\s*\([A-Za-z]+\)$", "", p["ward_name"]))].append(g)
    recs, seen, kept, dropped_ward, dropped_cat = [], 0, 0, 0, 0
    for y in years:
        f = DATA / f"bbmp_grievances_{y}.csv"
        with f.open(encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                seen += 1
                sub = r["Sub Category"].strip().lower()
                cat = None if sub in SKIP_SUB else SUB_TO_CAT.get(sub) or CAT_TO_CAT.get(r["Category"].strip().lower())
                st = STATUS.get(r["Grievance Status"].strip().lower())
                if not cat or not st:
                    dropped_cat += 1
                    continue
                key = norm(r["Ward Name"])
                geom = old.get(key) or (new_by_name[key][0] if len(new_by_name.get(key, [])) == 1 else None)
                if geom is None:
                    dropped_ward += 1
                    continue
                pt = point_in(geom, rng)
                ward = new_index.lookup(pt.y, pt.x)
                if not ward:
                    dropped_ward += 1
                    continue
                kept += 1
                recs.append({"category": cat, "sub": r["Sub Category"].strip(), "title": TITLE.get(sub, r["Sub Category"].strip().capitalize()),
                             "status": st, "ward": ward, "lat": pt.y, "lon": pt.x, "rid": r["Complaint ID"], "year": y})
    return recs, {"rows_read": seen, "kept": kept, "dropped_unmapped_category_or_status": dropped_cat, "dropped_unmatched_ward": dropped_ward}


def sample(recs: list[dict], n: int, open_share=0.45, seed=42) -> list[dict]:
    """Stratified draw: categories by sqrt of their real size (so rare water issues still appear), and `open_share` of
    open issues (real data is ~86% closed, which would leave an empty-looking officer queue)."""
    rng = random.Random(seed)
    by = defaultdict(lambda: {"open": [], "done": []})
    for r in recs:
        by[r["category"]]["open" if r["status"] in OPEN else "done"].append(r)
    tot = {c: len(v["open"]) + len(v["done"]) for c, v in by.items()}
    w = {c: t ** 0.5 for c, t in tot.items()}
    z = sum(w.values())
    out = []
    for c, v in by.items():
        k = round(n * w[c] / z)
        ko = min(len(v["open"]), round(k * open_share))
        out += rng.sample(v["open"], ko) + rng.sample(v["done"], min(len(v["done"]), k - ko))
    rng.shuffle(out)
    return out[:n]
