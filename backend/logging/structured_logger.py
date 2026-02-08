import logging
import json
import sys
from datetime import datetime
from typing import Dict, Any, Optional, Union
from enum import Enum
from pydantic import BaseModel
import traceback
import inspect
from contextvars import ContextVar

from .loki_logger import LokiStructuredLogger, get_loki_logger, initialize_loki_logger


# Context variables for request tracing
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar('user_id', default=None)
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class LogLevel(str, Enum):
    """
    Enum for log levels
    """
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class LogField(str, Enum):
    """
    Standardized field names for structured logging
    """
    TIMESTAMP = "timestamp"
    LEVEL = "level"
    MESSAGE = "message"
    SERVICE = "service"
    MODULE = "module"
    FUNCTION = "function"
    LINE = "line"
    REQUEST_ID = "request_id"
    USER_ID = "user_id"
    CORRELATION_ID = "correlation_id"
    TRACE_ID = "trace_id"
    SPAN_ID = "span_id"
    COMPONENT = "component"
    VERSION = "version"
    ENVIRONMENT = "environment"


class StructuredLogRecord(BaseModel):
    """
    Model for structured log records
    """
    timestamp: str
    level: str
    message: str
    service: str
    module: Optional[str] = None
    function: Optional[str] = None
    line: Optional[int] = None
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    correlation_id: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    component: Optional[str] = None
    version: Optional[str] = None
    environment: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None


class JsonFormatter(logging.Formatter):
    """
    Custom JSON formatter for structured logging
    """

    def __init__(self, service_name: str, version: str = "1.0.0", environment: str = "development"):
        super().__init__()
        self.service_name = service_name
        self.version = version
        self.environment = environment

    def format(self, record: logging.LogRecord) -> str:
        # Get the frame information
        frame = inspect.currentframe()
        if frame:
            # Go up the stack to get the actual caller
            caller_frame = frame.f_back.f_back if frame.f_back and frame.f_back.f_back else frame.f_back
            if caller_frame:
                module = caller_frame.f_globals.get("__name__", "")
                function = caller_frame.f_code.co_name
                line = caller_frame.f_lineno
            else:
                module = getattr(record, 'module', record.name)
                function = getattr(record, 'funcName', '')
                line = getattr(record, 'lineno', 0)
        else:
            module = getattr(record, 'module', record.name)
            function = getattr(record, 'funcName', '')
            line = getattr(record, 'lineno', 0)

        # Create the log record
        log_record = StructuredLogRecord(
            timestamp=datetime.utcnow().isoformat(),
            level=record.levelname.lower(),
            message=record.getMessage(),
            service=self.service_name,
            module=module,
            function=function,
            line=line,
            request_id=request_id_var.get(),
            user_id=user_id_var.get(),
            correlation_id=correlation_id_var.get(),
            component=getattr(record, 'component', ''),
            version=self.version,
            environment=self.environment,
            extra=getattr(record, 'extra_fields', {})
        )

        # Add any exception information
        if record.exc_info:
            log_record.extra = log_record.extra or {}
            log_record.extra['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }

        # Add any custom attributes attached to the record
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename', 'module', 'lineno',
                           'funcName', 'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
                           'processName', 'process', 'getMessage', 'exc_info', 'exc_text', 'stack_info']:
                if not key.startswith('_'):
                    log_record.extra = log_record.extra or {}
                    log_record.extra[key] = value

        return log_record.model_dump_json()


class StructuredLogger:
    """
    Structured logging implementation that can work with multiple backends
    """

    def __init__(self, service_name: str, version: str = "1.0.0", environment: str = "development",
                 loki_url: Optional[str] = None, enable_loki: bool = True):
        self.service_name = service_name
        self.version = version
        self.environment = environment
        self.enable_loki = enable_loki

        # Set up the logger
        self.logger = logging.getLogger(service_name)
        self.logger.setLevel(logging.DEBUG)

        # Remove any existing handlers to avoid duplicates
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)

        # Create and configure the JSON formatter
        json_formatter = JsonFormatter(service_name, version, environment)

        # Set up console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(json_formatter)
        self.logger.addHandler(console_handler)

        # Set up Loki handler if enabled
        self.loki_logger = None
        if enable_loki and loki_url:
            try:
                self.loki_logger = initialize_loki_logger(loki_url, service_name)
            except Exception as e:
                print(f"Failed to initialize Loki logger: {e}")
                self.enable_loki = False

    def _log(self, level: LogLevel, message: str, extra: Optional[Dict[str, Any]] = None,
             component: Optional[str] = None, **kwargs):
        """
        Internal method to log with context and extra fields
        """
        # Merge extra fields with kwargs
        all_extra = {}
        if extra:
            all_extra.update(extra)
        if kwargs:
            all_extra.update(kwargs)

        # Add component to extra fields if provided
        if component:
            all_extra['component'] = component

        # Create a log record with extra fields
        if self.enable_loki and self.loki_logger:
            # For Loki, we'll use the structured logger
            asyncio.run(
                self.loki_logger.log_event(
                    event_type=level.value,
                    message=message,
                    level=level.value,
                    extra=all_extra,
                    user_id=user_id_var.get()
                )
            )

        # Add extra fields to the log record
        log_record = self.logger.makeRecord(
            name=self.service_name,
            level=getattr(logging, level.value.upper()),
            fn="",  # Will be populated by formatter
            lno=0,  # Will be populated by formatter
            msg=message,
            args=(),
            exc_info=None
        )

        # Add extra fields to the record
        log_record.extra_fields = all_extra

        # Actually emit the log
        self.logger.handle(log_record)

    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None,
              component: Optional[str] = None, **kwargs):
        """Log a debug message"""
        self._log(LogLevel.DEBUG, message, extra, component, **kwargs)

    def info(self, message: str, extra: Optional[Dict[str, Any]] = None,
             component: Optional[str] = None, **kwargs):
        """Log an info message"""
        self._log(LogLevel.INFO, message, extra, component, **kwargs)

    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None,
                component: Optional[str] = None, **kwargs):
        """Log a warning message"""
        self._log(LogLevel.WARNING, message, extra, component, **kwargs)

    def error(self, message: str, extra: Optional[Dict[str, Any]] = None,
              component: Optional[str] = None, **kwargs):
        """Log an error message"""
        self._log(LogLevel.ERROR, message, extra, component, **kwargs)

    def critical(self, message: str, extra: Optional[Dict[str, Any]] = None,
                 component: Optional[str] = None, **kwargs):
        """Log a critical message"""
        self._log(LogLevel.CRITICAL, message, extra, component, **kwargs)

    def exception(self, message: str, extra: Optional[Dict[str, Any]] = None,
                  component: Optional[str] = None, **kwargs):
        """Log an exception with traceback"""
        all_extra = extra or {}
        all_extra['traceback'] = traceback.format_exc()
        self._log(LogLevel.ERROR, message, all_extra, component, **kwargs)

    def start_operation(self, operation_name: str, extra: Optional[Dict[str, Any]] = None,
                        component: Optional[str] = None) -> str:
        """
        Log the start of an operation and return an operation ID for tracking
        """
        import uuid
        operation_id = str(uuid.uuid4())

        extra = extra or {}
        extra['operation_id'] = operation_id
        extra['operation_status'] = 'started'

        self.info(f"Starting operation: {operation_name}", extra, component)
        return operation_id

    def end_operation(self, operation_name: str, operation_id: str,
                      success: bool = True, duration: Optional[float] = None,
                      extra: Optional[Dict[str, Any]] = None,
                      component: Optional[str] = None):
        """
        Log the end of an operation
        """
        extra = extra or {}
        extra['operation_id'] = operation_id
        extra['operation_status'] = 'completed' if success else 'failed'
        if duration:
            extra['duration_ms'] = duration

        status_msg = "completed successfully" if success else "failed"
        self.info(f"Operation {operation_name} {status_msg}", extra, component)

    def log_metric(self, metric_name: str, value: Union[int, float],
                   extra: Optional[Dict[str, Any]] = None,
                   component: Optional[str] = None):
        """
        Log a metric value
        """
        extra = extra or {}
        extra['metric_name'] = metric_name
        extra['metric_value'] = value
        extra['metric_type'] = 'gauge'  # Default metric type

        self.info(f"Metric: {metric_name} = {value}", extra, component)

    def log_duration(self, operation: str, duration_ms: float,
                     extra: Optional[Dict[str, Any]] = None,
                     component: Optional[str] = None):
        """
        Log a duration measurement
        """
        extra = extra or {}
        extra['operation'] = operation
        extra['duration_ms'] = duration_ms
        extra['metric_type'] = 'histogram'

        self.info(f"Duration: {operation} took {duration_ms}ms", extra, component)


# Global logger instances per service
_service_loggers: Dict[str, StructuredLogger] = {}


def get_structured_logger(service_name: str, version: str = "1.0.0", environment: str = "development",
                         loki_url: Optional[str] = None, enable_loki: bool = True) -> StructuredLogger:
    """
    Get or create a structured logger for a specific service
    """
    if service_name not in _service_loggers:
        _service_loggers[service_name] = StructuredLogger(
            service_name, version, environment, loki_url, enable_loki
        )

    return _service_loggers[service_name]


def set_request_context(request_id: Optional[str] = None, user_id: Optional[str] = None,
                       correlation_id: Optional[str] = None):
    """
    Set request context variables for structured logging
    """
    if request_id:
        request_id_var.set(request_id)
    if user_id:
        user_id_var.set(user_id)
    if correlation_id:
        correlation_id_var.set(correlation_id)


def clear_request_context():
    """
    Clear request context variables
    """
    request_id_var.set(None)
    user_id_var.set(None)
    correlation_id_var.set(None)


# Specific loggers for different components
class TaskServiceLogger(StructuredLogger):
    """
    Specialized logger for task-related operations
    """

    def log_task_created(self, task_id: int, user_id: str, title: str, extra: Optional[Dict[str, Any]] = None):
        """Log when a task is created"""
        extra = extra or {}
        extra.update({
            "task_id": task_id,
            "user_id": user_id,
            "task_title": title
        })

        self.info(f"Task {task_id} created for user {user_id}", extra, "task-service")

    def log_task_updated(self, task_id: int, user_id: str, fields_updated: List[str],
                         extra: Optional[Dict[str, Any]] = None):
        """Log when a task is updated"""
        extra = extra or {}
        extra.update({
            "task_id": task_id,
            "user_id": user_id,
            "fields_updated": fields_updated
        })

        self.info(f"Task {task_id} updated for user {user_id}", extra, "task-service")

    def log_task_deleted(self, task_id: int, user_id: str, extra: Optional[Dict[str, Any]] = None):
        """Log when a task is deleted"""
        extra = extra or {}
        extra.update({
            "task_id": task_id,
            "user_id": user_id
        })

        self.info(f"Task {task_id} deleted for user {user_id}", extra, "task-service")

    def log_task_completion(self, task_id: int, user_id: str, completed: bool,
                           extra: Optional[Dict[str, Any]] = None):
        """Log when a task completion status changes"""
        extra = extra or {}
        extra.update({
            "task_id": task_id,
            "user_id": user_id,
            "completed": completed
        })

        status = "completed" if completed else "marked incomplete"
        self.info(f"Task {task_id} {status} by user {user_id}", extra, "task-service")

    def log_task_query(self, user_id: str, filters: Dict[str, Any],
                       result_count: int, duration_ms: float,
                       extra: Optional[Dict[str, Any]] = None):
        """Log when tasks are queried"""
        extra = extra or {}
        extra.update({
            "user_id": user_id,
            "filters": filters,
            "result_count": result_count,
            "query_duration_ms": duration_ms
        })

        self.info(f"Task query for user {user_id} returned {result_count} results in {duration_ms}ms",
                 extra, "task-service")


class NotificationServiceLogger(StructuredLogger):
    """
    Specialized logger for notification-related operations
    """

    def log_notification_sent(self, notification_id: str, user_id: str, channel: str,
                             success: bool, extra: Optional[Dict[str, Any]] = None):
        """Log when a notification is sent"""
        extra = extra or {}
        extra.update({
            "notification_id": notification_id,
            "user_id": user_id,
            "channel": channel,
            "success": success
        })

        status = "successfully" if success else "failed to"
        self.info(f"Notification {notification_id} {status} sent to user {user_id} via {channel}",
                 extra, "notification-service")

    def log_reminder_processed(self, task_id: int, user_id: str, reminder_time: datetime,
                              extra: Optional[Dict[str, Any]] = None):
        """Log when a reminder is processed"""
        extra = extra or {}
        extra.update({
            "task_id": task_id,
            "user_id": user_id,
            "reminder_time": reminder_time.isoformat()
        })

        self.info(f"Reminder processed for task {task_id} and user {user_id}",
                 extra, "notification-service")

    def log_notification_scheduled(self, notification_id: str, user_id: str, scheduled_time: datetime,
                                  extra: Optional[Dict[str, Any]] = None):
        """Log when a notification is scheduled"""
        extra = extra or {}
        extra.update({
            "notification_id": notification_id,
            "user_id": user_id,
            "scheduled_time": scheduled_time.isoformat()
        })

        self.info(f"Notification {notification_id} scheduled for user {user_id} at {scheduled_time}",
                 extra, "notification-service")


class EventServiceLogger(StructuredLogger):
    """
    Specialized logger for event-driven operations
    """

    def log_event_published(self, event_type: str, event_id: str, destination: str,
                           extra: Optional[Dict[str, Any]] = None):
        """Log when an event is published"""
        extra = extra or {}
        extra.update({
            "event_type": event_type,
            "event_id": event_id,
            "destination": destination
        })

        self.info(f"Event {event_type} (ID: {event_id}) published to {destination}",
                 extra, "event-service")

    def log_event_consumed(self, event_type: str, event_id: str, consumer: str,
                          processing_time_ms: float, success: bool,
                          extra: Optional[Dict[str, Any]] = None):
        """Log when an event is consumed and processed"""
        extra = extra or {}
        extra.update({
            "event_type": event_type,
            "event_id": event_id,
            "consumer": consumer,
            "processing_time_ms": processing_time_ms,
            "success": success
        })

        status = "successfully" if success else "failed to"
        self.info(f"Event {event_type} (ID: {event_id}) {status} processed by {consumer} in {processing_time_ms}ms",
                 extra, "event-service")

    def log_event_retry(self, event_type: str, event_id: str, attempt: int, max_attempts: int,
                       error: str, extra: Optional[Dict[str, Any]] = None):
        """Log when an event is being retried"""
        extra = extra or {}
        extra.update({
            "event_type": event_type,
            "event_id": event_id,
            "attempt": attempt,
            "max_attempts": max_attempts,
            "error": error
        })

        self.warning(f"Event {event_type} (ID: {event_id}) retry attempt {attempt}/{max_attempts} failed: {error}",
                    extra, "event-service")

    def log_dead_letter_event(self, event_type: str, event_id: str, final_error: str,
                             extra: Optional[Dict[str, Any]] = None):
        """Log when an event goes to the dead letter queue"""
        extra = extra or {}
        extra.update({
            "event_type": event_type,
            "event_id": event_id,
            "final_error": final_error
        })

        self.error(f"Event {event_type} (ID: {event_id}) moved to dead letter queue: {final_error}",
                  extra, "event-service")


class DaprServiceLogger(StructuredLogger):
    """
    Specialized logger for Dapr-related operations
    """

    def log_dapr_component_initialized(self, component_type: str, component_name: str,
                                      extra: Optional[Dict[str, Any]] = None):
        """Log when a Dapr component is initialized"""
        extra = extra or {}
        extra.update({
            "component_type": component_type,
            "component_name": component_name
        })

        self.info(f"Dapr {component_type} component '{component_name}' initialized",
                 extra, "dapr-service")

    def log_dapr_state_operation(self, operation: str, key: str, store_name: str,
                                duration_ms: float, success: bool,
                                extra: Optional[Dict[str, Any]] = None):
        """Log Dapr state store operations"""
        extra = extra or {}
        extra.update({
            "operation": operation,
            "key": key,
            "store_name": store_name,
            "duration_ms": duration_ms,
            "success": success
        })

        status = "successfully" if success else "failed to"
        self.info(f"Dapr state {operation} for key '{key}' in store '{store_name}' {status} in {duration_ms}ms",
                 extra, "dapr-service")

    def log_dapr_pubsub_operation(self, operation: str, topic: str, pubsub_name: str,
                                 duration_ms: float, success: bool,
                                 extra: Optional[Dict[str, Any]] = None):
        """Log Dapr pub/sub operations"""
        extra = extra or {}
        extra.update({
            "operation": operation,
            "topic": topic,
            "pubsub_name": pubsub_name,
            "duration_ms": duration_ms,
            "success": success
        })

        status = "successfully" if success else "failed to"
        self.info(f"Dapr pubsub {operation} to topic '{topic}' in pubsub '{pubsub_name}' {status} in {duration_ms}ms",
                 extra, "dapr-service")


class APIServiceLogger(StructuredLogger):
    """
    Specialized logger for API operations
    """

    def log_request_started(self, request_id: str, method: str, path: str, user_id: str,
                           ip_address: str, user_agent: str,
                           extra: Optional[Dict[str, Any]] = None):
        """Log when an API request starts"""
        extra = extra or {}
        extra.update({
            "request_id": request_id,
            "method": method,
            "path": path,
            "user_id": user_id,
            "ip_address": ip_address,
            "user_agent": user_agent
        })

        self.info(f"API request {method} {path} started (Request ID: {request_id})",
                 extra, "api-service")

    def log_request_completed(self, request_id: str, method: str, path: str, status_code: int,
                             duration_ms: float, user_id: str,
                             extra: Optional[Dict[str, Any]] = None):
        """Log when an API request completes"""
        extra = extra or {}
        extra.update({
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "user_id": user_id
        })

        self.info(f"API request {method} {path} completed with status {status_code} in {duration_ms}ms (Request ID: {request_id})",
                 extra, "api-service")

    def log_authentication_result(self, user_id: str, success: bool, method: str,
                                 extra: Optional[Dict[str, Any]] = None):
        """Log authentication attempts"""
        extra = extra or {}
        extra.update({
            "user_id": user_id,
            "success": success,
            "method": method
        })

        status = "successful" if success else "failed"
        action = "Authenticated" if success else "Authentication failed for"
        self.info(f"{action} user {user_id} using {method}", extra, "auth-service")


# Context managers for common logging scenarios
from contextlib import contextmanager
import time


@contextmanager
def log_operation(logger: StructuredLogger, operation_name: str,
                  component: Optional[str] = None, extra: Optional[Dict[str, Any]] = None):
    """
    Context manager to log the start and end of an operation with timing
    """
    start_time = time.time()
    operation_id = logger.start_operation(operation_name, extra, component)

    try:
        yield
        duration = (time.time() - start_time) * 1000  # Convert to milliseconds
        logger.end_operation(operation_name, operation_id, True, duration, extra, component)
    except Exception as e:
        duration = (time.time() - start_time) * 1000  # Convert to milliseconds
        error_extra = (extra or {}).copy()
        error_extra['error'] = str(e)
        logger.end_operation(operation_name, operation_id, False, duration, error_extra, component)
        raise


@contextmanager
def log_api_request(api_logger: APIServiceLogger, request_id: str, method: str,
                    path: str, user_id: str, ip_address: str, user_agent: str):
    """
    Context manager to log an API request from start to finish
    """
    api_logger.log_request_started(request_id, method, path, user_id, ip_address, user_agent)
    start_time = time.time()

    try:
        yield
        duration = (time.time() - start_time) * 1000
        # In a real implementation, we'd have the status code from the response
        # For now, we'll assume success (200)
        api_logger.log_request_completed(request_id, method, path, 200, duration, user_id)
    except Exception as e:
        duration = (time.time() - start_time) * 1000
        # In a real implementation, we'd have the actual error status code
        api_logger.log_request_completed(request_id, method, path, 500, duration, user_id)
        raise


# Initialize default loggers
def initialize_service_loggers(loki_url: Optional[str] = None, environment: str = "development"):
    """
    Initialize all service-specific loggers
    """
    global task_logger, notification_logger, event_logger, dapr_logger, api_logger

    task_logger = TaskServiceLogger("task-service", "1.0.0", environment, loki_url)
    notification_logger = NotificationServiceLogger("notification-service", "1.0.0", environment, loki_url)
    event_logger = EventServiceLogger("event-service", "1.0.0", environment, loki_url)
    dapr_logger = DaprServiceLogger("dapr-service", "1.0.0", environment, loki_url)
    api_logger = APIServiceLogger("api-service", "1.0.0", environment, loki_url)


# Global instances of service loggers
task_logger: Optional[TaskServiceLogger] = None
notification_logger: Optional[NotificationServiceLogger] = None
event_logger: Optional[EventServiceLogger] = None
dapr_logger: Optional[DaprServiceLogger] = None
api_logger: Optional[APIServiceLogger] = None


# Convenience functions
def log_task_created(task_id: int, user_id: str, title: str, extra: Optional[Dict[str, Any]] = None):
    """Convenience function to log task creation"""
    if task_logger:
        task_logger.log_task_created(task_id, user_id, title, extra)


def log_notification_sent(notification_id: str, user_id: str, channel: str,
                         success: bool, extra: Optional[Dict[str, Any]] = None):
    """Convenience function to log notification sending"""
    if notification_logger:
        notification_logger.log_notification_sent(notification_id, user_id, channel, success, extra)


def log_event_published(event_type: str, event_id: str, destination: str,
                       extra: Optional[Dict[str, Any]] = None):
    """Convenience function to log event publishing"""
    if event_logger:
        event_logger.log_event_published(event_type, event_id, destination, extra)


def log_dapr_state_operation(operation: str, key: str, store_name: str,
                            duration_ms: float, success: bool,
                            extra: Optional[Dict[str, Any]] = None):
    """Convenience function to log Dapr state operations"""
    if dapr_logger:
        dapr_logger.log_dapr_state_operation(operation, key, store_name, duration_ms, success, extra)


def log_api_request_completed(request_id: str, method: str, path: str, status_code: int,
                             duration_ms: float, user_id: str,
                             extra: Optional[Dict[str, Any]] = None):
    """Convenience function to log API request completion"""
    if api_logger:
        api_logger.log_request_completed(request_id, method, path, status_code, duration_ms, user_id, extra)


# Setup function for easy initialization
def setup_structured_logging(
    service_name: str,
    version: str = "1.0.0",
    environment: str = "development",
    loki_url: Optional[str] = "http://localhost:3100",
    enable_loki: bool = True
) -> StructuredLogger:
    """
    Setup function for initializing structured logging
    """
    logger = get_structured_logger(service_name, version, environment, loki_url, enable_loki)

    # Set up request ID filter to add context to all logs
    class ContextFilter(logging.Filter):
        def filter(self, record):
            record.request_id = request_id_var.get()
            record.user_id = user_id_var.get()
            record.correlation_id = correlation_id_var.get()
            return True

    # Add the filter to the logger
    for handler in logger.logger.handlers:
        handler.addFilter(ContextFilter())

    return logger


# Initialize the default loggers
initialize_service_loggers()