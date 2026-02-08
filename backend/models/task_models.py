from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from enum import Enum
import json
from pydantic import validator

class PriorityEnum(int, Enum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    URGENT = 3

class TaskBase(SQLModel):
    title: str
    description: Optional[str] = None
    completed: bool = False
    user_id: str
    due_date: Optional[datetime] = None
    priority: Optional[PriorityEnum] = PriorityEnum.MEDIUM
    tags: Optional[str] = None  # JSON string storing tags
    recurrence_rule: Optional[str] = None
    next_occurrence: Optional[datetime] = None
    parent_task_id: Optional[int] = None

class Task(TaskBase, table=True):
    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship to self for recurring tasks
    children: List["Task"] = Relationship(
        back_populates="parent",
        sa_relationship_kwargs={
            "foreign_keys": "Task.parent_task_id",
        },
    )
    parent: Optional["Task"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs={
            "foreign_keys": "Task.parent_task_id",
        },
    )

    @validator('tags', pre=True)
    def validate_tags(cls, v):
        """Validate that tags is a valid JSON string"""
        if v is None:
            return v
        try:
            parsed = json.loads(v)
            if isinstance(parsed, list):
                return v
            else:
                raise ValueError("Tags must be a JSON array")
        except json.JSONDecodeError:
            raise ValueError("Tags must be a valid JSON string")

    @classmethod
    def parse_tags(cls, tags_json: Optional[str]) -> List[str]:
        """Helper method to parse tags from JSON string"""
        if not tags_json:
            return []
        try:
            return json.loads(tags_json)
        except json.JSONDecodeError:
            return []

    @classmethod
    def serialize_tags(cls, tags_list: List[str]) -> str:
        """Helper method to serialize tags to JSON string"""
        return json.dumps(tags_list)


class TagLink(SQLModel, table=True):
    __tablename__ = "tag_links"

    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id")
    tag_id: int = Field(foreign_key="tags.id")


class Tag(SQLModel, table=True):
    __tablename__ = "tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    user_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RecurringTask(SQLModel, table=True):
    __tablename__ = "recurring_tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = None
    recurrence_rule: str  # RRULE format
    user_id: str = Field(index=True)
    due_date_template: Optional[datetime] = None
    priority_template: PriorityEnum = PriorityEnum.MEDIUM
    tags_template: Optional[str] = None  # JSON string for template tags
    created_at: datetime = Field(default_factory=datetime.utcnow)
    next_occurrence: Optional[datetime] = None
    is_active: bool = Field(default=True)


class Notification(SQLModel, table=True):
    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id")
    user_id: str
    message: str
    scheduled_time: datetime
    sent_time: Optional[datetime] = None
    is_sent: bool = Field(default=False)
    notification_type: str = Field(default="reminder")  # reminder, overdue, etc.
    created_at: datetime = Field(default_factory=datetime.utcnow)
    method: str = Field(default="email")  # email, push, sms