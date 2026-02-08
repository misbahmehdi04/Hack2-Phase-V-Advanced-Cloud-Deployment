from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
from sqlmodel import Session
from sqlalchemy import select, func
import asyncio
import uuid
from pydantic import BaseModel


class ProcessingStatus(Enum):
    """
    Enum for event processing status
    """
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    RETRYING = "retrying"
    DEAD_LETTER = "dead_letter"


class RetryStrategy(Enum):
    """
    Enum for different retry strategies
    """
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    FIXED_INTERVAL = "fixed_interval"
    LINEAR_BACKOFF = "linear_backoff"
    IMMEDIATE_RETRY = "immediate_retry"


class DeadLetterQueueItem(BaseModel):
    """
    Model for an item in the dead letter queue
    """
    id: str
    original_event: Dict[str, Any]
    error_message: str
    failed_at: datetime
    processing_attempts: int
    max_retries: int
    event_type: str
    source: str
    retry_strategy: RetryStrategy
    next_retry_at: Optional[datetime] = None
    moved_to_dlq_at: Optional[datetime] = None
    dlq_reason: str


class DeadLetterQueueService:
    """
    Service class for managing dead letter queue for failed events
    """

    def __init__(self, db_session: Session, max_retries: int = 3, retry_strategy: RetryStrategy = RetryStrategy.EXPONENTIAL_BACKOFF):
        self.db = db_session
        self.max_retries = max_retries
        self.retry_strategy = retry_strategy
        self.failed_events = []
        self.dead_letter_queue = []
        self.retry_intervals = [1, 5, 15]  # Minutes for exponential backoff (try 1min, 5min, 15min)

    def add_to_dead_letter_queue(self, event: Dict[str, Any], error: str, source: str = "unknown") -> str:
        """
        Add a failed event to the dead letter queue

        Args:
            event: The event that failed to process
            error: The error message
            source: Source identifier for the event

        Returns:
            ID of the dead letter queue entry
        """
        dlq_item = DeadLetterQueueItem(
            id=str(uuid.uuid4()),
            original_event=event,
            error_message=error,
            failed_at=datetime.utcnow(),
            processing_attempts=1,  # This will be the first failure
            max_retries=self.max_retries,
            event_type=event.get("event_type", "unknown"),
            source=source,
            retry_strategy=self.retry_strategy,
            next_retry_at=self._calculate_next_retry_time(1),
            moved_to_dlq_at=datetime.utcnow(),
            dlq_reason="max_retries_exceeded"  # Default reason
        )

        # In a real implementation, this would be stored in a database
        # For this example, we'll keep it in memory
        self.dead_letter_queue.append(dlq_item)

        logging.error(f"Event added to dead letter queue: {dlq_item.id} - {error}")
        return dlq_item.id

    def should_move_to_dead_letter_queue(self, processing_attempts: int, max_retries: int) -> bool:
        """
        Determine if an event should be moved to the dead letter queue

        Args:
            processing_attempts: Number of times the event has been attempted
            max_retries: Maximum number of retry attempts

        Returns:
            Boolean indicating if the event should be moved to DLQ
        """
        return processing_attempts >= max_retries

    def _calculate_next_retry_time(self, attempt_number: int) -> Optional[datetime]:
        """
        Calculate the next retry time based on the retry strategy

        Args:
            attempt_number: The attempt number (1st retry, 2nd retry, etc.)

        Returns:
            DateTime for next retry or None if no more retries
        """
        if self.retry_strategy == RetryStrategy.IMMEDIATE_RETRY:
            return datetime.utcnow() + timedelta(seconds=10)  # 10 seconds for immediate retry
        elif self.retry_strategy == RetryStrategy.FIXED_INTERVAL:
            return datetime.utcnow() + timedelta(minutes=5)  # Fixed 5-minute interval
        elif self.retry_strategy == RetryStrategy.LINEAR_BACKOFF:
            # Linear backoff: 1min, 2min, 3min, etc.
            delay_minutes = min(attempt_number, 30)  # Cap at 30 minutes
            return datetime.utcnow() + timedelta(minutes=delay_minutes)
        elif self.retry_strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            # Exponential backoff: 1min, 5min, 15min, etc.
            if attempt_number <= len(self.retry_intervals):
                delay_minutes = self.retry_intervals[attempt_number - 1]
            else:
                # For attempts beyond our defined intervals, use the last interval
                delay_minutes = self.retry_intervals[-1]

            return datetime.utcnow() + timedelta(minutes=delay_minutes)

        return None

    def get_dead_letter_queue_items(self, limit: int = 50, offset: int = 0) -> List[DeadLetterQueueItem]:
        """
        Get items from the dead letter queue with pagination

        Args:
            limit: Maximum number of items to return
            offset: Number of items to skip

        Returns:
            List of dead letter queue items
        """
        # In a real implementation, this would query a database table
        # For this example, we'll return items from memory
        start_idx = offset
        end_idx = min(offset + limit, len(self.dead_letter_queue))
        return self.dead_letter_queue[start_idx:end_idx]

    def get_dead_letter_queue_count(self) -> int:
        """
        Get the total count of items in the dead letter queue

        Returns:
            Count of dead letter queue items
        """
        return len(self.dead_letter_queue)

    def get_dead_letter_queue_by_event_type(self, event_type: str) -> List[DeadLetterQueueItem]:
        """
        Get dead letter queue items filtered by event type

        Args:
            event_type: Type of event to filter by

        Returns:
            List of matching dead letter queue items
        """
        return [item for item in self.dead_letter_queue if item.event_type == event_type]

    def get_dead_letter_queue_by_source(self, source: str) -> List[DeadLetterQueueItem]:
        """
        Get dead letter queue items filtered by source

        Args:
            source: Source to filter by

        Returns:
            List of matching dead letter queue items
        """
        return [item for item in self.dead_letter_queue if item.source == source]

    def retry_dead_letter_item(self, dlq_item_id: str, processor_func: Callable) -> bool:
        """
        Retry processing a specific item from the dead letter queue

        Args:
            dlq_item_id: ID of the dead letter queue item to retry
            processor_func: Function to process the event

        Returns:
            Boolean indicating if the retry was successful
        """
        # Find the item in the DLQ
        item_to_retry = None
        item_index = -1

        for i, item in enumerate(self.dead_letter_queue):
            if item.id == dlq_item_id:
                item_to_retry = item
                item_index = i
                break

        if not item_to_retry:
            logging.error(f"Dead letter queue item {dlq_item_id} not found")
            return False

        try:
            # Attempt to process the event again
            success = processor_func(item_to_retry.original_event)

            if success:
                # Remove from DLQ if processing succeeded
                del self.dead_letter_queue[item_index]
                logging.info(f"Successfully processed DLQ item {dlq_item_id}, removed from queue")

                # Publish event that DLQ item was successfully processed
                self._publish_dlq_resolution_event(dlq_item_id, item_to_retry.event_type, "success")

                return True
            else:
                # Update the item's retry count and schedule next retry
                item_to_retry.processing_attempts += 1

                if self.should_move_to_dead_letter_queue(item_to_retry.processing_attempts, item_to_retry.max_retries):
                    # Item remains in DLQ
                    item_to_retry.moved_to_dlq_at = datetime.utcnow()
                    item_to_retry.dlq_reason = "max_retries_exceeded_after_retry"

                    logging.warning(f"DLQ item {dlq_item_id} still failing after retry, remains in queue")

                    # Publish event that DLQ item failed again
                    self._publish_dlq_resolution_event(dlq_item_id, item_to_retry.event_type, "retry_failed")
                else:
                    # Update next retry time
                    item_to_retry.next_retry_at = self._calculate_next_retry_time(item_to_retry.processing_attempts)

                    logging.info(f"DLQ item {dlq_item_id} retry failed, scheduled for next attempt at {item_to_retry.next_retry_at}")

                    # Publish event that DLQ retry failed
                    self._publish_dlq_resolution_event(dlq_item_id, item_to_retry.event_type, "retry_scheduled")

                return False

        except Exception as e:
            logging.error(f"Error retrying DLQ item {dlq_item_id}: {e}")

            # Update the item's retry count
            item_to_retry.processing_attempts += 1

            if self.should_move_to_dead_letter_queue(item_to_retry.processing_attempts, item_to_retry.max_retries):
                # Item remains in DLQ
                item_to_retry.moved_to_dlq_at = datetime.utcnow()
                item_to_retry.dlq_reason = f"permanent_error_after_retry: {str(e)}"

                logging.error(f"DLQ item {dlq_item_id} has permanent error, remains in queue: {e}")

                # Publish event that DLQ item has permanent error
                self._publish_dlq_resolution_event(dlq_item_id, item_to_retry.event_type, "permanent_error")
            else:
                # Update next retry time
                item_to_retry.next_retry_at = self._calculate_next_retry_time(item_to_retry.processing_attempts)

                logging.info(f"DLQ item {dlq_item_id} retry failed with error, scheduled for next attempt at {item_to_retry.next_retry_at}")

                # Publish event that DLQ retry failed
                self._publish_dlq_resolution_event(dlq_item_id, item_to_retry.event_type, "retry_error_scheduled")

            return False

    def retry_all_dead_letter_items(self, processor_func: Callable, max_items: int = 10) -> Dict[str, int]:
        """
        Retry all items in the dead letter queue

        Args:
            processor_func: Function to process the events
            max_items: Maximum number of items to retry in this batch

        Returns:
            Dictionary with retry results
        """
        results = {
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "total_processed": 0
        }

        # Process up to max_items that are ready for retry
        items_to_retry = []
        current_time = datetime.utcnow()

        for item in self.dead_letter_queue:
            if len(items_to_retry) >= max_items:
                break

            # Only retry items that are ready (past their next_retry_at time)
            if not item.next_retry_at or item.next_retry_at <= current_time:
                items_to_retry.append(item)

        for item in items_to_retry:
            success = self.retry_dead_letter_item(item.id, processor_func)
            if success:
                results["successful"] += 1
            else:
                results["failed"] += 1
            results["total_processed"] += 1

        results["skipped"] = len([item for item in self.dead_letter_queue
                                  if item.next_retry_at and item.next_retry_at > current_time])

        logging.info(f"Processed {results['total_processed']} DLQ items: {results['successful']} successful, {results['failed']} failed")
        return results

    def remove_from_dead_letter_queue(self, dlq_item_id: str) -> bool:
        """
        Remove an item from the dead letter queue permanently

        Args:
            dlq_item_id: ID of the dead letter queue item to remove

        Returns:
            Boolean indicating if the removal was successful
        """
        for i, item in enumerate(self.dead_letter_queue):
            if item.id == dlq_item_id:
                del self.dead_letter_queue[i]
                logging.info(f"Removed item {dlq_item_id} from dead letter queue")
                return True

        logging.warning(f"Attempted to remove non-existent DLQ item {dlq_item_id}")
        return False

    def clear_dead_letter_queue(self) -> int:
        """
        Clear all items from the dead letter queue

        Returns:
            Number of items removed
        """
        count = len(self.dead_letter_queue)
        self.dead_letter_queue.clear()
        logging.info(f"Cleared dead letter queue, removed {count} items")
        return count

    def get_retryable_items(self) -> List[DeadLetterQueueItem]:
        """
        Get items that are ready for retry (next_retry_at is in the past or None)

        Returns:
            List of dead letter queue items ready for retry
        """
        current_time = datetime.utcnow()
        return [
            item for item in self.dead_letter_queue
            if not item.next_retry_at or item.next_retry_at <= current_time
        ]

    def get_stuck_items(self, hours_threshold: int = 24) -> List[DeadLetterQueueItem]:
        """
        Get items that have been in the DLQ for more than the specified hours

        Args:
            hours_threshold: Number of hours after which an item is considered stuck

        Returns:
            List of stuck dead letter queue items
        """
        threshold_time = datetime.utcnow() - timedelta(hours=hours_threshold)
        return [
            item for item in self.dead_letter_queue
            if item.moved_to_dlq_at and item.moved_to_dlq_at < threshold_time
        ]

    def analyze_dead_letter_queue(self) -> Dict[str, Any]:
        """
        Analyze the dead letter queue for patterns and insights

        Returns:
            Dictionary containing analysis of the dead letter queue
        """
        analysis = {
            "total_count": len(self.dead_letter_queue),
            "by_event_type": {},
            "by_source": {},
            "by_error_pattern": {},
            "retry_ready_count": len(self.get_retryable_items()),
            "stuck_items_count": len(self.get_stuck_items()),
            "average_processing_attempts": 0,
            "oldest_item_age_hours": 0,
            "newest_item_age_hours": 0,
            "analysis_timestamp": datetime.utcnow().isoformat()
        }

        if not self.dead_letter_queue:
            return analysis

        # Calculate aggregate metrics
        processing_attempts_sum = 0
        oldest_time = datetime.utcnow()
        newest_time = datetime.min

        for item in self.dead_letter_queue:
            # Count by event type
            event_type = item.event_type
            analysis["by_event_type"][event_type] = analysis["by_event_type"].get(event_type, 0) + 1

            # Count by source
            source = item.source
            analysis["by_source"][source] = analysis["by_source"].get(source, 0) + 1

            # Group by error pattern (first few words of error message)
            error_prefix = " ".join(item.error_message.split()[:3])  # First 3 words
            analysis["by_error_pattern"][error_prefix] = analysis["by_error_pattern"].get(error_prefix, 0) + 1

            # Aggregate processing attempts
            processing_attempts_sum += item.processing_attempts

            # Track oldest and newest times
            if item.moved_to_dlq_at and item.moved_to_dlq_at < oldest_time:
                oldest_time = item.moved_to_dlq_at
            if item.moved_to_dlq_at and item.moved_to_dlq_at > newest_time:
                newest_time = item.moved_to_dlq_at

        analysis["average_processing_attempts"] = processing_attempts_sum / len(self.dead_letter_queue) if self.dead_letter_queue else 0

        if oldest_time != datetime.utcnow():
            analysis["oldest_item_age_hours"] = (datetime.utcnow() - oldest_time).total_seconds() / 3600
        if newest_time != datetime.min:
            analysis["newest_item_age_hours"] = (datetime.utcnow() - newest_time).total_seconds() / 3600

        return analysis

    def _publish_dlq_resolution_event(self, dlq_item_id: str, event_type: str, resolution_status: str):
        """
        Publish an event when a dead letter queue item is resolved

        Args:
            dlq_item_id: ID of the dead letter queue item
            event_type: Type of the original event
            resolution_status: Status of the resolution (success, retry_failed, permanent_error, etc.)
        """
        # In a real implementation, this would publish an event to the event bus
        # For this example, we'll just log the event
        event_data = {
            "event_type": "dead_letter_queue_resolution",
            "dlq_item_id": dlq_item_id,
            "original_event_type": event_type,
            "resolution_status": resolution_status,
            "timestamp": datetime.utcnow().isoformat()
        }

        logging.info(f"DLQ resolution event: {json.dumps(event_data)}")

    async def process_dead_letter_queue_background(self, processor_func: Callable, interval_minutes: int = 5):
        """
        Background task to periodically process the dead letter queue

        Args:
            processor_func: Function to process the events
            interval_minutes: Interval between processing runs
        """
        while True:
            try:
                # Process retryable items
                results = self.retry_all_dead_letter_items(processor_func)

                logging.info(f"Background DLQ processing completed: {results}")

                # Sleep for the specified interval
                await asyncio.sleep(interval_minutes * 60)

            except Exception as e:
                logging.error(f"Error in background DLQ processing: {e}")
                # Sleep for a shorter interval on error to avoid tight loop
                await asyncio.sleep(60)

    def set_retry_strategy(self, strategy: RetryStrategy, custom_intervals: Optional[List[int]] = None):
        """
        Set the retry strategy for the dead letter queue service

        Args:
            strategy: The retry strategy to use
            custom_intervals: Custom intervals for backoff strategies (in minutes)
        """
        self.retry_strategy = strategy
        if custom_intervals:
            self.retry_intervals = custom_intervals

    def get_dlq_items_for_manual_review(self, limit: int = 10) -> List[DeadLetterQueueItem]:
        """
        Get dead letter queue items that might need manual review
        Typically these are items that have failed many times or have been in the queue for a long time

        Args:
            limit: Maximum number of items to return

        Returns:
            List of dead letter queue items for manual review
        """
        # Sort items by processing attempts (descending) and age (descending)
        sorted_items = sorted(
            self.dead_letter_queue,
            key=lambda x: (x.processing_attempts, (datetime.utcnow() - x.moved_to_dlq_at).total_seconds() if x.moved_to_dlq_at else 0),
            reverse=True
        )

        return sorted_items[:limit]


class EventProcessingMonitor:
    """
    Monitor class to track event processing and identify when events should go to DLQ
    """

    def __init__(self, dlq_service: DeadLetterQueueService):
        self.dlq_service = dlq_service
        self.processing_stats = {}

    def record_event_processing_failure(self, event: Dict[str, Any], error: str, source: str = "unknown") -> bool:
        """
        Record that an event processing failed and determine if it should go to DLQ

        Args:
            event: The event that failed to process
            error: The error that occurred
            source: Source identifier for the event

        Returns:
            Boolean indicating if the event was moved to DLQ
        """
        event_id = event.get("id", str(uuid.uuid4()))

        # Update processing stats for this event
        if event_id not in self.processing_stats:
            self.processing_stats[event_id] = {
                "event": event,
                "failure_count": 0,
                "first_failure": datetime.utcnow(),
                "last_failure": datetime.utcnow(),
                "errors": []
            }

        self.processing_stats[event_id]["failure_count"] += 1
        self.processing_stats[event_id]["last_failure"] = datetime.utcnow()
        self.processing_stats[event_id]["errors"].append({
            "error": error,
            "timestamp": datetime.utcnow().isoformat()
        })

        # Check if we've exceeded max retries
        if self.processing_stats[event_id]["failure_count"] >= self.dlq_service.max_retries:
            # Move to dead letter queue
            dlq_id = self.dlq_service.add_to_dead_letter_queue(event, error, source)
            logging.info(f"Event {event_id} moved to dead letter queue after {self.dlq_service.max_retries} failures")

            # Clean up stats
            del self.processing_stats[event_id]

            return True
        else:
            logging.info(f"Event {event_id} failed, attempt {self.processing_stats[event_id]['failure_count']}/{self.dlq_service.max_retries}")
            return False

    def record_event_processing_success(self, event_id: str):
        """
        Record that an event was successfully processed

        Args:
            event_id: The ID of the event that was processed successfully
        """
        if event_id in self.processing_stats:
            del self.processing_stats[event_id]
            logging.info(f"Successfully processed event {event_id}, removed from monitoring")

    def get_processing_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about event processing

        Returns:
            Dictionary containing processing statistics
        """
        total_events_monitored = len(self.processing_stats)
        failing_events = sum(1 for stats in self.processing_stats.values() if stats["failure_count"] > 0)
        retry_ready = sum(1 for stats in self.processing_stats.values()
                         if stats["failure_count"] > 0 and stats["failure_count"] < self.dlq_service.max_retries)

        return {
            "total_events_monitored": total_events_monitored,
            "failing_events": failing_events,
            "retry_ready": retry_ready,
            "dlq_queue_size": self.dlq_service.get_dead_letter_queue_count(),
            "timestamp": datetime.utcnow().isoformat()
        }

    def get_problematic_events(self, min_failures: int = 2) -> List[Dict[str, Any]]:
        """
        Get events that are experiencing problems (have failed multiple times)

        Args:
            min_failures: Minimum number of failures to consider an event problematic

        Returns:
            List of problematic events with their failure statistics
        """
        problematic = []

        for event_id, stats in self.processing_stats.items():
            if stats["failure_count"] >= min_failures:
                problematic.append({
                    "event_id": event_id,
                    "event": stats["event"],
                    "failure_count": stats["failure_count"],
                    "first_failure": stats["first_failure"].isoformat(),
                    "last_failure": stats["last_failure"].isoformat(),
                    "latest_error": stats["errors"][-1]["error"] if stats["errors"] else "No error recorded"
                })

        return problematic


# Global instance for easy access
dead_letter_queue_service = DeadLetterQueueService(Session())
event_processing_monitor = EventProcessingMonitor(dead_letter_queue_service)


def add_event_to_dead_letter_queue(event: Dict[str, Any], error: str, source: str = "unknown") -> str:
    """
    Convenience function to add an event to the dead letter queue
    """
    return dead_letter_queue_service.add_to_dead_letter_queue(event, error, source)


def get_dead_letter_queue_items(limit: int = 50, offset: int = 0) -> List[DeadLetterQueueItem]:
    """
    Convenience function to get items from the dead letter queue
    """
    return dead_letter_queue_service.get_dead_letter_queue_items(limit, offset)


def get_dead_letter_queue_count() -> int:
    """
    Convenience function to get the count of items in the dead letter queue
    """
    return dead_letter_queue_service.get_dead_letter_queue_count()


def retry_dlq_item(dlq_item_id: str, processor_func: Callable) -> bool:
    """
    Convenience function to retry a specific dead letter queue item
    """
    return dead_letter_queue_service.retry_dead_letter_item(dlq_item_id, processor_func)


def retry_all_dlq_items(processor_func: Callable, max_items: int = 10) -> Dict[str, int]:
    """
    Convenience function to retry all dead letter queue items
    """
    return dead_letter_queue_service.retry_all_dead_letter_items(processor_func, max_items)


def remove_dlq_item(dlq_item_id: str) -> bool:
    """
    Convenience function to remove an item from the dead letter queue
    """
    return dead_letter_queue_service.remove_from_dead_letter_queue(dlq_item_id)


def clear_dead_letter_queue() -> int:
    """
    Convenience function to clear all items from the dead letter queue
    """
    return dead_letter_queue_service.clear_dead_letter_queue()


def analyze_dlq() -> Dict[str, Any]:
    """
    Convenience function to analyze the dead letter queue
    """
    return dead_letter_queue_service.analyze_dead_letter_queue()


def record_event_failure(event: Dict[str, Any], error: str, source: str = "unknown") -> bool:
    """
    Convenience function to record an event processing failure
    """
    return event_processing_monitor.record_event_processing_failure(event, error, source)


def record_event_success(event_id: str):
    """
    Convenience function to record an event processing success
    """
    event_processing_monitor.record_event_processing_success(event_id)


def get_processing_stats() -> Dict[str, Any]:
    """
    Convenience function to get event processing statistics
    """
    return event_processing_monitor.get_processing_statistics()


def get_problematic_events(min_failures: int = 2) -> List[Dict[str, Any]]:
    """
    Convenience function to get problematic events
    """
    return event_processing_monitor.get_problematic_events(min_failures)