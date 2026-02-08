from typing import Dict, Any, List, Optional, Callable, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging
import asyncio
import json
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading
from sqlmodel import Session
from sqlalchemy import select
import hashlib


class DeliveryGuarantee(Enum):
    """
    Enum for different event delivery guarantees
    """
    AT_MOST_ONCE = "at_most_once"
    AT_LEAST_ONCE = "at_least_once"
    EXACTLY_ONCE = "exactly_once"


class OrderingGuarantee(Enum):
    """
    Enum for different event ordering guarantees
    """
    NONE = "none"
    PARTITION_ORDERED = "partition_ordered"
    GLOBAL_ORDERED = "global_ordered"
    SESSION_ORDERED = "session_ordered"


@dataclass
class EventOrderingContext:
    """
    Context for event ordering
    """
    event_id: str
    event_type: str
    partition_key: str
    sequence_number: int
    timestamp: datetime
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None


class EventOrderingService:
    """
    Service class for implementing event ordering and delivery guarantees
    """

    def __init__(
        self,
        db_session: Session,
        delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
        ordering_guarantee: OrderingGuarantee = OrderingGuarantee.PARTITION_ORDERED
    ):
        self.db = db_session
        self.delivery_guarantee = delivery_guarantee
        self.ordering_guarantee = ordering_guarantee
        self.processed_events_cache = {}  # For exactly-once delivery
        self.event_sequences = {}  # For ordering guarantees
        self.out_of_order_events = []  # Queue for out-of-order events
        self.processing_locks = {}  # Locks for sequence processing
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.processed_event_store = {}  # In-memory store for tracking processed events

    def process_event_with_guarantees(
        self,
        event: Dict[str, Any],
        event_processor: Callable[[Dict[str, Any]], bool],
        partition_key: Optional[str] = None
    ) -> bool:
        """
        Process an event with delivery and ordering guarantees

        Args:
            event: The event to process
            event_processor: Function to process the event
            partition_key: Key to determine event partition (for ordering)

        Returns:
            Boolean indicating if the event was successfully processed
        """
        event_id = event.get("id", str(hash(json.dumps(event, sort_keys=True))))
        event_type = event.get("event_type", "unknown")

        if not partition_key:
            # Use a default partition key based on event type if not provided
            partition_key = event_type

        # Check for delivery guarantee
        if self.delivery_guarantee == DeliveryGuarantee.EXACTLY_ONCE:
            if self._has_event_been_processed(event_id):
                logging.info(f"Event {event_id} already processed (exactly-once guarantee), skipping")
                return True  # Return True as if it was processed successfully

        # Check for ordering guarantee
        if self.ordering_guarantee != OrderingGuarantee.NONE:
            ordering_context = self._create_ordering_context(event, partition_key)

            if not self._is_event_in_correct_order(ordering_context):
                # Handle out-of-order event based on ordering guarantee
                if self.ordering_guarantee == OrderingGuarantee.PARTITION_ORDERED:
                    # For partition ordering, we can queue the event until it's the right sequence
                    return self._handle_out_of_order_event(event, event_processor, ordering_context)
                elif self.ordering_guarantee == OrderingGuarantee.GLOBAL_ORDERED:
                    # For global ordering, we might need to wait or use a more complex strategy
                    return self._handle_global_out_of_order_event(event, event_processor, ordering_context)
                else:
                    # For other ordering types, process immediately
                    success = self._execute_event_processing(event, event_processor)
                    if success:
                        self._record_event_processed(event_id, ordering_context)
                    return success
            else:
                # Event is in correct order, process it
                success = self._execute_event_processing(event, event_processor)
                if success:
                    self._record_event_processed(event_id, ordering_context)
                    # Process any queued events that are now in order
                    self._process_queued_events(partition_key)
                return success
        else:
            # No ordering guarantee required, process immediately
            success = self._execute_event_processing(event, event_processor)
            if success and self.delivery_guarantee != DeliveryGuarantee.AT_MOST_ONCE:
                self._record_event_processed(event_id)
            return success

    def _create_ordering_context(self, event: Dict[str, Any], partition_key: str) -> EventOrderingContext:
        """
        Create an ordering context for an event
        """
        return EventOrderingContext(
            event_id=event.get("id", str(hash(json.dumps(event, sort_keys=True)))),
            event_type=event.get("event_type", "unknown"),
            partition_key=partition_key,
            sequence_number=event.get("sequence_number", 0),
            timestamp=event.get("timestamp", datetime.utcnow()),
            correlation_id=event.get("correlation_id"),
            causation_id=event.get("causation_id")
        )

    def _is_event_in_correct_order(self, context: EventOrderingContext) -> bool:
        """
        Check if an event is in the correct order for its partition
        """
        if self.ordering_guarantee == OrderingGuarantee.NONE:
            return True

        partition_seq = self.event_sequences.get(context.partition_key, 0)

        # For session-based ordering, we might consider correlation_id
        if self.ordering_guarantee == OrderingGuarantee.SESSION_ORDERED:
            if context.correlation_id:
                # Check sequence within this correlation session
                session_key = f"{context.partition_key}_{context.correlation_id}"
                session_seq = self.event_sequences.get(session_key, 0)
                return context.sequence_number == session_seq + 1

        # For partition or global ordering
        return context.sequence_number == partition_seq + 1

    def _has_event_been_processed(self, event_id: str) -> bool:
        """
        Check if an event has already been processed (for exactly-once delivery)
        """
        # First check in-memory cache
        if event_id in self.processed_event_store:
            return True

        # In a real implementation, we would also check a persistent store
        # For this example, we'll just use the in-memory store
        return False

    def _record_event_processed(self, event_id: str, context: Optional[EventOrderingContext] = None):
        """
        Record that an event has been processed (for delivery guarantees)
        """
        self.processed_event_store[event_id] = datetime.utcnow()

        # Update sequence number if we have ordering context
        if context:
            if self.ordering_guarantee == OrderingGuarantee.SESSION_ORDERED and context.correlation_id:
                session_key = f"{context.partition_key}_{context.correlation_id}"
                self.event_sequences[session_key] = max(
                    self.event_sequences.get(session_key, 0),
                    context.sequence_number
                )
            else:
                self.event_sequences[context.partition_key] = max(
                    self.event_sequences.get(context.partition_key, 0),
                    context.sequence_number
                )

    def _handle_out_of_order_event(
        self,
        event: Dict[str, Any],
        event_processor: Callable[[Dict[str, Any]], bool],
        context: EventOrderingContext
    ) -> bool:
        """
        Handle an event that is out of order
        """
        # Add to out-of-order queue
        self.out_of_order_events.append({
            "event": event,
            "processor": event_processor,
            "context": context,
            "queued_at": datetime.utcnow()
        })

        # Sort the queue by sequence number
        self.out_of_order_events.sort(key=lambda x: x["context"].sequence_number)

        logging.debug(f"Event {context.event_id} queued for out-of-order processing, current queue size: {len(self.out_of_order_events)}")
        return True  # Return True as it's queued for later processing

    def _handle_global_out_of_order_event(
        self,
        event: Dict[str, Any],
        event_processor: Callable[[Dict[str, Any]], bool],
        context: EventOrderingContext
    ) -> bool:
        """
        Handle an event that is out of order globally
        """
        # For global ordering, we might need to implement a more complex strategy
        # This is a simplified implementation that queues the event
        return self._handle_out_of_order_event(event, event_processor, context)

    def _process_queued_events(self, partition_key: str):
        """
        Process any queued events that are now in the correct order
        """
        if self.ordering_guarantee == OrderingGuarantee.NONE:
            return

        # Process any events in the queue that are now in correct order
        remaining_events = []
        processed_count = 0

        for queued_event in self.out_of_order_events:
            context = queued_event["context"]

            # Check if this event is now in correct order
            if context.partition_key == partition_key and self._is_event_in_correct_order(context):
                # Process the event
                success = self._execute_event_processing(
                    queued_event["event"],
                    queued_event["processor"]
                )

                if success:
                    self._record_event_processed(context.event_id, context)
                    processed_count += 1
                else:
                    # If processing failed, keep in queue
                    remaining_events.append(queued_event)
            else:
                # Still out of order, keep in queue
                remaining_events.append(queued_event)

        self.out_of_order_events = remaining_events
        logging.debug(f"Processed {processed_count} queued events for partition {partition_key}")

    def _execute_event_processing(self, event: Dict[str, Any], event_processor: Callable[[Dict[str, Any]], bool]) -> bool:
        """
        Execute the actual event processing
        """
        try:
            return event_processor(event)
        except Exception as e:
            logging.error(f"Error processing event {event.get('id', 'unknown')}: {e}")
            return False

    def process_event_batch_with_guarantees(
        self,
        events: List[Dict[str, Any]],
        event_processor: Callable[[Dict[str, Any]], bool],
        partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None
    ) -> Dict[str, Any]:
        """
        Process a batch of events with ordering and delivery guarantees

        Args:
            events: List of events to process
            event_processor: Function to process each event
            partition_key_func: Function to determine partition key for each event

        Returns:
            Dictionary with processing results
        """
        results = {
            "total_events": len(events),
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "processing_order": []
        }

        # Group events by partition to process them in order
        if partition_key_func:
            partitioned_events = {}
            for event in events:
                partition_key = partition_key_func(event)
                if partition_key not in partitioned_events:
                    partitioned_events[partition_key] = []
                partitioned_events[partition_key].append(event)
        else:
            # If no partition function provided, treat all events as one partition
            partitioned_events = {"default": events}

        # Process events in each partition
        for partition_key, partition_events in partitioned_events.items():
            # Sort events by sequence number if ordering is required
            if self.ordering_guarantee != OrderingGuarantee.NONE:
                partition_events.sort(key=lambda e: e.get("sequence_number", 0))

            # Process events in sequence
            for event in partition_events:
                success = self.process_event_with_guarantees(event, event_processor, partition_key)

                if success:
                    results["successful"] += 1
                    results["processing_order"].append({
                        "event_id": event.get("id"),
                        "status": "success",
                        "partition": partition_key
                    })
                else:
                    results["failed"] += 1
                    results["processing_order"].append({
                        "event_id": event.get("id"),
                        "status": "failed",
                        "partition": partition_key
                    })

        return results

    def ensure_event_ordering(
        self,
        events: List[Dict[str, Any]],
        ordering_field: str = "sequence_number"
    ) -> List[Dict[str, Any]]:
        """
        Ensure events are in the correct order based on a field

        Args:
            events: List of events to order
            ordering_field: Field to order by (default: sequence_number)

        Returns:
            List of events in correct order
        """
        # Sort events by the ordering field
        return sorted(events, key=lambda e: e.get(ordering_field, 0))

    def validate_event_sequence(
        self,
        events: List[Dict[str, Any]],
        partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None
    ) -> Dict[str, Any]:
        """
        Validate that events follow proper sequence order

        Args:
            events: List of events to validate
            partition_key_func: Function to determine partition key for each event

        Returns:
            Dictionary with validation results
        """
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "partitions": {}
        }

        # Group events by partition
        if partition_key_func:
            partitioned_events = {}
            for event in events:
                partition_key = partition_key_func(event)
                if partition_key not in partitioned_events:
                    partitioned_events[partition_key] = []
                partitioned_events[partition_key].append(event)
        else:
            partitioned_events = {"default": events}

        # Validate sequence within each partition
        for partition_key, partition_events in partitioned_events.items():
            partition_result = {
                "events_count": len(partition_events),
                "sequence_errors": [],
                "gap_warnings": []
            }

            # Sort events by sequence number
            sorted_events = sorted(partition_events, key=lambda e: e.get("sequence_number", 0))

            expected_seq = 0
            for event in sorted_events:
                seq_num = event.get("sequence_number", 0)

                if seq_num != expected_seq + 1 and expected_seq != 0:
                    # Check for gaps in sequence
                    if seq_num > expected_seq + 1:
                        gap = seq_num - (expected_seq + 1)
                        partition_result["gap_warnings"].append({
                            "event_id": event.get("id"),
                            "expected_sequence": expected_seq + 1,
                            "actual_sequence": seq_num,
                            "gap_size": gap
                        })
                        validation_result["warnings"].append(f"Sequence gap detected for partition {partition_key}: expected {expected_seq + 1}, got {seq_num}")

                expected_seq = seq_num

            validation_result["partitions"][partition_key] = partition_result

        # If any partition has sequence errors, mark overall as invalid
        for partition_result in validation_result["partitions"].values():
            if partition_result["sequence_errors"]:
                validation_result["is_valid"] = False
                break

        return validation_result

    def get_processing_guarantees_status(self) -> Dict[str, Any]:
        """
        Get status of processing guarantees
        """
        return {
            "delivery_guarantee": self.delivery_guarantee.value,
            "ordering_guarantee": self.ordering_guarantee.value,
            "processed_events_count": len(self.processed_event_store),
            "out_of_order_queue_size": len(self.out_of_order_events),
            "active_sequences": len(self.event_sequences),
            "timestamp": datetime.utcnow().isoformat()
        }

    def set_delivery_guarantee(self, guarantee: DeliveryGuarantee):
        """
        Set the delivery guarantee level
        """
        self.delivery_guarantee = guarantee
        logging.info(f"Delivery guarantee set to: {guarantee.value}")

    def set_ordering_guarantee(self, guarantee: OrderingGuarantee):
        """
        Set the ordering guarantee level
        """
        self.ordering_guarantee = guarantee
        logging.info(f"Ordering guarantee set to: {guarantee.value}")

    def flush_processed_events_store(self):
        """
        Flush the processed events store (for testing or cleanup)
        """
        old_count = len(self.processed_event_store)
        self.processed_event_store.clear()
        logging.info(f"Flushed processed events store, removed {old_count} entries")

    def cleanup_old_out_of_order_events(self, max_age_hours: int = 24):
        """
        Remove out-of-order events that are older than the specified age
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        initial_count = len(self.out_of_order_events)

        self.out_of_order_events = [
            event for event in self.out_of_order_events
            if event["queued_at"] > cutoff_time
        ]

        removed_count = initial_count - len(self.out_of_order_events)
        if removed_count > 0:
            logging.info(f"Cleaned up {removed_count} old out-of-order events (older than {max_age_hours} hours)")

    def get_out_of_order_events_count(self) -> int:
        """
        Get the count of out-of-order events in the queue
        """
        return len(self.out_of_order_events)

    def get_sequence_numbers_for_partition(self, partition_key: str) -> int:
        """
        Get the current sequence number for a partition
        """
        return self.event_sequences.get(partition_key, 0)

    async def process_events_with_backpressure_control(
        self,
        events: List[Dict[str, Any]],
        event_processor: Callable[[Dict[str, Any]], bool],
        max_concurrent: int = 10,
        partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None
    ) -> Dict[str, Any]:
        """
        Process events with backpressure control to prevent overwhelming the system

        Args:
            events: List of events to process
            event_processor: Function to process each event
            max_concurrent: Maximum number of concurrent event processors
            partition_key_func: Function to determine partition key for each event

        Returns:
            Dictionary with processing results
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_event_semaphore(event):
            async with semaphore:
                return self.process_event_with_guarantees(event, event_processor)

        # Process events concurrently but with controlled concurrency
        tasks = [process_event_semaphore(event) for event in events]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Count successes and failures
        successful = sum(1 for result in results if result is True)
        failed = sum(1 for result in results if result is False)
        exceptions = sum(1 for result in results if isinstance(result, Exception))

        return {
            "total_events": len(events),
            "successful": successful,
            "failed": failed,
            "exceptions": exceptions,
            "concurrency_limit": max_concurrent,
            "timestamp": datetime.utcnow().isoformat()
        }


class EventSequencer:
    """
    Service for managing event sequencing and generating sequence numbers
    """

    def __init__(self):
        self.sequences = {}  # Track sequences by partition/correlation
        self.locks = {}  # Thread locks for sequence management

    def get_next_sequence_number(self, partition_key: str, correlation_id: Optional[str] = None) -> int:
        """
        Get the next sequence number for a partition or correlation

        Args:
            partition_key: The partition key
            correlation_id: Optional correlation ID for session-based sequencing

        Returns:
            Next sequence number in the sequence
        """
        if correlation_id:
            # For session-based sequencing
            seq_key = f"{partition_key}_{correlation_id}"
        else:
            # For partition-based sequencing
            seq_key = partition_key

        # Use lock to ensure thread safety
        if seq_key not in self.locks:
            self.locks[seq_key] = threading.Lock()

        with self.locks[seq_key]:
            current_seq = self.sequences.get(seq_key, 0)
            next_seq = current_seq + 1
            self.sequences[seq_key] = next_seq
            return next_seq

    def reset_sequence(self, partition_key: str, correlation_id: Optional[str] = None):
        """
        Reset a sequence to 0

        Args:
            partition_key: The partition key
            correlation_id: Optional correlation ID
        """
        if correlation_id:
            seq_key = f"{partition_key}_{correlation_id}"
        else:
            seq_key = partition_key

        with self.locks.get(seq_key, threading.Lock()):
            self.sequences[seq_key] = 0

    def get_current_sequence_number(self, partition_key: str, correlation_id: Optional[str] = None) -> int:
        """
        Get the current sequence number for a partition or correlation

        Args:
            partition_key: The partition key
            correlation_id: Optional correlation ID

        Returns:
            Current sequence number
        """
        if correlation_id:
            seq_key = f"{partition_key}_{correlation_id}"
        else:
            seq_key = partition_key

        return self.sequences.get(seq_key, 0)

    def validate_sequence_continuity(self, events: List[Dict[str, Any]], partition_key: str) -> Dict[str, Any]:
        """
        Validate that a sequence of events has no gaps

        Args:
            events: List of events to validate
            partition_key: The partition key for these events

        Returns:
            Dictionary with validation results
        """
        validation_result = {
            "is_continuous": True,
            "missing_sequences": [],
            "duplicate_sequences": [],
            "total_events": len(events)
        }

        # Sort events by sequence number
        sorted_events = sorted(events, key=lambda e: e.get("sequence_number", 0))

        expected_seq = 0
        seen_sequences = set()

        for event in sorted_events:
            seq_num = event.get("sequence_number", 0)

            # Check for duplicates
            if seq_num in seen_sequences:
                validation_result["duplicate_sequences"].append(seq_num)
            else:
                seen_sequences.add(seq_num)

            # Check for gaps
            if seq_num != expected_seq + 1 and expected_seq != 0:
                # Add missing sequence numbers to the list
                for missing_seq in range(expected_seq + 1, seq_num):
                    validation_result["missing_sequences"].append(missing_seq)

            expected_seq = seq_num

        # If there are any missing sequences, the sequence is not continuous
        if validation_result["missing_sequences"]:
            validation_result["is_continuous"] = False

        return validation_result


class DeliveryGuaranteeEnforcer:
    """
    Service for enforcing different delivery guarantees
    """

    def __init__(self, delivery_guarantee: DeliveryGuarantee):
        self.delivery_guarantee = delivery_guarantee
        self.processed_events = set()  # For exactly-once delivery tracking
        self.pending_acks = {}  # For at-least-once delivery tracking

    def should_process_event(self, event_id: str) -> bool:
        """
        Determine if an event should be processed based on delivery guarantee

        Args:
            event_id: The event ID to check

        Returns:
            Boolean indicating if the event should be processed
        """
        if self.delivery_guarantee == DeliveryGuarantee.EXACTLY_ONCE:
            # Only process if not already processed
            return event_id not in self.processed_events
        elif self.delivery_guarantee in [DeliveryGuarantee.AT_LEAST_ONCE, DeliveryGuarantee.AT_MOST_ONCE]:
            # Always process for these guarantees
            return True

        return True  # Default to processing

    def record_successful_processing(self, event_id: str):
        """
        Record that an event was successfully processed

        Args:
            event_id: The event ID that was processed
        """
        if self.delivery_guarantee == DeliveryGuarantee.EXACTLY_ONCE:
            self.processed_events.add(event_id)

        # Remove from pending acks if it was being tracked
        if event_id in self.pending_acks:
            del self.pending_acks[event_id]

    def record_failed_processing(self, event_id: str, error: str):
        """
        Record that an event failed processing

        Args:
            event_id: The event ID that failed
            error: Error message
        """
        if self.delivery_guarantee == DeliveryGuarantee.AT_LEAST_ONCE:
            # Keep track of pending acknowledgments for retries
            self.pending_acks[event_id] = {
                "error": error,
                "failed_at": datetime.utcnow(),
                "retry_count": self.pending_acks.get(event_id, {}).get("retry_count", 0) + 1
            }

    def get_unacked_events(self) -> List[str]:
        """
        Get events that haven't been acknowledged (for at-least-once delivery)

        Returns:
            List of unacknowledged event IDs
        """
        if self.delivery_guarantee == DeliveryGuarantee.AT_LEAST_ONCE:
            return list(self.pending_acks.keys())
        return []


# Global instances for easy access
event_ordering_service = EventOrderingService(Session())
event_sequencer = EventSequencer()


def process_event_with_guarantees(
    event: Dict[str, Any],
    processor_func: Callable[[Dict[str, Any]], bool],
    partition_key: Optional[str] = None,
    delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
    ordering_guarantee: OrderingGuarantee = OrderingGuarantee.PARTITION_ORDERED
) -> bool:
    """
    Convenience function to process an event with guarantees
    """
    service = EventOrderingService(
        Session(),  # In a real implementation, you'd pass the actual session
        delivery_guarantee=delivery_guarantee,
        ordering_guarantee=ordering_guarantee
    )
    return service.process_event_with_guarantees(event, processor_func, partition_key)


def process_event_batch_with_guarantees(
    events: List[Dict[str, Any]],
    processor_func: Callable[[Dict[str, Any]], bool],
    partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None,
    delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
    ordering_guarantee: OrderingGuarantee = OrderingGuarantee.PARTITION_ORDERED
) -> Dict[str, Any]:
    """
    Convenience function to process a batch of events with guarantees
    """
    service = EventOrderingService(
        Session(),  # In a real implementation, you'd pass the actual session
        delivery_guarantee=delivery_guarantee,
        ordering_guarantee=ordering_guarantee
    )
    return service.process_event_batch_with_guarantees(events, processor_func, partition_key_func)


def validate_event_sequence_order(
    events: List[Dict[str, Any]],
    partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None
) -> Dict[str, Any]:
    """
    Convenience function to validate event sequence order
    """
    service = EventOrderingService(Session())  # In a real implementation, you'd pass the actual session
    return service.validate_event_sequence(events, partition_key_func)


def get_next_sequence_number(partition_key: str, correlation_id: Optional[str] = None) -> int:
    """
    Convenience function to get the next sequence number
    """
    return event_sequencer.get_next_sequence_number(partition_key, correlation_id)


def validate_sequence_continuity(
    events: List[Dict[str, Any]],
    partition_key: str
) -> Dict[str, Any]:
    """
    Convenience function to validate sequence continuity
    """
    return event_sequencer.validate_sequence_continuity(events, partition_key)


def ensure_event_ordering(
    events: List[Dict[str, Any]],
    ordering_field: str = "sequence_number"
) -> List[Dict[str, Any]]:
    """
    Convenience function to ensure events are in correct order
    """
    service = EventOrderingService(Session())  # In a real implementation, you'd pass the actual session
    return service.ensure_event_ordering(events, ordering_field)


def get_processing_guarantees_status() -> Dict[str, Any]:
    """
    Convenience function to get processing guarantees status
    """
    return event_ordering_service.get_processing_guarantees_status()


def process_events_with_backpressure_control(
    events: List[Dict[str, Any]],
    processor_func: Callable[[Dict[str, Any]], bool],
    max_concurrent: int = 10,
    partition_key_func: Optional[Callable[[Dict[str, Any]], str]] = None,
    delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
    ordering_guarantee: OrderingGuarantee = OrderingGuarantee.PARTITION_ORDERED
) -> Dict[str, Any]:
    """
    Convenience function to process events with backpressure control
    """
    service = EventOrderingService(
        Session(),  # In a real implementation, you'd pass the actual session
        delivery_guarantee=delivery_guarantee,
        ordering_guarantee=ordering_guarantee
    )
    return asyncio.run(service.process_events_with_backpressure_control(
        events, processor_func, max_concurrent, partition_key_func
    ))