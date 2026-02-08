from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime, timedelta
from pytz import timezone
import pytz
from dateutil.parser import parse

class DueDateMixin:
    """
    Mixin class to add due date functionality with timezone support
    """
    due_date: Optional[datetime] = Field(default=None)

    def set_due_date_with_timezone(self, date_value: datetime, tz_name: str = 'UTC'):
        """
        Set the due date with proper timezone handling
        """
        if date_value:
            # Get the target timezone
            target_tz = timezone(tz_name)

            # If the datetime is naive, localize it to the target timezone
            if date_value.tzinfo is None:
                localized_date = target_tz.localize(date_value)
            else:
                # If it has timezone info, convert to the target timezone
                localized_date = date_value.astimezone(target_tz)

            self.due_date = localized_date

    def get_due_date_in_timezone(self, tz_name: str = 'UTC') -> Optional[datetime]:
        """
        Get the due date converted to the specified timezone
        """
        if not self.due_date:
            return None

        target_tz = timezone(tz_name)
        return self.due_date.astimezone(target_tz)

    def is_overdue(self) -> bool:
        """
        Check if the task is overdue based on the due date
        """
        if not self.due_date:
            return False

        # Compare with current time in the same timezone as the due date
        current_time = datetime.now(self.due_date.tzinfo)
        return self.due_date < current_time

    def days_until_due(self) -> Optional[int]:
        """
        Calculate the number of days until the due date
        Positive if in the future, negative if in the past
        """
        if not self.due_date:
            return None

        current_date = datetime.now(self.due_date.tzinfo).date()
        due_date = self.due_date.date()

        delta = due_date - current_date
        return delta.days


class DueDateService:
    """
    Service class for handling due date operations
    """

    @staticmethod
    def validate_due_date(due_date: Optional[datetime], creation_date: datetime = None) -> bool:
        """
        Validate that the due date is reasonable (not too far in the past or future)
        """
        if not due_date:
            return True  # None is valid

        # If no creation date is provided, use now
        if not creation_date:
            creation_date = datetime.now(due_date.tzinfo)

        # Ensure due date is not in the past compared to creation date
        # (unless it's a recurring task that was already overdue)
        return due_date >= creation_date.replace(tzinfo=due_date.tzinfo)

    @staticmethod
    def get_timezone_aware_datetime(date_input, tz_name: str = 'UTC') -> datetime:
        """
        Convert various date inputs to a timezone-aware datetime
        """
        target_tz = pytz.timezone(tz_name)

        if isinstance(date_input, str):
            # Parse string to datetime
            from dateutil.parser import parse
            dt = parse(date_input)
        elif isinstance(date_input, datetime):
            dt = date_input
        else:
            raise ValueError(f"Unsupported date input type: {type(date_input)}")

        # Attach timezone if it's naive
        if dt.tzinfo is None:
            return target_tz.localize(dt)
        else:
            return dt.astimezone(target_tz)

    @staticmethod
    def format_due_date_for_display(due_date: datetime, user_timezone: str = 'UTC', format_str: str = '%Y-%m-%d %H:%M %Z') -> str:
        """
        Format the due date for display in the user's timezone
        """
        user_tz = pytz.timezone(user_timezone)
        localized_date = due_date.astimezone(user_tz)
        return localized_date.strftime(format_str)

    @staticmethod
    def get_due_date_summary(due_date: datetime) -> str:
        """
        Get a human-readable summary of how soon the task is due
        """
        if not due_date:
            return "No due date"

        current_time = datetime.now(due_date.tzinfo)
        delta = due_date - current_time

        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        if days < 0:
            return f"Overdue by {-days} days"
        elif days == 0:
            if hours > 0:
                return f"Due in {hours}h {minutes}m"
            elif minutes > 0:
                return f"Due in {minutes} minutes"
            else:
                return "Due now"
        elif days == 1:
            return f"Due tomorrow"
        elif days <= 7:
            return f"Due in {days} days"
        else:
            # More than a week away, return the formatted date
            return f"Due {due_date.strftime('%Y-%m-%d')}"


class DueDateFilter:
    """
    Utility class for filtering tasks by due date
    """

    @staticmethod
    def filter_by_due_date_range(tasks, start_date: datetime = None, end_date: datetime = None):
        """
        Filter tasks by a due date range
        """
        filtered_tasks = []

        for task in tasks:
            if hasattr(task, 'due_date') and task.due_date:
                if start_date and task.due_date < start_date:
                    continue
                if end_date and task.due_date > end_date:
                    continue
                filtered_tasks.append(task)

        return filtered_tasks

    @staticmethod
    def filter_overdue_tasks(tasks):
        """
        Filter tasks that are overdue
        """
        overdue_tasks = []

        for task in tasks:
            if hasattr(task, 'due_date') and task.due_date:
                if task.due_date < datetime.now(task.due_date.tzinfo):
                    overdue_tasks.append(task)

        return overdue_tasks

    @staticmethod
    def filter_upcoming_tasks(tasks, days_ahead: int = 7):
        """
        Filter tasks due within the specified number of days
        """
        upcoming_tasks = []
        now = datetime.now(pytz.UTC)
        future_date = now + timedelta(days=days_ahead)

        for task in tasks:
            if hasattr(task, 'due_date') and task.due_date:
                if now < task.due_date <= future_date:
                    upcoming_tasks.append(task)

        return upcoming_tasks