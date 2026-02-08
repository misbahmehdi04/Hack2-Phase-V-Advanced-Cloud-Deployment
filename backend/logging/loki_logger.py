import logging
import json
from datetime import datetime
from typing import Dict, Any, Optional
import requests
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import asyncio
import aiohttp
from urllib.parse import urlencode


class LokiHandler(logging.Handler):
    """
    Custom logging handler that sends logs to Loki
    """

    def __init__(self, loki_url: str, labels: Dict[str, str] = None, extra_fields: Dict[str, str] = None):
        super().__init__()
        self.loki_url = loki_url.rstrip('/') + '/loki/api/v1/push'
        self.labels = labels or {}
        self.extra_fields = extra_fields or {}
        self.session = requests.Session()

        # Add default labels
        self.default_labels = {
            'job': 'todo-app',
            'service': 'backend'
        }
        self.default_labels.update(self.labels)

    def emit(self, record):
        """
        Emit a log record to Loki
        """
        try:
            # Format the log entry
            log_line = self.format(record)

            # Prepare labels for this log entry
            entry_labels = self.default_labels.copy()

            # Add level-specific labels
            entry_labels['level'] = record.levelname.lower()

            # Add extra fields from the record
            if hasattr(record, 'extra_fields'):
                entry_labels.update(record.extra_fields)

            # Add any additional context from the record
            for key, value in record.__dict__.items():
                if key.startswith('http_'):
                    entry_labels[key.replace('http_', '')] = str(value)

            # Format labels as Loki expects (in curly braces)
            labels_formatted = '{' + ','.join([f'{k}="{v}"' for k, v in entry_labels.items()]) + '}'

            # Create the log entry
            log_entry = {
                "streams": [{
                    "stream": entry_labels,
                    "values": [
                        [str(int(record.created * 1e9)), log_line]  # Convert to nanoseconds
                    ]
                }]
            }

            # Send to Loki
            response = self.session.post(
                self.loki_url,
                json=log_entry,
                headers={'Content-Type': 'application/json'}
            )

            if response.status_code != 204:
                print(f"Loki logging error: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"Error sending log to Loki: {e}")


class LokiLoggerSetup:
    """
    Class to set up logging configuration for Loki
    """

    def __init__(self, loki_url: str = "http://localhost:3100", service_name: str = "todo-app"):
        self.loki_url = loki_url
        self.service_name = service_name

    def setup_logging(self, level: int = logging.INFO, additional_labels: Dict[str, str] = None):
        """
        Set up logging with Loki handler
        """
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

        # Create Loki handler
        loki_handler = LokiHandler(
            loki_url=self.loki_url,
            labels={
                'service': self.service_name,
                'environment': 'production'  # This would be configurable in a real app
            },
            extra_fields=additional_labels or {}
        )
        loki_handler.setFormatter(formatter)

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        # Add Loki handler to root logger
        root_logger.addHandler(loki_handler)

        # Prevent duplicate logs if other handlers exist
        root_logger.propagate = False

        logging.info(f"Loki logging configured for service: {self.service_name}")


class AsyncLokiHandler:
    """
    Async version of the Loki logging handler
    """

    def __init__(self, loki_url: str, labels: Dict[str, str] = None, extra_fields: Dict[str, str] = None):
        self.loki_url = loki_url.rstrip('/') + '/loki/api/v1/push'
        self.labels = labels or {}
        self.extra_fields = extra_fields or {}

        # Add default labels
        self.default_labels = {
            'job': 'todo-app',
            'service': 'backend'
        }
        self.default_labels.update(self.labels)

        # Create async session
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def log_async(self, level: str, message: str, extra: Dict[str, Any] = None):
        """
        Asynchronously log a message to Loki
        """
        if not self.session:
            # If not in async context, create temporary session
            async with aiohttp.ClientSession() as temp_session:
                return await self._send_log(temp_session, level, message, extra)
        else:
            return await self._send_log(self.session, level, message, extra)

    async def _send_log(self, session: aiohttp.ClientSession, level: str, message: str, extra: Dict[str, Any] = None):
        """
        Internal method to send log to Loki
        """
        try:
            # Prepare labels for this log entry
            entry_labels = self.default_labels.copy()
            entry_labels['level'] = level

            # Add extra fields
            if extra:
                for key, value in extra.items():
                    # Loki labels must be strings
                    entry_labels[str(key)] = str(value)

            # Format labels
            labels_formatted = '{' + ','.join([f'{k}="{v}"' for k, v in entry_labels.items()]) + '}'

            # Create the log entry
            log_entry = {
                "streams": [{
                    "stream": entry_labels,
                    "values": [
                        [str(int(datetime.utcnow().timestamp() * 1e9)), message]  # Convert to nanoseconds
                    ]
                }]
            }

            # Send to Loki
            async with session.post(
                self.loki_url,
                json=log_entry,
                headers={'Content-Type': 'application/json'}
            ) as response:
                if response.status != 204:
                    print(f"Loki logging error: {response.status} - await response.text()")

        except Exception as e:
            print(f"Error sending log to Loki: {e}")


class LokiLogMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log HTTP requests to Loki with additional context
    """

    def __init__(self, app, loki_handler: LokiHandler):
        super().__init__(app)
        self.loki_handler = loki_handler

    async def dispatch(self, request: Request, call_next):
        # Record start time
        start_time = datetime.utcnow()

        # Process request
        response = await call_next(request)

        # Calculate processing time
        process_time = (datetime.utcnow() - start_time).total_seconds()

        # Create log record with request context
        logger = logging.getLogger("http_access")

        # Add request context to the log
        record = logging.LogRecord(
            name=logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg=f"{request.method} {request.url.path} {response.status_code} {process_time:.4f}s",
            args=(),
            exc_info=None
        )

        # Add HTTP-specific fields
        record.http_method = request.method
        record.http_path = request.url.path
        record.http_status_code = response.status_code
        record.http_user_agent = request.headers.get("user-agent", "")
        record.http_referer = request.headers.get("referer", "")
        record.http_duration = process_time
        record.client_ip = self.get_client_ip(request)

        # Emit the record to Loki
        self.loki_handler.emit(record)

        return response

    def get_client_ip(self, request: Request) -> str:
        """
        Get the client IP address from the request
        """
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        return request.client.host


class LokiStructuredLogger:
    """
    Structured logging class for sending structured logs to Loki
    """

    def __init__(self, loki_url: str, service_name: str, default_labels: Dict[str, str] = None):
        self.loki_url = loki_url
        self.service_name = service_name
        self.default_labels = default_labels or {}
        self.default_labels.update({
            'service': service_name,
            'job': 'todo-app'
        })

        # Create async handler
        self.async_handler = AsyncLokiHandler(loki_url, self.default_labels)

    async def log_event(self,
                       event_type: str,
                       message: str,
                       level: str = "info",
                       extra: Dict[str, Any] = None,
                       user_id: Optional[str] = None,
                       task_id: Optional[int] = None):
        """
        Log an event to Loki with structured data
        """
        # Add contextual information
        log_data = {
            "event_type": event_type,
            "message": message,
            "service": self.service_name,
            "timestamp": datetime.utcnow().isoformat()
        }

        # Add optional contextual IDs
        if user_id:
            log_data["user_id"] = user_id
        if task_id:
            log_data["task_id"] = task_id

        # Add extra fields
        if extra:
            log_data.update(extra)

        # Format as JSON string for the log message
        formatted_message = json.dumps(log_data)

        # Add structured labels
        labels = self.default_labels.copy()
        labels["event_type"] = event_type
        labels["level"] = level

        if user_id:
            labels["user_id"] = user_id
        if task_id:
            labels["task_id"] = str(task_id)

        # Create extra data for Loki labels
        extra_for_handler = labels

        await self.async_handler.log_async(level, formatted_message, extra_for_handler)

    async def log_task_event(self,
                            action: str,
                            task_id: int,
                            user_id: str,
                            details: Dict[str, Any] = None):
        """
        Log a task-related event
        """
        await self.log_event(
            event_type="task_action",
            message=f"Task {task_id} {action} by user {user_id}",
            level="info",
            extra=details,
            user_id=user_id,
            task_id=task_id
        )

    async def log_notification_event(self,
                                    notification_type: str,
                                    user_id: str,
                                    success: bool,
                                    details: Dict[str, Any] = None):
        """
        Log a notification event
        """
        status = "success" if success else "failure"
        await self.log_event(
            event_type="notification",
            message=f"Notification {notification_type} for user {user_id} - {status}",
            level="info" if success else "error",
            extra=details,
            user_id=user_id
        )

    async def log_error(self,
                       error_message: str,
                       error_type: str,
                       user_id: Optional[str] = None,
                       task_id: Optional[int] = None,
                       traceback: Optional[str] = None):
        """
        Log an error to Loki
        """
        extra = {
            "error_type": error_type
        }

        if traceback:
            extra["traceback"] = traceback

        await self.log_event(
            event_type="error",
            message=error_message,
            level="error",
            extra=extra,
            user_id=user_id,
            task_id=task_id
        )

    async def log_performance(self,
                             operation: str,
                             duration_ms: float,
                             user_id: Optional[str] = None,
                             details: Dict[str, Any] = None):
        """
        Log performance metrics
        """
        extra = {
            "operation": operation,
            "duration_ms": duration_ms
        }

        if details:
            extra.update(details)

        await self.log_event(
            event_type="performance",
            message=f"Operation {operation} took {duration_ms}ms",
            level="info",
            extra=extra,
            user_id=user_id
        )


# Global logger instance
_loki_logger = None


def get_loki_logger() -> Optional[LokiStructuredLogger]:
    """
    Get the global Loki logger instance
    """
    return _loki_logger


def initialize_loki_logger(loki_url: str, service_name: str = "todo-app", default_labels: Dict[str, str] = None):
    """
    Initialize the global Loki logger
    """
    global _loki_logger
    _loki_logger = LokiStructuredLogger(loki_url, service_name, default_labels or {})
    return _loki_logger


def log_task_event(action: str, task_id: int, user_id: str, details: Dict[str, Any] = None):
    """
    Convenience function to log a task event
    """
    if _loki_logger:
        # In a real implementation, this would need to be awaited
        # For now, we'll just return the coroutine for the caller to await
        return _loki_logger.log_task_event(action, task_id, user_id, details)


def log_notification_event(notification_type: str, user_id: str, success: bool, details: Dict[str, Any] = None):
    """
    Convenience function to log a notification event
    """
    if _loki_logger:
        return _loki_logger.log_notification_event(notification_type, user_id, success, details)


def log_error(error_message: str, error_type: str, user_id: str = None, task_id: int = None, traceback: str = None):
    """
    Convenience function to log an error
    """
    if _loki_logger:
        return _loki_logger.log_error(error_message, error_type, user_id, task_id, traceback)


def log_performance(operation: str, duration_ms: float, user_id: str = None, details: Dict[str, Any] = None):
    """
    Convenience function to log performance metrics
    """
    if _loki_logger:
        return _loki_logger.log_performance(operation, duration_ms, user_id, details)


class LokiLogAggregator:
    """
    Service class to aggregate and batch log entries for efficient Loki submission
    """

    def __init__(self, loki_url: str, batch_size: int = 100, flush_interval: int = 5):
        self.loki_url = loki_url.rstrip('/') + '/loki/api/v1/push'
        self.batch_size = batch_size
        self.flush_interval = flush_interval  # seconds
        self.log_buffer = []
        self.lock = asyncio.Lock()

    async def add_log(self, level: str, message: str, labels: Dict[str, str], timestamp: Optional[datetime] = None):
        """
        Add a log entry to the buffer
        """
        if timestamp is None:
            timestamp = datetime.utcnow()

        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message,
            "labels": labels
        }

        async with self.lock:
            self.log_buffer.append(log_entry)

            # Flush if buffer is full
            if len(self.log_buffer) >= self.batch_size:
                await self.flush()

    async def flush(self):
        """
        Flush all buffered logs to Loki
        """
        if not self.log_buffer:
            return

        async with self.lock:
            logs_to_send = self.log_buffer[:]
            self.log_buffer = []

        # Group logs by labels to create efficient Loki streams
        streams = {}
        for log_entry in logs_to_send:
            labels_key = tuple(sorted(log_entry["labels"].items()))
            if labels_key not in streams:
                streams[labels_key] = {
                    "stream": dict(labels_key),
                    "values": []
                }

            timestamp_ns = str(int(log_entry["timestamp"].timestamp() * 1e9))
            streams[labels_key]["values"].append([timestamp_ns, log_entry["message"]])

        # Create the Loki payload
        payload = {
            "streams": list(streams.values())
        }

        # Send to Loki
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.loki_url,
                    json=payload,
                    headers={'Content-Type': 'application/json'}
                ) as response:
                    if response.status != 204:
                        print(f"Loki batch logging error: {response.status} - await response.text()")
        except Exception as e:
            print(f"Error sending log batch to Loki: {e}")

    async def start_flush_timer(self):
        """
        Start the periodic flush timer
        """
        while True:
            await asyncio.sleep(self.flush_interval)
            await self.flush()


# Loki query service for retrieving logs
class LokiQueryService:
    """
    Service class for querying logs from Loki
    """

    def __init__(self, loki_url: str):
        self.loki_url = loki_url.rstrip('/')

    async def query_logs(self,
                        query: str,
                        start_time: datetime = None,
                        end_time: datetime = None,
                        limit: int = 1000) -> Dict[str, Any]:
        """
        Query logs from Loki using LogQL
        """
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if end_time is None:
            end_time = datetime.utcnow()

        params = {
            'query': query,
            'start': str(int(start_time.timestamp())),
            'end': str(int(end_time.timestamp())),
            'limit': str(limit)
        }

        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.loki_url}/loki/api/v1/query_range?{urlencode(params)}"
                async with session.get(url) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result
                    else:
                        error_text = await response.text()
                        raise Exception(f"Loki query failed: {response.status} - {error_text}")
        except Exception as e:
            print(f"Error querying Loki: {e}")
            raise

    async def get_task_logs(self, task_id: int, hours_back: int = 24) -> Dict[str, Any]:
        """
        Get logs related to a specific task
        """
        query = f'{{job="todo-app", task_id="{task_id}"}}'
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours_back)

        return await self.query_logs(query, start_time, end_time)

    async def get_user_activity_logs(self, user_id: str, hours_back: int = 24) -> Dict[str, Any]:
        """
        Get logs related to a specific user
        """
        query = f'{{job="todo-app", user_id="{user_id}"}}'
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours_back)

        return await self.query_logs(query, start_time, end_time)

    async def get_error_logs(self, hours_back: int = 1) -> Dict[str, Any]:
        """
        Get error logs from the specified time period
        """
        query = f'{{job="todo-app", level="error"}}'
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours_back)

        return await self.query_logs(query, start_time, end_time)

    async def get_performance_logs(self, operation: str = None, hours_back: int = 1) -> Dict[str, Any]:
        """
        Get performance logs
        """
        if operation:
            query = f'{{job="todo-app", event_type="performance", operation="{operation}"}}'
        else:
            query = f'{{job="todo-app", event_type="performance"}}'

        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours_back)

        return await self.query_logs(query, start_time, end_time)


# Setup function for easy initialization
def setup_loki_logging(
    loki_url: str,
    service_name: str = "todo-app",
    level: int = logging.INFO,
    additional_labels: Dict[str, str] = None,
    enable_aggregation: bool = True
) -> Optional[LokiLogAggregator]:
    """
    Complete setup function for Loki logging
    """
    # Set up basic logging
    loki_setup = LokiLoggerSetup(loki_url, service_name)
    loki_setup.setup_logging(level, additional_labels)

    # Initialize structured logger
    initialize_loki_logger(loki_url, service_name, additional_labels)

    # Optionally set up aggregator
    aggregator = None
    if enable_aggregation:
        aggregator = LokiLogAggregator(loki_url)

        # Start the flush timer in the background
        # Note: This would need to be managed by the application's event loop
        # asyncio.create_task(aggregator.start_flush_timer())

    return aggregator


# Background task function for periodic flushing
async def run_loki_log_aggregator():
    """
    Background task to run the Loki log aggregator
    """
    loki_url = "http://localhost:3100"  # This would come from config
    aggregator = LokiLogAggregator(loki_url)

    # Start the periodic flush
    await aggregator.start_flush_timer()


# Example usage patterns
async def example_usage():
    """
    Example of how to use the Loki logging system
    """
    # Setup logging
    aggregator = setup_loki_logging(
        loki_url="http://loki:3100",
        service_name="todo-backend",
        additional_labels={"team": "productivity", "component": "task-manager"}
    )

    # Use structured logging
    await log_task_event("created", 123, "user-456", {"title": "Sample task"})
    await log_notification_event("reminder", "user-456", True, {"channel": "email", "task_id": 123})
    await log_error("Database connection failed", "ConnectionError", "user-456", 123)
    await log_performance("task_fetch", 150.25, "user-456", {"query_type": "by_user"})

    # Query logs
    query_service = LokiQueryService("http://loki:3100")
    recent_errors = await query_service.get_error_logs(hours_back=1)
    print(f"Found {len(recent_errors.get('data', {}).get('result', []))} recent errors")


# Configuration class for Loki settings
class LokiConfig:
    """
    Configuration class for Loki logging settings
    """

    def __init__(
        self,
        loki_url: str = "http://localhost:3100",
        service_name: str = "todo-app",
        level: str = "INFO",
        enabled: bool = True,
        batch_size: int = 100,
        flush_interval: int = 5,
        additional_labels: Dict[str, str] = None
    ):
        self.loki_url = loki_url
        self.service_name = service_name
        self.level = getattr(logging, level.upper())
        self.enabled = enabled
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.additional_labels = additional_labels or {}

    def get_logger_setup(self) -> LokiLoggerSetup:
        """
        Get a Loki logger setup instance with these configurations
        """
        return LokiLoggerSetup(self.loki_url, self.service_name)

    def get_structured_logger(self) -> LokiStructuredLogger:
        """
        Get a structured logger instance with these configurations
        """
        return LokiStructuredLogger(
            self.loki_url,
            self.service_name,
            self.additional_labels
        )

    def get_aggregator(self) -> LokiLogAggregator:
        """
        Get a log aggregator with these configurations
        """
        return LokiLogAggregator(
            self.loki_url,
            self.batch_size,
            self.flush_interval
        )


# Default configuration
default_loki_config = LokiConfig()