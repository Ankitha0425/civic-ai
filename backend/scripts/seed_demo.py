"""Seed DEMO accounts and complaints placed inside the REAL ward polygons.

Usage (from backend/):  python scripts/seed_demo.py [N] [--reset] [--synthetic]
If data/raw/bangalore-extra/grievances exists, complaints are drawn from REAL BBMP records (see real_grievances.py for what is
real and what is invented); --synthetic forces the old fully synthetic seed.

Creates a commissioner, one officer per department, and 3 demo citizens. Passwords are random and
written to backend/DEMO_CREDENTIALS.txt (gitignored). Complaints are fake (descriptions say
[synthetic]); the ward boundaries they fall in are real.
"""
import random
import secrets
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shapely.geometry import Point

from app import models
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.security import hash_password
from app.services.duplicates import find_master
from app.services.priority import compute_priority
from app.services.wards import load_ward_index
from app.services.workflow import CATEGORY_LABEL

CATS = ["road", "streetlight", "water_supply", "drainage", "garbage", "other"]
CAT_WEIGHTS = [30, 20, 15, 15, 15, 5]
TITLES = {
    "road": ["Deep pothole on main road", "Road caved in after rain", "Broken footpath slabs", "Potholes near the junction"],
    "streetlight": ["Streetlight not working", "Entire lane dark at night", "Flickering street lamp", "Pole light hanging loose"],
    "water_supply": ["No water supply since morning", "Pipe leaking on the street", "Low pressure in taps", "Borewell pump fault"],
    "drainage": ["Drain overflowing onto road", "Sewage smell and blocked drain", "Open manhole cover missing", "Stagnant water after rain"],
    "garbage": ["Garbage not collected for days", "Illegal dumping at corner", "Overflowing dustbin", "Waste burning near park"],
    "other": ["Stray dog menace", "Encroachment on footpath", "Fallen tree branch"],
}
OFFICERS = [
    ("commissioner", None, "Commissioner Office", "commissioner@civicmind.example"),
    ("officer", "road", "Roads Officer", "roads@civicmind.example"),
    ("officer", "streetlight", "Lighting Officer", "lighting@civicmind.example"),
    ("officer", "water_supply", "Water Supply Officer", "water@civicmind.example"),
    ("officer", "drainage", "Drainage Officer", "drainage@civicmind.example"),
    ("officer", "garbage", "Solid Waste Officer", "waste@civicmind.example"),
]
CITIZENS = [
    ("Asha Rao", "asha@civicmind.example", "9876500001", "12 MG Road, Bengaluru", "560001"),
    ("Ravi Kumar", "ravi@civicmind.example", "9876500002", "45 Indiranagar 2nd Stage", "560038"),
    ("Meera Nair", "meera@civicmind.example", "9876500003", "7 Jayanagar 4th Block", "560011"),
]


def main(n: int, reset: bool, real: bool) -> None:
    rng = random.Random(42)
    settings = get_settings()
    idx = load_ward_index(settings.wards_geojson)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    if reset:
        for m in (models.Notification, models.ComplaintEvent, models.Complaint, models.User):
            db.query(m).delete()
        db.commit()
    if db.query(models.User).count():
        print("users already exist; run with --reset to recreate")
        return

    lines = ["CivicMind DEMO credentials (local dev only; do not reuse these passwords anywhere)", ""]
    officers = {}
    for role, dept, name, email in OFFICERS:
        pw = secrets.token_urlsafe(9)
        u = models.User(email=email, password_hash=hash_password(pw), full_name=name, role=role, department=dept)
        db.add(u)
        officers[dept] = u
        lines.append(f"{role:13} {CATEGORY_LABEL.get(dept, 'All departments'):20} {email}  {pw}")
    citizens = []
    lines.append("")
    for name, email, phone, addr, pin in CITIZENS:
        pw = secrets.token_urlsafe(9)
        u = models.User(email=email, password_hash=hash_password(pw), full_name=name, phone=phone,
                        address=addr, pincode=pin, role="citizen")
        db.add(u)
        citizens.append(u)
        lines.append(f"{'citizen':13} {'':20} {email}  {pw}")
    db.commit()
    Path("DEMO_CREDENTIALS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    now = datetime.now(UTC)
    specs = []
    real_stats = None
    if real:
        from real_grievances import load, sample
        recs, real_stats = load(idx)
        for r in sample(recs, n):
            specs.append({"cat": r["category"], "title": r["title"], "lat": r["lat"], "lon": r["lon"], "ward": r["ward"], "status": r["status"],
                          "desc": f"[real BBMP record {r['rid']}, {r['year']}: {r['sub']}] category, ward and status are real; "
                                  "location, text and time are synthetic",
                          "note": f"{r['title']}. (from real BBMP grievance {r['rid']}; demo location and time)"})
    else:
        geoms = list(zip(idx._geoms, idx._props, strict=True))
        while len(specs) < n:
            g, props = rng.choice(geoms)
            minx, miny, maxx, maxy = g.bounds
            pt = next((c for c in (Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy)) for _ in range(30)) if g.contains(c)), None)
            if pt is None:
                continue
            cat = rng.choices(CATS, CAT_WEIGHTS)[0]
            title = rng.choice(TITLES[cat])
            specs.append({"cat": cat, "title": title, "lat": pt.y, "lon": pt.x, "ward": props, "status": None,
                          "desc": f"[synthetic] {title.lower()}", "note": f"{title}. Please fix soon. (demo data)"})

    made = 0
    for sp in specs:
        cat, pt_lat, pt_lon, props = sp["cat"], sp["lat"], sp["lon"], sp["ward"]
        created = now - timedelta(days=rng.uniform(0, 21), hours=rng.uniform(0, 12))
        c = models.Complaint(
            user_id=rng.choice(citizens).id, title=sp["title"], note=sp["note"],
            lat=pt_lat, lon=pt_lon, address_text="", image_path="", category=cat,
            severity=rng.choices([1, 2, 3, 4, 5], [10, 25, 35, 20, 10])[0],
            description=sp["desc"], confidence=round(rng.uniform(0.55, 0.95), 2),
            ward_id=props["ward_id"], ward_name=props["ward_name"], report_count=1,
            status="submitted", created_at=created,
        )
        master = find_master(db, pt_lat, pt_lon, cat, settings.duplicate_radius_m)
        if master:
            master.report_count += 1
            c.duplicate_of = master.id
            c.status = master.status
            db.add(c)
            db.commit()
            made += 1
            continue

        status = sp["status"] or rng.choices(["submitted", "approved", "in_progress", "resolved", "rejected"], [38, 20, 20, 17, 5])[0]
        c.status = status
        db.add(c)
        db.flush()
        officer = officers.get(cat) or officers[None]
        db.add(models.ComplaintEvent(complaint_id=c.id, status="submitted", note="Issue reported", actor=citizens[0].full_name, created_at=created))
        t = created
        order = ["submitted", "approved", "in_progress", "resolved"]
        if status == "rejected":
            reason = "Closed as not relevant in the BBMP record" if real else "Duplicate of an already closed work order"
            db.add(models.ComplaintEvent(complaint_id=c.id, status="rejected", note=reason, actor=officer.full_name, created_at=t + timedelta(hours=6)))
        else:
            for st, note in (("approved", "Verified and approved"), ("in_progress", "Crew assigned"), ("resolved", "Work completed")):
                if order.index(st) > order.index(status):
                    break
                t = t + timedelta(hours=rng.uniform(4, 40))
                db.add(models.ComplaintEvent(complaint_id=c.id, status=st, note=note, actor=officer.full_name, created_at=t))
        p = compute_priority(c.category, c.severity, c.report_count, (now - created).total_seconds() / 86400, settings.sla_days)
        c.priority_score, c.priority_level, c.priority_explain = p["score"], p["level"], p["explain"]
        db.commit()
        made += 1
    kind = "REAL BBMP-derived" if real else "synthetic"
    if real_stats:
        print("real data:", real_stats)
    print(f"seeded {len(OFFICERS)} officers, {len(CITIZENS)} citizens, {made} {kind} complaints in real wards")
    from app.services.forecast_loader import load_csv

    print(f"forecast rows loaded: {load_csv(db)}")
    print("credentials written to backend/DEMO_CREDENTIALS.txt")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    have_real = (Path(__file__).resolve().parents[2] / "data" / "raw" / "bangalore-extra" / "grievances" / "bbmp_grievances_2025.csv").exists()
    main(int(args[0]) if args else 400, "--reset" in sys.argv, have_real and "--synthetic" not in sys.argv)
