from sqlmodel import SQLModel, Field, create_engine, Session, select
from typing import Optional, List
from enum import Enum
from datetime import datetime
from pydantic import BaseModel
import uuid


class NotificationType(str, Enum):
    """
    Types of notifications that can be sent to users
    """
    REMINDER = "reminder"
    DEADLINE = "deadline"
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    TASK_OVERDUE = "task_overdue"
    SYSTEM_ALERT = "system_alert"
    CUSTOM = "custom"


class NotificationStatus(str, Enum):
    """
    Status of notification delivery
    """
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"  # For push notifications
    READ = "read"


class NotificationChannel(str, Enum):
    """
    Channels through which notifications can be delivered
    """
    EMAIL = "email"
    PUSH = "push"
    SMS = "sms"
    IN_APP = "in_app"
    WEBHOOK = "webhook"


class NotificationPreference(SQLModel, table=True):
    """
    User preferences for notifications
    """
    __tablename__ = "notification_preferences"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    notification_type: str  # Maps to NotificationType
    channel: str  # Maps to NotificationChannel
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Notification(SQLModel, table=True):
    """
    Notification model representing a notification to be sent to a user
    """
    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    uuid: str = Field(default_factory=lambda: str(uuid.uuid4()), unique=True, index=True)
    user_id: str = Field(index=True)  # Recipient of the notification
    task_id: Optional[int] = Field(default=None, index=True)  # Associated task (if applicable)
    type: str  # Maps to NotificationType
    status: str = Field(default="pending")  # Maps to NotificationStatus
    channel: str  # Maps to NotificationChannel
    title: str
    message: str
    data: Optional[str] = Field(default=None)  # JSON string for additional data
    scheduled_at: datetime = Field(default_factory=datetime.utcnow)  # When to send
    sent_at: Optional[datetime] = Field(default=None)  # When actually sent
    delivered_at: Optional[datetime] = Field(default=None)  # When delivered (for push)
    read_at: Optional[datetime] = Field(default=None)  # When read by user
    retry_count: int = Field(default=0)
    max_retries: int = Field(default=3)
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class NotificationCreate(BaseModel):
    """
    Schema for creating a new notification
    """
    user_id: str
    task_id: Optional[int] = None
    type: NotificationType
    channel: NotificationChannel
    title: str
    message: str
    data: Optional[dict] = None
    scheduled_at: Optional[datetime] = None


class NotificationUpdate(BaseModel):
    """
    Schema for updating a notification
    """
    status: Optional[NotificationStatus] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    retry_count: Optional[int] = None
    error_message: Optional[str] = None


class NotificationRead(BaseModel):
    """
    Schema for reading notification details
    """
    id: int
    uuid: str
    user_id: str
    task_id: Optional[int]
    type: NotificationType
    status: NotificationStatus
    channel: NotificationChannel
    title: str
    message: str
    data: Optional[dict] = None
    scheduled_at: datetime
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    retry_count: int
    max_retries: int
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class NotificationPreferencesUpdate(BaseModel):
    """
    Schema for updating notification preferences
    """
    notification_type: NotificationType
    channel: NotificationChannel
    enabled: bool


class NotificationService:
    """
    Service class for managing notifications
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def create_notification(self, notification_data: NotificationCreate) -> Notification:
        """
        Create a new notification in the database
        """
        # Set default scheduled time if not provided
        if not notification_data.scheduled_at:
            notification_data.scheduled_at = datetime.utcnow()

        # Convert data to JSON string if provided
        data_json = None
        if notification_data.data:
            import json
            data_json = json.dumps(notification_data.data)

        db_notification = Notification(
            user_id=notification_data.user_id,
            task_id=notification_data.task_id,
            type=notification_data.type.value,
            channel=notification_data.channel.value,
            title=notification_data.title,
            message=notification_data.message,
            data=data_json,
            scheduled_at=notification_data.scheduled_at
        )

        self.db.add(db_notification)
        self.db.commit()
        self.db.refresh(db_notification)

        return db_notification

    def get_notification_by_id(self, notification_id: int, user_id: str) -> Optional[Notification]:
        """
        Get a notification by its ID for a specific user
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()

        return notification

    def get_notification_by_uuid(self, notification_uuid: str, user_id: str) -> Optional[Notification]:
        """
        Get a notification by its UUID for a specific user
        """
        notification = self.db.query(Notification).filter(
            Notification.uuid == notification_uuid,
            Notification.user_id == user_id
        ).first()

        return notification

    def get_notifications_for_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 100,
        status: Optional[NotificationStatus] = None,
        type: Optional[NotificationType] = None,
        channel: Optional[NotificationChannel] = None,
        after: Optional[datetime] = None,
        before: Optional[datetime] = None
    ) -> List[Notification]:
        """
        Get notifications for a user with optional filters
        """
        query = self.db.query(Notification).filter(Notification.user_id == user_id)

        if status:
            query = query.filter(Notification.status == status.value)
        if type:
            query = query.filter(Notification.type == type.value)
        if channel:
            query = query.filter(Notification.channel == channel.value)
        if after:
            query = query.filter(Notification.created_at >= after)
        if before:
            query = query.filter(Notification.created_at <= before)

        notifications = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()

        return notifications

    def update_notification(self, notification_id: int, update_data: NotificationUpdate) -> Optional[Notification]:
        """
        Update a notification with new data
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id
        ).first()

        if not notification:
            return None

        # Update fields that are provided
        for field, value in update_data.dict(exclude_unset=True).items():
            if hasattr(notification, field):
                setattr(notification, field, value)

        notification.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(notification)

        return notification

    def mark_notification_as_read(self, notification_id: int, user_id: str) -> bool:
        """
        Mark a notification as read by the user
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()

        if not notification:
            return False

        notification.read_at = datetime.utcnow()
        notification.status = NotificationStatus.READ.value
        notification.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    def get_unread_count(self, user_id: str) -> int:
        """
        Get the count of unread notifications for a user
        """
        count = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.status != NotificationStatus.READ.value,
            Notification.status != NotificationStatus.DELIVERED.value  # Assuming delivered means user saw it
        ).count()

        return count

    def get_pending_notifications(self, before: Optional[datetime] = None) -> List[Notification]:
        """
        Get all pending notifications, optionally before a certain time
        """
        query = self.db.query(Notification).filter(
            Notification.status == NotificationStatus.PENDING.value
        )

        if before:
            query = query.filter(Notification.scheduled_at <= before)

        return query.all()

    def get_notification_preferences(self, user_id: str) -> List[NotificationPreference]:
        """
        Get notification preferences for a user
        """
        preferences = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id
        ).all()

        return preferences

    def set_notification_preference(
        self,
        user_id: str,
        notification_type: NotificationType,
        channel: NotificationChannel,
        enabled: bool
    ) -> NotificationPreference:
        """
        Set notification preference for a user
        """
        # Check if preference already exists
        existing_pref = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id,
            NotificationPreference.notification_type == notification_type.value,
            NotificationPreference.channel == channel.value
        ).first()

        if existing_pref:
            existing_pref.enabled = enabled
            existing_pref.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(existing_pref)
            return existing_pref

        # Create new preference
        pref = NotificationPreference(
            user_id=user_id,
            notification_type=notification_type.value,
            channel=channel.value,
            enabled=enabled
        )

        self.db.add(pref)
        self.db.commit()
        self.db.refresh(pref)

        return pref

    def can_send_notification(
        self,
        user_id: str,
        notification_type: NotificationType,
        channel: NotificationChannel
    ) -> bool:
        """
        Check if a notification can be sent based on user preferences
        """
        preference = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id,
            NotificationPreference.notification_type == notification_type.value,
            NotificationPreference.channel == channel.value
        ).first()

        # If no preference exists, default to enabled
        if not preference:
            return True

        return preference.enabled

    def get_recent_notifications_summary(self, user_id: str, days: int = 7) -> dict:
        """
        Get a summary of recent notifications for a user
        """
        from datetime import timedelta

        since_date = datetime.utcnow() - timedelta(days=days)

        # Count notifications by type
        type_counts = self.db.query(
            Notification.type,
            func.count(Notification.id)
        ).filter(
            Notification.user_id == user_id,
            Notification.created_at >= since_date
        ).group_by(Notification.type).all()

        # Count by status
        status_counts = self.db.query(
            Notification.status,
            func.count(Notification.id)
        ).filter(
            Notification.user_id == user_id,
            Notification.created_at >= since_date
        ).group_by(Notification.status).all()

        # Count total
        total_count = self.db.query(func.count(Notification.id)).filter(
            Notification.user_id == user_id,
            Notification.created_at >= since_date
        ).scalar()

        # Count unread
        unread_count = self.db.query(func.count(Notification.id)).filter(
            Notification.user_id == user_id,
            Notification.status != NotificationStatus.READ.value,
            Notification.status != NotificationStatus.DELIVERED.value,
            Notification.created_at >= since_date
        ).scalar()

        return {
            "total": total_count,
            "unread": unread_count,
            "by_type": {item[0]: item[1] for item in type_counts},
            "by_status": {item[0]: item[1] for item in status_counts},
            "period_days": days,
            "period_start": since_date.isoformat()
        }

    def cleanup_old_notifications(self, days_old: int = 30) -> int:
        """
        Clean up old notifications that are no longer needed
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        old_notifications = self.db.query(Notification).filter(
            Notification.created_at < cutoff_date
        ).all()

        count = len(old_notifications)

        for notification in old_notifications:
            self.db.delete(notification)

        self.db.commit()

        return count

    def send_scheduled_notifications(self) -> int:
        """
        Send any notifications that are scheduled to be sent now
        This would typically be called by a background job scheduler
        """
        now = datetime.utcnow()

        # Get all pending notifications that should be sent now
        pending_notifications = self.get_pending_notifications(before=now)

        sent_count = 0
        for notification in pending_notifications:
            # In a real implementation, this would call the appropriate
            # notification delivery service based on the channel
            # For now, we'll just mark them as sent
            notification.status = NotificationStatus.SENT.value
            notification.sent_at = now
            sent_count += 1

        self.db.commit()
        return sent_count

    def get_upcoming_reminders(self, user_id: str, hours_ahead: int = 24) -> List[Notification]:
        """
        Get upcoming reminders for a user within the specified time window
        """
        from datetime import timedelta

        now = datetime.utcnow()
        future_time = now + timedelta(hours=hours_ahead)

        upcoming_reminders = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.type == NotificationType.REMINDER.value,
            Notification.status == NotificationStatus.PENDING.value,
            Notification.scheduled_at >= now,
            Notification.scheduled_at <= future_time
        ).order_by(Notification.scheduled_at.asc()).all()

        return upcoming_reminders


# Convenience functions
def create_notification_for_task_due_soon(
    db_session: Session,
    user_id: str,
    task_id: int,
    task_title: str,
    due_datetime: datetime,
    notification_channel: NotificationChannel = NotificationChannel.IN_APP
) -> Optional[Notification]:
    """
    Create a notification for a task that is due soon
    """
    notification_service = NotificationService(db_session)

    # Check if user wants this type of notification
    if not notification_service.can_send_notification(
        user_id, NotificationType.REMINDER, notification_channel
    ):
        return None

    notification_data = NotificationCreate(
        user_id=user_id,
        task_id=task_id,
        type=NotificationType.REMINDER,
        channel=notification_channel,
        title="Task Due Soon",
        message=f"Your task '{task_title}' is due soon on {due_datetime.strftime('%Y-%m-%d %H:%M')}",
        scheduled_at=due_datetime  # Actually schedule for when the reminder should be sent
    )

    return notification_service.create_notification(notification_data)


def create_notification_for_overdue_task(
    db_session: Session,
    user_id: str,
    task_id: int,
    task_title: str,
    notification_channel: NotificationChannel = NotificationChannel.IN_APP
) -> Optional[Notification]:
    """
    Create a notification for an overdue task
    """
    notification_service = NotificationService(db_session)

    # Check if user wants this type of notification
    if not notification_service.can_send_notification(
        user_id, NotificationType.TASK_OVERDUE, notification_channel
    ):
        return None

    notification_data = NotificationCreate(
        user_id=user_id,
        task_id=task_id,
        type=NotificationType.TASK_OVERDUE,
        channel=notification_channel,
        title="Overdue Task",
        message=f"Your task '{task_title}' is now overdue",
        scheduled_at=datetime.utcnow()  # Send immediately
    )

    return notification_service.create_notification(notification_data)


def create_task_completion_notification(
    db_session: Session,
    user_id: str,
    task_id: int,
    task_title: str,
    completer_user_id: str,
    notification_channel: NotificationChannel = NotificationChannel.IN_APP
) -> Optional[Notification]:
    """
    Create a notification when a task is completed
    """
    notification_service = NotificationService(db_session)

    # Check if user wants this type of notification
    if not notification_service.can_send_notification(
        user_id, NotificationType.TASK_COMPLETED, notification_channel
    ):
        return None

    notification_data = NotificationCreate(
        user_id=user_id,
        task_id=task_id,
        type=NotificationType.TASK_COMPLETED,
        channel=notification_channel,
        title="Task Completed",
        message=f"Task '{task_title}' has been completed",
        scheduled_at=datetime.utcnow()  # Send immediately
    )

    return notification_service.create_notification(notification_data)