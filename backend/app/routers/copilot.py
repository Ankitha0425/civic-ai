from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import models
from ..config import Settings, get_settings
from ..db import get_db
from ..security import rate_limit, require_officer
from ..services import briefing as briefing_svc
from ..services import proposals as proposals_svc
from ..services.copilot import HELP, ask
from ..services.copilot_tools import Ctx
from ..services.workflow import CATEGORY_LABEL

router = APIRouter(prefix="/api/v1/officer/copilot", tags=["copilot"])

EXAMPLES = [
    "How many open issues are there, and how many need fixing immediately?",
    "Which wards have the most critical issues?",
    "Show overdue issues",
    "Tell me about issue 1",
    "What is the status breakdown?",
    "Which wards will get the most complaints next month?",
]


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=400)


class DecisionIn(BaseModel):
    approve: bool
    note: str = Field("", max_length=300)


class ProposalOut(BaseModel):
    id: int
    kind: str
    complaint_id: int
    title: str
    ward_name: str | None
    category_label: str
    reason: str
    payload: dict
    status: str
    decided_by: str
    created_at: datetime


def _ctx(user: models.User, db: Session, settings: Settings) -> Ctx:
    return Ctx(db=db, user=user, settings=settings)


def _out(db: Session, p: models.CopilotProposal) -> ProposalOut:
    c = db.get(models.Complaint, p.complaint_id)
    return ProposalOut(id=p.id, kind=p.kind, complaint_id=p.complaint_id, title=c.title if c else "", ward_name=c.ward_name if c else None,
                       category_label=CATEGORY_LABEL.get(p.category, p.category), reason=p.reason, payload=p.payload, status=p.status,
                       decided_by=p.decided_by, created_at=p.created_at)


@router.get("/examples")
def examples(officer: models.User = Depends(require_officer)):
    return {"examples": EXAMPLES, "help": HELP}


@router.post("/ask", dependencies=[Depends(rate_limit)])
def copilot_ask(
    body: AskIn,
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return ask(_ctx(officer, db, settings), body.question)


@router.get("/briefing")
def get_briefing(
    refresh: bool = False,
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    b = briefing_svc.get_or_create(_ctx(officer, db, settings), refresh=refresh)
    at = b.created_at if b.created_at.tzinfo else b.created_at.replace(tzinfo=UTC)  # SQLite drops the timezone on reload
    return {"day": b.day.isoformat(), "text": b.text, "content": b.content, "generated_at": at}


@router.get("/proposals", response_model=list[ProposalOut])
def list_proposals(
    status: str = Query("pending", pattern="^(pending|approved|rejected|all)$"),
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    rows = proposals_svc.visible(_ctx(officer, db, settings), None if status == "all" else status)
    return [_out(db, p) for p in rows]


@router.post("/proposals/generate", dependencies=[Depends(rate_limit)])
def generate_proposals(
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return {"created": proposals_svc.generate(_ctx(officer, db, settings))}


@router.post("/proposals/{pid}/decision", response_model=ProposalOut)
def decide_proposal(
    pid: int,
    body: DecisionIn,
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    try:
        p = proposals_svc.decide(_ctx(officer, db, settings), pid, body.approve, body.note)
    except LookupError as e:
        raise HTTPException(404, str(e)) from None
    except PermissionError as e:
        raise HTTPException(403, str(e)) from None
    except ValueError as e:
        raise HTTPException(409, str(e)) from None
    return _out(db, p)
