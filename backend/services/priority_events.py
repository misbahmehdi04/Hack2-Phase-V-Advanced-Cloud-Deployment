from typing import Dict, Any
from datetime import datetime
from .event_publisher import publish_event, publish_event_dapr
from ..models.task_models import Task
from ..models.priority_model import PriorityEnum


class PriorityEventPublisher:
    """
    Service class to publish priority change related events
    """

    @staticmethod
    def publish_task_priority_assigned(task: Task) -> bool:
        """
        Publish an event when a task's priority is initially assigned
        """
        event_data = {
            "event_type": "task_priority_assigned",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "priority": int(task.priority),
                "priority_label": PriorityEnum(task.priority).to_string(),
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_task_priority_changed(task: Task, old_priority: PriorityEnum) -> bool:
        """
        Publish an event when a task's priority is changed
        """
        event_data = {
            "event_type": "task_priority_changed",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "old_priority": int(old_priority),
                "new_priority": int(task.priority),
                "old_priority_label": PriorityEnum(old_priority).to_string(),
                "new_priority_label": PriorityEnum(task.priority).to_string(),
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_task_priority_removed(task: Task) -> bool:
        """
        Publish an event when a task's priority is removed/reset to default
        """
        event_data = {
            "event_type": "task_priority_removed",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "removed_priority": int(task.priority),
                "priority_label": PriorityEnum(task.priority).to_string(),
                "updated_at": task.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_high_priority_task_alert(task: Task) -> bool:
        """
        Publish an event when a task is set to high priority (HIGH or URGENT)
        """
        event_data = {
            "event_type": "high_priority_task_alert",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "title": task.title,
                "priority": int(task.priority),
                "priority_label": PriorityEnum(task.priority).to_string(),
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "is_urgent": task.priority == PriorityEnum.URGENT,
                "created_at": task.created_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_priority_summary_report(user_id: str, summary_data: Dict[str, Any]) -> bool:
        """
        Publish an event with a priority summary report
        """
        event_data = {
            "event_type": "priority_summary_report",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": summary_data
        }

        return publish_event(event_data)

    @staticmethod
    def publish_priority_distribution_alert(user_id: str, distribution: Dict[str, int]) -> bool:
        """
        Publish an event when there's an unusual priority distribution for a user
        """
        # Calculate if there are too many high priority tasks
        total_tasks = sum(distribution.values())
        if total_tasks > 0:
            high_priority_ratio = (distribution.get('high', 0) + distribution.get('urgent', 0)) / total_tasks

            if high_priority_ratio > 0.5:  # More than 50% are high priority
                event_data = {
                    "event_type": "priority_distribution_alert",
                    "user_id": user_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "data": {
                        "distribution": distribution,
                        "high_priority_ratio": high_priority_ratio,
                        "message": f"Unusual priority distribution: {high_priority_ratio:.1%} of tasks are HIGH or URGENT priority",
                        "recommendation": "Consider redistributing priorities for better focus"
                    }
                }

                return publish_event(event_data)

        return True  # No alert needed, return success


# Convenience functions for common event publishing
def publish_task_priority_assigned_event(task: Task) -> bool:
    return PriorityEventPublisher.publish_task_priority_assigned(task)


def publish_task_priority_changed_event(task: Task, old_priority: PriorityEnum) -> bool:
    return PriorityEventPublisher.publish_task_priority_changed(task, old_priority)


def publish_task_priority_removed_event(task: Task) -> bool:
    return PriorityEventPublisher.publish_task_priority_removed(task)


def publish_high_priority_task_alert_event(task: Task) -> bool:
    return PriorityEventPublisher.publish_high_priority_task_alert(task)


def publish_priority_summary_report_event(user_id: str, summary_data: Dict[str, Any]) -> bool:
    return PriorityEventPublisher.publish_priority_summary_report(user_id, summary_data)


def publish_priority_distribution_alert_event(user_id: str, distribution: Dict[str, int]) -> bool:
    return PriorityEventPublisher.publish_priority_distribution_alert(user_id, distribution)


class PriorityEventService:
    """
    Service class to handle priority events and their business logic
    """

    @staticmethod
    def process_priority_assignment(task: Task) -> bool:
        """
        Process a priority assignment and publish appropriate events
        """
        if task.priority in [PriorityEnum.HIGH, PriorityEnum.URGENT]:
            # For high priority tasks, publish both assignment and alert events
            success1 = publish_task_priority_assigned_event(task)
            success2 = publish_high_priority_task_alert_event(task)
            return success1 and success2
        else:
            # For regular priority tasks, just publish assignment event
            return publish_task_priority_assigned_event(task)

    @staticmethod
    def process_priority_change(task: Task, old_priority: PriorityEnum) -> bool:
        """
        Process a priority change and publish appropriate events
        """
        # Publish the change event
        success = publish_task_priority_changed_event(task, old_priority)

        # If the new priority is high, also publish an alert
        if task.priority in [PriorityEnum.HIGH, PriorityEnum.URGENT]:
            success = success and publish_high_priority_task_alert_event(task)

        # If the old priority was high but the new one is not, this might be noteworthy
        if old_priority in [PriorityEnum.HIGH, PriorityEnum.URGENT] and task.priority not in [PriorityEnum.HIGH, PriorityEnum.URGENT]:
            # Publish a demotion event (could be implemented if needed)
            pass

        return success

    @staticmethod
    def process_priority_removal(task: Task) -> bool:
        """
        Process a priority removal and publish appropriate events
        """
        return publish_task_priority_removed_event(task)

    @staticmethod
    def generate_priority_summary(user_id: str, tasks) -> Dict[str, Any]:
        """
        Generate a priority summary and publish as an event
        """
        summary = {
            "user_id": user_id,
            "generated_at": datetime.utcnow().isoformat(),
            "total_tasks": len(tasks),
            "low_priority": 0,
            "medium_priority": 0,
            "high_priority": 0,
            "urgent_priority": 0,
            "average_priority": 0.0,
            "highest_priority_task": None,
            "priority_distribution": {}
        }

        total_priority_points = 0

        for task in tasks:
            if hasattr(task, 'priority'):
                priority_value = int(task.priority)
                total_priority_points += priority_value

                if task.priority == PriorityEnum.LOW:
                    summary["low_priority"] += 1
                elif task.priority == PriorityEnum.MEDIUM:
                    summary["medium_priority"] += 1
                elif task.priority == PriorityEnum.HIGH:
                    summary["high_priority"] += 1
                elif task.priority == PriorityEnum.URGENT:
                    summary["urgent_priority"] += 1

                # Track highest priority task
                if (summary["highest_priority_task"] is None or
                    int(task.priority) > int(summary["highest_priority_task"]["priority"])):
                    summary["highest_priority_task"] = {
                        "task_id": task.id,
                        "title": task.title,
                        "priority": int(task.priority),
                        "priority_label": PriorityEnum(task.priority).to_string()
                    }

        if len(tasks) > 0:
            summary["average_priority"] = total_priority_points / len(tasks)

        summary["priority_distribution"] = {
            "low": summary["low_priority"],
            "medium": summary["medium_priority"],
            "high": summary["high_priority"],
            "urgent": summary["urgent_priority"]
        }

        # Publish summary event
        publish_priority_summary_report_event(user_id, summary)

        # Check for unusual distributions and publish alerts if needed
        publish_priority_distribution_alert_event(user_id, summary["priority_distribution"])

        return summary

    @staticmethod
    def process_batch_priority_changes(changed_tasks: list, user_id: str) -> int:
        """
        Process a batch of priority changes and publish events for each

        Args:
            changed_tasks: List of tuples (task, old_priority)
            user_id: User ID for the tasks

        Returns:
            Number of successful event publications
        """
        success_count = 0

        for task, old_priority in changed_tasks:
            if PriorityEventService.process_priority_change(task, old_priority):
                success_count += 1

        # After processing all changes, generate and publish a summary
        # This would require fetching all tasks for the user again
        # For now, we'll just return the count of successful changes

        return success_count

    @staticmethod
    def monitor_priority_patterns(tasks, user_id: str) -> Dict[str, Any]:
        """
        Monitor priority patterns and alert on anomalies

        Args:
            tasks: List of tasks to analyze
            user_id: User ID for the tasks

        Returns:
            Dictionary with pattern analysis results
        """
        analysis = {
            "user_id": user_id,
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "total_tasks": len(tasks),
            "patterns_detected": [],
            "alerts_generated": []
        }

        if len(tasks) == 0:
            return analysis

        # Check for priority clustering (many tasks with same priority)
        priority_counts = {}
        for task in tasks:
            if hasattr(task, 'priority'):
                priority = int(task.priority)
                priority_counts[priority] = priority_counts.get(priority, 0) + 1

        # Check if one priority dominates (more than 70% of tasks)
        for priority, count in priority_counts.items():
            if count > len(tasks) * 0.7:
                priority_label = PriorityEnum(priority).to_string()
                pattern_msg = f"Priority clustering detected: {count}/{len(tasks)} tasks ({count/len(tasks)*100:.1f}%) have {priority_label} priority"
                analysis["patterns_detected"].append(pattern_msg)

                # Generate alert
                alert_msg = f"Many tasks ({count}) share the same priority ({priority_label}). Consider diversifying priorities."
                analysis["alerts_generated"].append(alert_msg)

        # Check for frequent priority changes (would need historical data)
        # This would require access to historical event data

        return analysis


# Background monitoring function
def monitor_user_priority_health(user_id: str, tasks):
    """
    Monitor and report on the health of priority assignments for a user
    """
    event_service = PriorityEventService()

    # Generate summary
    summary = event_service.generate_priority_summary(user_id, tasks)

    # Analyze patterns
    pattern_analysis = event_service.monitor_priority_patterns(tasks, user_id)

    return {
        "summary": summary,
        "pattern_analysis": pattern_analysis
    }