from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import Settings, get_settings
from ..db import get_db
from ..security import (
    _FAKE_HASH,
    create_password_reset_token,
    create_token,
    current_user,
    hash_password,
    hash_reset_token,
    rate_limit,
    verify_password,

)
import secrets
import hashlib
import hmac
import requests

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from ..services.presenters import user_out

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=schemas.AuthOut, status_code=201, dependencies=[Depends(rate_limit)])
def register(body: schemas.RegisterIn, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """Citizen self-registration. Officer accounts are never created here."""
    if db.scalar(select(models.User).where(models.User.email == body.email)):
        raise HTTPException(409, "an account with this email already exists")
    user = models.User(
        email=body.email, password_hash=hash_password(body.password), full_name=body.full_name,
        phone=body.phone, address=body.address, pincode=body.pincode, role="citizen",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "an account with this email already exists") from None
    return schemas.AuthOut(token=create_token(user, settings), user=user_out(user))


@router.post("/login", response_model=schemas.AuthOut, dependencies=[Depends(rate_limit)])
def login(body: schemas.LoginIn, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    user = db.scalar(select(models.User).where(models.User.email == body.email.strip().lower()))
    # Always run one scrypt verification so response time does not reveal whether the email exists.
    ok = verify_password(body.password, user.password_hash if user else _FAKE_HASH)
    if not user or not ok or not user.is_active:
        raise HTTPException(401, "incorrect email or password")
    return schemas.AuthOut(token=create_token(user, settings), user=user_out(user))


@router.post("/google", response_model=schemas.AuthOut, dependencies=[Depends(rate_limit)])
def google_login(
    body: schemas.GoogleLoginIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not settings.google_client_id:
        raise HTTPException(503, "Google login is not configured")

    try:
        info = id_token.verify_oauth2_token(
            body.credential,
            google_requests.Request(),
            settings.google_client_id,
        )
    except Exception:
        raise HTTPException(401, "Invalid Google sign-in token") from None

    email = (info.get("email") or "").strip().lower()
    subject = info.get("sub")

    if not email or info.get("email_verified") is not True or not subject:
        raise HTTPException(401, "Google account could not be verified")

    # Find returning Google users by Google's unique account ID.
    user = db.scalar(
        select(models.User).where(models.User.google_sub == subject)
    )

    if user:
        if user.role != "citizen":
            raise HTTPException(403, "Officer accounts must use officer sign in")
        if not user.is_active:
            raise HTTPException(403, "Account is not active")

        return schemas.AuthOut(
            token=create_token(user, settings),
            user=user_out(user),
        )

    # Do not automatically link an existing email/password account.
    existing_user = db.scalar(
        select(models.User).where(models.User.email == email)
    )

    if existing_user:
        if existing_user.role != "citizen":
            raise HTTPException(403, "Officer accounts must use officer sign in")
        raise HTTPException(
            409,
            "An account already exists with this email. Sign in using your password.",
        )

    user = models.User(
        email=email,
        google_sub=subject,
        password_hash=hash_password(secrets.token_urlsafe(32)),
        full_name=(info.get("name") or "Citizen").strip()[:100] or "Citizen",
        role="citizen",
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account already exists. Please sign in.") from None

    return schemas.AuthOut(
        token=create_token(user, settings),
        user=user_out(user),
    )


@router.post("/phone/request-otp", dependencies=[Depends(rate_limit)])
def request_phone_otp(
    body: schemas.PhoneOTPRequestIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not (
        (settings.env == "dev" and settings.database_url.startswith("sqlite"))
        or (
            settings.connectotp_mode == "live"
            and bool(settings.connectotp_live_api_key)
        )
    ):
        raise HTTPException(503, "Live phone OTP is not configured")

    phone = body.phone.replace(" ", "").replace("-", "").removeprefix("+91")

    if not phone.isdigit() or len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(400, "Enter a valid Indian mobile number")

    users = db.scalars(
        select(models.User).where(
            models.User.phone == phone,
            models.User.role == "citizen",
            models.User.is_active.is_(True),
        )
    ).all()


    if len(users) != 1:
        raise HTTPException(400, "Unable to process OTP request for this number")


    # Check OTP requests made by this phone in the last hour.
    now = datetime.now(UTC)
    one_hour_ago = now - timedelta(hours=1)

    recent_requests = db.scalars(
        select(models.PhoneOTPRequest)
        .where(
            models.PhoneOTPRequest.phone == phone,
            models.PhoneOTPRequest.created_at >= one_hour_ago,
        )
        .order_by(models.PhoneOTPRequest.created_at.desc())
    ).all()

    if len(recent_requests) >= 4:
        raise HTTPException(
            429,
            "Hourly OTP request limit reached. Please try again later.",
        )

    # Enforce a 60-second resend cooldown.
    if recent_requests:
        latest_request = recent_requests[0].created_at
        if latest_request.tzinfo is None:
            latest_request = latest_request.replace(tzinfo=UTC)

        elapsed = (now - latest_request).total_seconds()

        if elapsed < 60:
            remaining = int(60 - elapsed) + 1
            raise HTTPException(
                429,
                f"Please wait {remaining} seconds before requesting another OTP",
            )


    if settings.connectotp_mode == "live":
        provider_api_key = settings.connectotp_live_api_key
    elif settings.connectotp_mode == "test":
        provider_api_key = settings.connectotp_api_key
    else:
        raise HTTPException(500, "Invalid ConnectOTP mode")

    if not provider_api_key:
        raise HTTPException(500, "ConnectOTP API key is not configured")


    otp = f"{secrets.randbelow(1_000_000):06d}"

    try:
        response = requests.post(
            "https://api.connectotp.com/v1/otp",
            headers={
                "Authorization": f"Bearer {provider_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "phone": f"+91{phone}",
                "code": otp,
                "valid_minutes": 5,
            },
            timeout=10,
        )
    except requests.RequestException as exc:
        raise HTTPException(502, "OTP service is temporarily unavailable") from None

    if response.status_code == 429:
        raise HTTPException(
        429,
        "Too many OTP requests. Please try again later."
    )

    if response.status_code != 202:
        raise HTTPException(
        502,
        "ConnectOTP could not send the OTP. Please try again later."
    )

    # Remove older OTP records for this phone after provider acceptance.
    db.query(models.PhoneOTP).filter(
        models.PhoneOTP.phone == phone
    ).delete(synchronize_session=False)

    db.add(
        models.PhoneOTP(
            phone=phone,
            otp_hash=hashlib.sha256(otp.encode()).hexdigest(),
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
            attempts=0,
        )
    )
    db.add(models.PhoneOTPRequest(phone=phone))
    db.commit()

    return {
        "message": "OTP sent successfully. Please check your phone."
    }


@router.post(
    "/phone/verify-otp",
    response_model=schemas.AuthOut,
    dependencies=[Depends(rate_limit)],
)
def verify_phone_otp(
    body: schemas.PhoneOTPVerifyIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not (
        (settings.env == "dev" and settings.database_url.startswith("sqlite"))
        or (
            settings.connectotp_mode == "live"
            and bool(settings.connectotp_live_api_key)
        )
    ):
        raise HTTPException(503, "Live phone OTP is not configured")

    phone = body.phone.replace(" ", "").replace("-", "").removeprefix("+91")

    if not phone.isdigit() or len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(400, "Enter a valid Indian mobile number")

    record = db.scalar(
        select(models.PhoneOTP)
        .where(models.PhoneOTP.phone == phone)
        .order_by(models.PhoneOTP.created_at.desc())
    )

    if not record:
        raise HTTPException(400, "Request a new OTP")

    expiry = record.expires_at
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=UTC)

    if datetime.now(UTC) >= expiry:
        db.delete(record)
        db.commit()
        raise HTTPException(400, "OTP expired. Request a new one")

    if record.attempts >= 5:
        db.delete(record)
        db.commit()
        raise HTTPException(429, "Too many incorrect attempts. Request a new OTP")

    submitted_hash = hashlib.sha256(body.otp.encode()).hexdigest()

    if not hmac.compare_digest(record.otp_hash, submitted_hash):
        record.attempts += 1
        if record.attempts >= 5:
            db.delete(record)
        db.commit()
        raise HTTPException(400, "Incorrect OTP")

    users = db.scalars(
        select(models.User).where(
            models.User.phone == phone,
            models.User.role == "citizen",
            models.User.is_active.is_(True),
        )
    ).all()

    if len(users) != 1:
        db.delete(record)
        db.commit()
        raise HTTPException(401, "Citizen account could not be verified")

    user = users[0]

    # OTP is single-use.
    db.delete(record)
    db.commit()

    return schemas.AuthOut(
        token=create_token(user, settings),
        user=user_out(user),
    )


@router.post("/forgot-password", dependencies=[Depends(rate_limit)])
def forgot_password(
    body: schemas.ForgotPasswordIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    message = "If an account exists for that email, reset instructions are available."

    user = db.scalar(
        select(models.User).where(models.User.email == body.email)
    )

    # Keep the response identical for unknown accounts.
    if not user or not user.is_active:
        return {"message": message}

    # Invalidate earlier unused reset tokens.
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.user_id == user.id,
        models.PasswordResetToken.used.is_(False),
    ).update({"used": True}, synchronize_session=False)

    raw_token, token_hash = create_password_reset_token()

    reset_record = models.PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(minutes=15),
        used=False,
    )

    db.add(reset_record)
    db.commit()
    # Send the reset link through Resend when configured.
    if settings.resend_api_key:
        reset_url = (
            f"{settings.frontend_url.rstrip('/')}"
            f"/reset-password?token={raw_token}"
        )

        try:
            response = requests.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.resend_from_email,
                    "to": [user.email],
                    "subject": "Reset your CivicMind password",
                    "html": f"""
                    <div style="font-family: Arial, sans-serif; max-width: 600px;">
                        <h2>Password reset request</h2>
                        <p>We received a request to reset your CivicMind password.</p>
                        <p>
                            <a href="{reset_url}"
                               style="background:#2563eb;color:white;
                               padding:12px 20px;text-decoration:none;
                               border-radius:6px;">
                                Reset my password
                            </a>
                        </p>
                        <p>This link expires in 15 minutes and can only be used once.</p>
                        <p>If you did not request this, ignore this email.</p>
                    </div>
                    """,
                },
                timeout=10,
            )

            if response.status_code not in (200, 201):
                raise requests.RequestException("Email provider rejected request")

        except requests.RequestException:
            reset_record.used = True
            db.commit()

            if settings.env == "dev":
                raise HTTPException(
                    502,
                    "Could not send the reset email. Please try again later.",
                ) from None

            return {"message": message}

        return {"message": message}

    # Local development: return the token for testing instead of sending email.
    if settings.env == "dev" and settings.database_url.startswith("sqlite"):
        return {
            "message": message,
            "development_reset_token": raw_token,
        }
    return {"message": message}


@router.post("/reset-password", dependencies=[Depends(rate_limit)])
def reset_password(
    body: schemas.ResetPasswordIn,
    db: Session = Depends(get_db),
):
    token_hash = hash_reset_token(body.token)

    reset_record = db.scalar(
        select(models.PasswordResetToken)
        .where(models.PasswordResetToken.token_hash == token_hash)
    )

    if not reset_record or reset_record.used:
        raise HTTPException(400, "Invalid or expired reset token")

    now = datetime.now(UTC)
    expires_at = reset_record.expires_at

    # SQLite may return a timezone-naive datetime.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)

    if expires_at <= now:
        raise HTTPException(400, "Invalid or expired reset token")

    user = db.get(models.User, reset_record.user_id)

    if not user or not user.is_active:
        raise HTTPException(400, "Invalid or expired reset token")

    user.password_hash = hash_password(body.new_password)
    reset_record.used = True

    # Invalidate all other reset tokens belonging to this user.
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.user_id == user.id,
        models.PasswordResetToken.id != reset_record.id,
        models.PasswordResetToken.used.is_(False),
    ).update({"used": True}, synchronize_session=False)

    db.commit()

    return {"message": "Password reset successful. Please log in."}

@router.post("/change-password")
def change_password(
    body: schemas.ChangePasswordIn,
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not user.is_active:
        raise HTTPException(403, "Account is inactive")

    user.password_hash = hash_password(body.new_password)
    db.commit()

    return {"message": "Password changed successfully. You can now use email and password to log in."}

@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(current_user)):
    return user_out(user)
