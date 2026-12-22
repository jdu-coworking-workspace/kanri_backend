from sqlalchemy import Boolean, Column, Index, SmallInteger, String, Text

# pyrefly: ignore [missing-import]
from sqlalchemy.dialects.postgresql import UUID

from .base import Base, TimeStampsMixin, generate_uuid


class EmailLog(Base, TimeStampsMixin):
    __tablename__ = "email_logs"
    __table_args__ = (
        Index("ix_email_logs_period", "year", "month"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    recipient = Column(String(255), nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    # Qaysi oy uchun yuborilgani (blast uchun). Decision emaillarida None.
    year = Column(SmallInteger, nullable=True)
    month = Column(SmallInteger, nullable=True)
    success = Column(Boolean, nullable=False, default=True)
    error = Column(Text, nullable=True)
    # created_at (TimeStampsMixin) = sent_at
