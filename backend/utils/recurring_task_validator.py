from typing import Optional, Dict, Any
from datetime import datetime
import re
from enum import Enum


class ValidationError(Exception):
    """Custom exception for recurring task validation errors"""
    pass


class ValidationRule(Enum):
    """Enumeration of validation rules for recurring tasks"""
    FREQ_REQUIRED = "FREQ is required in RRULE"
    FREQ_VALID = "FREQ must be one of DAILY, WEEKLY, MONTHLY, YEARLY"
    INTERVAL_POSITIVE = "INTERVAL must be a positive integer"
    COUNT_NON_NEGATIVE = "COUNT must be a non-negative integer"
    BYDAY_FORMAT = "BYDAY must follow day abbreviation format (MO,TU,WE,etc.)"
    BYMONTHDAY_RANGE = "BYMONTHDAY must be between 1 and 31"
    BYMONTH_RANGE = "BYMONTH must be between 1 and 12"
    UNTIL_FORMAT = "UNTIL must be in YYYYMMDD format"
    DTSTART_FORMAT = "DTSTART must be in YYYYMMDDTHHMMSSZ format"


class RecurringTaskValidator:
    """
    Validator class for recurring task configurations
    """

    # Constants for validation
    VALID_FREQUENCIES = {'DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY'}
    VALID_WEEKDAYS = {'MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'}
    DATE_REGEX = re.compile(r'^\d{8}$')  # YYYYMMDD
    DATETIME_REGEX = re.compile(r'^\d{8}T\d{6}Z$')  # YYYYMMDDTHHMMSSZ
    DAY_ABBR_REGEX = re.compile(r'^[A-Z]{2}$')  # Two uppercase letters

    @classmethod
    def validate_rrule(cls, rrule_str: str) -> Dict[str, Any]:
        """
        Validate an RRULE string and return a dictionary of parsed components

        Args:
            rrule_str: The RRULE string to validate

        Returns:
            Dictionary containing the parsed components and validation results

        Raises:
            ValidationError: If the RRULE is invalid
        """
        if not rrule_str or not isinstance(rrule_str, str):
            raise ValidationError("RRULE must be a non-empty string")

        # Split the RRULE string into components
        components = rrule_str.split(';')
        parsed_components = {}

        for component in components:
            if '=' not in component:
                raise ValidationError(f"Invalid component format: {component}. Expected KEY=VALUE format.")

            key, value = component.split('=', 1)
            key = key.upper()
            parsed_components[key] = value

        # Validate required components
        cls._validate_required_components(parsed_components)

        # Validate individual components
        cls._validate_freq(parsed_components.get('FREQ'))
        cls._validate_interval(parsed_components.get('INTERVAL'))
        cls._validate_count(parsed_components.get('COUNT'))
        cls._validate_byday(parsed_components.get('BYDAY'))
        cls._validate_bymonthday(parsed_components.get('BYMONTHDAY'))
        cls._validate_bymonth(parsed_components.get('BYMONTH'))
        cls._validate_until(parsed_components.get('UNTIL'))
        cls._validate_dtstart(parsed_components.get('DTSTART'))

        return parsed_components

    @classmethod
    def _validate_required_components(cls, components: Dict[str, str]):
        """
        Validate that required components are present
        """
        if 'FREQ' not in components:
            raise ValidationError(ValidationRule.FREQ_REQUIRED.value)

    @classmethod
    def _validate_freq(cls, freq: Optional[str]):
        """
        Validate the FREQ component
        """
        if not freq:
            return  # FREQ is required and validated separately

        if freq.upper() not in cls.VALID_FREQUENCIES:
            raise ValidationError(ValidationRule.FREQ_VALID.value)

    @classmethod
    def _validate_interval(cls, interval: Optional[str]):
        """
        Validate the INTERVAL component
        """
        if interval is None:
            return  # INTERVAL is optional, defaults to 1

        try:
            interval_int = int(interval)
            if interval_int <= 0:
                raise ValidationError(ValidationRule.INTERVAL_POSITIVE.value)
        except ValueError:
            raise ValidationError(f"INTERVAL must be a valid integer, got: {interval}")

    @classmethod
    def _validate_count(cls, count: Optional[str]):
        """
        Validate the COUNT component
        """
        if count is None:
            return  # COUNT is optional

        try:
            count_int = int(count)
            if count_int < 0:
                raise ValidationError(ValidationRule.COUNT_NON_NEGATIVE.value)
        except ValueError:
            raise ValidationError(f"COUNT must be a valid non-negative integer, got: {count}")

    @classmethod
    def _validate_byday(cls, byday: Optional[str]):
        """
        Validate the BYDAY component
        """
        if byday is None:
            return  # BYDAY is optional

        days = byday.split(',')
        for day in days:
            day = day.strip()
            if not cls.DAY_ABBR_REGEX.match(day):
                raise ValidationError(ValidationRule.BYDAY_FORMAT.value)

            if day not in cls.VALID_WEEKDAYS:
                raise ValidationError(f"Invalid weekday: {day}. Must be one of: {', '.join(cls.VALID_WEEKDAYS)}")

    @classmethod
    def _validate_bymonthday(cls, bymonthday: Optional[str]):
        """
        Validate the BYMONTHDAY component
        """
        if bymonthday is None:
            return  # BYMONTHDAY is optional

        days = bymonthday.split(',')
        for day_str in days:
            day_str = day_str.strip()
            try:
                day = int(day_str)
                if day < 1 or day > 31:
                    raise ValidationError(ValidationRule.BYMONTHDAY_RANGE.value)
            except ValueError:
                raise ValidationError(f"BYMONTHDAY must contain valid integers, got: {day_str}")

    @classmethod
    def _validate_bymonth(cls, bymonth: Optional[str]):
        """
        Validate the BYMONTH component
        """
        if bymonth is None:
            return  # BYMONTH is optional

        months = bymonth.split(',')
        for month_str in months:
            month_str = month_str.strip()
            try:
                month = int(month_str)
                if month < 1 or month > 12:
                    raise ValidationError(ValidationRule.BYMONTH_RANGE.value)
            except ValueError:
                raise ValidationError(f"BYMONTH must contain valid integers, got: {month_str}")

    @classmethod
    def _validate_until(cls, until: Optional[str]):
        """
        Validate the UNTIL component
        """
        if until is None:
            return  # UNTIL is optional

        if not cls.DATE_REGEX.match(until):
            raise ValidationError(ValidationRule.UNTIL_FORMAT.value)

        # Additional check: try to parse the date
        try:
            # Format is YYYYMMDD
            year = int(until[:4])
            month = int(until[4:6])
            day = int(until[6:8])

            # Basic validation of date components
            if month < 1 or month > 12:
                raise ValidationError("UNTIL: month must be between 1 and 12")
            if day < 1 or day > 31:
                raise ValidationError("UNTIL: day must be between 1 and 31")

        except (ValueError, IndexError):
            raise ValidationError(f"UNTIL: unable to parse date: {until}")

    @classmethod
    def _validate_dtstart(cls, dtstart: Optional[str]):
        """
        Validate the DTSTART component
        """
        if dtstart is None:
            return  # DTSTART is optional

        if not cls.DATETIME_REGEX.match(dtstart):
            raise ValidationError(ValidationRule.DTSTART_FORMAT.value)

        # Additional check: try to parse the datetime
        try:
            # Format is YYYYMMDDTHHMMSSZ
            year = int(dtstart[:4])
            month = int(dtstart[4:6])
            day = int(dtstart[6:8])
            hour = int(dtstart[9:11])
            minute = int(dtstart[11:13])
            second = int(dtstart[13:15])

            # Basic validation of datetime components
            if month < 1 or month > 12:
                raise ValidationError("DTSTART: month must be between 1 and 12")
            if day < 1 or day > 31:
                raise ValidationError("DTSTART: day must be between 1 and 31")
            if hour < 0 or hour > 23:
                raise ValidationError("DTSTART: hour must be between 0 and 23")
            if minute < 0 or minute > 59:
                raise ValidationError("DTSTART: minute must be between 0 and 59")
            if second < 0 or second > 59:
                raise ValidationError("DTSTART: second must be between 0 and 59")

        except (ValueError, IndexError):
            raise ValidationError(f"DTSTART: unable to parse datetime: {dtstart}")

    @classmethod
    def validate_recurring_task_config(cls, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate a recurring task configuration object

        Args:
            config: Dictionary containing recurring task configuration

        Returns:
            Dictionary with validation results and any corrections made

        Raises:
            ValidationError: If the configuration is invalid
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'corrections': []
        }

        # Validate title
        title = config.get('title', '').strip()
        if not title:
            validation_result['is_valid'] = False
            validation_result['errors'].append("Title is required")

        # Validate recurrence rule
        recurrence_rule = config.get('recurrence_rule', '')
        if not recurrence_rule:
            validation_result['is_valid'] = False
            validation_result['errors'].append("Recurrence rule is required")
        else:
            try:
                cls.validate_rrule(recurrence_rule)
            except ValidationError as e:
                validation_result['is_valid'] = False
                validation_result['errors'].append(f"Invalid recurrence rule: {str(e)}")

        # Validate due date template
        due_date_template = config.get('due_date_template')
        if due_date_template:
            if isinstance(due_date_template, str):
                try:
                    # Try to parse the date string
                    datetime.fromisoformat(due_date_template.replace('Z', '+00:00'))
                except ValueError:
                    validation_result['is_valid'] = False
                    validation_result['errors'].append(f"Invalid due date template format: {due_date_template}")
            elif not isinstance(due_date_template, datetime):
                validation_result['is_valid'] = False
                validation_result['errors'].append("Due date template must be a datetime object or ISO format string")

        # Validate priority
        priority = config.get('priority_template', 1)
        if not isinstance(priority, int) or priority < 0 or priority > 3:
            validation_result['is_valid'] = False
            validation_result['errors'].append("Priority must be an integer between 0 and 3")

        # Validate tags
        tags = config.get('tags_template', [])
        if tags and not isinstance(tags, list):
            validation_result['is_valid'] = False
            validation_result['errors'].append("Tags must be a list of strings")

        if isinstance(tags, list):
            for tag in tags:
                if not isinstance(tag, str):
                    validation_result['is_valid'] = False
                    validation_result['errors'].append(f"All tags must be strings, got: {type(tag)} for '{tag}'")

        # Validate active status
        is_active = config.get('is_active', True)
        if not isinstance(is_active, bool):
            validation_result['is_valid'] = False
            validation_result['errors'].append("Active status must be a boolean")

        return validation_result

    @classmethod
    def sanitize_rrule(cls, rrule_str: str) -> str:
        """
        Sanitize an RRULE string by removing invalid components and correcting formatting

        Args:
            rrule_str: The RRULE string to sanitize

        Returns:
            Sanitized RRULE string

        Raises:
            ValidationError: If the RRULE cannot be sanitized
        """
        try:
            # Validate first to ensure it's structurally sound
            components = cls.validate_rrule(rrule_str)

            # Reconstruct the RRULE with proper formatting
            valid_parts = []
            for key, value in components.items():
                # Normalize the key to uppercase
                normalized_key = key.upper()

                # Add to valid parts
                valid_parts.append(f"{normalized_key}={value}")

            return ';'.join(valid_parts)

        except ValidationError:
            # If validation fails, try to repair common issues
            return cls._attempt_repair_rrule(rrule_str)

    @classmethod
    def _attempt_repair_rrule(cls, rrule_str: str) -> str:
        """
        Attempt to repair common RRULE formatting issues
        """
        # Remove extra spaces and normalize separators
        repaired = rrule_str.strip()

        # Ensure semicolon separators
        repaired = re.sub(r'\s*;\s*', ';', repaired)

        # Ensure equals separators
        repaired = re.sub(r'\s*=\s*', '=', repaired)

        # Split into components
        components = repaired.split(';')
        repaired_components = []

        for component in components:
            if '=' in component:
                key, value = component.split('=', 1)
                # Ensure key is uppercase
                key = key.strip().upper()
                # Ensure value is trimmed
                value = value.strip()
                repaired_components.append(f"{key}={value}")
            else:
                # Skip malformed components
                continue

        return ';'.join(repaired_components)


# Convenience functions
def validate_rrule_string(rrule_str: str) -> bool:
    """
    Validate an RRULE string, returning True if valid, False otherwise
    """
    try:
        RecurringTaskValidator.validate_rrule(rrule_str)
        return True
    except ValidationError:
        return False


def validate_recurring_task_configuration(config: Dict[str, Any]) -> bool:
    """
    Validate a recurring task configuration, returning True if valid, False otherwise
    """
    try:
        result = RecurringTaskValidator.validate_recurring_task_config(config)
        return result['is_valid']
    except Exception:
        return False


def sanitize_rrule_string(rrule_str: str) -> str:
    """
    Sanitize an RRULE string, returning a corrected version
    """
    return RecurringTaskValidator.sanitize_rrule(rrule_str)