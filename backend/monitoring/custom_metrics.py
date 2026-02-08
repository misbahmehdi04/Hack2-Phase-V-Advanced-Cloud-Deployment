from prometheus_client import Counter, Histogram, Gauge, Enum, Info
from typing import Dict, Any, Optional
from datetime import datetime
import time
import logging
from enum import Enum as PyEnum


# Custom metrics for business events in the Todo application
TASK_OPERATIONS_TOTAL = Counter(
    'todo_app_task_operations_total',
    'Total number of task operations',
    ['operation', 'user_id', 'priority']  # operation: create, update, delete, complete
)

TASK_LATENCY_SECONDS = Histogram(
    'todo_app_task_operation_duration_seconds',
    'Time spent in task operations',
    ['operation', 'user_id'],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0]
)

ACTIVE_TASKS_GAUGE = Gauge(
    'todo_app_active_tasks',
    'Number of active tasks',
    ['user_id', 'priority']
)

TASK_DUE_SOON_GAUGE = Gauge(
    'todo_app_tasks_due_soon',
    'Number of tasks due soon (within 24 hours)',
    ['user_id']
)

OVERDUE_TASKS_GAUGE = Gauge(
    'todo_app_overdue_tasks',
    'Number of overdue tasks',
    ['user_id']
)

RECURRING_TASK_GENERATION_TOTAL = Counter(
    'todo_app_recurring_task_generation_total',
    'Total number of recurring task instances generated',
    ['frequency', 'user_id']  # frequency: daily, weekly, monthly, yearly
)

NOTIFICATION_OPERATIONS_TOTAL = Counter(
    'todo_app_notification_operations_total',
    'Total number of notification operations',
    ['operation', 'channel', 'user_id']  # operation: send, deliver, open, fail
)

NOTIFICATION_LATENCY_SECONDS = Histogram(
    'todo_app_notification_operation_duration_seconds',
    'Time spent in notification operations',
    ['operation', 'channel'],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

EVENT_PROCESSED_TOTAL = Counter(
    'todo_app_event_processed_total',
    'Total number of events processed',
    ['event_type', 'source', 'status']  # status: success, failed
)

EVENT_PROCESSING_LATENCY_SECONDS = Histogram(
    'todo_app_event_processing_duration_seconds',
    'Time spent processing events',
    ['event_type'],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
)

USER_ACTIVE_MINUTES = Counter(
    'todo_app_user_active_minutes_total',
    'Total active minutes per user',
    ['user_id']
)

API_REQUEST_STATUS_CODES = Counter(
    'todo_app_api_requests_by_status_total',
    'Total API requests by status code',
    ['method', 'endpoint', 'status_code']
)

BUSINESS_METRICS_INFO = Info(
    'todo_app_business_metrics_info',
    'Information about business metrics'
)


class BusinessMetricType(PyEnum):
    """
    Enumeration of business metric types
    """
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_DELETED = "task_deleted"
    TASK_COMPLETED = "task_completed"
    TASK_RECURRING_GENERATED = "task_recurring_generated"
    NOTIFICATION_SENT = "notification_sent"
    NOTIFICATION_DELIVERED = "notification_delivered"
    NOTIFICATION_OPENED = "notification_opened"
    EVENT_PROCESSED = "event_processed"
    USER_ACTIVE = "user_active"


class BusinessMetricsCollector:
    """
    Collector class for business metrics
    """

    def __init__(self):
        self.start_times = {}  # To track operation start times for latency measurements

    def record_task_operation(self, operation: str, user_id: str, priority: Optional[int] = None):
        """
        Record a task operation (create, update, delete, complete)
        """
        priority_label = str(priority) if priority is not None else "unknown"
        TASK_OPERATIONS_TOTAL.labels(
            operation=operation,
            user_id=user_id,
            priority=priority_label
        ).inc()

    def start_task_operation_timer(self, operation_id: str, user_id: str):
        """
        Start timing for a task operation
        """
        key = f"task_op_{operation_id}_{user_id}"
        self.start_times[key] = time.time()

    def end_task_operation_timer(self, operation_id: str, user_id: str, operation: str):
        """
        End timing for a task operation and record the latency
        """
        key = f"task_op_{operation_id}_{user_id}"
        if key in self.start_times:
            duration = time.time() - self.start_times[key]
            TASK_LATENCY_SECONDS.labels(
                operation=operation,
                user_id=user_id
            ).observe(duration)
            del self.start_times[key]

    def update_active_tasks_count(self, user_id: str, priority: int, change: int):
        """
        Update the count of active tasks for a user
        """
        priority_label = str(priority)
        ACTIVE_TASKS_GAUGE.labels(
            user_id=user_id,
            priority=priority_label
        ).inc(change)

    def update_due_soon_tasks(self, user_id: str, change: int):
        """
        Update the count of tasks due soon for a user
        """
        TASK_DUE_SOON_GAUGE.labels(user_id=user_id).inc(change)

    def update_overdue_tasks(self, user_id: str, change: int):
        """
        Update the count of overdue tasks for a user
        """
        OVERDUE_TASKS_GAUGE.labels(user_id=user_id).inc(change)

    def record_recurring_task_generation(self, frequency: str, user_id: str):
        """
        Record generation of a recurring task instance
        """
        RECURRING_TASK_GENERATION_TOTAL.labels(
            frequency=frequency,
            user_id=user_id
        ).inc()

    def record_notification_operation(self, operation: str, channel: str, user_id: str, success: bool = True):
        """
        Record a notification operation
        """
        status = "success" if success else "failed"
        NOTIFICATION_OPERATIONS_TOTAL.labels(
            operation=operation,
            channel=channel,
            user_id=user_id
        ).inc()

    def start_notification_timer(self, notification_id: str, channel: str):
        """
        Start timing for a notification operation
        """
        key = f"notification_{notification_id}_{channel}"
        self.start_times[key] = time.time()

    def end_notification_timer(self, notification_id: str, channel: str, operation: str):
        """
        End timing for a notification operation and record the latency
        """
        key = f"notification_{notification_id}_{channel}"
        if key in self.start_times:
            duration = time.time() - self.start_times[key]
            NOTIFICATION_LATENCY_SECONDS.labels(
                operation=operation,
                channel=channel
            ).observe(duration)
            del self.start_times[key]

    def record_event_processed(self, event_type: str, source: str, success: bool = True):
        """
        Record an event being processed
        """
        status = "success" if success else "failed"
        EVENT_PROCESSED_TOTAL.labels(
            event_type=event_type,
            source=source,
            status=status
        ).inc()

    def start_event_timer(self, event_id: str, event_type: str):
        """
        Start timing for event processing
        """
        key = f"event_{event_id}_{event_type}"
        self.start_times[key] = time.time()

    def end_event_timer(self, event_id: str, event_type: str):
        """
        End timing for event processing and record the latency
        """
        key = f"event_{event_id}_{event_type}"
        if key in self.start_times:
            duration = time.time() - self.start_times[key]
            EVENT_PROCESSING_LATENCY_SECONDS.labels(
                event_type=event_type
            ).observe(duration)
            del self.start_times[key]

    def record_user_active_minute(self, user_id: str):
        """
        Record a user being active for a minute
        """
        USER_ACTIVE_MINUTES.labels(user_id=user_id).inc()

    def record_api_request_status(self, method: str, endpoint: str, status_code: int):
        """
        Record an API request with its status code
        """
        API_REQUEST_STATUS_CODES.labels(
            method=method.upper(),
            endpoint=endpoint,
            status_code=str(status_code)
        ).inc()

    def update_business_metrics_info(self, metrics_data: Dict[str, Any]):
        """
        Update business metrics info
        """
        BUSINESS_METRICS_INFO.info(metrics_data)


# Global metrics collector instance
business_metrics = BusinessMetricsCollector()


# Convenience functions for recording business metrics
def record_task_created(user_id: str, priority: Optional[int] = None):
    """
    Record that a task was created
    """
    business_metrics.record_task_operation("create", user_id, priority)


def record_task_updated(user_id: str, priority: Optional[int] = None):
    """
    Record that a task was updated
    """
    business_metrics.record_task_operation("update", user_id, priority)


def record_task_deleted(user_id: str, priority: Optional[int] = None):
    """
    Record that a task was deleted
    """
    business_metrics.record_task_operation("delete", user_id, priority)


def record_task_completed(user_id: str, priority: Optional[int] = None):
    """
    Record that a task was completed
    """
    business_metrics.record_task_operation("complete", user_id, priority)


def start_task_operation_timer(operation_id: str, user_id: str):
    """
    Start timing for a task operation
    """
    business_metrics.start_task_operation_timer(operation_id, user_id)


def end_task_operation_timer(operation_id: str, user_id: str, operation: str):
    """
    End timing for a task operation
    """
    business_metrics.end_task_operation_timer(operation_id, user_id, operation)


def update_active_tasks_count(user_id: str, priority: int, change: int):
    """
    Update the count of active tasks for a user
    """
    business_metrics.update_active_tasks_count(user_id, priority, change)


def update_due_soon_tasks(user_id: str, change: int):
    """
    Update the count of tasks due soon for a user
    """
    business_metrics.update_due_soon_tasks(user_id, change)


def update_overdue_tasks(user_id: str, change: int):
    """
    Update the count of overdue tasks for a user
    """
    business_metrics.update_overdue_tasks(user_id, change)


def record_recurring_task_generated(frequency: str, user_id: str):
    """
    Record generation of a recurring task instance
    """
    business_metrics.record_recurring_task_generation(frequency, user_id)


def record_notification_sent(channel: str, user_id: str, success: bool = True):
    """
    Record that a notification was sent
    """
    business_metrics.record_notification_operation("send", channel, user_id, success)


def record_notification_delivered(notification_id: str, channel: str, success: bool = True):
    """
    Record that a notification was delivered
    """
    business_metrics.record_notification_operation("deliver", channel, notification_id, success)
    if success:
        start_notification_timer(notification_id, channel)


def end_notification_timer(notification_id: str, channel: str):
    """
    End timing for a notification operation
    """
    business_metrics.end_notification_timer(notification_id, channel, "deliver")


def record_event_processed(event_type: str, source: str, success: bool = True):
    """
    Record that an event was processed
    """
    business_metrics.record_event_processed(event_type, source, success)


def start_event_timer(event_id: str, event_type: str):
    """
    Start timing for event processing
    """
    business_metrics.start_event_timer(event_id, event_type)


def end_event_timer(event_id: str, event_type: str):
    """
    End timing for event processing
    """
    business_metrics.end_event_timer(event_id, event_type)


def record_user_active_minute(user_id: str):
    """
    Record a user being active for a minute
    """
    business_metrics.record_user_active_minute(user_id)


def record_api_request_status(method: str, endpoint: str, status_code: int):
    """
    Record an API request with its status code
    """
    business_metrics.record_api_request_status(method, endpoint, status_code)


class TaskBusinessMetrics:
    """
    Specialized class for task-related business metrics
    """

    @staticmethod
    def track_task_lifecycle(task_id: int, user_id: str, priority: int):
        """
        Track the complete lifecycle of a task
        """
        # Record task creation
        record_task_created(user_id, priority)

        # Update active tasks count
        update_active_tasks_count(user_id, priority, 1)

    @staticmethod
    def track_task_completion(task_id: int, user_id: str, priority: int):
        """
        Track when a task is completed
        """
        record_task_completed(user_id, priority)

        # Update active tasks count
        update_active_tasks_count(user_id, priority, -1)

    @staticmethod
    def track_task_update(task_id: int, user_id: str, old_priority: int, new_priority: int):
        """
        Track when a task is updated (especially priority changes)
        """
        record_task_updated(user_id, new_priority)

        # If priority changed, update counts accordingly
        if old_priority != new_priority:
            update_active_tasks_count(user_id, old_priority, -1)
            update_active_tasks_count(user_id, new_priority, 1)

    @staticmethod
    def track_task_deletion(task_id: int, user_id: str, priority: int):
        """
        Track when a task is deleted
        """
        record_task_deleted(user_id, priority)

        # Update active tasks count
        update_active_tasks_count(user_id, priority, -1)

    @staticmethod
    def track_recurring_task_generation(parent_task_id: int, user_id: str, frequency: str):
        """
        Track generation of recurring task instances
        """
        record_recurring_task_generated(frequency, user_id)

        # Also update active tasks count for the new instance
        update_active_tasks_count(user_id, 1, 1)  # Assuming medium priority for recurring tasks


class NotificationBusinessMetrics:
    """
    Specialized class for notification-related business metrics
    """

    @staticmethod
    def track_notification_attempt(notification_id: str, user_id: str, channel: str):
        """
        Track when a notification attempt is made
        """
        record_notification_sent(channel, user_id, True)  # Initially assume success

    @staticmethod
    def track_notification_delivery(notification_id: str, user_id: str, channel: str, success: bool):
        """
        Track when a notification delivery is confirmed
        """
        record_notification_delivered(notification_id, channel, success)

    @staticmethod
    def track_notification_open(notification_id: str, user_id: str, channel: str):
        """
        Track when a notification is opened by the user
        """
        business_metrics.record_notification_operation("open", channel, user_id, True)

    @staticmethod
    def track_notification_failure(notification_id: str, user_id: str, channel: str, error_type: str):
        """
        Track when a notification fails
        """
        record_notification_sent(channel, user_id, False)  # Mark as failed
        business_metrics.record_notification_operation("fail", channel, user_id, False)


class EventBusinessMetrics:
    """
    Specialized class for event-related business metrics
    """

    @staticmethod
    def track_event_received(event_id: str, event_type: str, source: str):
        """
        Track when an event is received
        """
        # Start timing for this event
        start_event_timer(event_id, event_type)

    @staticmethod
    def track_event_processed_successfully(event_id: str, event_type: str, source: str):
        """
        Track when an event is successfully processed
        """
        # End timing and record success
        end_event_timer(event_id, event_type)
        record_event_processed(event_type, source, True)

    @staticmethod
    def track_event_processing_failed(event_id: str, event_type: str, source: str, error: str):
        """
        Track when event processing fails
        """
        # End timing and record failure
        end_event_timer(event_id, event_type)
        record_event_processed(event_type, source, False)


class UserActivityMetrics:
    """
    Specialized class for user activity metrics
    """

    @staticmethod
    def track_user_active_minute(user_id: str):
        """
        Track when a user is active for a minute
        """
        record_user_active_minute(user_id)

    @staticmethod
    def track_user_task_interaction(user_id: str, interaction_type: str):
        """
        Track different types of user interactions with tasks
        """
        if interaction_type == "create":
            record_task_created(user_id)
        elif interaction_type == "update":
            record_task_updated(user_id)
        elif interaction_type == "complete":
            record_task_completed(user_id)
        elif interaction_type == "delete":
            record_task_deleted(user_id)

    @staticmethod
    def track_user_notification_interaction(user_id: str, interaction_type: str):
        """
        Track user interactions with notifications
        """
        if interaction_type == "open":
            business_metrics.record_notification_operation("open", "any", user_id, True)


class BusinessIntelligenceMetrics:
    """
    Higher-level metrics for business intelligence
    """

    @staticmethod
    def calculate_user_productivity_score(user_id: str, time_period_days: int = 30) -> float:
        """
        Calculate a productivity score for a user based on task completion rate
        This is a simplified calculation - a real implementation would be more complex
        """
        # In a real implementation, this would query the metrics database
        # to calculate based on tasks created vs completed over the time period
        # For now, we'll return a placeholder calculation
        return 0.0

    @staticmethod
    def calculate_feature_adoption_rate(feature_name: str) -> float:
        """
        Calculate adoption rate for a specific feature
        """
        # In a real implementation, this would analyze usage metrics
        # to determine how many users are using a particular feature
        # For now, we'll return a placeholder
        return 0.0

    @staticmethod
    def get_user_engagement_metrics(user_id: str) -> Dict[str, Any]:
        """
        Get engagement metrics for a specific user
        """
        # In a real implementation, this would query the metrics database
        # to get detailed engagement metrics for the user
        # For now, we'll return a placeholder structure
        return {
            "user_id": user_id,
            "active_days_last_30": 0,
            "tasks_created_last_30": 0,
            "tasks_completed_rate": 0.0,
            "notifications_open_rate": 0.0,
            "feature_usage_breakdown": {}
        }

    @staticmethod
    def get_system_health_indicators() -> Dict[str, Any]:
        """
        Get system health indicators across all users
        """
        # In a real implementation, this would aggregate metrics
        # across all users to provide system health indicators
        # For now, we'll return a placeholder structure
        return {
            "total_active_users": 0,
            "total_tasks_processed": 0,
            "avg_task_completion_rate": 0.0,
            "system_uptime_indicator": 1.0,
            "error_rate": 0.0
        }


# Initialize business metrics
def initialize_business_metrics():
    """
    Initialize business metrics with default values
    """
    logging.info("Business metrics initialized")
    business_metrics.update_business_metrics_info({
        "app_name": "Todo App",
        "deployment_environment": "development",  # This would come from config in production
        "initialized_at": datetime.utcnow().isoformat()
    })


# Initialize the metrics when this module is loaded
initialize_business_metrics()


class MetricsAggregationService:
    """
    Service class for aggregating and reporting metrics
    """

    def __init__(self):
        pass

    def get_task_metrics_summary(self, user_id: str, days_back: int = 7) -> Dict[str, Any]:
        """
        Get a summary of task-related metrics for a user
        """
        # In a real implementation, this would query the metrics database
        # to aggregate metrics over the specified time period
        # For now, we'll return a placeholder structure
        return {
            "user_id": user_id,
            "period_days": days_back,
            "tasks_created": 0,
            "tasks_completed": 0,
            "completion_rate": 0.0,
            "average_priority": 0.0,
            "recurring_tasks_generated": 0,
            "tasks_deleted": 0,
            "period_start": (datetime.utcnow() - timedelta(days=days_back)).isoformat(),
            "period_end": datetime.utcnow().isoformat()
        }

    def get_notification_metrics_summary(self, user_id: str, days_back: int = 7) -> Dict[str, Any]:
        """
        Get a summary of notification-related metrics for a user
        """
        # In a real implementation, this would query the metrics database
        # For now, we'll return a placeholder structure
        return {
            "user_id": user_id,
            "period_days": days_back,
            "notifications_sent": 0,
            "delivery_success_rate": 0.0,
            "open_rate": 0.0,
            "by_channel": {},
            "period_start": (datetime.utcnow() - timedelta(days=days_back)).isoformat(),
            "period_end": datetime.utcnow().isoformat()
        }

    def get_event_processing_metrics(self, days_back: int = 7) -> Dict[str, Any]:
        """
        Get a summary of event processing metrics
        """
        # In a real implementation, this would query the metrics database
        # For now, we'll return a placeholder structure
        return {
            "period_days": days_back,
            "events_processed": 0,
            "success_rate": 0.0,
            "avg_processing_time": 0.0,
            "by_type": {},
            "failures": 0,
            "dead_letter_events": 0,
            "period_start": (datetime.utcnow() - timedelta(days=days_back)).isoformat(),
            "period_end": datetime.utcnow().isoformat()
        }

    def get_user_engagement_summary(self, user_id: str, days_back: int = 30) -> Dict[str, Any]:
        """
        Get a comprehensive engagement summary for a user
        """
        task_metrics = self.get_task_metrics_summary(user_id, days_back)
        notification_metrics = self.get_notification_metrics_summary(user_id, days_back)

        # Combine metrics
        return {
            "user_id": user_id,
            "period_days": days_back,
            "task_metrics": task_metrics,
            "notification_metrics": notification_metrics,
            "engagement_score": 0.0,  # Calculated based on combined metrics
            "trends": {
                "task_creation_trend": "stable",  # Could be increasing, decreasing, stable
                "completion_rate_trend": "stable",
                "notification_engagement_trend": "stable"
            }
        }

    def generate_business_report(self, days_back: int = 30) -> Dict[str, Any]:
        """
        Generate a comprehensive business report
        """
        return {
            "report_type": "business_summary",
            "days_back": days_back,
            "generation_time": datetime.utcnow().isoformat(),
            "user_metrics": {
                "total_active_users": 0,
                "new_users_period": 0,
                "user_retention_rate": 0.0,
                "avg_engagement_score": 0.0
            },
            "task_metrics": {
                "total_tasks_created": 0,
                "total_tasks_completed": 0,
                "avg_completion_rate": 0.0,
                "feature_adoption_rates": {
                    "recurring_tasks": 0.0,
                    "due_dates": 0.0,
                    "priorities": 0.0,
                    "tags": 0.0
                }
            },
            "system_metrics": {
                "avg_response_time": 0.0,
                "error_rate": 0.0,
                "uptime": 1.0
            }
        }


# Global aggregation service instance
metrics_aggregation_service = MetricsAggregationService()