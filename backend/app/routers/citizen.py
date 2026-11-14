import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import Settings, get_settings
from ..db import get_db
from ..security import current_user, require_citizen
from ..services.classifier import Classifier, get_classifier
from ..services.duplicates import find_master
from ..services.pois import load_pois
from ..services.presenters import serialize
from ..services.priority import compute_priority
from ..services.wards import load_ward_index
from ..services.workflow import CATEGORY_LABEL, add_event, can_act, notify

router = APIRouter(prefix="/api/v1", tags=["citizen"])

MAX_BYTES = 8 * 1024 * 1024
_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def get_classifier_dep(settings: Settings = Depends(get_settings)) -> Classifier:
    return get_classifier(settings)


def sniff_image_type(data: bytes) -> str | None:
    """Trust the bytes, not the client's Content-Type header."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.get("/categories")
def categories():
    return [{"category": k, "label": v} for k, v in CATEGORY_LABEL.items() if k != "unclear"]


@router.post("/complaints", response_model=schemas.CreateResult, status_code=201)
def create_complaint(  # sync on purpose: the classifier does blocking network I/O (runs in a threadpool)
    title: str = Form(..., min_length=3, max_length=120),
    text: str = Form("", max_length=2000),
    lat: float = Form(..., ge=-90, le=90),
    lon: float = Form(..., ge=-180, le=180),
    address_text: str = Form("", max_length=200),
    photo: UploadFile | None = File(None),
    user: models.User = Depends(require_citizen),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    classifier: Classifier = Depends(get_classifier_dep),
):
    data: bytes | None = None
    media_type: str | None = None
    if photo is not None and photo.filename:
        data = photo.file.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            raise HTTPException(413, "photo is empty or larger than 8 MB")
        media_type = sniff_image_type(data)
        if media_type is None:
            raise HTTPException(415, "photo must be a JPEG, PNG or WebP image")
    text = text.strip()
    if data is None and len(text) < 10:
        raise HTTPException(422, "describe the issue (at least 10 characters) or attach a photo")

    image_name, blob = "", None
    if data:
        image_name = f"{uuid.uuid4().hex}{_EXT[media_type]}"
        if settings.photo_storage == "db":
            blob = data
            image_name = "db:" + image_name
        else:
            upload_dir = Path(settings.upload_dir)
            upload_dir.mkdir(parents=True, exist_ok=True)
            (upload_dir / image_name).write_bytes(data)

    cls = classifier.classify(data, media_type, f"{title}. {text}".strip())
    ward = load_ward_index(settings.wards_geojson).lookup(lat, lon)

    c = models.Complaint(
        user_id=user.id, title=title.strip(), note=text, lat=lat, lon=lon,
        address_text=address_text.strip(), image_path=image_name, image_blob=blob, image_type=media_type or "",
        category=cls.category, severity=cls.severity, description=cls.description,
        confidence=cls.confidence,
        ward_id=ward["ward_id"] if ward else None, ward_name=ward["ward_name"] if ward else None,
        status="submitted", report_count=1,  # column defaults only apply at flush
    )
    where = c.ward_name or "your area"
    dept = CATEGORY_LABEL[c.category]

    master = find_master(db, lat, lon, cls.category, settings.duplicate_radius_m)
    merged = master is not None
    if master:
        master.report_count += 1
        master.severity = max(master.severity, cls.severity)
        c.duplicate_of = master.id
        c.status = master.status
        db.add(c)
        db.flush()
        add_event(db, master, master.status, f"Another citizen reported the same issue ({master.report_count} reports)")
        message = (
            f"Thanks. Others nearby already reported this issue, so yours was linked to report #{master.id} "
            f"({master.report_count} reports now). That raises its priority with the {dept} department."
        )
        target = master
    else:
        db.add(c)
        db.flush()
        add_event(db, c, "submitted", "Issue reported and forwarded to the department", user.full_name)
        message = (
            f"Your issue was forwarded to the {dept} department in {where}. "
            "You can follow its progress under My issues."
        )
        target = c
    if c.category == "unclear":
        message = (
            "Your issue was received. We could not tell its type automatically, so the commissioner's "
            "office will review and route it."
        )

    poi = load_pois(settings.pois_json).proximity(target.lat, target.lon)
    p = compute_priority(target.category, target.severity, target.report_count, 0, settings.sla_days, poi)
    target.priority_score, target.priority_level, target.priority_explain = p["score"], p["level"], p["explain"]
    c.priority_score, c.priority_level, c.priority_explain = p["score"], p["level"], p["explain"]
    notify(db, user.id, c.id, message)
    db.commit()
    return schemas.CreateResult(complaint=serialize(db, c, settings.sla_days, with_events=True), message=message, merged=merged)


@router.get("/complaints/mine", response_model=list[schemas.ComplaintOut])
def my_complaints(
    user: models.User = Depends(require_citizen),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    rows = db.scalars(
        select(models.Complaint).where(models.Complaint.user_id == user.id).order_by(models.Complaint.created_at.desc())
    ).all()
    return [serialize(db, c, settings.sla_days) for c in rows]


def _load_visible(db: Session, cid: int, user: models.User) -> models.Complaint:
    c = db.get(models.Complaint, cid)
    if not c:
        raise HTTPException(404, "not found")
    if user.role == "citizen":
        if c.user_id != user.id:
            raise HTTPException(404, "not found")  # 404, not 403: do not reveal other people's ticket ids
    else:
        root = db.get(models.Complaint, c.duplicate_of) if c.duplicate_of else c
        if not can_act(user, root):
            raise HTTPException(403, "this issue belongs to another department")
    return c


@router.get("/complaints/{cid}", response_model=schemas.ComplaintOut)
def get_complaint(
    cid: int,
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    c = _load_visible(db, cid, user)
    return serialize(db, c, settings.sla_days, with_events=True, with_reporter=user.role != "citizen")


@router.get("/complaints/{cid}/photo")
def complaint_photo(
    cid: int,
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    c = _load_visible(db, cid, user)
    if not c.image_path:
        raise HTTPException(404, "no photo")
    if c.image_blob:
        return Response(c.image_blob, media_type=c.image_type or "application/octet-stream",
                        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})
    path = Path(settings.upload_dir) / Path(c.image_path).name
    if not path.is_file():
        raise HTTPException(404, "no photo")
    return FileResponse(path)


@router.get("/notifications", response_model=list[schemas.NotificationOut])
def notifications(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(models.Notification)
        .where(models.Notification.user_id == user.id)
        .order_by(models.Notification.created_at.desc(), models.Notification.id.desc())
        .limit(50)
    ).all()


@router.post("/notifications/read-all", status_code=204)
def read_all(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    for n in db.scalars(
        select(models.Notification).where(models.Notification.user_id == user.id, models.Notification.read.is_(False))
    ).all():
        n.read = True
    db.commit()

