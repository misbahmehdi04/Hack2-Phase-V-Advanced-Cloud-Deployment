from sqlmodel import SQLModel, Field, create_engine, Session
from typing import Optional, List
from datetime import datetime, timedelta
from enum import Enum
import json
from rrule import rrule, DAILY, WEEKLY, MONTHLY, YEARLY
from pydantic import BaseModel
from datetime import datetime
from typing import Union
import re

class FrequencyEnum(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    YEARLY = "YEARLY"

class RecurringTaskConfig(BaseModel):
    """
    Configuration for recurring tasks based on RRULE format
    """
    freq: FrequencyEnum
    interval: int = 1
    count: Optional[int] = None
    until: Optional[datetime] = None
    byweekday: Optional[List[int]] = None  # 0=Monday, 6=Sunday
    bymonthday: Optional[List[int]] = None  # Day of month (1-31)
    bymonth: Optional[List[int]] = None    # Month (1-12)
    byyearday: Optional[List[int]] = None  # Day of year (1-366)
    dtstart: Optional[datetime] = None

class RecurringTaskBase(SQLModel):
    title: str
    description: Optional[str] = None
    recurrence_rule: str  # RRULE format string
    user_id: str
    due_date_template: Optional[datetime] = None
    priority_template: int = 1  # Default to MEDIUM priority
    tags_template: Optional[str] = None  # JSON string for template tags
    is_active: bool = True

class RecurringTask(RecurringTaskBase, table=True):
    __tablename__ = "recurring_tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    next_occurrence: Optional[datetime] = None
    last_generated: Optional[datetime] = None

class RecurringTaskService:
    """
    Service class to handle recurring task logic
    """

    @staticmethod
    def parse_rrule(rrule_str: str) -> dict:
        """
        Parse RRULE string into component parts
        Example: FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE,FR
        """
        if not rrule_str:
            return {}

        components = {}
        pairs = rrule_str.split(';')

        for pair in pairs:
            if '=' in pair:
                key, value = pair.split('=', 1)
                key = key.upper()

                if key == 'FREQ':
                    components['freq'] = getattr(rrule, value, rrule.WEEKLY)
                elif key in ['INTERVAL', 'COUNT']:
                    components['interval'] = int(value)
                elif key == 'UNTIL':
                    components['until'] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                elif key == 'BYDAY':
                    # Parse day abbreviations to weekday numbers
                    days_map = {'MO': 0, 'TU': 1, 'WE': 2, 'TH': 3, 'FR': 4, 'SA': 5, 'SU': 6}
                    byweekday = []
                    for day in value.split(','):
                        if day in days_map:
                            byweekday.append(days_map[day])
                    if byweekday:
                        components['byweekday'] = byweekday
                elif key == 'BYMONTHDAY':
                    components['bymonthday'] = [int(x) for x in value.split(',')]
                elif key == 'BYMONTH':
                    components['bymonth'] = [int(x) for x in value.split(',')]

        return components

    @staticmethod
    def generate_next_occurrence(rrule_str: str, start_date: datetime, after: Optional[datetime] = None) -> Optional[datetime]:
        """
        Generate the next occurrence based on RRULE
        """
        try:
            rule_parts = RecurringTaskService.parse_rrule(rrule_str)

            if not rule_parts.get('freq'):
                return None

            if after is None:
                after = start_date

            rule_instance = rrule(
                freq=rule_parts.get('freq'),
                dtstart=rule_parts.get('dtstart', start_date),
                until=rule_parts.get('until'),
                interval=rule_parts.get('interval', 1),
                byweekday=rule_parts.get('byweekday'),
                bymonthday=rule_parts.get('bymonthday'),
                bymonth=rule_parts.get('bymonth')
            )

            next_date = rule_instance.after(after, inc=False)
            return next_date
        except Exception as e:
            print(f"Error generating next occurrence: {e}")
            return None

    @staticmethod
    def generate_occurrences(rrule_str: str, start_date: datetime, end_date: datetime) -> List[datetime]:
        """
        Generate all occurrences within a date range
        """
        try:
            rule_parts = RecurringTaskService.parse_rrule(rrule_str)

            if not rule_parts.get('freq'):
                return []

            rule_instance = rrule(
                freq=rule_parts.get('freq'),
                dtstart=rule_parts.get('dtstart', start_date),
                until=rule_parts.get('until', end_date),
                interval=rule_parts.get('interval', 1),
                byweekday=rule_parts.get('byweekday'),
                bymonthday=rule_parts.get('bymonthday'),
                bymonth=rule_parts.get('bymonth')
            )

            occurrences = []
            for date in rule_instance.between(start_date, end_date, inc=True):
                occurrences.append(date)

            return occurrences
        except Exception as e:
            print(f"Error generating occurrences: {e}")
            return []

    @staticmethod
    def validate_rrule(rrule_str: str) -> bool:
        """
        Validate if the RRULE string is properly formatted
        """
        try:
            # Basic validation - check if it follows the general pattern
            pattern = r'^FREQ=(DAILY|WEEKLY|MONTHLY|YEARLY)(;[^=]+=([^;]+))*$'
            if not re.match(pattern, rrule_str, re.IGNORECASE):
                return False

            # Try to parse it
            RecurringTaskService.parse_rrule(rrule_str)
            return True
        except:
            return False

# Example usage:
# rrule_str = "FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE,FR"
# next_date = RecurringTaskService.generate_next_occurrence(rrule_str, datetime.now())