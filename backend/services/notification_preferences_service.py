from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlmodel import select
from datetime import datetime
import json
import logging

from ..models.user_models import User
from ..models.notification_model import NotificationPreference, NotificationType, NotificationChannel
from .. import crud
from ..database import SessionLocal


class NotificationPreferencesService:
    """
    Service class for managing user notification preferences
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Get all notification preferences for a user
        """
        # Get all preferences for the user
        preferences = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id
        ).all()

        # Organize preferences by notification type
        organized_prefs = {}
        for pref in preferences:
            if pref.notification_type not in organized_prefs:
                organized_prefs[pref.notification_type] = {}

            organized_prefs[pref.notification_type][pref.channel] = {
                "enabled": pref.enabled,
                "created_at": pref.created_at.isoformat(),
                "updated_at": pref.updated_at.isoformat()
            }

        # Also get user-level settings
        user = crud.get_user(self.db, user_id)

        return {
            "user_id": user_id,
            "preferences": organized_prefs,
            "user_settings": {
                "email": user.email if user else None,
                "phone": user.phone_number if user else None,
                "timezone": user.timezone if hasattr(user, 'timezone') else "UTC"
            },
            "updated_at": datetime.utcnow().isoformat()
        }

    def update_user_preferences(self, user_id: str, preferences: Dict[str, Dict[str, bool]]) -> bool:
        """
        Update user notification preferences

        Args:
            user_id: ID of the user
            preferences: Nested dictionary with structure:
                        {
                            "notification_type": {
                                "channel": enabled_boolean,
                                ...
                            },
                            ...
                        }

        Returns:
            Boolean indicating success
        """
        try:
            for notification_type, channels in preferences.items():
                for channel, enabled in channels.items():
                    # Check if preference already exists
                    existing_pref = self.db.query(NotificationPreference).filter(
                        NotificationPreference.user_id == user_id,
                        NotificationPreference.notification_type == notification_type,
                        NotificationPreference.channel == channel
                    ).first()

                    if existing_pref:
                        # Update existing preference
                        existing_pref.enabled = enabled
                        existing_pref.updated_at = datetime.utcnow()
                    else:
                        # Create new preference
                        new_pref = NotificationPreference(
                            user_id=user_id,
                            notification_type=notification_type,
                            channel=channel,
                            enabled=enabled
                        )
                        self.db.add(new_pref)

            self.db.commit()
            return True

        except Exception as e:
            logging.error(f"Error updating notification preferences for user {user_id}: {e}")
            self.db.rollback()
            return False

    def set_notification_preference(self, user_id: str, notification_type: str, channel: str, enabled: bool) -> bool:
        """
        Set a specific notification preference

        Args:
            user_id: ID of the user
            notification_type: Type of notification (e.g., "reminder", "task_update", etc.)
            channel: Channel for delivery (e.g., "email", "push", "sms", "in_app")
            enabled: Whether this combination is enabled

        Returns:
            Boolean indicating success
        """
        try:
            # Check if preference already exists
            existing_pref = self.db.query(NotificationPreference).filter(
                NotificationPreference.user_id == user_id,
                NotificationPreference.notification_type == notification_type,
                NotificationPreference.channel == channel
            ).first()

            if existing_pref:
                existing_pref.enabled = enabled
                existing_pref.updated_at = datetime.utcnow()
            else:
                new_pref = NotificationPreference(
                    user_id=user_id,
                    notification_type=notification_type,
                    channel=channel,
                    enabled=enabled
                )
                self.db.add(new_pref)

            self.db.commit()
            return True

        except Exception as e:
            logging.error(f"Error setting notification preference for user {user_id}: {e}")
            self.db.rollback()
            return False

    def get_notification_channels_for_type(self, user_id: str, notification_type: str) -> List[str]:
        """
        Get all enabled channels for a specific notification type for a user
        """
        enabled_channels = []

        preferences = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id,
            NotificationPreference.notification_type == notification_type,
            NotificationPreference.enabled == True
        ).all()

        for pref in preferences:
            enabled_channels.append(pref.channel)

        return enabled_channels

    def can_send_notification(self, user_id: str, notification_type: str, channel: str) -> bool:
        """
        Check if a notification can be sent based on user preferences

        Args:
            user_id: ID of the user
            notification_type: Type of notification to send
            channel: Channel to send through

        Returns:
            Boolean indicating if notification is allowed
        """
        preference = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id,
            NotificationPreference.notification_type == notification_type,
            NotificationPreference.channel == channel
        ).first()

        # If no preference exists, default to enabled
        if not preference:
            return True

        return preference.enabled

    def get_default_preferences(self) -> Dict[str, Dict[str, bool]]:
        """
        Get default notification preferences that apply to new users
        """
        return {
            "reminder": {
                "in_app": True,
                "email": True,
                "push": True,
                "sms": False
            },
            "task_update": {
                "in_app": True,
                "email": False,
                "push": True,
                "sms": False
            },
            "task_completion": {
                "in_app": True,
                "email": False,
                "push": False,
                "sms": False
            },
            "system_alert": {
                "in_app": True,
                "email": True,
                "push": True,
                "sms": False
            },
            "task_overdue": {
                "in_app": True,
                "email": True,
                "push": True,
                "sms": False
            }
        }

    def apply_default_preferences(self, user_id: str) -> bool:
        """
        Apply default notification preferences to a user
        """
        defaults = self.get_default_preferences()
        return self.update_user_preferences(user_id, defaults)

    def get_user_quiet_hours(self, user_id: str) -> Optional[Dict[str, str]]:
        """
        Get quiet hours setting for a user (times when notifications should not be sent)
        """
        # In a real implementation, this would be stored in a separate user settings table
        # For now, we'll return None to indicate no quiet hours
        # This could be extended to check for a UserSettings model
        return None

    def set_user_quiet_hours(self, user_id: str, start_time: str, end_time: str) -> bool:
        """
        Set quiet hours for a user (times when notifications should not be sent)

        Args:
            user_id: ID of the user
            start_time: Start time in HH:MM format (24-hour)
            end_time: End time in HH:MM format (24-hour)

        Returns:
            Boolean indicating success
        """
        # In a real implementation, this would update a UserSettings model
        # For now, this is a placeholder
        return True

    def is_user_in_quiet_hours(self, user_id: str, check_time: Optional[datetime] = None) -> bool:
        """
        Check if the specified time falls within the user's quiet hours
        """
        if check_time is None:
            check_time = datetime.utcnow()

        # Get user's timezone (would come from User model in real implementation)
        # For now, assume UTC
        user_timezone = "UTC"  # This would come from user settings

        # Get quiet hours (placeholder implementation)
        quiet_hours = self.get_user_quiet_hours(user_id)

        if not quiet_hours:
            return False  # No quiet hours set

        start_time_str = quiet_hours.get("start")
        end_time_str = quiet_hours.get("end")

        if not start_time_str or not end_time_str:
            return False

        try:
            # Parse the time strings (HH:MM format)
            start_hour, start_minute = map(int, start_time_str.split(':'))
            end_hour, end_minute = map(int, end_time_str.split(':'))

            # Create datetime objects for comparison
            start_time = check_time.replace(hour=start_hour, minute=start_minute, second=0, microsecond=0)
            end_time = check_time.replace(hour=end_hour, minute=end_minute, second=0, microsecond=0)

            # Handle overnight quiet hours (e.g., 22:00 to 07:00)
            if end_time < start_time:  # Overnight period
                return check_time >= start_time or check_time < end_time
            else:  # Same-day period
                return start_time <= check_time <= end_time

        except ValueError:
            # Invalid time format
            logging.warning(f"Invalid time format for quiet hours for user {user_id}")
            return False

    def get_preferred_notification_channels(self, user_id: str, notification_type: str) -> List[str]:
        """
        Get all preferred (enabled) channels for a specific notification type
        """
        all_channels = ["email", "push", "sms", "in_app"]
        enabled_channels = []

        for channel in all_channels:
            if self.can_send_notification(user_id, notification_type, channel):
                enabled_channels.append(channel)

        return enabled_channels

    def get_most_important_channel(self, user_id: str, notification_type: str) -> Optional[str]:
        """
        Get the most important channel for a specific notification type based on user preferences
        Priority: push > sms > email > in_app
        """
        channels = self.get_preferred_notification_channels(user_id, notification_type)

        # Define priority order
        priority_order = ["push", "sms", "email", "in_app"]

        # Return the highest priority channel that's enabled
        for channel in priority_order:
            if channel in channels:
                return channel

        return None  # No channels enabled

    def bulk_update_user_preferences(self, user_id: str, updates: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Bulk update multiple notification preferences for a user

        Args:
            user_id: ID of the user
            updates: List of updates in format:
                    [
                        {
                            "notification_type": "reminder",
                            "channel": "email",
                            "enabled": True
                        },
                        ...
                    ]

        Returns:
            Dictionary with counts of successful and failed updates
        """
        results = {
            "successful": 0,
            "failed": 0,
            "total": len(updates)
        }

        for update in updates:
            try:
                success = self.set_notification_preference(
                    user_id,
                    update["notification_type"],
                    update["channel"],
                    update["enabled"]
                )

                if success:
                    results["successful"] += 1
                else:
                    results["failed"] += 1

            except Exception as e:
                logging.error(f"Error updating preference for user {user_id}: {e}")
                results["failed"] += 1

        return results

    def reset_user_preferences_to_defaults(self, user_id: str) -> bool:
        """
        Reset a user's notification preferences to default values
        """
        try:
            # Delete all existing preferences for the user
            self.db.query(NotificationPreference).filter(
                NotificationPreference.user_id == user_id
            ).delete()

            # Apply default preferences
            success = self.apply_default_preferences(user_id)

            if success:
                self.db.commit()
                return True
            else:
                self.db.rollback()
                return False

        except Exception as e:
            logging.error(f"Error resetting notification preferences for user {user_id}: {e}")
            self.db.rollback()
            return False

    def export_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Export user preferences in a portable format
        """
        preferences = self.get_user_preferences(user_id)

        export_data = {
            "export_date": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "preferences": preferences["preferences"],
            "version": "1.0"
        }

        return export_data

    def import_user_preferences(self, user_id: str, import_data: Dict[str, Any]) -> bool:
        """
        Import user preferences from exported data
        """
        try:
            if import_data.get("version") != "1.0":
                raise ValueError(f"Unsupported import data version: {import_data.get('version')}")

            preferences = import_data.get("preferences", {})

            # Validate that user_id matches
            if import_data.get("user_id") != user_id:
                raise ValueError("User ID in import data does not match target user")

            # Update preferences
            success = self.update_user_preferences(user_id, preferences)

            return success

        except Exception as e:
            logging.error(f"Error importing notification preferences for user {user_id}: {e}")
            return False

    def get_notification_statistics(self, user_id: str) -> Dict[str, Any]:
        """
        Get statistics about notification preferences for a user
        """
        all_prefs = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id
        ).all()

        stats = {
            "total_preference_settings": len(all_prefs),
            "channels_enabled": {
                "email": 0,
                "push": 0,
                "sms": 0,
                "in_app": 0
            },
            "notification_types_configured": set(),
            "enabled_count": 0,
            "disabled_count": 0
        }

        for pref in all_prefs:
            if pref.enabled:
                stats["channels_enabled"][pref.channel] += 1
                stats["enabled_count"] += 1
            else:
                stats["disabled_count"] += 1

            stats["notification_types_configured"].add(pref.notification_type)

        stats["notification_types_configured"] = list(stats["notification_types_configured"])
        stats["enabled_percentage"] = (
            stats["enabled_count"] / (stats["enabled_count"] + stats["disabled_count"]) * 100
            if (stats["enabled_count"] + stats["disabled_count"]) > 0
            else 0
        )

        return stats

    def validate_preferences_structure(self, preferences: Dict[str, Dict[str, bool]]) -> List[str]:
        """
        Validate the structure of preferences data

        Args:
            preferences: Preferences dictionary to validate

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        if not isinstance(preferences, dict):
            errors.append("Preferences must be a dictionary")
            return errors

        valid_notification_types = {
            "reminder", "task_update", "task_completion",
            "system_alert", "task_overdue", "custom"
        }
        valid_channels = {"email", "push", "sms", "in_app"}

        for notification_type, channels in preferences.items():
            if not isinstance(channels, dict):
                errors.append(f"Channels for notification type '{notification_type}' must be a dictionary")
                continue

            if notification_type not in valid_notification_types:
                errors.append(f"Invalid notification type: {notification_type}")

            for channel, enabled in channels.items():
                if channel not in valid_channels:
                    errors.append(f"Invalid channel: {channel} for notification type {notification_type}")

                if not isinstance(enabled, bool):
                    errors.append(f"Enabled value for {notification_type}.{channel} must be boolean")

        return errors


class NotificationPreferencesController:
    """
    Controller class to handle notification preferences requests
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.service = NotificationPreferencesService(db_session)

    def get_user_notification_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Get notification preferences for a user
        """
        return self.service.get_user_preferences(user_id)

    def update_user_notification_preferences(self, user_id: str, preferences: Dict[str, Dict[str, bool]]) -> Dict[str, Any]:
        """
        Update notification preferences for a user
        """
        # Validate the preferences structure first
        validation_errors = self.service.validate_preferences_structure(preferences)

        if validation_errors:
            return {
                "success": False,
                "errors": validation_errors,
                "message": "Invalid preferences structure"
            }

        success = self.service.update_user_preferences(user_id, preferences)

        return {
            "success": success,
            "message": "Preferences updated successfully" if success else "Failed to update preferences"
        }

    def set_specific_preference(self, user_id: str, notification_type: str, channel: str, enabled: bool) -> Dict[str, Any]:
        """
        Set a specific notification preference
        """
        success = self.service.set_notification_preference(user_id, notification_type, channel, enabled)

        return {
            "success": success,
            "message": f"Preference for {notification_type} via {channel} set to {enabled}" if success else "Failed to update preference"
        }

    def get_enabled_channels_for_type(self, user_id: str, notification_type: str) -> List[str]:
        """
        Get all enabled channels for a specific notification type
        """
        return self.service.get_notification_channels_for_type(user_id, notification_type)

    def check_notification_permission(self, user_id: str, notification_type: str, channel: str) -> bool:
        """
        Check if a notification can be sent
        """
        return self.service.can_send_notification(user_id, notification_type, channel)

    def get_user_notification_statistics(self, user_id: str) -> Dict[str, Any]:
        """
        Get statistics about user's notification preferences
        """
        return self.service.get_notification_statistics(user_id)

    def reset_preferences_to_defaults(self, user_id: str) -> Dict[str, Any]:
        """
        Reset user preferences to defaults
        """
        success = self.service.reset_user_preferences_to_defaults(user_id)

        return {
            "success": success,
            "message": "Preferences reset to defaults" if success else "Failed to reset preferences"
        }

    def get_most_important_channel(self, user_id: str, notification_type: str) -> Optional[str]:
        """
        Get the most important enabled channel for a notification type
        """
        return self.service.get_most_important_channel(user_id, notification_type)

    def bulk_update_preferences(self, user_id: str, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Bulk update multiple preferences
        """
        results = self.service.bulk_update_user_preferences(user_id, updates)

        return {
            "success": True,
            "results": results
        }


# Convenience functions
def get_user_notification_preferences(user_id: str) -> Dict[str, Any]:
    """
    Convenience function to get user notification preferences
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.get_user_preferences(user_id)
    finally:
        db.close()


def update_user_notification_preferences(user_id: str, preferences: Dict[str, Dict[str, bool]]) -> bool:
    """
    Convenience function to update user notification preferences
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.update_user_preferences(user_id, preferences)
    finally:
        db.close()


def set_user_notification_preference(user_id: str, notification_type: str, channel: str, enabled: bool) -> bool:
    """
    Convenience function to set a specific notification preference
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.set_notification_preference(user_id, notification_type, channel, enabled)
    finally:
        db.close()


def can_send_user_notification(user_id: str, notification_type: str, channel: str) -> bool:
    """
    Convenience function to check if a notification can be sent
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.can_send_notification(user_id, notification_type, channel)
    finally:
        db.close()


def get_user_enabled_channels(user_id: str, notification_type: str) -> List[str]:
    """
    Convenience function to get enabled channels for a notification type
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.get_notification_channels_for_type(user_id, notification_type)
    finally:
        db.close()


def apply_default_notification_preferences(user_id: str) -> bool:
    """
    Convenience function to apply default preferences to a user
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.apply_default_preferences(user_id)
    finally:
        db.close()


def is_user_in_notification_quiet_hours(user_id: str, check_time: Optional[datetime] = None) -> bool:
    """
    Convenience function to check if user is in quiet hours
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.is_user_in_quiet_hours(user_id, check_time)
    finally:
        db.close()


def get_user_notification_preferences_with_validation(user_id: str, preferences: Dict[str, Dict[str, bool]]) -> Dict[str, Any]:
    """
    Convenience function to update preferences with validation
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)

        # Validate first
        validation_errors = service.validate_preferences_structure(preferences)
        if validation_errors:
            return {
                "success": False,
                "errors": validation_errors,
                "message": "Invalid preferences structure"
            }

        # Update if valid
        success = service.update_user_preferences(user_id, preferences)
        return {
            "success": success,
            "message": "Preferences updated successfully" if success else "Failed to update preferences"
        }
    finally:
        db.close()


def get_notification_preferences_statistics(user_id: str) -> Dict[str, Any]:
    """
    Convenience function to get notification preferences statistics
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.get_notification_statistics(user_id)
    finally:
        db.close()


def export_notification_preferences(user_id: str) -> Dict[str, Any]:
    """
    Convenience function to export notification preferences
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.export_user_preferences(user_id)
    finally:
        db.close()


def import_notification_preferences(user_id: str, import_data: Dict[str, Any]) -> bool:
    """
    Convenience function to import notification preferences
    """
    db = SessionLocal()
    try:
        service = NotificationPreferencesService(db)
        return service.import_user_preferences(user_id, import_data)
    finally:
        db.close()


# Default preferences initialization for new users
def initialize_user_notification_preferences(user_id: str):
    """
    Initialize notification preferences for a new user with defaults
    """
    success = apply_default_notification_preferences(user_id)

    if success:
        logging.info(f"Initialized default notification preferences for user {user_id}")
    else:
        logging.error(f"Failed to initialize notification preferences for user {user_id}")

    return success