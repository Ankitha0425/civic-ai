"""Create (or reset the password of) a real officer or commissioner account. No demo data is touched.

Usage (from backend/, with DATABASE_URL pointing at the target database):
  python scripts/create_officer.py --email roads@city.example --name "Roads Officer" --role officer --department road
  python scripts/create_officer.py --email boss@city.example --name "Commissioner" --role commissioner
The password is typed at a hidden prompt (or read from CIVIC_OFFICER_PASSWORD for automation), never passed as an argument,
so it does not end up in shell history. Minimum 12 characters.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app import models
from app.db import Base, SessionLocal, engine
from app.security import hash_password
from app.services.workflow import CATEGORY_LABEL


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--role", choices=["officer", "commissioner"], required=True)
    ap.add_argument("--department", choices=[c for c in CATEGORY_LABEL if c not in ("unclear",)], help="required for officers")
    a = ap.parse_args()
    if a.role == "officer" and not a.department:
        ap.error("--department is required for an officer")
    pw = os.environ.get("CIVIC_OFFICER_PASSWORD") or getpass.getpass("Password (12+ characters): ")
    if len(pw) < 12:
        print("password must be at least 12 characters", file=sys.stderr)
        return 1
    Base.metadata.create_all(engine)  # no-op when the schema already exists (migrations normally did it)
    db = SessionLocal()
    email = a.email.strip().lower()
    u = db.scalar(select(models.User).where(models.User.email == email))
    if u is None:
        u = models.User(email=email, full_name=a.name, role=a.role, department=a.department if a.role == "officer" else None, password_hash=hash_password(pw))
        db.add(u)
        verb = "created"
    else:
        if u.role == "citizen":
            print("that email belongs to a citizen account; use another address", file=sys.stderr)
            return 1
        u.full_name, u.role, u.department, u.password_hash, u.is_active = a.name, a.role, a.department if a.role == "officer" else None, hash_password(pw), True
        verb = "updated"
    db.commit()
    print(f"{verb} {a.role} {email}" + (f" ({CATEGORY_LABEL[a.department]})" if a.role == "officer" else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
