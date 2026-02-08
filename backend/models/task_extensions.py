from sqlmodel import SQLModel, Field, create_engine, Relationship
from typing import Optional, List
from datetime import datetime
import json
from enum import Enum

class PriorityEnum(int, Enum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    URGENT = 3

class TaskExtension(SQLModel, table=True):
    __tablename__ = "tasks"

    id: int = Field(default=None, primary_key=True)
    due_date: Optional[datetime] = Field(default=None)
    priority: Optional[PriorityEnum] = Field(default=PriorityEnum.MEDIUM)
    tags: Optional[str] = Field(default=None)  # JSON string for tags
    recurrence_rule: Optional[str] = Field(default=None)
    next_occurrence: Optional[datetime] = Field(default=None)
    parent_task_id: Optional[int] = Field(default=None, foreign_key="tasks.id")

    # Relationship to self for recurring tasks
    children: List["TaskExtension"] = Relationship(back_populates="parent")
    parent: Optional["TaskExtension"] = Relationship(back_populates="children")


class TagLink(SQLModel, table=True):
    __tablename__ = "tag_links"

    id: int = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id")
    tag_id: int = Field(foreign_key="tags.id")


class Tag(SQLModel, table=True):
    __tablename__ = "tags"

    id: int = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    user_id: str = Field(index=True)  # Assuming user_id is stored as string


class RecurringTask(SQLModel, table=True):
    __tablename__ = "recurring_tasks"

    id: int = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = None
    recurrence_rule: str  # RRULE format
    user_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    next_occurrence: Optional[datetime] = Field(default=None)
    is_active: bool = Field(default=True)


class Notification(SQLModel, table=True):
    __tablename__ = "notifications"

    id: int = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id")
    user_id: str
    message: str
    scheduled_time: datetime
    sent_time: Optional[datetime] = None
    is_sent: bool = Field(default=False)
    notification_type: str = Field(default="reminder")  # reminder, overdue, etc.
    created_at: datetime = Field(default_factory=datetime.utcnow)