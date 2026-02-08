from prometheus_client import Counter, Histogram, Gauge, Info, start_http_server
from fastapi import FastAPI
from typing import Dict, Any
import time
import logging
from datetime import datetime
import os

# Define custom metrics for the Todo application
REQUEST_COUNT = Counter(
    'todo_app_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status_code']
)

REQUEST_DURATION = Histogram(
    'todo_app_request_duration_seconds',
    'Duration of requests in seconds',
    ['method', 'endpoint'],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0]
)

ACTIVE_USERS = Gauge(
    'todo_app_active_users',
    'Number of active users'
)

TASK_COUNT = Gauge(
    'todo_app_tasks_total',
    'Total number of tasks',
    ['user_id', 'status']  # status: active, completed, overdue
)

NOTIFICATION_COUNT = Counter(
    'todo_app_notifications_sent_total',
    'Total number of notifications sent',
    ['notification_type', 'channel', 'status']
)

REMINDER_COUNT = Counter(
    'todo_app_reminders_processed_total',
    'Total number of reminders processed',
    ['reminder_type', 'status']  # status: sent, failed, cancelled
)

RECURRING_TASK_COUNT = Counter(
    'todo_app_recurring_tasks_generated_total',
    'Total number of recurring task instances generated',
    ['frequency']  # daily, weekly, monthly, yearly
)

DATABASE_CONNECTIONS = Gauge(
    'todo_app_database_connections',
    'Number of database connections',
    ['pool']
)

DAPR_COMPONENT_HEALTH = Gauge(
    'todo_app_dapr_component_health',
    'Health status of Dapr components',
    ['component_name', 'component_type']
)

EVENT_PROCESSING_LATENCY = Histogram(
    'todo_app_event_processing_duration_seconds',
    'Duration of event processing in seconds',
    ['event_type'],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
)


class MonitoringService:
    """
    Service class for application monitoring and metrics collection
    """

    def __init__(self):
        self.app_startup_time = time.time()
        self.active_users_count = 0
        self.metrics_initialized = False

    def initialize_metrics(self):
        """
        Initialize monitoring metrics
        """
        if not self.metrics_initialized:
            # Set initial values for gauges
            ACTIVE_USERS.set(0)
            self.metrics_initialized = True
            logging.info("Monitoring metrics initialized")

    def track_request(self, method: str, endpoint: str, status_code: int, duration: float):
        """
        Track an HTTP request
        """
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status_code=status_code).inc()
        REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)

    def track_notification_sent(self, notification_type: str, channel: str, success: bool = True):
        """
        Track a notification being sent
        """
        status = "success" if success else "failure"
        NOTIFICATION_COUNT.labels(
            notification_type=notification_type,
            channel=channel,
            status=status
        ).inc()

    def track_reminder_processed(self, reminder_type: str, success: bool = True):
        """
        Track a reminder being processed
        """
        status = "success" if success else "failure"
        REMINDER_COUNT.labels(reminder_type=reminder_type, status=status).inc()

    def track_recurring_task_generated(self, frequency: str):
        """
        Track a recurring task instance being generated
        """
        RECURRING_TASK_COUNT.labels(frequency=frequency).inc()

    def track_event_processed(self, event_type: str, duration: float):
        """
        Track an event being processed
        """
        EVENT_PROCESSING_LATENCY.labels(event_type=event_type).observe(duration)

    def update_active_users(self, count: int):
        """
        Update the count of active users
        """
        ACTIVE_USERS.set(count)
        self.active_users_count = count

    def update_task_count(self, user_id: str, status: str, count: int):
        """
        Update the count of tasks for a user
        """
        TASK_COUNT.labels(user_id=user_id, status=status).set(count)

    def update_database_connections(self, pool_name: str, count: int):
        """
        Update the count of database connections
        """
        DATABASE_CONNECTIONS.labels(pool=pool_name).set(count)

    def update_dapr_component_health(self, component_name: str, component_type: str, is_healthy: bool):
        """
        Update the health status of a Dapr component
        """
        health_status = 1 if is_healthy else 0
        DAPR_COMPONENT_HEALTH.labels(
            component_name=component_name,
            component_type=component_type
        ).set(health_status)

    def get_application_info(self) -> Dict[str, Any]:
        """
        Get application information metrics
        """
        return {
            "startup_time": self.app_startup_time,
            "uptime_seconds": time.time() - self.app_startup_time,
            "active_users": self.active_users_count,
            "metrics_initialized": self.metrics_initialized
        }

    def increment_active_users(self):
        """
        Increment the active users counter
        """
        self.active_users_count += 1
        ACTIVE_USERS.inc()

    def decrement_active_users(self):
        """
        Decrement the active users counter
        """
        if self.active_users_count > 0:
            self.active_users_count -= 1
            ACTIVE_USERS.dec()


# Global monitoring service instance
monitoring_service = MonitoringService()


def setup_monitoring(app: FastAPI, port: int = 8000):
    """
    Setup monitoring for the FastAPI application
    """
    # Initialize metrics
    monitoring_service.initialize_metrics()

    # Add middleware to track requests
    @app.middleware("http")
    async def monitor_requests(request, call_next):
        start_time = time.time()

        try:
            response = await call_next(request)
        finally:
            duration = time.time() - start_time
            monitoring_service.track_request(
                method=request.method,
                endpoint=str(request.url.path),
                status_code=response.status_code,
                duration=duration
            )

        return response

    # Start the Prometheus metrics server
    try:
        start_http_server(port + 1)  # Use port+1 to avoid conflicts with main app
        logging.info(f"Prometheus metrics server started on port {port + 1}")
    except Exception as e:
        logging.error(f"Failed to start Prometheus metrics server: {e}")


def get_metrics_for_user(user_id: str) -> Dict[str, Any]:
    """
    Get metrics specifically for a user
    """
    # In a real implementation, this would query the metrics database
    # For now, we'll return a mock response
    return {
        "user_id": user_id,
        "tasks_created_today": 5,
        "notifications_sent_today": 3,
        "reminders_processed_today": 2,
        "average_response_time": 0.15,  # seconds
        "active_sessions": 1
    }


def get_system_metrics() -> Dict[str, Any]:
    """
    Get system-wide metrics
    """
    return {
        "active_users": monitoring_service.active_users_count,
        "total_requests": REQUEST_COUNT._metrics,  # This would need to be retrieved differently in practice
        "request_duration": REQUEST_DURATION._metrics,  # This would need to be retrieved differently in practice
        "app_info": monitoring_service.get_application_info()
    }


class EventMonitoringService:
    """
    Service class specifically for monitoring event-driven architecture
    """

    def __init__(self):
        self.event_processing_times = {}

    def track_event_received(self, event_type: str, event_id: str):
        """
        Track when an event is received
        """
        self.event_processing_times[event_id] = time.time()

    def track_event_processed(self, event_type: str, event_id: str):
        """
        Track when an event is processed and calculate duration
        """
        if event_id in self.event_processing_times:
            start_time = self.event_processing_times[event_id]
            duration = time.time() - start_time

            monitoring_service.track_event_processed(event_type, duration)

            # Remove from tracking to prevent memory leaks
            del self.event_processing_times[event_id]

    def track_event_failed(self, event_type: str, event_id: str, error: str):
        """
        Track when an event processing fails
        """
        # Still track the duration even if it failed
        if event_id in self.event_processing_times:
            start_time = self.event_processing_times[event_id]
            duration = time.time() - start_time

            # Use histogram to track failed events too
            EVENT_PROCESSING_LATENCY.labels(event_type=f"{event_type}_failed").observe(duration)

            # Remove from tracking
            del self.event_processing_times[event_id]


# Global event monitoring service instance
event_monitoring_service = EventMonitoringService()


class TaskMonitoringService:
    """
    Service class specifically for monitoring task-related operations
    """

    def track_task_created(self, user_id: str):
        """
        Track when a task is created
        """
        # Update the gauge for this user's active tasks
        # In a real implementation, this would query the database to get the actual count
        pass

    def track_task_updated(self, user_id: str, field_updated: str):
        """
        Track when a task is updated
        """
        # Track specific field updates
        pass

    def track_task_completed(self, user_id: str):
        """
        Track when a task is completed
        """
        # Update counts for completed tasks
        monitoring_service.update_task_count(user_id, "completed", 1)

    def track_task_deleted(self, user_id: str):
        """
        Track when a task is deleted
        """
        # Update counts appropriately
        pass

    def track_due_date_approaching(self, user_id: str, hours_before: int):
        """
        Track when a task's due date is approaching
        """
        # Could be used to track how many tasks are approaching due date
        pass

    def track_overdue_task(self, user_id: str):
        """
        Track when a task becomes overdue
        """
        # Update overdue task count
        monitoring_service.update_task_count(user_id, "overdue", 1)


# Global task monitoring service instance
task_monitoring_service = TaskMonitoringService()


class NotificationMonitoringService:
    """
    Service class specifically for monitoring notification operations
    """

    def track_notification_queued(self, notification_type: str, channel: str, user_id: str):
        """
        Track when a notification is queued for sending
        """
        # Could be used to track notification queuing
        pass

    def track_notification_sent(self, notification_type: str, channel: str, success: bool = True):
        """
        Track when a notification is sent
        """
        monitoring_service.track_notification_sent(notification_type, channel, success)

    def track_notification_delivery_confirmed(self, notification_id: str, channel: str):
        """
        Track when a notification delivery is confirmed
        """
        # Track delivery confirmation separately if needed
        pass

    def track_notification_opened(self, notification_id: str, user_id: str):
        """
        Track when a notification is opened/read by the user
        """
        # Track engagement metrics
        pass

    def track_notification_error(self, notification_type: str, channel: str, error: str):
        """
        Track when a notification encounters an error
        """
        monitoring_service.track_notification_sent(notification_type, channel, success=False)


# Global notification monitoring service instance
notification_monitoring_service = NotificationMonitoringService()


def setup_dapr_monitoring():
    """
    Setup monitoring for Dapr components
    """
    # This would integrate with Dapr's health endpoints
    # For now, we'll just set up the tracking functions
    pass


def health_check() -> Dict[str, Any]:
    """
    Perform a health check of the monitoring system
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "metrics_collector": "running",
        "active_users": monitoring_service.active_users_count,
        "uptime": time.time() - monitoring_service.app_startup_time
    }


def get_prometheus_metrics():
    """
    Get the raw Prometheus metrics
    """
    from prometheus_client import generate_latest, REGISTRY
    return generate_latest(REGISTRY)


# Initialize the monitoring service when module is loaded
monitoring_service.initialize_metrics()
logging.info("Monitoring service initialized")