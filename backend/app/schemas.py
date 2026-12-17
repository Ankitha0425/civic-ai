import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(max_length=200)
    phone: str
    address: str = Field(min_length=5, max_length=300)
    pincode: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("enter a valid email address")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        digits = re.sub(r"[\s-]", "", v)
        digits = digits.removeprefix("+91")
        if not re.fullmatch(r"[6-9]\d{9}", digits):
            raise ValueError("enter a valid 10-digit Indian mobile number")
        return digits

    @field_validator("pincode")
    @classmethod
    def _pin(cls, v: str) -> str:
        v = v.strip()
        if not re.fullmatch(r"\d{6}", v):
            raise ValueError("pincode must be 6 digits")
        return v

    @field_validator("full_name", "address")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=128)
class GoogleLoginIn(BaseModel):
    credential: str = Field(min_length=20, max_length=5000)
class PhoneOTPRequestIn(BaseModel):
    phone: str = Field(min_length=10, max_length=13)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        digits = re.sub(r"[\s-]", "", v).removeprefix("+91")
        if not re.fullmatch(r"[6-9]\d{9}", digits):
            raise ValueError("enter a valid 10-digit Indian mobile number")
        return digits


class PhoneOTPVerifyIn(BaseModel):
    phone: str = Field(min_length=10, max_length=13)
    otp: str = Field(pattern=r"^\d{6}$")

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        digits = re.sub(r"[\s-]", "", v).removeprefix("+91")
        if not re.fullmatch(r"[6-9]\d{9}", digits):
            raise ValueError("enter a valid 10-digit Indian mobile number")
        return digits
class ForgotPasswordIn(BaseModel):
    email: str = Field(max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("enter a valid email address")
        return v


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)
class ChangePasswordIn(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)



class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    address: str
    pincode: str
    role: str
    department: str | None
    department_label: str | None


class AuthOut(BaseModel):
    token: str
    user: UserOut


class EventOut(BaseModel):
    status: str
    status_label: str
    note: str
    actor: str
    created_at: datetime


class ComplaintOut(BaseModel):
    id: int
    created_at: datetime
    title: str
    note: str
    address_text: str
    lat: float
    lon: float
    category: str
    category_label: str
    severity: int
    description: str
    confidence: float
    ward_id: str | None
    ward_name: str | None
    status: str
    status_label: str
    progress: int
    duplicate_of: int | None
    report_count: int
    priority_score: float
    priority_level: str
    priority_label: str
    priority_explain: dict
    has_photo: bool
    reporter: str | None = None  # shown to officers only
    events: list[EventOut] | None = None


class CreateResult(BaseModel):
    complaint: ComplaintOut
    message: str
    merged: bool


class TransitionIn(BaseModel):
    status: str
    note: str = Field("", max_length=500)


class CategoryIn(BaseModel):
    category: str


class NotificationOut(BaseModel):
    id: int
    created_at: datetime
    complaint_id: int | None
    message: str
    read: bool


class CategoryCount(BaseModel):
    category: str
    label: str
    total: int
    active: int
    fix_immediately: int


class WardSummary(BaseModel):
    ward_id: str | None
    ward_name: str | None
    open_issues: int
    by_category: dict[str, int]
    top_priority_score: float
    top_priority_level: str
    top_priority_label: str
