from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import pytz
from dateutil import parser


class TimezoneConverter:
    """
    Utility class for handling timezone conversions for due dates and other timestamps
    """

    # Common timezones used in the application
    COMMON_TIMEZONES = [
        'UTC',
        'US/Eastern',
        'US/Central',
        'US/Mountain',
        'US/Pacific',
        'Europe/London',
        'Europe/Paris',
        'Europe/Berlin',
        'Asia/Tokyo',
        'Asia/Shanghai',
        'Asia/Kolkata',
        'Australia/Sydney',
    ]

    @classmethod
    def get_available_timezones(cls) -> List[str]:
        """
        Get a list of available timezones
        """
        return cls.COMMON_TIMEZONES

    @classmethod
    def convert_utc_to_timezone(cls, utc_time: datetime, target_timezone: str) -> datetime:
        """
        Convert a UTC datetime to the specified timezone

        Args:
            utc_time: A timezone-aware datetime object in UTC
            target_timezone: Target timezone string (e.g., 'US/Eastern', 'Europe/Paris')

        Returns:
            A datetime object in the target timezone
        """
        if utc_time.tzinfo != timezone.utc:
            # If the input isn't UTC, normalize it first
            if utc_time.tzinfo is None:
                # If it's naive, assume it's UTC
                utc_time = utc_time.replace(tzinfo=timezone.utc)
            else:
                # Convert to UTC
                utc_time = utc_time.astimezone(timezone.utc)

        target_tz = pytz.timezone(target_timezone)
        return utc_time.astimezone(target_tz)

    @classmethod
    def convert_timezone_to_utc(cls, local_time: datetime, source_timezone: str) -> datetime:
        """
        Convert a timezone-aware datetime to UTC

        Args:
            local_time: A timezone-aware datetime object
            source_timezone: Source timezone string

        Returns:
            A datetime object in UTC
        """
        source_tz = pytz.timezone(source_timezone)

        # If the datetime is naive, localize it to the source timezone
        if local_time.tzinfo is None:
            local_time = source_tz.localize(local_time)

        # Convert to UTC
        return local_time.astimezone(timezone.utc)

    @classmethod
    def convert_between_timezones(cls, time_to_convert: datetime, from_timezone: str, to_timezone: str) -> datetime:
        """
        Convert a datetime from one timezone to another

        Args:
            time_to_convert: The datetime to convert (can be naive or timezone-aware)
            from_timezone: Source timezone string
            to_timezone: Target timezone string

        Returns:
            A datetime object in the target timezone
        """
        # First, ensure the input time is timezone-aware in the source timezone
        from_tz = pytz.timezone(from_timezone)

        if time_to_convert.tzinfo is None:
            # If the datetime is naive, localize it to the source timezone
            time_to_convert = from_tz.localize(time_to_convert)
        else:
            # If it's already timezone-aware, convert it to the source timezone
            time_to_convert = time_to_convert.astimezone(from_tz)

        # Now convert to the target timezone
        to_tz = pytz.timezone(to_timezone)
        return time_to_convert.astimezone(to_tz)

    @classmethod
    def get_current_time_in_timezone(cls, target_timezone: str) -> datetime:
        """
        Get the current time in the specified timezone

        Args:
            target_timezone: Target timezone string

        Returns:
            Current datetime in the specified timezone
        """
        target_tz = pytz.timezone(target_timezone)
        return datetime.now(target_tz)

    @classmethod
    def format_datetime_for_display(
        cls,
        dt: datetime,
        target_timezone: str,
        format_string: str = "%Y-%m-%d %H:%M:%S %Z"
    ) -> str:
        """
        Format a datetime for display in the specified timezone

        Args:
            dt: The datetime to format (can be naive or timezone-aware)
            target_timezone: Target timezone for display
            format_string: Format string (default: "%Y-%m-%d %H:%M:%S %Z")

        Returns:
            Formatted datetime string in the target timezone
        """
        if dt.tzinfo is None:
            # If the datetime is naive, assume it's in UTC
            dt = dt.replace(tzinfo=timezone.utc)

        converted_dt = cls.convert_utc_to_timezone(dt, target_timezone)
        return converted_dt.strftime(format_string)

    @classmethod
    def parse_datetime_with_timezone(
        cls,
        datetime_str: str,
        assumed_timezone: Optional[str] = None
    ) -> datetime:
        """
        Parse a datetime string and make it timezone-aware

        Args:
            datetime_str: The datetime string to parse
            assumed_timezone: Timezone to assume if the string doesn't contain tz info

        Returns:
            Timezone-aware datetime object
        """
        parsed_dt = parser.parse(datetime_str)

        if parsed_dt.tzinfo is not None:
            # If the parsed datetime already has timezone info, return as is
            return parsed_dt

        # If the parsed datetime is naive, apply the assumed timezone
        if assumed_timezone:
            tz = pytz.timezone(assumed_timezone)
            return tz.localize(parsed_dt)

        # If no timezone is specified, assume UTC
        return parsed_dt.replace(tzinfo=timezone.utc)

    @classmethod
    def get_timezone_offset(cls, timezone_name: str, at_datetime: Optional[datetime] = None) -> str:
        """
        Get the UTC offset for a timezone at a specific date/time

        Args:
            timezone_name: Name of the timezone
            at_datetime: Datetime to check the offset for (defaults to now)

        Returns:
            UTC offset string (e.g., "+05:00", "-08:00")
        """
        if at_datetime is None:
            at_datetime = datetime.now()

        tz = pytz.timezone(timezone_name)
        if at_datetime.tzinfo is None:
            at_datetime = tz.localize(at_datetime)
        else:
            at_datetime = at_datetime.astimezone(tz)

        offset_seconds = at_datetime.utcoffset().total_seconds()
        offset_hours = int(offset_seconds // 3600)
        offset_minutes = int((offset_seconds % 3600) // 60)

        sign = '+' if offset_hours >= 0 else '-'
        return f"{sign}{abs(offset_hours):02d}:{abs(offset_minutes):02d}"

    @classmethod
    def is_dst_active(cls, timezone_name: str, at_datetime: Optional[datetime] = None) -> bool:
        """
        Check if daylight saving time is active for a timezone at a specific date/time

        Args:
            timezone_name: Name of the timezone
            at_datetime: Datetime to check DST for (defaults to now)

        Returns:
            Boolean indicating if DST is active
        """
        if at_datetime is None:
            at_datetime = datetime.now()

        tz = pytz.timezone(timezone_name)
        if at_datetime.tzinfo is None:
            at_datetime = tz.localize(at_datetime)
        else:
            at_datetime = at_datetime.astimezone(tz)

        return bool(at_datetime.dst())


class TimezoneAwareDueDateHandler:
    """
    Handler class specifically for dealing with timezone-aware due dates
    """

    def __init__(self, user_timezone: str = 'UTC'):
        """
        Initialize with a user's default timezone
        """
        self.user_timezone = user_timezone

    def set_due_date_for_user(self, due_date_naive: datetime) -> datetime:
        """
        Convert a naive due date to a timezone-aware one for the user
        """
        user_tz = pytz.timezone(self.user_timezone)
        return user_tz.localize(due_date_naive)

    def get_due_date_for_display(self, due_date_utc: datetime) -> str:
        """
        Format the UTC due date for display in the user's timezone
        """
        return TimezoneConverter.format_datetime_for_display(
            due_date_utc,
            self.user_timezone,
            "%A, %B %d, %Y at %I:%M %p %Z"
        )

    def get_relative_time_to_due_date(self, due_date_utc: datetime) -> Dict[str, Any]:
        """
        Get a human-readable representation of time until the due date
        """
        from datetime import datetime, timedelta

        user_time = TimezoneConverter.get_current_time_in_timezone(self.user_timezone)
        due_date_user_tz = TimezoneConverter.convert_utc_to_timezone(due_date_utc, self.user_timezone)

        time_diff = due_date_user_tz - user_time

        result = {
            'total_seconds': int(time_diff.total_seconds()),
            'is_overdue': time_diff.total_seconds() < 0,
            'formatted': '',
            'days': 0,
            'hours': 0,
            'minutes': 0
        }

        if result['is_overdue']:
            abs_diff = abs(time_diff)
            result['days'] = abs_diff.days
            result['hours'], remainder = divmod(abs_diff.seconds, 3600)
            result['minutes'], _ = divmod(remainder, 60)
            result['formatted'] = f"Overdue by {result['days']}d {result['hours']}h {result['minutes']}m"
        else:
            result['days'] = time_diff.days
            result['hours'], remainder = divmod(time_diff.seconds, 3600)
            result['minutes'], _ = divmod(remainder, 60)

            if result['days'] > 0:
                result['formatted'] = f"Due in {result['days']}d {result['hours']}h"
            elif result['hours'] > 0:
                result['formatted'] = f"Due in {result['hours']}h {result['minutes']}m"
            elif result['minutes'] > 0:
                result['formatted'] = f"Due in {result['minutes']} minutes"
            else:
                result['formatted'] = "Due now"

        return result

    def get_due_date_summary(self, due_date_utc: datetime) -> Dict[str, str]:
        """
        Get a comprehensive summary of the due date from the user's perspective
        """
        due_date_user_tz = TimezoneConverter.convert_utc_to_timezone(due_date_utc, self.user_timezone)

        return {
            'user_timezone': self.user_timezone,
            'due_date_utc': due_date_utc.isoformat(),
            'due_date_user_local': due_date_user_tz.isoformat(),
            'formatted_due_date': due_date_user_tz.strftime("%A, %B %d, %Y at %I:%M %p %Z"),
            'relative_time': self.get_relative_time_to_due_date(due_date_utc)['formatted']
        }


# Convenience functions
def convert_utc_to_user_timezone(utc_time: datetime, user_timezone: str = 'UTC') -> datetime:
    """
    Convert a UTC time to the user's timezone
    """
    return TimezoneConverter.convert_utc_to_timezone(utc_time, user_timezone)


def format_due_date_for_user(due_date_utc: datetime, user_timezone: str = 'UTC') -> str:
    """
    Format a due date for display in the user's timezone
    """
    return TimezoneConverter.format_datetime_for_display(
        due_date_utc,
        user_timezone,
        "%A, %B %d, %Y at %I:%M %p %Z"
    )


def get_time_remaining(due_date_utc: datetime, user_timezone: str = 'UTC') -> Dict[str, Any]:
    """
    Get time remaining until a due date from the user's timezone perspective
    """
    handler = TimezoneAwareDueDateHandler(user_timezone)
    return handler.get_relative_time_to_due_date(due_date_utc)


def get_due_date_details(due_date_utc: datetime, user_timezone: str = 'UTC') -> Dict[str, str]:
    """
    Get comprehensive due date details for the user
    """
    handler = TimezoneAwareDueDateHandler(user_timezone)
    return handler.get_due_date_summary(due_date_utc)