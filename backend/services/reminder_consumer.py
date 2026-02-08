from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio
import logging
from sqlmodel import Session
import json

try:
    from aiokafka import AIOKafkaConsumer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logging.warning("aiokafka not available. Reminder consumer will not function.")

from .notification_service import NotificationService
from ..models.task_models import Task
from ..models.notification_model import Notification, NotificationType, NotificationChannel
from .. import crud
from ..database import SessionLocal


class ReminderConsumer:
    """
    Kafka consumer service for processing reminder-related events
    """

    def __init__(self, bootstrap_servers: str = "localhost:9092", group_id: str = "reminder-group"):
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.consumer = None
        self.running = False
        self.notification_service = None

        if KAFKA_AVAILABLE:
            try:
                self.consumer = AIOKafkaConsumer(
                    'reminder-events',
                    'task-events',  # Also listen to task events that might trigger reminders
                    'notification-events',  # Listen for notification events that might affect reminders
                    bootstrap_servers=self.bootstrap_servers,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')) if x else None,
                    auto_offset_reset='earliest',
                    group_id=self.group_id
                )
            except Exception as e:
                logging.error(f"Failed to initialize Kafka consumer: {e}")
                self.consumer = None
        else:
            logging.warning("Kafka not available - reminder consumer will not start")

    async def start(self):
        """
        Start the reminder consumer
        """
        if not KAFKA_AVAILABLE or not self.consumer:
            logging.error("Kafka not available or consumer not initialized - cannot start reminder consumer")
            return

        try:
            await self.consumer.start()
            self.running = True
            logging.info("Reminder consumer started successfully")

            # Initialize notification service
            # In a real implementation, this would be injected or accessed differently
            # For now, we'll create a temporary session for the notification service
            temp_db = SessionLocal()
            self.notification_service = NotificationService(temp_db)

            # Start consuming messages
            async for msg in self.consumer:
                await self.process_message(msg.topic, msg.value)

        except Exception as e:
            logging.error(f"Error in reminder consumer: {e}")
        finally:
            await self.stop()

    async def stop(self):
        """
        Stop the reminder consumer
        """
        self.running = False
        if self.consumer:
            await self.consumer.stop()
        logging.info("Reminder consumer stopped")

    async def process_message(self, topic: str, message: Dict[str, Any]):
        """
        Process an incoming message from Kafka
        """
        try:
            logging.info(f"Processing message from topic {topic}: {message}")

            if topic == "reminder-events":
                await self.process_reminder_event(message)
            elif topic == "task-events":
                await self.process_task_event(message)
            elif topic == "notification-events":
                await self.process_notification_event(message)
            else:
                logging.warning(f"Unknown topic: {topic}, message: {message}")

        except Exception as e:
            logging.error(f"Error processing message from topic {topic}: {e}")
            # In a real implementation, you might want to send the message to a dead letter queue

    async def process_reminder_event(self, event_data: Dict[str, Any]):
        """
        Process a reminder-specific event
        """
        event_type = event_data.get("event_type")
        logging.info(f"Processing reminder event: {event_type}")

        if event_type == "reminder_due":
            await self.handle_reminder_due_event(event_data)
        elif event_type == "reminder_scheduled":
            await self.handle_reminder_scheduled_event(event_data)
        elif event_type == "reminder_cancelled":
            await self.handle_reminder_cancelled_event(event_data)
        elif event_type == "recurring_task_reminder":
            await self.handle_recurring_task_reminder_event(event_data)
        else:
            logging.warning(f"Unknown reminder event type: {event_type}")

    async def process_task_event(self, event_data: Dict[str, Any]):
        """
        Process a task-related event that might affect reminders
        """
        event_type = event_data.get("event_type")
        logging.info(f"Processing task event that might affect reminders: {event_type}")

        if event_type == "task_created":
            await self.handle_task_created_event(event_data)
        elif event_type == "task_updated":
            await self.handle_task_updated_event(event_data)
        elif event_type == "task_completed":
            await self.handle_task_completed_event(event_data)
        elif event_type == "task_deleted":
            await self.handle_task_deleted_event(event_data)
        elif event_type == "task_due_date_changed":
            await self.handle_task_due_date_changed_event(event_data)
        elif event_type == "task_priority_changed":
            await self.handle_task_priority_changed_event(event_data)
        else:
            logging.debug(f"Task event {event_type} does not require reminder processing")

    async def process_notification_event(self, event_data: Dict[str, Any]):
        """
        Process a notification-related event that might affect reminders
        """
        event_type = event_data.get("event_type")
        logging.info(f"Processing notification event: {event_type}")

        # For now, we'll just log these events
        # In a real implementation, you might want to track notification delivery status
        # to adjust future reminder strategies
        logging.debug(f"Notification event received: {event_data}")

    async def handle_reminder_due_event(self, event_data: Dict[str, Any]):
        """
        Handle an event when a reminder is due to be sent
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        task_title = event_data.get("task_title", "Unknown Task")
        due_date = event_data.get("due_date")

        # Get the task to ensure it still exists and is not completed
        db = SessionLocal()
        try:
            task = crud.get_task(db, task_id)

            if not task:
                logging.warning(f"Task {task_id} not found for reminder")
                return

            if task.completed:
                logging.info(f"Task {task_id} is already completed, skipping reminder")
                return

            # Determine the appropriate notification channel based on user preferences
            # In a real implementation, this would come from user preferences
            notification_channel = self._get_user_notification_preference(user_id, "reminder")

            # Create and send the notification
            success = await self.notification_service.send_notification_by_preference(
                user_id=user_id,
                notification_type=NotificationType.REMINDER,
                title=f"Task Reminder: {task_title}",
                message=f"It's time to work on your task: {task_title}",
                task_id=task_id,
                additional_data={
                    "due_date": due_date,
                    "triggered_by": "reminder_due_event"
                }
            )

            if success:
                logging.info(f"Successfully sent reminder for task {task_id}")
            else:
                logging.error(f"Failed to send reminder for task {task_id}")

        except Exception as e:
            logging.error(f"Error handling reminder due event: {e}")
        finally:
            db.close()

    async def handle_task_created_event(self, event_data: Dict[str, Any]):
        """
        Handle a task created event - check if reminders need to be scheduled
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        due_date = event_data.get("due_date")
        title = event_data.get("title", "Unknown Task")

        if not due_date:
            # If no due date, no reminders needed
            return

        # In a real implementation, this would trigger the reminder scheduler
        # to schedule reminders for this new task
        logging.info(f"Task {task_id} created with due date {due_date}, should schedule reminders")

        # For now, we'll just log that reminders should be scheduled
        # The actual scheduling would be done by the reminder scheduler service
        # which might be triggered by this event

    async def handle_task_updated_event(self, event_data: Dict[str, Any]):
        """
        Handle a task updated event - check if reminder schedule needs updating
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")

        # Extract the update information
        changes = event_data.get("changes", {})
        old_due_date = changes.get("old_due_date")
        new_due_date = changes.get("new_due_date")
        old_priority = changes.get("old_priority")
        new_priority = changes.get("new_priority")
        completed = event_data.get("completed")

        # If due date changed, we might need to reschedule reminders
        if old_due_date != new_due_date:
            await self.handle_task_due_date_changed_event({
                "task_id": task_id,
                "user_id": user_id,
                "old_due_date": old_due_date,
                "new_due_date": new_due_date
            })

        # If priority changed, we might need to adjust reminder timing
        if old_priority != new_priority:
            await self.handle_task_priority_changed_event({
                "task_id": task_id,
                "user_id": user_id,
                "old_priority": old_priority,
                "new_priority": new_priority
            })

        # If task was completed, cancel any future reminders
        if completed:
            await self.handle_task_completed_event({
                "task_id": task_id,
                "user_id": user_id,
                "title": event_data.get("title", "Unknown Task")
            })

    async def handle_task_due_date_changed_event(self, event_data: Dict[str, Any]):
        """
        Handle a task due date changed event - reschedule reminders if needed
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        old_due_date = event_data.get("old_due_date")
        new_due_date = event_data.get("new_due_date")

        logging.info(f"Task {task_id} due date changed from {old_due_date} to {new_due_date}")

        # In a real implementation, this would communicate with the reminder scheduler
        # to cancel old reminders and schedule new ones based on the new due date
        # For now, we'll just log this event

    async def handle_task_priority_changed_event(self, event_data: Dict[str, Any]):
        """
        Handle a task priority changed event - adjust reminder strategy if needed
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        old_priority = event_data.get("old_priority")
        new_priority = event_data.get("new_priority")

        logging.info(f"Task {task_id} priority changed from {old_priority} to {new_priority}")

        # In a real implementation, this might trigger the reminder scheduler
        # to adjust reminder frequency or channels based on priority change
        # For now, we'll just log this event

    async def handle_task_completed_event(self, event_data: Dict[str, Any]):
        """
        Handle a task completed event - cancel any future reminders
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        title = event_data.get("title", "Unknown Task")

        logging.info(f"Task {task_id} completed, cancelling future reminders")

        # In a real implementation, this would communicate with the reminder scheduler
        # to cancel any scheduled reminders for this task
        # For now, we'll just log this event

    async def handle_task_deleted_event(self, event_data: Dict[str, Any]):
        """
        Handle a task deleted event - cancel any future reminders
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        title = event_data.get("title", "Unknown Task")

        logging.info(f"Task {task_id} deleted, cancelling future reminders")

        # In a real implementation, this would communicate with the reminder scheduler
        # to cancel any scheduled reminders for this task
        # For now, we'll just log this event

    async def handle_recurring_task_reminder_event(self, event_data: Dict[str, Any]):
        """
        Handle a recurring task reminder event
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        parent_task_id = event_data.get("parent_task_id")
        occurrence_date = event_data.get("occurrence_date")
        title = event_data.get("title", "Unknown Recurring Task")

        logging.info(f"Recurring task occurrence {task_id} for parent {parent_task_id} on {occurrence_date}")

        # Send a specific notification for the recurring task occurrence
        success = await self.notification_service.send_notification_by_preference(
            user_id=user_id,
            notification_type=NotificationType.REMINDER,
            title=f"Recurring Task: {title}",
            message=f"Reminder: Your recurring task '{title}' is due on {occurrence_date}",
            task_id=task_id,
            additional_data={
                "parent_task_id": parent_task_id,
                "occurrence_date": occurrence_date,
                "is_recurring": True,
                "triggered_by": "recurring_task_reminder_event"
            }
        )

        if success:
            logging.info(f"Successfully sent recurring task reminder for occurrence {task_id}")
        else:
            logging.error(f"Failed to send recurring task reminder for occurrence {task_id}")

    async def handle_reminder_scheduled_event(self, event_data: Dict[str, Any]):
        """
        Handle a reminder scheduled event - just log for monitoring
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        reminder_time = event_data.get("reminder_time")
        reminder_type = event_data.get("reminder_type", "generic")

        logging.info(f"Reminder scheduled for task {task_id} at {reminder_time} (type: {reminder_type})")

    async def handle_reminder_cancelled_event(self, event_data: Dict[str, Any]):
        """
        Handle a reminder cancelled event - just log for monitoring
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        cancelled_reason = event_data.get("reason", "unknown")

        logging.info(f"Reminder cancelled for task {task_id} (reason: {cancelled_reason})")

    def _get_user_notification_preference(self, user_id: str, notification_type: str) -> NotificationChannel:
        """
        Get the user's preferred notification channel for a specific notification type
        This is a simplified implementation - in a real system this would query user preferences
        """
        # For now, default to in-app notifications
        # In a real implementation, this would query the user's notification preferences
        return NotificationChannel.IN_APP

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the reminder consumer
        """
        status = {
            "service": "reminder_consumer",
            "status": "healthy" if self.running else "stopped",
            "kafka_available": KAFKA_AVAILABLE,
            "consumer_connected": self.consumer is not None and self.running,
            "topics_subscribed": ["reminder-events", "task-events", "notification-events"] if self.consumer else [],
            "timestamp": datetime.utcnow().isoformat()
        }

        return status

    async def get_consumer_metrics(self) -> Dict[str, Any]:
        """
        Get metrics about the consumer's performance
        """
        if not self.consumer:
            return {"error": "Consumer not initialized"}

        # In a real implementation, this would gather actual metrics
        # from the Kafka consumer
        metrics = {
            "messages_consumed": 0,  # Would be tracked in a real implementation
            "processing_errors": 0,  # Would be tracked in a real implementation
            "active_topics": ["reminder-events", "task-events", "notification-events"],
            "last_heartbeat": datetime.utcnow().isoformat()
        }

        return metrics


# Global instance for easy access
_reminder_consumer = None


def get_reminder_consumer(kafka_servers: str = "localhost:9092") -> ReminderConsumer:
    """
    Get or create the global reminder consumer instance
    """
    global _reminder_consumer
    if _reminder_consumer is None:
        _reminder_consumer = ReminderConsumer(kafka_servers)
    return _reminder_consumer


def initialize_reminder_consumer(kafka_servers: str = "localhost:9092", group_id: str = "reminder-group"):
    """
    Initialize the reminder consumer with the given Kafka servers
    """
    global _reminder_consumer
    _reminder_consumer = ReminderConsumer(kafka_servers, group_id)


# Background task runner
async def run_reminder_consumer():
    """
    Background task to run the reminder consumer
    """
    consumer = get_reminder_consumer()

    try:
        await consumer.start()
    except KeyboardInterrupt:
        logging.info("Shutting down reminder consumer...")
        await consumer.stop()
    except Exception as e:
        logging.error(f"Error in reminder consumer: {e}")
        await consumer.stop()


# Initialize with default settings
initialize_reminder_consumer()


class ReminderEventHandler:
    """
    Handler class for different types of reminder-related events
    """

    @staticmethod
    async def process_reminder_due_event(event_data: Dict[str, Any], db_session: Session):
        """
        Process a reminder due event specifically
        """
        reminder_consumer = get_reminder_consumer()
        await reminder_consumer.handle_reminder_due_event(event_data)

    @staticmethod
    async def process_task_due_soon_event(event_data: Dict[str, Any], db_session: Session):
        """
        Process a task due soon event that triggers reminders
        """
        # This would be a specific type of reminder event
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        due_date = event_data.get("due_date")
        hours_before = event_data.get("hours_before", 1)

        # Format as a reminder due event and process
        reminder_event = {
            "event_type": "reminder_due",
            "task_id": task_id,
            "user_id": user_id,
            "task_title": event_data.get("task_title", "Unknown Task"),
            "due_date": due_date,
            "reminder_type": f"due_soon_{hours_before}h"
        }

        await ReminderEventHandler.process_reminder_due_event(reminder_event, db_session)

    @staticmethod
    async def process_overdue_task_event(event_data: Dict[str, Any], db_session: Session):
        """
        Process an overdue task event that triggers notifications
        """
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")
        title = event_data.get("title", "Unknown Task")

        # Create an overdue notification
        notification_service = NotificationService(db_session)

        success = await notification_service.send_notification_by_preference(
            user_id=user_id,
            notification_type=NotificationType.TASK_OVERDUE,
            title=f"Overdue Task: {title}",
            message=f"Your task '{title}' is now overdue. Please complete it as soon as possible.",
            task_id=task_id,
            additional_data={
                "is_overdue": True,
                "triggered_by": "overdue_task_event"
            }
        )

        if success:
            logging.info(f"Successfully sent overdue notification for task {task_id}")
        else:
            logging.error(f"Failed to send overdue notification for task {task_id}")

    @staticmethod
    async def process_recurring_task_occurrence_event(event_data: Dict[str, Any], db_session: Session):
        """
        Process a recurring task occurrence event
        """
        reminder_consumer = get_reminder_consumer()
        await reminder_consumer.handle_recurring_task_reminder_event(event_data)


class ReminderEventProcessor:
    """
    Processor class that coordinates handling of reminder events
    """
    def __init__(self, db_session: Session):
        self.db = db_session
        self.handlers = {
            'reminder_due': ReminderEventHandler.process_reminder_due_event,
            'task_due_soon': ReminderEventHandler.process_task_due_soon_event,
            'task_overdue': ReminderEventHandler.process_overdue_task_event,
            'recurring_task_occurrence': ReminderEventHandler.process_recurring_task_occurrence_event,
        }

    async def process_event(self, event_type: str, event_data: Dict[str, Any]):
        """
        Process an event using the appropriate handler
        """
        handler = self.handlers.get(event_type)
        if handler:
            await handler(event_data, self.db)
        else:
            logging.warning(f"No handler found for event type: {event_type}")


# Utility functions for common event processing
async def process_reminder_due_event(event_data: Dict[str, Any], db_session: Session):
    """
    Process a reminder due event
    """
    handler = ReminderEventHandler()
    await handler.process_reminder_due_event(event_data, db_session)


async def process_task_due_soon_event(event_data: Dict[str, Any], db_session: Session):
    """
    Process a task due soon event
    """
    handler = ReminderEventHandler()
    await handler.process_task_due_soon_event(event_data, db_session)


async def process_overdue_task_event(event_data: Dict[str, Any], db_session: Session):
    """
    Process an overdue task event
    """
    handler = ReminderEventHandler()
    await handler.process_overdue_task_event(event_data, db_session)


async def process_recurring_task_occurrence_event(event_data: Dict[str, Any], db_session: Session):
    """
    Process a recurring task occurrence event
    """
    handler = ReminderEventHandler()
    await handler.process_recurring_task_occurrence_event(event_data, db_session)


async def run_reminder_event_processor():
    """
    Run the reminder event processor as a background service
    """
    # This would typically be run as a separate service or as part of a task queue
    # For now, this is just a placeholder
    pass


# Dapr-based alternative implementation
class DaprReminderSubscriber:
    """
    Alternative implementation using Dapr for event subscription
    """
    def __init__(self, dapr_client=None):
        self.dapr_client = dapr_client
        self.running = False

    async def start(self):
        """
        Start the Dapr-based reminder subscriber
        """
        # In a real implementation, this would register with Dapr
        # to receive pub/sub events
        self.running = True
        logging.info("Dapr-based reminder subscriber started")

    async def handle_dapr_reminder_event(self, event_data: Dict[str, Any]):
        """
        Handle a reminder event received via Dapr pub/sub
        """
        # Process the event the same way as the Kafka version
        await self.process_reminder_event(event_data)

    async def process_reminder_event(self, event_data: Dict[str, Any]):
        """
        Process a reminder event (same logic as Kafka version)
        """
        event_type = event_data.get("event_type")

        if event_type == "reminder_due":
            # In a real Dapr implementation, we'd have access to the database session
            # For now, we'll use a temporary session
            temp_db = SessionLocal()
            try:
                await ReminderEventHandler.process_reminder_due_event(event_data, temp_db)
            finally:
                temp_db.close()
        elif event_type == "task_overdue":
            temp_db = SessionLocal()
            try:
                await ReminderEventHandler.process_overdue_task_event(event_data, temp_db)
            finally:
                temp_db.close()
        # ... handle other event types


def get_dapr_reminder_subscriber() -> DaprReminderSubscriber:
    """
    Get a Dapr-based reminder subscriber instance
    """
    # In a real implementation, this would get the Dapr client
    # For now, we'll return a basic instance
    return DaprReminderSubscriber()


# Convenience functions
def get_reminder_consumer_status() -> Dict[str, Any]:
    """
    Get the status of the reminder consumer
    """
    consumer = get_reminder_consumer()
    return asyncio.run(consumer.health_check())


def get_reminder_consumer_metrics() -> Dict[str, Any]:
    """
    Get metrics from the reminder consumer
    """
    consumer = get_reminder_consumer()
    return asyncio.run(consumer.get_consumer_metrics())


async def process_reminder_event_directly(event_data: Dict[str, Any]):
    """
    Process a reminder event directly without going through Kafka
    Useful for testing or direct API calls
    """
    event_type = event_data.get("event_type", "reminder_due")

    temp_db = SessionLocal()
    try:
        processor = ReminderEventProcessor(temp_db)
        await processor.process_event(event_type, event_data)
    finally:
        temp_db.close()