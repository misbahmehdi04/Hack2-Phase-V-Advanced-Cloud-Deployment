from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import pytz
from enum import Enum


class DueDateValidationError(Exception):
    """Custom exception for due date validation errors"""
    pass


class DueDateRule(Enum):
    """Enumeration of due date validation rules"""
    NOT_IN_PAST = "Due date cannot be in the past"
    REASONABLE_FUTURE = "Due date cannot be too far in the future"
    RECURRING_TASK_RULE = "Recurring tasks have special due date rules"
    WORKING_HOURS_ONLY = "Due dates can be restricted to working hours"
    MINIMUM_NOTICE = "Due dates must have minimum advance notice"


class DueDateValidator:
    """
    Validator class for due date configurations
    """

    # Constants for validation
    MAX_DAYS_IN_FUTURE = 365 * 5  # 5 years in the future
    MIN_HOURS_NOTICE = 1  # 1 hour minimum notice
    DEFAULT_TIMEZONE = 'UTC'

    @classmethod
    def validate_due_date(
        cls,
        due_date: Optional[datetime],
        creation_date: Optional[datetime] = None,
        max_days_in_future: int = None,
        min_notice_hours: int = None,
        allow_past_dates: bool = False,
        timezone: str = None
    ) -> Dict[str, Any]:
        """
        Validate a due date against various business rules

        Args:
            due_date: The due date to validate
            creation_date: The creation date for reference (defaults to now)
            max_days_in_future: Maximum days allowed in the future (defaults to class constant)
            min_notice_hours: Minimum hours of notice required (defaults to class constant)
            allow_past_dates: Whether past dates are allowed (default False)
            timezone: Timezone for validation (defaults to UTC)

        Returns:
            Dictionary containing validation results
        """
        if max_days_in_future is None:
            max_days_in_future = cls.MAX_DAYS_IN_FUTURE

        if min_notice_hours is None:
            min_notice_hours = cls.MIN_HOURS_NOTICE

        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if due_date is None:
            # None is valid - means no due date
            return validation_result

        # Ensure timezone awareness
        if due_date.tzinfo is None:
            # If the datetime is naive, assume it's in the specified timezone
            tz = pytz.timezone(timezone)
            due_date = tz.localize(due_date)

        # Get reference time (creation time or now)
        if creation_date is None:
            reference_time = datetime.now(pytz.utc).astimezone(due_date.tzinfo)
        else:
            if creation_date.tzinfo is None:
                tz = pytz.timezone(timezone)
                creation_date = tz.localize(creation_date)
            reference_time = creation_date

        # Check if due date is in the past (relative to reference time)
        if not allow_past_dates and due_date < reference_time:
            validation_result['is_valid'] = False
            validation_result['errors'].append(DueDateRule.NOT_IN_PAST.value)

        # Check if due date is too far in the future
        max_future_date = reference_time + timedelta(days=max_days_in_future)
        if due_date > max_future_date:
            validation_result['is_valid'] = False
            validation_result['errors'].append(DueDateRule.REASONABLE_FUTURE.value)
            validation_result['suggestions'].append(
                f"Suggest due date no more than {max_days_in_future} days in the future"
            )

        # Check minimum notice period
        min_allowed_date = reference_time + timedelta(hours=min_notice_hours)
        if not allow_past_dates and due_date < min_allowed_date:
            validation_result['is_valid'] = False
            validation_result['errors'].append(
                f"Due date must be at least {min_notice_hours} hours in the future"
            )

        return validation_result

    @classmethod
    def validate_due_date_for_recurring_task(
        cls,
        due_date: Optional[datetime],
        recurrence_rule: str,
        creation_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Validate due date specifically for recurring tasks
        """
        # First run general validation
        result = cls.validate_due_date(due_date, creation_date)

        if not due_date or not result['is_valid']:
            return result

        # Additional rules for recurring tasks
        # For recurring tasks, the due date should typically be set for the template
        # and then inherited by instances

        # Check if the due date is reasonable for a recurring pattern
        if creation_date:
            time_difference = abs((due_date - creation_date).days)
            if time_difference > 365 * 10:  # More than 10 years difference
                result['warnings'].append(
                    "Due date is very far from creation date, which may be unusual for recurring tasks"
                )

        return result

    @classmethod
    def validate_due_date_range(
        cls,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        timezone: str = None
    ) -> Dict[str, Any]:
        """
        Validate a range of due dates (e.g., for filtering)
        """
        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }

        # If both dates are provided, ensure start <= end
        if start_date and end_date:
            # Ensure both dates are timezone-aware
            if start_date.tzinfo is None:
                tz = pytz.timezone(timezone)
                start_date = tz.localize(start_date)

            if end_date.tzinfo is None:
                tz = pytz.timezone(timezone)
                end_date = tz.localize(end_date)

            if start_date > end_date:
                validation_result['is_valid'] = False
                validation_result['errors'].append("Start date cannot be after end date")

        # Validate each date individually if provided
        if start_date:
            start_validation = cls.validate_due_date(start_date, allow_past_dates=True, timezone=timezone)
            if not start_validation['is_valid']:
                validation_result['is_valid'] = False
                validation_result['errors'].extend(start_validation['errors'])

        if end_date:
            end_validation = cls.validate_due_date(end_date, allow_past_dates=True, timezone=timezone)
            if not end_validation['is_valid']:
                validation_result['is_valid'] = False
                validation_result['errors'].extend(end_validation['errors'])

        return validation_result

    @classmethod
    def validate_working_hours_due_date(
        cls,
        due_date: Optional[datetime],
        start_hour: int = 9,
        end_hour: int = 17,
        weekdays_only: bool = True,
        timezone: str = None
    ) -> Dict[str, Any]:
        """
        Validate that a due date falls within working hours
        """
        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'adjusted_date': None
        }

        if due_date is None:
            return validation_result

        # Ensure timezone awareness
        if due_date.tzinfo is None:
            tz = pytz.timezone(timezone)
            due_date = tz.localize(due_date)

        # Check if it's a weekday
        if weekdays_only and due_date.weekday() >= 5:  # Saturday or Sunday
            validation_result['is_valid'] = False
            validation_result['errors'].append("Due date falls on a weekend")
            validation_result['adjusted_date'] = cls.adjust_to_working_days(due_date, timezone)

        # Check if it's during working hours
        if due_date.hour < start_hour or due_date.hour >= end_hour:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Due date falls outside working hours ({start_hour}:00 to {end_hour}:00)")

            if validation_result['adjusted_date'] is None:
                validation_result['adjusted_date'] = cls.adjust_to_working_hours(
                    due_date, start_hour, end_hour, timezone
                )

        return validation_result

    @classmethod
    def adjust_to_working_days(cls, date: datetime, timezone: str = None) -> datetime:
        """
        Adjust a date to the next working day
        """
        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        tz = pytz.timezone(timezone)
        if date.tzinfo is None:
            date = tz.localize(date)

        # Move to next Monday if it's weekend
        adjusted_date = date
        while adjusted_date.weekday() >= 5:  # Saturday or Sunday
            adjusted_date = adjusted_date + timedelta(days=1)

        return adjusted_date

    @classmethod
    def adjust_to_working_hours(
        cls,
        date: datetime,
        start_hour: int = 9,
        end_hour: int = 17,
        timezone: str = None
    ) -> datetime:
        """
        Adjust a date to the next working hour
        """
        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        tz = pytz.timezone(timezone)
        if date.tzinfo is None:
            date = tz.localize(date)

        adjusted_date = date

        # If it's a weekend, adjust to next working day
        if adjusted_date.weekday() >= 5:
            adjusted_date = cls.adjust_to_working_days(adjusted_date, timezone)

        # If it's before working hours, adjust to start of next working day
        if adjusted_date.hour < start_hour:
            # Set to start of the same day at working hours
            adjusted_date = adjusted_date.replace(hour=start_hour, minute=0, second=0, microsecond=0)
        # If it's after working hours, adjust to start of next working day
        elif adjusted_date.hour >= end_hour:
            # Move to next day and set to start of working hours
            adjusted_date = adjusted_date + timedelta(days=1)
            adjusted_date = adjusted_date.replace(hour=start_hour, minute=0, second=0, microsecond=0)
            # If that day is a weekend, adjust again
            if adjusted_date.weekday() >= 5:
                adjusted_date = cls.adjust_to_working_days(adjusted_date, timezone)

        return adjusted_date

    @classmethod
    def get_due_date_business_rules(cls) -> Dict[str, Any]:
        """
        Get all due date business rules as a reference
        """
        return {
            'max_days_in_future': cls.MAX_DAYS_IN_FUTURE,
            'min_hours_notice': cls.MIN_HOURS_NOTICE,
            'default_timezone': cls.DEFAULT_TIMEZONE,
            'rules': {
                'past_dates': 'By default, due dates cannot be in the past',
                'future_limits': f'Due dates cannot be more than {cls.MAX_DAYS_IN_FUTURE} days in the future',
                'minimum_notice': f'Due dates must be at least {cls.MIN_HOURS_NOTICE} hour(s) in the future',
                'timezone_handling': 'All due dates should be timezone-aware',
                'recurring_tasks': 'Special rules apply to recurring task due dates'
            }
        }

    @classmethod
    def suggest_optimal_due_date(
        cls,
        preferred_date: datetime,
        creation_date: datetime = None,
        timezone: str = None
    ) -> Dict[str, Any]:
        """
        Suggest an optimal due date based on business rules
        """
        if timezone is None:
            timezone = cls.DEFAULT_TIMEZONE

        if creation_date is None:
            creation_date = datetime.now(pytz.utc).astimezone(pytz.timezone(timezone))

        # Ensure timezone awareness
        if preferred_date.tzinfo is None:
            tz = pytz.timezone(timezone)
            preferred_date = tz.localize(preferred_date)

        result = {
            'original_date': preferred_date,
            'suggested_date': preferred_date,
            'changes_made': [],
            'validation_result': None
        }

        # If the preferred date is in the past, suggest a future date
        if preferred_date < creation_date:
            suggested = creation_date + timedelta(hours=cls.MIN_HOURS_NOTICE)
            result['suggested_date'] = suggested
            result['changes_made'].append(f"Adjusted from past date to {cls.MIN_HOURS_NOTICE} hours from now")

        # If the preferred date is too far in the future, suggest a more reasonable date
        max_future = creation_date + timedelta(days=cls.MAX_DAYS_IN_FUTURE)
        if preferred_date > max_future:
            result['suggested_date'] = max_future
            result['changes_made'].append(f"Adjusted from too distant future to max allowed date")

        # Validate the suggested date
        result['validation_result'] = cls.validate_due_date(
            result['suggested_date'],
            creation_date=creation_date,
            timezone=timezone
        )

        return result


# Convenience functions
def validate_due_date_format(due_date: Optional[datetime], **kwargs) -> bool:
    """
    Validate a due date, returning True if valid, False otherwise
    """
    try:
        result = DueDateValidator.validate_due_date(due_date, **kwargs)
        return result['is_valid']
    except Exception:
        return False


def validate_recurring_task_due_date(due_date: Optional[datetime], recurrence_rule: str, **kwargs) -> bool:
    """
    Validate a due date for a recurring task, returning True if valid, False otherwise
    """
    try:
        result = DueDateValidator.validate_due_date_for_recurring_task(due_date, recurrence_rule, **kwargs)
        return result['is_valid']
    except Exception:
        return False


def adjust_due_date_to_business_rules(original_date: datetime, **kwargs) -> datetime:
    """
    Adjust a due date to comply with business rules
    """
    # This would implement adjustment logic based on business rules
    # For now, it returns the original date
    return original_date