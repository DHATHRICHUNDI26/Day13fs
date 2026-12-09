from datetime import datetime

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_tickets: int
    within_sla: int
    overdue: int
    resolved_late: int
    data_quality_exceptions: int
    compliance_percentage: float | None
    generated_at: datetime
