from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, deferred, mapped_column

from .db import Base


def _now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    google_sub: Mapped[str | None] = mapped_column(
    String(255), unique=True, nullable=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    full_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20), default="")
    address: Mapped[str] = mapped_column(String(300), default="")
    pincode: Mapped[str] = mapped_column(String(10), default="")
    role: Mapped[str] = mapped_column(String(20), default="citizen")  # citizen | officer | commissioner
    department: Mapped[str | None] = mapped_column(String(32), nullable=True)  # officers: a category
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

class PhoneOTP(Base):
    __tablename__ = "phone_otps"

    id: Mapped[int] = mapped_column(primary_key=True)

    phone: Mapped[str] = mapped_column(
        String(20), index=True
    )

    otp_hash: Mapped[str] = mapped_column(String(64))

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    attempts: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now
    )


class PhoneOTPRequest(Base):
    __tablename__ = "phone_otp_requests"

    id: Mapped[int] = mapped_column(primary_key=True)

    phone: Mapped[str] = mapped_column(
        String(20), index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, index=True
    )


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(120), default="")
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    address_text: Mapped[str] = mapped_column(String(200), default="")
    note: Mapped[str] = mapped_column(Text, default="")  # the citizen's own text
    image_path: Mapped[str] = mapped_column(String(300), default="")
    # photo bytes when PHOTO_STORAGE=db (deferred: list queries never load them); image_path then holds a "db:<name>" marker
    image_blob: Mapped[bytes | None] = deferred(mapped_column(LargeBinary, nullable=True))
    image_type: Mapped[str] = mapped_column(String(30), default="")

    category: Mapped[str] = mapped_column(String(32), default="unclear", index=True)
    severity: Mapped[int] = mapped_column(Integer, default=1)  # 1..5
    description: Mapped[str] = mapped_column(Text, default="")  # model's one-line description
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    ward_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    ward_name: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # submitted -> approved -> in_progress -> resolved  (or rejected)
    status: Mapped[str] = mapped_column(String(20), default="submitted", index=True)
    duplicate_of: Mapped[int | None] = mapped_column(ForeignKey("complaints.id"), nullable=True, index=True)
    report_count: Mapped[int] = mapped_column(Integer, default=1)

    priority_score: Mapped[float] = mapped_column(Float, default=0.0)  # snapshot; live value is recomputed
    priority_level: Mapped[str] = mapped_column(String(12), default="low")
    priority_explain: Mapped[dict] = mapped_column(JSON, default=dict)


class ComplaintEvent(Base):
    __tablename__ = "complaint_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(100), default="System")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    complaint_id: Mapped[int | None] = mapped_column(ForeignKey("complaints.id"), nullable=True)
    message: Mapped[str] = mapped_column(String(400))
    read: Mapped[bool] = mapped_column(Boolean, default=False)


class CopilotProposal(Base):
    """An action the Copilot suggests. Nothing happens until an officer approves it."""

    __tablename__ = "copilot_proposals"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    kind: Mapped[str] = mapped_column(String(20))  # escalate | reroute
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)  # department that owns the issue (for scoping)
    reason: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)  # pending | approved | rejected
    decided_by: Mapped[str] = mapped_column(String(100), default="")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Briefing(Base):
    """One generated daily briefing per scope (a department, or all) per day."""

    __tablename__ = "briefings"
    __table_args__ = (UniqueConstraint("scope", "day", name="uq_briefing_scope_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    scope: Mapped[str] = mapped_column(String(32))
    day: Mapped[datetime] = mapped_column(Date)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    text: Mapped[str] = mapped_column(Text, default="")


class Forecast(Base):
    """Expected complaints per ward and category over the next weeks, loaded by scripts/build_forecast.py (batch, not live ML)."""

    __tablename__ = "forecasts"

    id: Mapped[int] = mapped_column(primary_key=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    ward_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    ward_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(32), index=True)
    horizon_weeks: Mapped[int] = mapped_column(Integer, default=4)
    expected_total: Mapped[float] = mapped_column(Float)  # expected complaints over the whole horizon
    method: Mapped[str] = mapped_column(String(200), default="")
    note: Mapped[str] = mapped_column(String(300), default="")
