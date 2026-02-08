from typing import Dict, Any
from datetime import datetime
from .event_publisher import publish_event, publish_event_dapr
from ..models.task_models import Task

class DueDateEventPublisher:
    """
    Service class to publish due date related events
    """

    @staticmethod
    def publish_task_due_date_set(task: Task) -> bool:
        """
        Publish an event when a task's due date is set
        """
        event_data = {
            "event_type": "task_due_date_set",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "priority": task.priority,
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_task_due_date_updated(task: Task) -> bool:
        """
        Publish an event when a task's due date is updated
        """
        event_data = {
            "event_type": "task_due_date_updated",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "previous_due_date": None,  # Would come from a parameter in a real implementation
                "new_due_date": task.due_date.isoformat() if task.due_date else None,
                "priority": task.priority,
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_task_due_date_removed(task: Task) -> bool:
        """
        Publish an event when a task's due date is removed
        """
        event_data = {
            "event_type": "task_due_date_removed",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "removed_due_date": task.due_date.isoformat() if task.due_date else None,
                "priority": task.priority,
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_task_overdue(task: Task) -> bool:
        """
        Publish an event when a task becomes overdue
        """
        event_data = {
            "event_type": "task_overdue",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "actual_overdue_time": datetime.utcnow().isoformat(),
                "priority": task.priority
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_due_date_reminder(task: Task, reminder_type: str = "standard") -> bool:
        """
        Publish an event when a due date reminder is triggered
        """
        event_data = {
            "event_type": "due_date_reminder",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "reminder_type": reminder_type,
                "time_to_due": None,  # Would be calculated in a real implementation
                "priority": task.priority
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_due_date_summary_report(
        user_id: str,
        report_data: Dict[str, Any]
    ) -> bool:
        """
        Publish an event with a due date summary report
        """
        event_data = {
            "event_type": "due_date_summary_report",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": report_data
        }

        return publish_event(event_data)


# Convenience functions for common event publishing
def publish_task_due_date_set_event(task: Task) -> bool:
    return DueDateEventPublisher.publish_task_due_date_set(task)


def publish_task_due_date_updated_event(task: Task) -> bool:
    return DueDateEventPublisher.publish_task_due_date_updated(task)


def publish_task_due_date_removed_event(task: Task) -> bool:
    return DueDateEventPublisher.publish_task_due_date_removed(task)


def publish_task_overdue_event(task: Task) -> bool:
    return DueDateEventPublisher.publish_task_overdue(task)


def publish_due_date_reminder_event(task: Task, reminder_type: str = "standard") -> bool:
    return DueDateEventPublisher.publish_due_date_reminder(task, reminder_type)


def publish_due_date_summary_report_event(user_id: str, report_data: Dict[str, Any]) -> bool:
    return DueDateEventPublisher.publish_due_date_summary_report(user_id, report_data)


class DueDateEventService:
    """
    Service class to handle due date events and their business logic
    """

    @staticmethod
    def process_due_date_change(old_due_date, new_due_date, task: Task) -> bool:
        """
        Process a due date change and publish appropriate events
        """
        if old_due_date is None and new_due_date is not None:
            # Due date was set
            return publish_task_due_date_set_event(task)
        elif old_due_date is not None and new_due_date is not None:
            # Due date was updated
            return publish_task_due_date_updated_event(task)
        elif old_due_date is not None and new_due_date is None:
            # Due date was removed
            return publish_task_due_date_removed_event(task)

        # No change
        return True

    @staticmethod
    def check_and_process_overdue_tasks(tasks) -> int:
        """
        Check a list of tasks and process any that are overdue
        Returns the count of overdue tasks processed
        """
        from datetime import datetime

        overdue_count = 0
        now = datetime.utcnow()

        for task in tasks:
            if task.due_date and task.due_date < now and not task.completed:
                # Publish overdue event
                publish_task_overdue_event(task)
                overdue_count += 1

        return overdue_count

    @staticmethod
    def generate_due_date_reminders(tasks, hours_before: int = 24) -> int:
        """
        Generate reminders for tasks due within the specified hours
        Returns the count of reminders generated
        """
        from datetime import datetime, timedelta

        reminder_count = 0
        now = datetime.utcnow()
        target_time = now + timedelta(hours=hours_before)

        for task in tasks:
            if (task.due_date and
                now < task.due_date <= target_time and
                not task.completed):

                # Publish reminder event
                publish_due_date_reminder_event(task, "upcoming_due_date")
                reminder_count += 1

        return reminder_count

    @staticmethod
    def generate_due_date_summary(user_id: str, tasks) -> Dict[str, Any]:
        """
        Generate a due date summary and publish as an event
        """
        from datetime import datetime, timedelta

        now = datetime.utcnow()
        summary = {
            "user_id": user_id,
            "generated_at": now.isoformat(),
            "total_tasks": len(tasks),
            "tasks_with_due_dates": 0,
            "overdue_tasks": 0,
            "due_today": 0,
            "due_tomorrow": 0,
            "due_this_week": 0,
            "due_future": 0
        }

        for task in tasks:
            if task.due_date:
                summary["tasks_with_due_dates"] += 1

                # Calculate days difference
                days_diff = (task.due_date.date() - now.date()).days

                if task.due_date < now and not task.completed:
                    summary["overdue_tasks"] += 1
                elif days_diff == 0:
                    summary["due_today"] += 1
                elif days_diff == 1:
                    summary["due_tomorrow"] += 1
                elif days_diff <= 7:
                    summary["due_this_week"] += 1
                else:
                    summary["due_future"] += 1

        # Publish summary event
        publish_due_date_summary_report_event(user_id, summary)

        return summary