from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import uuid
import logging
from enum import Enum
from pydantic import BaseModel
import asyncio
import json
from opentelemetry import trace, metrics
from opentelemetry.trace import Span, Status, StatusCode
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from contextlib import contextmanager
from functools import wraps


class EventTraceStatus(Enum):
    """
    Enum for event trace statuses
    """
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRIED = "retried"
    DLQ = "dead_letter_queue"


class EventTraceContext(BaseModel):
    """
    Model for event tracing context
    """
    trace_id: str
    span_id: str
    event_id: str
    event_type: str
    parent_span_id: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    status: EventTraceStatus = EventTraceStatus.PENDING
    error_message: Optional[str] = None
    tags: Dict[str, str] = {}
    logs: List[Dict[str, Any]] = []


class EventTracingService:
    """
    Service class for implementing event tracing for debugging and monitoring
    """

    def __init__(self, service_name: str = "todo-app", enable_otel: bool = True):
        self.service_name = service_name
        self.enable_otel = enable_otel
        self.tracer = None
        self.meter = None
        self.event_trace_store = {}  # In-memory store for event traces
        self.active_spans = {}  # Track active spans
        self.span_processor = None

        if enable_otel:
            self._setup_opentelemetry()

    def _setup_opentelemetry(self):
        """
        Set up OpenTelemetry tracing and metrics
        """
        try:
            # Set up tracer provider
            trace_provider = TracerProvider(
                resource=Resource.create({
                    "service.name": self.service_name
                })
            )

            # Add OTLP exporter for sending traces to collector
            otlp_exporter = OTLPSpanExporter(endpoint="http://localhost:4317")  # Default OTLP gRPC endpoint
            self.span_processor = BatchSpanProcessor(otlp_exporter)
            trace_provider.add_span_processor(self.span_processor)

            # Set the global tracer provider
            trace.set_tracer_provider(trace_provider)

            # Get the tracer
            self.tracer = trace.get_tracer(__name__)

            # Set up meter for metrics
            from opentelemetry.sdk.metrics import MeterProvider
            from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
            from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

            metric_reader = PeriodicExportingMetricReader(
                OTLPMetricExporter(endpoint="http://localhost:4317")
            )
            meter_provider = MeterProvider(resource=Resource.create({"service.name": self.service_name}))
            meter_provider.metric_readers.append(metric_reader)
            metrics.set_meter_provider(meter_provider)
            self.meter = metrics.get_meter(__name__)

            # Create metrics for event tracing
            self.event_processing_histogram = self.meter.create_histogram(
                "todo_app_event_processing_duration",
                unit="seconds",
                description="Event processing duration"
            )

            self.event_count_counter = self.meter.create_counter(
                "todo_app_event_count",
                unit="1",
                description="Count of processed events"
            )

            logging.info("OpenTelemetry tracing and metrics initialized successfully")
        except Exception as e:
            logging.error(f"Failed to set up OpenTelemetry: {e}")
            self.enable_otel = False

    def start_event_trace(
        self,
        event_id: str,
        event_type: str,
        parent_context: Optional[Span] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> EventTraceContext:
        """
        Start tracing for an event

        Args:
            event_id: Unique identifier for the event
            event_type: Type of the event being traced
            parent_context: Parent span context (if any)
            tags: Additional tags to attach to the trace

        Returns:
            EventTraceContext with trace information
        """
        trace_id = str(uuid.uuid4())
        span_id = str(uuid.uuid4())

        trace_context = EventTraceContext(
            trace_id=trace_id,
            span_id=span_id,
            event_id=event_id,
            event_type=event_type,
            parent_span_id=parent_context.context.span_id if parent_context else None,
            start_time=datetime.utcnow(),
            tags=tags or {}
        )

        # Store in the trace store
        self.event_trace_store[event_id] = trace_context

        # Create OpenTelemetry span if enabled
        if self.enable_otel and self.tracer:
            span_name = f"event.{event_type}"
            with self.tracer.start_as_current_span(span_name) as span:
                span.set_attribute("event.id", event_id)
                span.set_attribute("event.type", event_type)

                # Add any provided tags as attributes
                for key, value in trace_context.tags.items():
                    span.set_attribute(key, value)

                # Store the span reference
                self.active_spans[event_id] = span

        # Add to trace store
        self.event_trace_store[event_id] = trace_context

        # Update metrics
        if self.meter:
            self.event_count_counter.add(1, {"event_type": event_type, "status": "started"})

        logging.info(f"Started trace for event {event_id} (type: {event_type})")
        return trace_context

    def add_event_trace_log(self, event_id: str, message: str, level: str = "INFO", **kwargs) -> bool:
        """
        Add a log entry to an event trace

        Args:
            event_id: Event ID to add log to
            message: Log message
            level: Log level
            **kwargs: Additional log attributes

        Returns:
            Boolean indicating success
        """
        if event_id not in self.event_trace_store:
            logging.warning(f"No trace found for event {event_id}")
            return False

        trace_context = self.event_trace_store[event_id]

        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "message": message,
            "level": level,
            "attributes": kwargs
        }

        trace_context.logs.append(log_entry)

        # Add log to OpenTelemetry span if enabled
        if self.enable_otel and event_id in self.active_spans:
            span = self.active_spans[event_id]
            span.add_event(message, attributes=kwargs)

        return True

    def update_event_trace_status(self, event_id: str, status: EventTraceStatus, error_message: Optional[str] = None) -> bool:
        """
        Update the status of an event trace

        Args:
            event_id: Event ID to update
            status: New status for the trace
            error_message: Error message if status is FAILED

        Returns:
            Boolean indicating success
        """
        if event_id not in self.event_trace_store:
            logging.warning(f"No trace found for event {event_id}")
            return False

        trace_context = self.event_trace_store[event_id]
        old_status = trace_context.status
        trace_context.status = status
        trace_context.error_message = error_message
        trace_context.end_time = datetime.utcnow()

        # Update OpenTelemetry span if enabled
        if self.enable_otel and event_id in self.active_spans:
            span = self.active_spans[event_id]

            # Set status based on trace status
            if status == EventTraceStatus.FAILED:
                span.set_status(Status(StatusCode.ERROR, error_message))
            elif status in [EventTraceStatus.COMPLETED, EventTraceStatus.RETRIED]:
                span.set_status(Status(StatusCode.OK))
            else:
                span.set_status(Status(StatusCode.UNSET))

            # Add status as attribute
            span.set_attribute("event.status", status.value)

        # Update metrics
        if self.meter:
            processing_duration = (trace_context.end_time - trace_context.start_time).total_seconds()
            self.event_processing_histogram.record(
                processing_duration,
                {"event_type": trace_context.event_type, "status": status.value}
            )
            self.event_count_counter.add(
                1,
                {"event_type": trace_context.event_type, "status": status.value}
            )

        logging.info(f"Updated trace status for event {event_id} from {old_status.value} to {status.value}")
        return True

    def end_event_trace(self, event_id: str, status: EventTraceStatus, error_message: Optional[str] = None) -> bool:
        """
        End tracing for an event and finalize the trace

        Args:
            event_id: Event ID to end tracing for
            status: Final status of the event processing
            error_message: Error message if the event failed

        Returns:
            Boolean indicating success
        """
        success = self.update_event_trace_status(event_id, status, error_message)

        # End OpenTelemetry span if enabled
        if self.enable_otel and event_id in self.active_spans:
            span = self.active_spans[event_id]
            span.end()
            del self.active_spans[event_id]

        return success

    def get_event_trace(self, event_id: str) -> Optional[EventTraceContext]:
        """
        Get the trace information for a specific event

        Args:
            event_id: Event ID to get trace for

        Returns:
            EventTraceContext or None if not found
        """
        return self.event_trace_store.get(event_id)

    def get_event_trace_summary(self, event_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a summary of the trace for a specific event

        Args:
            event_id: Event ID to get trace summary for

        Returns:
            Dictionary with trace summary or None if not found
        """
        trace_context = self.event_trace_store.get(event_id)

        if not trace_context:
            return None

        duration = None
        if trace_context.end_time:
            duration = (trace_context.end_time - trace_context.start_time).total_seconds()

        return {
            "event_id": trace_context.event_id,
            "event_type": trace_context.event_type,
            "trace_id": trace_context.trace_id,
            "status": trace_context.status.value,
            "start_time": trace_context.start_time.isoformat(),
            "end_time": trace_context.end_time.isoformat() if trace_context.end_time else None,
            "duration_seconds": duration,
            "error_message": trace_context.error_message,
            "log_count": len(trace_context.logs),
            "tags": trace_context.tags
        }

    def get_traces_by_status(self, status: EventTraceStatus) -> List[EventTraceContext]:
        """
        Get all traces with a specific status

        Args:
            status: Status to filter traces by

        Returns:
            List of EventTraceContext objects
        """
        return [
            trace for trace in self.event_trace_store.values()
            if trace.status == status
        ]

    def get_traces_by_type(self, event_type: str) -> List[EventTraceContext]:
        """
        Get all traces for a specific event type

        Args:
            event_type: Event type to filter traces by

        Returns:
            List of EventTraceContext objects
        """
        return [
            trace for trace in self.event_trace_store.values()
            if trace.event_type == event_type
        ]

    def get_traces_by_time_range(self, start_time: datetime, end_time: datetime) -> List[EventTraceContext]:
        """
        Get all traces within a specific time range

        Args:
            start_time: Start of the time range
            end_time: End of the time range

        Returns:
            List of EventTraceContext objects
        """
        return [
            trace for trace in self.event_trace_store.values()
            if trace.start_time >= start_time and trace.start_time <= end_time
        ]

    def get_traces_with_errors(self) -> List[EventTraceContext]:
        """
        Get all traces that have error messages

        Returns:
            List of EventTraceContext objects with errors
        """
        return [
            trace for trace in self.event_trace_store.values()
            if trace.error_message is not None
        ]

    def get_event_processing_statistics(self) -> Dict[str, Any]:
        """
        Get overall statistics about event processing based on traces

        Returns:
            Dictionary with processing statistics
        """
        total_traces = len(self.event_trace_store)

        status_counts = {}
        type_counts = {}
        error_counts = {}
        avg_durations_by_type = {}

        completed_traces = []
        failed_traces = []

        for trace in self.event_trace_store.values():
            # Count by status
            status_val = trace.status.value
            status_counts[status_val] = status_counts.get(status_val, 0) + 1

            # Count by type
            event_type = trace.event_type
            type_counts[event_type] = type_counts.get(event_type, 0) + 1

            # Calculate duration if complete
            if trace.end_time:
                duration = (trace.end_time - trace.start_time).total_seconds()

                # Group by type for average calculation
                if event_type not in avg_durations_by_type:
                    avg_durations_by_type[event_type] = []
                avg_durations_by_type[event_type].append(duration)

            # Track completed vs failed for success rate
            if trace.status == EventTraceStatus.COMPLETED:
                completed_traces.append(trace)
            elif trace.status == EventTraceStatus.FAILED:
                failed_traces.append(trace)
                if trace.error_message:
                    error_counts[trace.error_message] = error_counts.get(trace.error_message, 0) + 1

        # Calculate averages
        avg_durations = {}
        for event_type, durations in avg_durations_by_type.items():
            avg_durations[event_type] = sum(durations) / len(durations) if durations else 0

        success_rate = len(completed_traces) / total_traces if total_traces > 0 else 0

        return {
            "total_events_traced": total_traces,
            "status_distribution": status_counts,
            "type_distribution": type_counts,
            "success_rate": success_rate,
            "failed_count": len(failed_traces),
            "completed_count": len(completed_traces),
            "average_durations_by_type": avg_durations,
            "top_errors": sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:10],
            "timestamp": datetime.utcnow().isoformat()
        }

    def clear_old_traces(self, max_age_hours: int = 24) -> int:
        """
        Clear traces that are older than the specified age

        Args:
            max_age_hours: Maximum age of traces in hours

        Returns:
            Number of traces removed
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        initial_count = len(self.event_trace_store)

        # Find old traces
        old_trace_ids = [
            event_id for event_id, trace in self.event_trace_store.items()
            if trace.start_time < cutoff_time
        ]

        # Remove old traces
        for event_id in old_trace_ids:
            del self.event_trace_store[event_id]

        removed_count = initial_count - len(self.event_trace_store)
        logging.info(f"Cleared {removed_count} traces older than {max_age_hours} hours")
        return removed_count

    def trace_event_processing(
        self,
        event: Dict[str, Any],
        processor_func: Callable,
        tags: Optional[Dict[str, str]] = None
    ) -> Any:
        """
        Decorator-like method to trace event processing

        Args:
            event: The event being processed
            processor_func: Function that processes the event
            tags: Additional tags to attach to the trace

        Returns:
            Result of the processor function
        """
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("event_type", "unknown")

        # Start trace
        trace_context = self.start_event_trace(event_id, event_type, tags=tags)

        try:
            # Add log for starting processing
            self.add_event_trace_log(event_id, f"Starting processing of {event_type} event", "INFO")

            # Execute the processor function
            result = processor_func(event)

            # Update trace status to completed
            self.update_event_trace_status(event_id, EventTraceStatus.COMPLETED)

            # Add log for completion
            self.add_event_trace_log(event_id, f"Successfully completed processing of {event_type} event", "INFO")

            return result

        except Exception as e:
            # Update trace status to failed
            self.update_event_trace_status(event_id, EventTraceStatus.FAILED, str(e))

            # Add error log
            self.add_event_trace_log(
                event_id,
                f"Failed to process {event_type} event: {str(e)}",
                "ERROR",
                exception=str(type(e).__name__)
            )

            # Re-raise the exception
            raise

    def trace_event_pipeline(
        self,
        event: Dict[str, Any],
        pipeline_functions: List[Callable],
        pipeline_name: str = "event_pipeline"
    ) -> Dict[str, Any]:
        """
        Trace an entire event processing pipeline with multiple stages

        Args:
            event: The event being processed
            pipeline_functions: List of functions to execute in the pipeline
            pipeline_name: Name of the pipeline for tracing

        Returns:
            Dictionary with pipeline results and trace information
        """
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("event_type", "unknown")

        # Start trace for the entire pipeline
        trace_context = self.start_event_trace(
            event_id,
            f"{pipeline_name}_{event_type}",
            tags={"pipeline": pipeline_name}
        )

        results = {
            "event_id": event_id,
            "pipeline_name": pipeline_name,
            "stages_completed": 0,
            "stages_failed": 0,
            "stage_results": [],
            "overall_success": True,
            "error_details": None
        }

        try:
            for i, stage_func in enumerate(pipeline_functions):
                stage_name = f"{pipeline_name}_stage_{i+1}"

                # Add log for stage start
                self.add_event_trace_log(
                    event_id,
                    f"Starting stage {i+1} of pipeline: {stage_name}",
                    "INFO",
                    stage=i+1,
                    stage_name=stage_name
                )

                try:
                    # Execute the stage
                    stage_result = stage_func(event)

                    # Record successful stage
                    results["stage_results"].append({
                        "stage": i+1,
                        "name": stage_name,
                        "status": "success",
                        "result": stage_result
                    })
                    results["stages_completed"] += 1

                    # Add log for stage completion
                    self.add_event_trace_log(
                        event_id,
                        f"Completed stage {i+1}: {stage_name}",
                        "INFO",
                        stage=i+1,
                        stage_name=stage_name
                    )

                except Exception as e:
                    # Record failed stage
                    results["stage_results"].append({
                        "stage": i+1,
                        "name": stage_name,
                        "status": "failed",
                        "error": str(e)
                    })
                    results["stages_failed"] += 1
                    results["overall_success"] = False
                    results["error_details"] = str(e)

                    # Add error log
                    self.add_event_trace_log(
                        event_id,
                        f"Failed stage {i+1}: {stage_name} - {str(e)}",
                        "ERROR",
                        stage=i+1,
                        stage_name=stage_name,
                        exception=str(type(e).__name__)
                    )

                    # If stage failed, we might want to stop the pipeline
                    # This could be configurable based on requirements
                    break

            # Update overall status based on results
            if results["overall_success"]:
                self.update_event_trace_status(event_id, EventTraceStatus.COMPLETED)
            else:
                self.update_event_trace_status(event_id, EventTraceStatus.FAILED, results["error_details"])

        except Exception as e:
            # Handle unexpected errors in the pipeline
            self.update_event_trace_status(event_id, EventTraceStatus.FAILED, str(e))
            results["overall_success"] = False
            results["error_details"] = str(e)

        return results

    def get_correlation_trace(self, correlation_id: str) -> List[EventTraceContext]:
        """
        Get all traces related to a specific correlation ID

        Args:
            correlation_id: Correlation ID to search for

        Returns:
            List of EventTraceContext objects with the correlation ID
        """
        return [
            trace for trace in self.event_trace_store.values()
            if trace.tags.get("correlation_id") == correlation_id
        ]

    def export_trace_data(self, format_type: str = "json") -> str:
        """
        Export trace data in the specified format

        Args:
            format_type: Format to export in ("json", "csv", etc.)

        Returns:
            Exported trace data as a string
        """
        if format_type.lower() == "json":
            # Convert traces to JSON
            traces_data = []
            for trace in self.event_trace_store.values():
                trace_dict = trace.dict()
                # Convert datetime objects to ISO format strings
                trace_dict["start_time"] = trace.start_time.isoformat()
                if trace.end_time:
                    trace_dict["end_time"] = trace.end_time.isoformat()
                traces_data.append(trace_dict)

            return json.dumps(traces_data, indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")

    def shutdown(self):
        """
        Shut down the tracing service and clean up resources
        """
        if self.span_processor:
            self.span_processor.shutdown()
        logging.info("Event tracing service shut down")


class DistributedEventTracer:
    """
    Extended tracer for distributed event tracing across multiple services
    """

    def __init__(self, service_name: str, enable_otel: bool = True):
        self.service_name = service_name
        self.local_tracer = EventTracingService(service_name, enable_otel)
        self.inter_service_traces = {}  # Track cross-service trace propagation

    def start_distributed_trace(
        self,
        event: Dict[str, Any],
        initiating_service: str,
        propagated_context: Optional[Dict[str, Any]] = None
    ) -> EventTraceContext:
        """
        Start a distributed trace that may span multiple services

        Args:
            event: The event being traced
            initiating_service: The service that initiated the trace
            propagated_context: Trace context from upstream service (if any)

        Returns:
            EventTraceContext with trace information
        """
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("event_type", "unknown")

        # If we have propagated context, use the same trace ID
        if propagated_context:
            trace_id = propagated_context.get("trace_id")
            parent_span_id = propagated_context.get("span_id")
        else:
            trace_id = str(uuid.uuid4())
            parent_span_id = None

        trace_context = EventTraceContext(
            trace_id=trace_id,
            span_id=str(uuid.uuid4()),
            event_id=event_id,
            event_type=event_type,
            parent_span_id=parent_span_id,
            start_time=datetime.utcnow(),
            tags={
                "service.name": self.service_name,
                "initiating_service": initiating_service,
                "distributed_trace": "true"
            }
        )

        # Store the trace context
        self.local_tracer.event_trace_store[event_id] = trace_context

        # Create span in OpenTelemetry
        if self.local_tracer.enable_otel and self.local_tracer.tracer:
            from opentelemetry.trace import Link
            from opentelemetry.baggage import set_baggage, get_all

            span_name = f"distributed_event.{event_type}"

            # Start span with links to parent if provided
            if parent_span_id:
                # In a real implementation, we would create a link to the parent span
                pass

            with self.local_tracer.tracer.start_as_current_span(span_name) as span:
                span.set_attribute("event.id", event_id)
                span.set_attribute("event.type", event_type)
                span.set_attribute("service.name", self.service_name)
                span.set_attribute("distributed_trace", True)

        logging.info(f"Started distributed trace for event {event_id} in service {self.service_name}")
        return trace_context

    def propagate_trace_context(self, event_id: str) -> Optional[Dict[str, Any]]:
        """
        Get trace context that can be propagated to other services

        Args:
            event_id: Event ID to get context for

        Returns:
            Dictionary with trace context that can be sent to other services
        """
        trace_context = self.local_tracer.get_event_trace(event_id)
        if not trace_context:
            return None

        return {
            "trace_id": trace_context.trace_id,
            "span_id": trace_context.span_id,
            "event_id": trace_context.event_id,
            "service_name": self.service_name
        }

    def continue_distributed_trace(
        self,
        event: Dict[str, Any],
        upstream_context: Dict[str, Any],
        current_stage: str
    ) -> EventTraceContext:
        """
        Continue a distributed trace in this service

        Args:
            event: The event being processed
            upstream_context: Trace context from upstream service
            current_stage: Current processing stage in this service

        Returns:
            EventTraceContext with continued trace information
        """
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("event_type", "unknown")

        trace_context = EventTraceContext(
            trace_id=upstream_context["trace_id"],
            span_id=str(uuid.uuid4()),
            event_id=event_id,
            event_type=event_type,
            parent_span_id=upstream_context["span_id"],
            start_time=datetime.utcnow(),
            tags={
                "service.name": self.service_name,
                "stage": current_stage,
                "upstream_service": upstream_context.get("service_name", "unknown"),
                "distributed_trace": "true"
            }
        )

        # Store the trace context
        self.local_tracer.event_trace_store[event_id] = trace_context

        # Add to inter-service trace tracking
        trace_key = f"{trace_context.trace_id}_{current_stage}"
        self.inter_service_traces[trace_key] = {
            "trace_context": trace_context,
            "upstream_context": upstream_context,
            "stage": current_stage
        }

        # Create span in OpenTelemetry
        if self.local_tracer.enable_otel and self.local_tracer.tracer:
            with self.local_tracer.tracer.start_as_current_span(f"service.{current_stage}") as span:
                span.set_attribute("event.id", event_id)
                span.set_attribute("event.type", event_type)
                span.set_attribute("service.name", self.service_name)
                span.set_attribute("stage", current_stage)

        return trace_context

    def get_full_distributed_trace(self, trace_id: str) -> List[Dict[str, Any]]:
        """
        Get the full distributed trace across all services

        Args:
            trace_id: Trace ID to retrieve full trace for

        Returns:
            List of trace segments from all services
        """
        # This would normally query other services or a central trace store
        # For this implementation, we'll return local traces with matching trace_id
        local_segments = [
            trace for trace in self.local_tracer.event_trace_store.values()
            if trace.trace_id == trace_id
        ]

        # Format the segments for consistency
        formatted_segments = []
        for trace in local_segments:
            formatted_segments.append({
                "trace_id": trace.trace_id,
                "span_id": trace.span_id,
                "event_id": trace.event_id,
                "event_type": trace.event_type,
                "service_name": self.service_name,
                "stage": trace.tags.get("stage", "unknown"),
                "start_time": trace.start_time.isoformat(),
                "end_time": trace.end_time.isoformat() if trace.end_time else None,
                "status": trace.status.value,
                "error_message": trace.error_message
            })

        return formatted_segments


# Decorator for easy tracing of event processing functions
def trace_event_processing(event_type: str, service_name: str = "todo-app"):
    """
    Decorator to automatically trace event processing functions
    """
    def decorator(func):
        @wraps(func)
        def wrapper(event: Dict[str, Any], *args, **kwargs):
            # Create a tracing service instance
            tracer = EventTracingService(service_name)

            # Get event ID or create one
            event_id = event.get("id", str(uuid.uuid4()))

            # Start tracing
            trace_context = tracer.start_event_trace(event_id, event_type)

            try:
                # Add log for function start
                tracer.add_event_trace_log(
                    event_id,
                    f"Starting execution of function {func.__name__}",
                    "INFO",
                    function_name=func.__name__
                )

                # Execute the original function
                result = func(event, *args, **kwargs)

                # Update trace status to completed
                tracer.update_event_trace_status(event_id, EventTraceStatus.COMPLETED)

                # Add log for function completion
                tracer.add_event_trace_log(
                    event_id,
                    f"Successfully completed execution of function {func.__name__}",
                    "INFO",
                    function_name=func.__name__
                )

                return result

            except Exception as e:
                # Update trace status to failed
                tracer.update_event_trace_status(event_id, EventTraceStatus.FAILED, str(e))

                # Add error log
                tracer.add_event_trace_log(
                    event_id,
                    f"Function {func.__name__} failed: {str(e)}",
                    "ERROR",
                    function_name=func.__name__,
                    exception=str(type(e).__name__)
                )

                # Re-raise the exception
                raise

        return wrapper
    return decorator


# Global tracer instance
event_tracer = EventTracingService("todo-app-events")


# Convenience functions for common tracing operations
def start_event_trace_for_processing(event_id: str, event_type: str, tags: Optional[Dict[str, str]] = None) -> EventTraceContext:
    """
    Convenience function to start event tracing
    """
    return event_tracer.start_event_trace(event_id, event_type, tags=tags)


def add_log_to_event_trace(event_id: str, message: str, level: str = "INFO", **kwargs) -> bool:
    """
    Convenience function to add a log to an event trace
    """
    return event_tracer.add_event_trace_log(event_id, message, level, **kwargs)


def update_event_trace_status_and_end(event_id: str, status: EventTraceStatus, error_message: Optional[str] = None) -> bool:
    """
    Convenience function to update event trace status and end the trace
    """
    return event_tracer.end_event_trace(event_id, status, error_message)


def get_event_trace_summary_by_id(event_id: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to get event trace summary
    """
    return event_tracer.get_event_trace_summary(event_id)


def get_event_processing_stats() -> Dict[str, Any]:
    """
    Convenience function to get event processing statistics
    """
    return event_tracer.get_event_processing_statistics()


def trace_and_process_event(
    event: Dict[str, Any],
    processor_func: Callable,
    tags: Optional[Dict[str, str]] = None
) -> Any:
    """
    Convenience function to trace and process an event
    """
    return event_tracer.trace_event_processing(event, processor_func, tags)


def trace_event_processing_pipeline(
    event: Dict[str, Any],
    pipeline_funcs: List[Callable],
    pipeline_name: str = "event_pipeline"
) -> Dict[str, Any]:
    """
    Convenience function to trace an event processing pipeline
    """
    return event_tracer.trace_event_pipeline(event, pipeline_funcs, pipeline_name)


def get_events_with_errors() -> List[EventTraceContext]:
    """
    Convenience function to get all events with errors
    """
    return event_tracer.get_traces_with_errors()


def get_events_by_status(status: EventTraceStatus) -> List[EventTraceContext]:
    """
    Convenience function to get events by status
    """
    return event_tracer.get_traces_by_status(status)


def clear_old_event_traces(max_age_hours: int = 24) -> int:
    """
    Convenience function to clear old event traces
    """
    return event_tracer.clear_old_traces(max_age_hours)


def export_event_trace_data(format_type: str = "json") -> str:
    """
    Convenience function to export event trace data
    """
    return event_tracer.export_trace_data(format_type)


def create_distributed_event_tracer(service_name: str) -> DistributedEventTracer:
    """
    Convenience function to create a distributed event tracer
    """
    return DistributedEventTracer(service_name)