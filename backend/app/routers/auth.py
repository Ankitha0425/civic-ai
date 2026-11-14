from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import Settings, get_settings
from ..db import get_db
from ..security import (
    _FAKE_HASH,
    create_token,
    current_user,
    hash_password,
    rate_limit,
    verify_password,
)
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


@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(current_user)):
    return user_out(user)
