import logging

# pyrefly: ignore [missing-import]
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status

# pyrefly: ignore [missing-import]
from pydantic import BaseModel, field_validator

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from src.api.deps import require_admin
from src.database.session import SessionLocal, get_db
from src.models.email_log import EmailLog
from src.models.user import User
from src.models.work_report import ReportStatus
from src.services.email_blast_service import get_email_targets, send_blast
from src.services.work_report_service import WorkReportService

logger = logging.getLogger(__name__)

router = APIRouter()

_VALID_STATUSES = {s.value for s in ReportStatus} | {"not_created"}


class EmailSendIn(BaseModel):
    year: int
    month: int
    statuses: list[str] = []
    subject: str
    message: str

    @field_validator("year")
    @classmethod
    def validate_year(cls, v: int) -> int:
        if not 2000 <= v <= 2100:
            raise ValueError("year must be between 2000 and 2100")
        return v

    @field_validator("month")
    @classmethod
    def validate_month(cls, v: int) -> int:
        if not 1 <= v <= 12:
            raise ValueError("month must be between 1 and 12")
        return v

    @field_validator("statuses")
    @classmethod
    def validate_statuses(cls, v: list[str]) -> list[str]:
        for s in v:
            if s not in _VALID_STATUSES:
                raise ValueError(f"invalid status: {s!r}")
        return v

    @field_validator("subject")
    @classmethod
    def validate_subject(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("subject must not be empty")
        if len(v) > 200:
            raise ValueError("subject must be 200 characters or fewer")
        return v

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("message must not be empty")
        if len(v) > 5000:
            raise ValueError("message must be 5000 characters or fewer")
        return v


def _validate_status_query(statuses: list[str]) -> None:
    for s in statuses:
        if s not in _VALID_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "INVALID_STATUS", "message": f"Invalid status: {s!r}"},
            )


@router.get("/recipients")
def list_email_recipients(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    status_filter: list[str] = Query(default=[], alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    _validate_status_query(status_filter)
    targets = get_email_targets(db, year, month, status_filter)
    periods = WorkReportService.available_periods(db)
    return {
        "success": True,
        "data": {
            "year": year,
            "month": month,
            "periods": periods,
            "items": targets,
            "total": len(targets),
        },
    }


def _run_blast_in_background(
    year: int, month: int, statuses: list[str], subject: str, message: str
) -> None:
    db = SessionLocal()
    try:
        send_blast(db, year, month, statuses, subject, message)
    except Exception:
        logger.exception("Background email blast failed")
    finally:
        db.close()


@router.post("/send")
def send_email_blast(
    payload: EmailSendIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    targets = get_email_targets(db, payload.year, payload.month, payload.statuses)
    background_tasks.add_task(
        _run_blast_in_background,
        payload.year,
        payload.month,
        payload.statuses,
        payload.subject,
        payload.message,
    )
    return {"success": True, "data": {"total": len(targets), "queued": True}}


@router.get("/logs")
def list_email_logs(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    logs = (
        db.query(EmailLog)
        .filter(EmailLog.year == year, EmailLog.month == month)
        .order_by(EmailLog.created_at.desc())
        .all()
    )
    items = [
        {
            "id": str(log.id),
            "recipient": log.recipient,
            "subject": log.subject,
            "success": log.success,
            "error": log.error,
            "sent_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
    return {"success": True, "data": {"year": year, "month": month, "items": items}}
