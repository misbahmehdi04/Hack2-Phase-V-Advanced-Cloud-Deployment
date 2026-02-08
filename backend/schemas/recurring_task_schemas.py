from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class RecurringTaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    recurrence_rule: str  # RRULE format string
    due_date_template: Optional[datetime] = None
    priority_template: int = 1  # Default to MEDIUM priority (0-3 scale)
    tags_template: Optional[List[str]] = None
    is_active: bool = True

class RecurringTaskCreate(RecurringTaskBase):
    pass

class RecurringTaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    recurrence_rule: Optional[str] = None
    due_date_template: Optional[datetime] = None
    priority_template: Optional[int] = None
    tags_template: Optional[List[str]] = None
    is_active: Optional[bool] = None

class RecurringTaskResponse(RecurringTaskBase):
    id: int
    user_id: str
    created_at: datetime
    updated_at: datetime
    next_occurrence: Optional[datetime] = None
    last_generated: Optional[datetime] = None

    class Config:
        from_attributes = True