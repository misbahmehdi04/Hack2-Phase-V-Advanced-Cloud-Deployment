from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import asyncio
import logging
from sqlalchemy.orm import Session
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import HTTPException
import requests
import aiohttp
from pydantic import BaseModel

from ..models.notification_model import Notification, NotificationType, NotificationChannel, NotificationStatus
from ..models.user_model import User
from .. import crud
from ..core.config import settings


class EmailConfig(BaseModel):
    smtp_server: str
    smtp_port: int
    username: str
    password: str
    from_address: str


class PushNotificationConfig(BaseModel):
    fcm_server_key: Optional[str] = None
    apns_cert_path: Optional[str] = None


class SmsConfig(BaseModel):
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str]


class NotificationService:
    """
    Service class for sending notifications through multiple channels
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.email_config = self._load_email_config()
        self.push_config = self._load_push_config()
        self.sms_config = self._load_sms_config()

    def _load_email_config(self) -> Optional[EmailConfig]:
        """
        Load email configuration from settings or environment
        """
        if settings.SMTP_SERVER and settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            return EmailConfig(
                smtp_server=settings.SMTP_SERVER,
                smtp_port=settings.SMTP_PORT or 587,
                username=settings.SMTP_USERNAME,
                password=settings.SMTP_PASSWORD,
                from_address=settings.EMAIL_FROM_ADDRESS or settings.SMTP_USERNAME
            )
        return None

    def _load_push_config(self) -> Optional[PushNotificationConfig]:
        """
        Load push notification configuration
        """
        if settings.FCM_SERVER_KEY:
            return PushNotificationConfig(fcm_server_key=settings.FCM_SERVER_KEY)
        return None

    def _load_sms_config(self) -> Optional[SmsConfig]:
        """
        Load SMS configuration
        """
        if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
            return SmsConfig(
                twilio_account_sid=settings.TWILIO_ACCOUNT_SID,
                twilio_auth_token=settings.TWILIO_AUTH_TOKEN,
                twilio_phone_number=settings.TWILIO_PHONE_NUMBER
            )
        return None

    async def send_notification(self, notification: Notification) -> bool:
        """
        Send a notification using the appropriate channel
        """
        try:
            if notification.channel == NotificationChannel.EMAIL.value:
                success = await self._send_email_notification(notification)
            elif notification.channel == NotificationChannel.PUSH.value:
                success = await self._send_push_notification(notification)
            elif notification.channel == NotificationChannel.SMS.value:
                success = await self._send_sms_notification(notification)
            elif notification.channel == NotificationChannel.IN_APP.value:
                success = await self._send_in_app_notification(notification)
            elif notification.channel == NotificationChannel.WEBHOOK.value:
                success = await self._send_webhook_notification(notification)
            else:
                logging.error(f"Unsupported notification channel: {notification.channel}")
                success = False

            # Update notification status
            if success:
                notification.status = NotificationStatus.SENT.value
                notification.sent_at = datetime.utcnow()
            else:
                notification.status = NotificationStatus.FAILED.value
                notification.retry_count += 1
                if notification.retry_count >= notification.max_retries:
                    notification.status = NotificationStatus.FAILED.value

            self.db.commit()

            return success

        except Exception as e:
            logging.error(f"Error sending notification {notification.id}: {e}")
            notification.status = NotificationStatus.FAILED.value
            notification.error_message = str(e)
            self.db.commit()
            return False

    async def _send_email_notification(self, notification: Notification) -> bool:
        """
        Send an email notification
        """
        if not self.email_config:
            logging.error("Email configuration not available")
            return False

        try:
            # Get user information to personalize the email
            user = crud.get_user(self.db, notification.user_id)
            if not user or not user.email:
                logging.error(f"User {notification.user_id} has no email address")
                return False

            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_config.from_address
            msg['To'] = user.email
            msg['Subject'] = notification.title

            # Create email body
            body = self._format_email_body(notification, user)
            msg.attach(MIMEText(body, 'html'))

            # Connect to SMTP server and send email
            with smtplib.SMTP(self.email_config.smtp_server, self.email_config.smtp_port) as server:
                server.starttls()
                server.login(self.email_config.username, self.email_config.password)
                server.send_message(msg)

            logging.info(f"Email notification sent successfully to {user.email}")
            return True

        except Exception as e:
            logging.error(f"Error sending email notification: {e}")
            return False

    def _format_email_body(self, notification: Notification, user: User) -> str:
        """
        Format the email body with appropriate HTML
        """
        # This is a simplified email template - in a real app, you'd use a proper template
        body_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{notification.title}</title>
        </head>
        <body>
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #333;">{notification.title}</h1>
                <p>Hello {user.first_name or user.email},</p>
                <p>{notification.message}</p>

                {self._get_additional_notification_data_html(notification)}

                <hr style="margin: 20px 0;" />
                <p style="font-size: 12px; color: #666;">
                    This is an automated notification from the Todo App.
                    You received this because you're subscribed to notifications.
                </p>
            </div>
        </body>
        </html>
        """
        return body_html

    def _get_additional_notification_data_html(self, notification: Notification) -> str:
        """
        Get additional notification data formatted as HTML
        """
        if not notification.data:
            return ""

        try:
            import json
            data = json.loads(notification.data) if isinstance(notification.data, str) else notification.data

            html_parts = []
            if "task_title" in data:
                html_parts.append(f"<p><strong>Task:</strong> {data['task_title']}</p>")
            if "due_date" in data:
                html_parts.append(f"<p><strong>Due Date:</strong> {data['due_date']}</p>")
            if "priority" in data:
                html_parts.append(f"<p><strong>Priority:</strong> {data['priority']}</p>")

            return "".join(html_parts)
        except Exception as e:
            logging.error(f"Error formatting additional notification data: {e}")
            return ""

    async def _send_push_notification(self, notification: Notification) -> bool:
        """
        Send a push notification using Firebase Cloud Messaging (FCM)
        """
        if not self.push_config or not self.push_config.fcm_server_key:
            logging.error("Push notification configuration not available")
            return False

        try:
            # Get user's device tokens for push notifications
            user_device_tokens = self._get_user_device_tokens(notification.user_id)

            if not user_device_tokens:
                logging.warning(f"No device tokens found for user {notification.user_id}")
                return False

            # Prepare FCM payload
            payload = {
                "registration_ids": user_device_tokens,
                "notification": {
                    "title": notification.title,
                    "body": notification.message
                },
                "data": {
                    "notification_id": str(notification.id),
                    "type": notification.type
                }
            }

            # Add notification-specific data
            if notification.data:
                import json
                try:
                    data_dict = json.loads(notification.data) if isinstance(notification.data, str) else notification.data
                    payload["data"].update(data_dict)
                except:
                    pass  # If data parsing fails, continue without additional data

            # Send to FCM
            headers = {
                'Authorization': f'key={self.push_config.fcm_server_key}',
                'Content-Type': 'application/json'
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    'https://fcm.googleapis.com/fcm/send',
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        # Check for any failures in the response
                        success_count = sum(1 for res in result.get('results', []) if 'error' not in res)
                        total_count = len(result.get('results', []))

                        if success_count == total_count:
                            logging.info(f"Push notification sent successfully to {total_count} devices")
                            return True
                        else:
                            logging.warning(f"Push notification partially successful: {success_count}/{total_count} devices")
                            return success_count > 0
                    else:
                        logging.error(f"FCM request failed with status {response.status}")
                        return False

        except Exception as e:
            logging.error(f"Error sending push notification: {e}")
            return False

    def _get_user_device_tokens(self, user_id: str) -> List[str]:
        """
        Get device tokens for a user (in a real implementation, this would come from a device registration table)
        """
        # This is a placeholder - in a real implementation, you would query
        # a table that stores user device tokens
        # For now, return an empty list to indicate no tokens available
        return []

    async def _send_sms_notification(self, notification: Notification) -> bool:
        """
        Send an SMS notification using Twilio
        """
        if not self.sms_config or not self.sms_config.twilio_account_sid or not self.sms_config.twilio_auth_token:
            logging.error("SMS configuration not available")
            return False

        try:
            # Get user's phone number
            user = crud.get_user(self.db, notification.user_id)
            if not user or not user.phone_number:
                logging.error(f"User {notification.user_id} has no phone number")
                return False

            # Prepare message
            message_body = f"[Todo App] {notification.title}: {notification.message}"

            # Use Twilio API to send SMS
            from twilio.rest import Client

            client = Client(self.sms_config.twilio_account_sid, self.sms_config.twilio_auth_token)

            message = client.messages.create(
                body=message_body,
                from_=self.sms_config.twilio_phone_number,
                to=user.phone_number
            )

            logging.info(f"SMS notification sent successfully with SID: {message.sid}")
            return True

        except Exception as e:
            logging.error(f"Error sending SMS notification: {e}")
            return False

    async def _send_in_app_notification(self, notification: Notification) -> bool:
        """
        Send an in-app notification (stored in the database for retrieval by the frontend)
        """
        try:
            # For in-app notifications, we just need to ensure the notification is properly stored
            # and marked as sent. The frontend will poll or use WebSockets to receive the notification.

            # In a real implementation, this might trigger a WebSocket broadcast to the user's devices
            # or update a real-time feed

            logging.info(f"In-app notification {notification.id} marked as sent")
            return True

        except Exception as e:
            logging.error(f"Error processing in-app notification: {e}")
            return False

    async def _send_webhook_notification(self, notification: Notification) -> bool:
        """
        Send a notification via webhook to a user-configured endpoint
        """
        try:
            # Get user's webhook endpoint (in a real implementation, this would come from user preferences)
            webhook_url = self._get_user_webhook_url(notification.user_id)

            if not webhook_url:
                logging.warning(f"No webhook URL configured for user {notification.user_id}")
                return False

            # Prepare webhook payload
            payload = {
                "notification_id": notification.id,
                "user_id": notification.user_id,
                "task_id": notification.task_id,
                "type": notification.type,
                "title": notification.title,
                "message": notification.message,
                "timestamp": datetime.utcnow().isoformat(),
                "data": notification.data
            }

            # Send webhook request
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook_url,
                    json=payload,
                    timeout=30  # 30 second timeout
                ) as response:
                    if response.status in [200, 201, 202]:
                        logging.info(f"Webhook notification sent successfully to {webhook_url}")
                        return True
                    else:
                        logging.error(f"Webhook request failed with status {response.status}")
                        return False

        except asyncio.TimeoutError:
            logging.error(f"Webhook notification timed out for URL: {webhook_url}")
            return False
        except Exception as e:
            logging.error(f"Error sending webhook notification: {e}")
            return False

    def _get_user_webhook_url(self, user_id: str) -> Optional[str]:
        """
        Get the webhook URL configured for a user (placeholder implementation)
        """
        # In a real implementation, this would query a user preferences table
        # For now, return None to indicate no webhook configured
        return None

    async def send_batch_notifications(self, notifications: List[Notification]) -> Dict[str, int]:
        """
        Send multiple notifications in batch
        """
        results = {
            "total": len(notifications),
            "successful": 0,
            "failed": 0
        }

        for notification in notifications:
            success = await self.send_notification(notification)
            if success:
                results["successful"] += 1
            else:
                results["failed"] += 1

        return results

    async def send_notification_by_preference(self,
                                            user_id: str,
                                            notification_type: NotificationType,
                                            title: str,
                                            message: str,
                                            task_id: Optional[int] = None,
                                            additional_data: Optional[Dict[str, Any]] = None) -> bool:
        """
        Send a notification respecting the user's preferences for this notification type
        """
        # Check if user wants this type of notification
        if not self._user_wants_notification(user_id, notification_type):
            logging.info(f"User {user_id} has disabled {notification_type} notifications")
            return True  # Return True as this is not a failure, just a preference

        # Determine the preferred channel for this notification type
        preferred_channel = self._get_user_preferred_channel(user_id, notification_type)

        # Create notification object
        notification = Notification(
            user_id=user_id,
            task_id=task_id,
            type=notification_type.value,
            channel=preferred_channel.value,
            title=title,
            message=message,
            data=additional_data
        )

        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)

        # Send the notification
        return await self.send_notification(notification)

    def _user_wants_notification(self, user_id: str, notification_type: NotificationType) -> bool:
        """
        Check if a user wants a specific type of notification (placeholder implementation)
        """
        # In a real implementation, this would query user preferences
        # For now, assume all users want all notification types
        return True

    def _get_user_preferred_channel(self, user_id: str, notification_type: NotificationType) -> NotificationChannel:
        """
        Get the user's preferred channel for a specific notification type (placeholder implementation)
        """
        # In a real implementation, this would query user preferences
        # For now, return in-app as default
        return NotificationChannel.IN_APP

    async def send_task_reminder(self, task_id: int, user_id: str, reminder_type: str = "due_soon") -> bool:
        """
        Send a task reminder notification
        """
        # Get task details
        task = crud.get_task(self.db, task_id)
        if not task:
            logging.error(f"Task {task_id} not found for reminder")
            return False

        # Create appropriate message based on reminder type
        if reminder_type == "due_soon":
            title = f"Task Due Soon: {task.title}"
            message = f"Your task '{task.title}' is due soon on {task.due_date.strftime('%Y-%m-%d %H:%M') if task.due_date else 'no due date'}"
        elif reminder_type == "overdue":
            title = f"Task Overdue: {task.title}"
            message = f"Your task '{task.title}' is now overdue. Please complete it as soon as possible."
        else:
            title = f"Task Reminder: {task.title}"
            message = f"This is a reminder for your task: {task.title}"

        # Prepare additional data
        additional_data = {
            "task_id": task.id,
            "task_title": task.title,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "priority": task.priority,
            "reminder_type": reminder_type
        }

        # Send the notification
        return await self.send_notification_by_preference(
            user_id=user_id,
            notification_type=NotificationType.REMINDER,
            title=title,
            message=message,
            task_id=task_id,
            additional_data=additional_data
        )

    async def send_task_completion_notification(self, task_id: int, user_id: str, completer_user_id: str) -> bool:
        """
        Send a notification when a task is completed
        """
        task = crud.get_task(self.db, task_id)
        if not task:
            logging.error(f"Task {task_id} not found for completion notification")
            return False

        title = f"Task Completed: {task.title}"
        message = f"Task '{task.title}' has been marked as completed"

        additional_data = {
            "task_id": task.id,
            "task_title": task.title,
            "completer_user_id": completer_user_id,
            "completed_at": datetime.utcnow().isoformat()
        }

        return await self.send_notification_by_preference(
            user_id=user_id,
            notification_type=NotificationType.TASK_COMPLETED,
            title=title,
            message=message,
            task_id=task_id,
            additional_data=additional_data
        )

    async def send_system_notification(self,
                                     user_id: str,
                                     title: str,
                                     message: str,
                                     notification_type: NotificationType = NotificationType.SYSTEM_ALERT) -> bool:
        """
        Send a system notification to a user
        """
        return await self.send_notification_by_preference(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            additional_data={"sent_by_system": True}
        )

    def get_user_notification_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Get a user's notification preferences (placeholder implementation)
        """
        # In a real implementation, this would query user preferences from the database
        return {
            "user_id": user_id,
            "email_enabled": True,
            "push_enabled": True,
            "sms_enabled": False,
            "in_app_enabled": True,
            "webhook_enabled": False,
            "notification_types": {
                "reminders": {"email": True, "push": True, "in_app": True},
                "completions": {"email": True, "push": True, "in_app": True},
                "assignments": {"email": True, "push": True, "in_app": True}
            }
        }

    def update_user_notification_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """
        Update a user's notification preferences (placeholder implementation)
        """
        # In a real implementation, this would update user preferences in the database
        # For now, just log the update attempt
        logging.info(f"Updating notification preferences for user {user_id}: {preferences}")
        return True

    async def test_notification_channel(self, user_id: str, channel: NotificationChannel) -> bool:
        """
        Test if a notification channel is working for a user
        """
        try:
            if channel == NotificationChannel.EMAIL:
                user = crud.get_user(self.db, user_id)
                if not user or not user.email:
                    return False

                test_notification = Notification(
                    user_id=user_id,
                    type=NotificationType.SYSTEM_ALERT.value,
                    channel=channel.value,
                    title="Test Notification",
                    message="This is a test of your notification settings"
                )

                return await self._send_email_notification(test_notification)

            elif channel == NotificationChannel.PUSH:
                # For push notifications, we'd need to verify device tokens
                device_tokens = self._get_user_device_tokens(user_id)
                return len(device_tokens) > 0

            elif channel == NotificationChannel.SMS:
                user = crud.get_user(self.db, user_id)
                if not user or not user.phone_number:
                    return False

                test_notification = Notification(
                    user_id=user_id,
                    type=NotificationType.SYSTEM_ALERT.value,
                    channel=channel.value,
                    title="Test SMS",
                    message="This is a test SMS notification"
                )

                return await self._send_sms_notification(test_notification)

            elif channel == NotificationChannel.IN_APP:
                # In-app notifications are always "available" since they're stored in the DB
                return True

            elif channel == NotificationChannel.WEBHOOK:
                webhook_url = self._get_user_webhook_url(user_id)
                if not webhook_url:
                    return False

                test_notification = Notification(
                    user_id=user_id,
                    type=NotificationType.SYSTEM_ALERT.value,
                    channel=channel.value,
                    title="Test Webhook",
                    message="This is a test webhook notification"
                )

                return await self._send_webhook_notification(test_notification)

        except Exception as e:
            logging.error(f"Error testing notification channel {channel} for user {user_id}: {e}")
            return False

    async def get_notification_delivery_status(self, notification_id: int) -> Dict[str, Any]:
        """
        Get the delivery status of a specific notification
        """
        notification = self.db.query(Notification).filter(Notification.id == notification_id).first()

        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")

        return {
            "notification_id": notification.id,
            "status": notification.status,
            "channel": notification.channel,
            "sent_at": notification.sent_at,
            "delivered_at": notification.delivered_at,
            "read_at": notification.read_at,
            "retry_count": notification.retry_count,
            "error_message": notification.error_message
        }

    async def resend_failed_notification(self, notification_id: int) -> bool:
        """
        Resend a failed notification
        """
        notification = self.db.query(Notification).filter(Notification.id == notification_id).first()

        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")

        if notification.status != NotificationStatus.FAILED.value:
            raise HTTPException(status_code=400, detail="Notification was not failed")

        # Reset the notification status to pending and try again
        notification.status = NotificationStatus.PENDING.value
        notification.sent_at = None
        notification.error_message = None

        self.db.commit()

        # Send the notification again
        return await self.send_notification(notification)

    def get_user_notification_stats(self, user_id: str) -> Dict[str, Any]:
        """
        Get notification statistics for a user
        """
        from sqlalchemy import func

        # Count notifications by status
        status_counts = self.db.query(
            Notification.status,
            func.count(Notification.id)
        ).filter(
            Notification.user_id == user_id
        ).group_by(Notification.status).all()

        # Count notifications by type
        type_counts = self.db.query(
            Notification.type,
            func.count(Notification.id)
        ).filter(
            Notification.user_id == user_id
        ).group_by(Notification.type).all()

        # Count notifications by channel
        channel_counts = self.db.query(
            Notification.channel,
            func.count(Notification.id)
        ).filter(
            Notification.user_id == user_id
        ).group_by(Notification.channel).all()

        # Calculate recent activity (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_notifications = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.created_at >= thirty_days_ago
        ).count()

        return {
            "user_id": user_id,
            "status_breakdown": {status: count for status, count in status_counts},
            "type_breakdown": {type_: count for type_, count in type_counts},
            "channel_breakdown": {channel: count for channel, count in channel_counts},
            "recent_30_days": recent_notifications,
            "total_notifications": self.db.query(Notification).filter(
                Notification.user_id == user_id
            ).count()
        }


class NotificationDeliveryService:
    """
    Service for managing notification delivery and tracking
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.notification_service = NotificationService(db_session)

    async def process_notification_queue(self, max_processing_time: int = 30) -> Dict[str, int]:
        """
        Process pending notifications in the queue
        """
        from datetime import timedelta

        start_time = datetime.now()
        results = {
            "processed": 0,
            "successful": 0,
            "failed": 0
        }

        # Get pending notifications that are scheduled to be sent now or earlier
        pending_notifications = self.db.query(Notification).filter(
            Notification.status == NotificationStatus.PENDING.value,
            Notification.scheduled_at <= datetime.utcnow()
        ).order_by(Notification.created_at.asc()).all()

        for notification in pending_notifications:
            # Check if we've exceeded the processing time limit
            if (datetime.now() - start_time).total_seconds() > max_processing_time:
                logging.info(f"Stopping notification processing due to time limit ({max_processing_time}s)")
                break

            success = await self.notification_service.send_notification(notification)
            results["processed"] += 1

            if success:
                results["successful"] += 1
            else:
                results["failed"] += 1

        return results

    async def mark_notification_as_delivered(self, notification_id: int) -> bool:
        """
        Mark a notification as delivered (for channels like push where delivery can be confirmed)
        """
        notification = self.db.query(Notification).filter(Notification.id == notification_id).first()

        if not notification:
            return False

        notification.status = NotificationStatus.DELIVERED.value
        notification.delivered_at = datetime.utcnow()
        notification.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    async def mark_notification_as_read(self, notification_id: int, user_id: str) -> bool:
        """
        Mark a notification as read by the user
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()

        if not notification:
            return False

        notification.status = NotificationStatus.READ.value
        notification.read_at = datetime.utcnow()
        notification.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    def get_unread_notification_count(self, user_id: str) -> int:
        """
        Get the count of unread notifications for a user
        """
        from sqlalchemy import and_

        count = self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.status != NotificationStatus.READ.value,
                Notification.status != NotificationStatus.DELIVERED.value  # Assuming delivered means user saw it
            )
        ).count()

        return count

    def get_user_notifications(self, user_id: str,
                             status: Optional[str] = None,
                             notification_type: Optional[str] = None,
                             limit: int = 50,
                             offset: int = 0) -> List[Notification]:
        """
        Get notifications for a user with optional filters
        """
        query = self.db.query(Notification).filter(Notification.user_id == user_id)

        if status:
            query = query.filter(Notification.status == status)
        if notification_type:
            query = query.filter(Notification.type == notification_type)

        notifications = query.order_by(
            Notification.created_at.desc()
        ).offset(offset).limit(limit).all()

        return notifications


# Convenience functions
async def send_task_reminder_notification(
    db_session: Session,
    task_id: int,
    user_id: str,
    reminder_type: str = "due_soon"
) -> bool:
    """
    Convenience function to send a task reminder
    """
    notification_service = NotificationService(db_session)
    return await notification_service.send_task_reminder(task_id, user_id, reminder_type)


async def send_task_completion_notification_to_user(
    db_session: Session,
    task_id: int,
    user_id: str,
    completer_user_id: str
) -> bool:
    """
    Convenience function to send a task completion notification
    """
    notification_service = NotificationService(db_session)
    return await notification_service.send_task_completion_notification(task_id, user_id, completer_user_id)


async def send_system_notification_to_user(
    db_session: Session,
    user_id: str,
    title: str,
    message: str
) -> bool:
    """
    Convenience function to send a system notification
    """
    notification_service = NotificationService(db_session)
    return await notification_service.send_system_notification(user_id, title, message)


def get_user_notification_preferences_for_user(
    db_session: Session,
    user_id: str
) -> Dict[str, Any]:
    """
    Convenience function to get user notification preferences
    """
    notification_service = NotificationService(db_session)
    return notification_service.get_user_notification_preferences(user_id)


def update_user_notification_preferences_for_user(
    db_session: Session,
    user_id: str,
    preferences: Dict[str, Any]
) -> bool:
    """
    Convenience function to update user notification preferences
    """
    notification_service = NotificationService(db_session)
    return notification_service.update_user_notification_preferences(user_id, preferences)


async def test_user_notification_channel(
    db_session: Session,
    user_id: str,
    channel: NotificationChannel
) -> bool:
    """
    Convenience function to test a notification channel for a user
    """
    notification_service = NotificationService(db_session)
    return await notification_service.test_notification_channel(user_id, channel)


async def process_notification_queue(
    db_session: Session,
    max_processing_time: int = 30
) -> Dict[str, int]:
    """
    Convenience function to process pending notifications
    """
    delivery_service = NotificationDeliveryService(db_session)
    return await delivery_service.process_notification_queue(max_processing_time)


def get_unread_notification_count_for_user(
    db_session: Session,
    user_id: str
) -> int:
    """
    Convenience function to get unread notification count
    """
    delivery_service = NotificationDeliveryService(db_session)
    return delivery_service.get_unread_notification_count(user_id)


def get_user_notifications_list(
    db_session: Session,
    user_id: str,
    status: Optional[str] = None,
    notification_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[Notification]:
    """
    Convenience function to get user notifications
    """
    delivery_service = NotificationDeliveryService(db_session)
    return delivery_service.get_user_notifications(
        user_id, status, notification_type, limit, offset
    )