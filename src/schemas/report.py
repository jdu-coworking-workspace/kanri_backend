from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.models.work_report import ReportStatus, ReportType


class MonthlyReportCreate(BaseModel):
    # title ataylab yo'q: serverda project.name dan olinadi
    project_id: UUID
    report_type: ReportType
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    condition_1_label: str | None = Field(default=None, max_length=100)
    condition_2_label: str | None = Field(default=None, max_length=100)
    unit_price_1: int | None = Field(default=None, ge=0)
    unit_price_2: int | None = Field(default=None, ge=0)

    @field_validator("report_type", mode="before")
    @classmethod
    def _parse_type(cls, v):
        parsed = ReportType.try_parse(v)
        if parsed is None:
            raise ValueError("report_type must be 'hourly' or 'output'")
        return parsed


class AvailableProjectOut(BaseModel):
    id: UUID
    name: str
    has_report: bool  # tanlangan oy uchun report bor-yo'qligi
    report_id: UUID | None = None


class MonthlyReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    project_id: UUID | None
    title: str  # frontendda "プロジェクト" ustuniga shu chiqadi
    report_type: ReportType  # frontendda "報告タイプ" ustuni
    year: int
    month: int
    status: ReportStatus
    condition_1_label: str | None
    condition_2_label: str | None
    unit_price_1: int | None
    unit_price_2: int | None
    created_at: datetime
