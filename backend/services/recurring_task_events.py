from typing import Dict, Any
from datetime import datetime
from .event_publisher import publish_event, publish_event_dapr
from ..models.task_models import RecurringTask, Task

class RecurringTaskEventPublisher:
    """
    Service class to publish recurring task related events
    """

    @staticmethod
    def publish_recurring_task_created(recurring_task: RecurringTask) -> bool:
        """
        Publish an event when a recurring task is created
        """
        event_data = {
            "event_type": "recurring_task_created",
            "recurring_task_id": str(recurring_task.id),
            "user_id": recurring_task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": recurring_task.title,
                "description": recurring_task.description,
                "recurrence_rule": recurring_task.recurrence_rule,
                "due_date_template": recurring_task.due_date_template.isoformat() if recurring_task.due_date_template else None,
                "priority_template": recurring_task.priority_template,
                "tags_template": recurring_task.tags_template,
                "created_at": recurring_task.created_at.isoformat(),
                "next_occurrence": recurring_task.next_occurrence.isoformat() if recurring_task.next_occurrence else None
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_recurring_task_updated(recurring_task: RecurringTask) -> bool:
        """
        Publish an event when a recurring task is updated
        """
        event_data = {
            "event_type": "recurring_task_updated",
            "recurring_task_id": str(recurring_task.id),
            "user_id": recurring_task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": recurring_task.title,
                "description": recurring_task.description,
                "recurrence_rule": recurring_task.recurrence_rule,
                "due_date_template": recurring_task.due_date_template.isoformat() if recurring_task.due_date_template else None,
                "priority_template": recurring_task.priority_template,
                "tags_template": recurring_task.tags_template,
                "updated_at": recurring_task.updated_at.isoformat(),
                "next_occurrence": recurring_task.next_occurrence.isoformat() if recurring_task.next_occurrence else None,
                "is_active": recurring_task.is_active
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_recurring_task_deleted(recurring_task_id: int, user_id: str, title: str) -> bool:
        """
        Publish an event when a recurring task is deleted
        """
        event_data = {
            "event_type": "recurring_task_deleted",
            "recurring_task_id": str(recurring_task_id),
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": title,
                "deletion_reason": "user_request"
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_recurring_task_instance_generated(instance_task: Task, parent_recurring_task: RecurringTask) -> bool:
        """
        Publish an event when a recurring task instance is generated
        """
        event_data = {
            "event_type": "recurring_task_instance_generated",
            "task_id": str(instance_task.id),
            "recurring_task_id": str(parent_recurring_task.id),
            "user_id": instance_task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": instance_task.title,
                "description": instance_task.description,
                "due_date": instance_task.due_date.isoformat() if instance_task.due_date else None,
                "priority": instance_task.priority,
                "tags": instance_task.tags,
                "parent_recurring_task_title": parent_recurring_task.title,
                "recurrence_rule": parent_recurring_task.recurrence_rule,
                "instance_number": RecurringTaskEventPublisher.calculate_instance_number(parent_recurring_task, instance_task.due_date)
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_recurring_task_next_scheduled(recurring_task: RecurringTask) -> bool:
        """
        Publish an event when the next occurrence of a recurring task is scheduled
        """
        event_data = {
            "event_type": "recurring_task_next_scheduled",
            "recurring_task_id": str(recurring_task.id),
            "user_id": recurring_task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": recurring_task.title,
                "next_occurrence": recurring_task.next_occurrence.isoformat() if recurring_task.next_occurrence else None,
                "recurrence_rule": recurring_task.recurrence_rule
            }
        }

        return publish_event(event_data)

    @staticmethod
    def calculate_instance_number(parent_task: RecurringTask, instance_due_date: datetime) -> int:
        """
        Calculate the instance number based on the recurrence rule and due date
        This is a simplified calculation - in practice, this would need to
        properly parse the RRULE and calculate the position in the sequence
        """
        # This is a simplified implementation
        # A full implementation would need to properly parse the RRULE
        # and determine the position in the recurrence sequence
        return 1  # Placeholder - would need proper RRULE parsing to calculate actual instance number


# Convenience functions for common event publishing
def publish_recurring_task_created_event(recurring_task: RecurringTask) -> bool:
    return RecurringTaskEventPublisher.publish_recurring_task_created(recurring_task)


def publish_recurring_task_updated_event(recurring_task: RecurringTask) -> bool:
    return RecurringTaskEventPublisher.publish_recurring_task_updated(recurring_task)


def publish_recurring_task_deleted_event(recurring_task_id: int, user_id: str, title: str) -> bool:
    return RecurringTaskEventPublisher.publish_recurring_task_deleted(recurring_task_id, user_id, title)


def publish_recurring_task_instance_generated_event(instance_task: Task, parent_recurring_task: RecurringTask) -> bool:
    return RecurringTaskEventPublisher.publish_recurring_task_instance_generated(instance_task, parent_recurring_task)


def publish_recurring_task_next_scheduled_event(recurring_task: RecurringTask) -> bool:
    return RecurringTaskEventPublisher.publish_recurring_task_next_scheduled(recurring_task)