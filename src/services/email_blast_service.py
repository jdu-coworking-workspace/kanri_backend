import logging
from datetime import date

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from src.models.email_log import EmailLog
from src.models.student import WorkStatus
from src.models.work_report import ReportStatus
from src.repository.work_report_repository import WorkReportRepository
from src.utils.email_service import send_email

logger = logging.getLogger(__name__)

_DAY1_STATUSES = ["draft", "submitted", "rejected", "not_created"]
_DAY2_STATUSES = ["draft", "rejected", "not_created"]


def _prev_month(year: int, month: int) -> tuple[int, int]:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def get_email_targets(
    db: Session, year: int, month: int, statuses: list[str]
) -> list[dict]:
    result = WorkReportRepository.search_period(
        db,
        year,
        month,
        statuses=statuses or None,
        page=1,
        limit=100_000,
    )
    seen: set[str] = set()
    targets = []
    for student, report, *_ in result["rows"]:
        if not student.email:
            continue
        if student.work_status == WorkStatus.ON_LEAVE:
            continue
        if student.email in seen:
            continue
        seen.add(student.email)
        status_val = ReportStatus.parse(report.status).value if report else "not_created"
        targets.append(
            {
                "email": student.email,
                "student_name": student.full_name,
                "status": status_val,
            }
        )
    return targets


def send_blast(
    db: Session,
    year: int,
    month: int,
    statuses: list[str],
    subject: str,
    message: str,
) -> dict:
    targets = get_email_targets(db, year, month, statuses)
    sent, failed = 0, 0

    # Email yuborish va natijalarni yig'ish — log alohida, bir commit bilan
    log_entries = []
    for t in targets:
        error_text: str | None = None
        success = False
        try:
            send_email(recipient=t["email"], subject=subject, text=message)
            success = True
            sent += 1
        except Exception as exc:
            logger.exception("Email delivery failed for %s", t["email"])
            error_text = str(exc)
            failed += 1
        log_entries.append(
            EmailLog(
                recipient=t["email"],
                subject=subject,
                year=year,
                month=month,
                success=success,
                error=error_text,
            )
        )

    # Barcha loglarni bitta tranzaksiyada saqlash
    try:
        db.add_all(log_entries)
        db.commit()
    except Exception:
        logger.exception("Failed to save email logs to DB")
        db.rollback()

    return {"sent": sent, "failed": failed, "total": len(targets)}


def auto_blast(db: Session, *, day: int = 1) -> dict:
    today = date.today()
    year, month = _prev_month(today.year, today.month)

    if day == 1:
        statuses = _DAY1_STATUSES
        subject = f"【作業報告書】{year}年{month}月分の提出期限のお知らせ"
        message = (
            f"{year}年{month}月分の作業報告書の提出期限です。\n"
            "まだ提出が完了していない場合は、速やかに提出してください。\n\n"
            "Kanri System"
        )
    else:
        statuses = _DAY2_STATUSES
        subject = f"【最終通知】{year}年{month}月分の作業報告書 — 本日が締め切りです"
        message = (
            f"{year}年{month}月分の作業報告書の締め切りは本日です。\n"
            "まだ提出が完了していない場合は、今すぐ提出してください。\n\n"
            "Kanri System"
        )

    return send_blast(db, year, month, statuses, subject, message)
