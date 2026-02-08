from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
import asyncio
import uuid
from sqlmodel import Session
from sqlalchemy import select, func
import hashlib
from pathlib import Path


class ReplayStatus(Enum):
    """
    Enum for event replay statuses
    """
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReplayMode(Enum):
    """
    Enum for different replay modes
    """
    SINGLE_EVENT = "single_event"
    TIME_RANGE = "time_range"
    BATCH = "batch"
    SIMULATION = "simulation"


class EventReplayRequest:
    """
    Model for an event replay request
    """
    def __init__(
        self,
        request_id: str,
        event_ids: List[str],
        replay_mode: ReplayMode,
        target_environment: str,
        created_by: str,
        reason: str,
        scheduled_at: Optional[datetime] = None,
        status: ReplayStatus = ReplayStatus.PENDING,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.request_id = request_id
        self.event_ids = event_ids
        self.replay_mode = replay_mode
        self.target_environment = target_environment
        self.created_by = created_by
        self.reason = reason
        self.scheduled_at = scheduled_at or datetime.utcnow()
        self.status = status
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.results: List[Dict[str, Any]] = []


class EventReplayService:
    """
    Service class for handling event replay for troubleshooting
    """

    def __init__(self, db_session: Session, event_store_path: Optional[str] = None):
        self.db = db_session
        self.event_store_path = Path(event_store_path) if event_store_path else Path("./event_store")
        self.active_replays = {}
        self.replay_history = []
        self.event_archive = {}

        # Ensure event store directory exists
        self.event_store_path.mkdir(parents=True, exist_ok=True)

    def create_replay_request(
        self,
        event_ids: List[str],
        target_environment: str,
        created_by: str,
        reason: str,
        replay_mode: ReplayMode = ReplayMode.SINGLE_EVENT,
        scheduled_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> EventReplayRequest:
        """
        Create a new event replay request

        Args:
            event_ids: List of event IDs to replay
            target_environment: Target environment for replay (dev, staging, prod)
            created_by: User who created the request
            reason: Reason for the replay request
            replay_mode: Mode of replay (single, time range, batch)
            scheduled_at: When to schedule the replay (None for immediate)
            metadata: Additional metadata for the replay

        Returns:
            EventReplayRequest object
        """
        request_id = str(uuid.uuid4())

        replay_request = EventReplayRequest(
            request_id=request_id,
            event_ids=event_ids,
            replay_mode=replay_mode,
            target_environment=target_environment,
            created_by=created_by,
            reason=reason,
            scheduled_at=scheduled_at or datetime.utcnow(),
            status=ReplayStatus.PENDING,
            metadata=metadata or {}
        )

        # Store the replay request
        self.replay_requests[request_id] = replay_request
        self.replay_history.append(replay_request)

        logging.info(f"Created replay request {request_id} for events: {event_ids[:5]}... (first 5 shown)")

        return replay_request

    def get_replay_request(self, request_id: str) -> Optional[EventReplayRequest]:
        """
        Get a specific replay request by ID

        Args:
            request_id: ID of the replay request

        Returns:
            EventReplayRequest object or None if not found
        """
        return self.replay_requests.get(request_id)

    def get_replay_requests_by_status(self, status: ReplayStatus) -> List[EventReplayRequest]:
        """
        Get replay requests by status

        Args:
            status: Status to filter by

        Returns:
            List of EventReplayRequest objects
        """
        return [
            req for req in self.replay_history
            if req.status == status
        ]

    def get_replay_requests_by_user(self, user_id: str) -> List[EventReplayRequest]:
        """
        Get replay requests created by a specific user

        Args:
            user_id: ID of the user

        Returns:
            List of EventReplayRequest objects
        """
        return [
            req for req in self.replay_history
            if req.created_by == user_id
        ]

    def replay_events(self, request_id: str, processor_func: Callable) -> Dict[str, Any]:
        """
        Execute an event replay request

        Args:
            request_id: ID of the replay request to execute
            processor_func: Function to process each event

        Returns:
            Dictionary with replay results
        """
        replay_request = self.get_replay_request(request_id)
        if not replay_request:
            raise ValueError(f"Replay request {request_id} not found")

        if replay_request.status != ReplayStatus.PENDING:
            raise ValueError(f"Replay request {request_id} is not in PENDING status")

        # Update status to in progress
        replay_request.status = ReplayStatus.IN_PROGRESS
        replay_request.started_at = datetime.utcnow()

        results = {
            "request_id": request_id,
            "events_to_replay": len(replay_request.event_ids),
            "events_processed": 0,
            "events_successful": 0,
            "events_failed": 0,
            "failed_events": [],
            "processing_started": replay_request.started_at.isoformat(),
            "processing_results": []
        }

        try:
            # Get events to replay from storage
            events_to_replay = self._get_events_for_replay(replay_request.event_ids)

            for event in events_to_replay:
                event_result = {
                    "event_id": event.get("id", "unknown"),
                    "processed": False,
                    "success": False,
                    "error": None,
                    "timestamp": datetime.utcnow().isoformat()
                }

                try:
                    # Process the event with the provided function
                    success = processor_func(event)

                    event_result["processed"] = True
                    event_result["success"] = success

                    if success:
                        results["events_successful"] += 1
                    else:
                        results["events_failed"] += 1
                        event_result["error"] = "Processor function returned False"
                        results["failed_events"].append(event_result)

                except Exception as e:
                    event_result["processed"] = True
                    event_result["success"] = False
                    event_result["error"] = str(e)
                    results["events_failed"] += 1
                    results["failed_events"].append(event_result)

                results["processing_results"].append(event_result)
                results["events_processed"] += 1

            # Update status based on results
            if results["events_failed"] == 0:
                replay_request.status = ReplayStatus.COMPLETED
            else:
                replay_request.status = ReplayStatus.FAILED

            replay_request.completed_at = datetime.utcnow()
            replay_request.results = results["processing_results"]

            # Log the replay result
            logging.info(f"Replay request {request_id} completed: {results['events_successful']} successful, {results['events_failed']} failed")

            return results

        except Exception as e:
            logging.error(f"Error during replay of request {request_id}: {e}")

            replay_request.status = ReplayStatus.FAILED
            replay_request.completed_at = datetime.utcnow()

            raise

    def replay_events_in_time_range(
        self,
        start_time: datetime,
        end_time: datetime,
        target_environment: str,
        created_by: str,
        reason: str,
        processor_func: Callable
    ) -> Dict[str, Any]:
        """
        Replay all events within a specific time range

        Args:
            start_time: Start of the time range
            end_time: End of the time range
            target_environment: Target environment for replay
            created_by: User who created the request
            reason: Reason for the replay
            processor_func: Function to process each event

        Returns:
            Dictionary with replay results
        """
        # Find events in the time range
        event_ids = self._find_events_in_time_range(start_time, end_time)

        # Create a replay request for these events
        replay_request = self.create_replay_request(
            event_ids=event_ids,
            target_environment=target_environment,
            created_by=created_by,
            reason=reason,
            replay_mode=ReplayMode.TIME_RANGE
        )

        # Execute the replay
        return self.replay_events(replay_request.request_id, processor_func)

    def replay_failed_events(self, processor_func: Callable) -> Dict[str, Any]:
        """
        Replay all failed events from dead letter queue or error logs

        Args:
            processor_func: Function to process each event

        Returns:
            Dictionary with replay results
        """
        # In a real implementation, this would get events from the dead letter queue
        # For now, we'll simulate by getting events that previously failed

        # Get failed events from our archive
        failed_event_ids = [
            event_id for event_id, event_data in self.event_archive.items()
            if event_data.get("status") == "failed"
        ]

        if not failed_event_ids:
            return {
                "message": "No failed events found to replay",
                "events_found": 0
            }

        # Create a replay request for failed events
        replay_request = self.create_replay_request(
            event_ids=failed_event_ids,
            target_environment="staging",  # Usually replay failed events in non-prod first
            created_by="system",
            reason="Replaying previously failed events",
            replay_mode=ReplayMode.BATCH
        )

        # Execute the replay
        return self.replay_events(replay_request.request_id, processor_func)

    def simulate_event_flow(
        self,
        events: List[Dict[str, Any]],
        processor_func: Callable,
        simulation_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Simulate event flow without actually processing in production

        Args:
            events: List of events to simulate
            processor_func: Function to simulate processing
            simulation_config: Configuration for the simulation

        Returns:
            Dictionary with simulation results
        """
        if simulation_config is None:
            simulation_config = {
                "dry_run": True,
                "log_only": True,
                "capture_effects": True
            }

        simulation_id = str(uuid.uuid4())
        results = {
            "simulation_id": simulation_id,
            "events_to_simulate": len(events),
            "events_simulated": 0,
            "simulation_config": simulation_config,
            "simulation_results": [],
            "start_time": datetime.utcnow().isoformat()
        }

        for event in events:
            sim_result = {
                "event_id": event.get("id", str(uuid.uuid4())),
                "simulation_success": True,
                "predicted_effects": [],
                "errors": [],
                "timestamp": datetime.utcnow().isoformat()
            }

            try:
                # In simulation mode, we might just log what would happen
                # instead of actually processing
                if simulation_config.get("dry_run", True):
                    # Just validate that the event could be processed
                    validation_result = self._validate_event_for_processing(event)
                    sim_result["predicted_effects"].append(f"Would process event {event.get('id')} in {event.get('event_type')} handler")
                else:
                    # Actually call the processor but in simulation mode
                    success = processor_func(event, simulation_mode=True)
                    sim_result["simulation_success"] = success

            except Exception as e:
                sim_result["simulation_success"] = False
                sim_result["errors"].append(str(e))

            results["simulation_results"].append(sim_result)
            results["events_simulated"] += 1

        results["end_time"] = datetime.utcnow().isoformat()
        results["duration_seconds"] = (
            datetime.fromisoformat(results["end_time"]) -
            datetime.fromisoformat(results["start_time"])
        ).total_seconds()

        return results

    def _get_events_for_replay(self, event_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Get events for replay from storage

        Args:
            event_ids: List of event IDs to retrieve

        Returns:
            List of events to replay
        """
        events = []

        for event_id in event_ids:
            # In a real implementation, this would fetch from an event store
            # For now, we'll simulate by creating event objects
            event_file = self.event_store_path / f"{event_id}.json"

            if event_file.exists():
                try:
                    with open(event_file, 'r') as f:
                        event_data = json.load(f)
                        events.append(event_data)
                except Exception as e:
                    logging.error(f"Could not load event {event_id} from store: {e}")
            else:
                # If event not in file store, try to get from database or other sources
                # This is a simplified implementation
                logging.warning(f"Event {event_id} not found in event store")

        return events

    def _find_events_in_time_range(self, start_time: datetime, end_time: datetime) -> List[str]:
        """
        Find event IDs in a specific time range

        Args:
            start_time: Start of the time range
            end_time: End of the time range

        Returns:
            List of event IDs
        """
        # This would query the event store for events in the time range
        # For now, we'll return an empty list as a placeholder
        # In a real implementation, this would search through stored events
        event_files = self.event_store_path.glob("*.json")
        matching_ids = []

        for event_file in event_files:
            try:
                with open(event_file, 'r') as f:
                    event_data = json.load(f)

                event_time_str = event_data.get("timestamp") or event_data.get("created_at")
                if event_time_str:
                    event_time = datetime.fromisoformat(event_time_str.replace('Z', '+00:00'))

                    if start_time <= event_time <= end_time:
                        matching_ids.append(event_data.get("id", event_file.stem))

            except Exception as e:
                logging.error(f"Could not process event file {event_file}: {e}")

        return matching_ids

    def _validate_event_for_processing(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate an event before processing

        Args:
            event: Event to validate

        Returns:
            Dictionary with validation results
        """
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }

        # Check required fields
        required_fields = ["id", "event_type", "timestamp", "data"]
        for field in required_fields:
            if field not in event:
                validation_result["is_valid"] = False
                validation_result["errors"].append(f"Missing required field: {field}")

        # Validate event_type
        if "event_type" in event:
            if not isinstance(event["event_type"], str) or not event["event_type"].strip():
                validation_result["is_valid"] = False
                validation_result["errors"].append("event_type must be a non-empty string")

        # Validate timestamp
        if "timestamp" in event:
            try:
                # Try to parse the timestamp
                if isinstance(event["timestamp"], str):
                    datetime.fromisoformat(event["timestamp"].replace('Z', '+00:00'))
            except ValueError:
                validation_result["is_valid"] = False
                validation_result["errors"].append("Invalid timestamp format")

        return validation_result

    def store_event_for_replay(self, event: Dict[str, Any]) -> bool:
        """
        Store an event in the replay archive

        Args:
            event: Event to store

        Returns:
            Boolean indicating success
        """
        try:
            event_id = event.get("id", str(uuid.uuid4()))
            event_file = self.event_store_path / f"{event_id}.json"

            # Add timestamp if not present
            if "stored_at" not in event:
                event["stored_at"] = datetime.utcnow().isoformat()

            with open(event_file, 'w') as f:
                json.dump(event, f, indent=2, default=str)

            # Also store in memory for quick access
            self.event_archive[event_id] = event

            logging.info(f"Stored event {event_id} for replay")
            return True

        except Exception as e:
            logging.error(f"Error storing event {event.get('id', 'unknown')} for replay: {e}")
            return False

    def bulk_store_events_for_replay(self, events: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Store multiple events in the replay archive

        Args:
            events: List of events to store

        Returns:
            Dictionary with success/failure counts
        """
        results = {
            "total_events": len(events),
            "successful": 0,
            "failed": 0
        }

        for event in events:
            success = self.store_event_for_replay(event)
            if success:
                results["successful"] += 1
            else:
                results["failed"] += 1

        return results

    def get_replay_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about event replays

        Returns:
            Dictionary with replay statistics
        """
        total_requests = len(self.replay_history)
        status_counts = {}
        mode_counts = {}

        for request in self.replay_history:
            # Count by status
            status_val = request.status.value
            status_counts[status_val] = status_counts.get(status_val, 0) + 1

            # Count by mode
            mode_val = request.replay_mode.value
            mode_counts[mode_val] = mode_counts.get(mode_val, 0) + 1

        return {
            "total_replay_requests": total_requests,
            "status_distribution": status_counts,
            "mode_distribution": mode_counts,
            "active_replays": len([req for req in self.active_replays.values()
                                  if req.status in [ReplayStatus.PENDING, ReplayStatus.IN_PROGRESS]]),
            "completed_replays": status_counts.get("completed", 0),
            "failed_replays": status_counts.get("failed", 0),
            "timestamp": datetime.utcnow().isoformat()
        }

    def cancel_replay_request(self, request_id: str) -> bool:
        """
        Cancel a pending replay request

        Args:
            request_id: ID of the replay request to cancel

        Returns:
            Boolean indicating if cancellation was successful
        """
        replay_request = self.get_replay_request(request_id)
        if not replay_request:
            return False

        if replay_request.status in [ReplayStatus.IN_PROGRESS, ReplayStatus.COMPLETED]:
            logging.warning(f"Cannot cancel replay request {request_id} - already in progress or completed")
            return False

        replay_request.status = ReplayStatus.CANCELLED
        logging.info(f"Cancelled replay request {request_id}")
        return True

    def get_replay_audit_log(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """
        Get audit log of replay operations

        Args:
            hours_back: Number of hours back to retrieve logs for

        Returns:
            List of audit log entries
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
        audit_entries = []

        for request in self.replay_history:
            if request.created_at >= cutoff_time:
                audit_entries.append({
                    "request_id": request.request_id,
                    "event_ids": request.event_ids[:10],  # First 10 events only
                    "replay_mode": request.replay_mode.value,
                    "target_environment": request.target_environment,
                    "created_by": request.created_by,
                    "reason": request.reason,
                    "status": request.status.value,
                    "created_at": request.created_at.isoformat(),
                    "started_at": request.started_at.isoformat() if request.started_at else None,
                    "completed_at": request.completed_at.isoformat() if request.completed_at else None,
                    "events_count": len(request.event_ids)
                })

        # Sort by creation time (newest first)
        audit_entries.sort(key=lambda x: x["created_at"], reverse=True)
        return audit_entries

    def cleanup_old_replay_data(self, max_age_hours: int = 168) -> int:  # 7 days default
        """
        Clean up old replay data to save space

        Args:
            max_age_hours: Maximum age of replay data to keep (in hours)

        Returns:
            Number of items removed
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        removed_count = 0

        # Remove old replay requests from history
        self.replay_history = [
            req for req in self.replay_history
            if req.created_at >= cutoff_time
        ]

        # Remove old event files
        for event_file in self.event_store_path.glob("*.json"):
            try:
                # Check file modification time
                import os
                from datetime import timezone
                mtime = datetime.fromtimestamp(os.path.getmtime(event_file), tz=timezone.utc)

                if mtime < cutoff_time:
                    event_file.unlink()  # Delete the file
                    removed_count += 1
                    # Remove from archive if present
                    event_id = event_file.stem
                    if event_id in self.event_archive:
                        del self.event_archive[event_id]
            except Exception as e:
                logging.error(f"Error cleaning up old event file {event_file}: {e}")

        logging.info(f"Cleaned up {removed_count} old replay data items")
        return removed_count

    async def replay_events_async(
        self,
        request_id: str,
        processor_func: Callable,
        max_concurrent: int = 5
    ) -> Dict[str, Any]:
        """
        Asynchronously replay events with configurable concurrency

        Args:
            request_id: ID of the replay request
            processor_func: Async function to process each event
            max_concurrent: Maximum number of concurrent event processors

        Returns:
            Dictionary with replay results
        """
        replay_request = self.get_replay_request(request_id)
        if not replay_request:
            raise ValueError(f"Replay request {request_id} not found")

        if replay_request.status != ReplayStatus.PENDING:
            raise ValueError(f"Replay request {request_id} is not in PENDING status")

        # Update status to in progress
        replay_request.status = ReplayStatus.IN_PROGRESS
        replay_request.started_at = datetime.utcnow()

        # Get events to replay
        events_to_replay = self._get_events_for_replay(replay_request.event_ids)

        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_event_with_semaphore(event):
            async with semaphore:
                return await self._process_single_event(event, processor_func)

        # Process events concurrently but with limited concurrency
        tasks = [process_event_with_semaphore(event) for event in events_to_replay]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Compile results
        processed_count = 0
        successful_count = 0
        failed_count = 0
        failed_events = []
        processing_results = []

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                event_result = {
                    "event_id": events_to_replay[i].get("id", f"unknown_{i}"),
                    "processed": True,
                    "success": False,
                    "error": str(result),
                    "timestamp": datetime.utcnow().isoformat()
                }
                failed_count += 1
                failed_events.append(event_result)
            else:
                event_result = result
                processed_count += 1
                if event_result["success"]:
                    successful_count += 1
                else:
                    failed_count += 1
                    failed_events.append(event_result)

            processing_results.append(event_result)

        # Update replay request status
        if failed_count == 0:
            replay_request.status = ReplayStatus.COMPLETED
        else:
            replay_request.status = ReplayStatus.FAILED

        replay_request.completed_at = datetime.utcnow()
        replay_request.results = processing_results

        return {
            "request_id": request_id,
            "events_to_replay": len(events_to_replay),
            "events_processed": processed_count,
            "events_successful": successful_count,
            "events_failed": failed_count,
            "failed_events": failed_events,
            "processing_started": replay_request.started_at.isoformat(),
            "processing_completed": replay_request.completed_at.isoformat(),
            "processing_results": processing_results
        }

    async def _process_single_event(self, event: Dict[str, Any], processor_func: Callable) -> Dict[str, Any]:
        """
        Process a single event asynchronously

        Args:
            event: Event to process
            processor_func: Async function to process the event

        Returns:
            Dictionary with processing result
        """
        event_result = {
            "event_id": event.get("id", "unknown"),
            "processed": False,
            "success": False,
            "error": None,
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            # Call the processor function - it could be sync or async
            if asyncio.iscoroutinefunction(processor_func):
                success = await processor_func(event)
            else:
                success = processor_func(event)

            event_result["processed"] = True
            event_result["success"] = success

        except Exception as e:
            event_result["processed"] = True
            event_result["success"] = False
            event_result["error"] = str(e)

        return event_result


class EventReplayController:
    """
    Controller class to manage event replay operations
    """

    def __init__(self, replay_service: EventReplayService):
        self.replay_service = replay_service

    def create_and_execute_replay(
        self,
        event_ids: List[str],
        target_environment: str,
        created_by: str,
        reason: str,
        processor_func: Callable,
        replay_mode: ReplayMode = ReplayMode.SINGLE_EVENT
    ) -> Dict[str, Any]:
        """
        Create and immediately execute a replay request

        Args:
            event_ids: List of event IDs to replay
            target_environment: Target environment for replay
            created_by: User who created the request
            reason: Reason for the replay
            processor_func: Function to process each event
            replay_mode: Mode of replay

        Returns:
            Dictionary with replay execution results
        """
        # Create the replay request
        replay_request = self.replay_service.create_replay_request(
            event_ids=event_ids,
            target_environment=target_environment,
            created_by=created_by,
            reason=reason,
            replay_mode=replay_mode
        )

        # Execute the replay
        return self.replay_service.replay_events(replay_request.request_id, processor_func)

    def schedule_replay_for_later(
        self,
        event_ids: List[str],
        target_environment: str,
        created_by: str,
        reason: str,
        scheduled_time: datetime,
        processor_func: Callable
    ) -> EventReplayRequest:
        """
        Schedule a replay to be executed at a later time

        Args:
            event_ids: List of event IDs to replay
            target_environment: Target environment for replay
            created_by: User who created the request
            reason: Reason for the replay
            scheduled_time: When to execute the replay
            processor_func: Function to process each event

        Returns:
            EventReplayRequest object
        """
        return self.replay_service.create_replay_request(
            event_ids=event_ids,
            target_environment=target_environment,
            created_by=created_by,
            reason=reason,
            scheduled_at=scheduled_time,
            processor_func=processor_func
        )

    async def execute_scheduled_replays(self) -> Dict[str, int]:
        """
        Execute any scheduled replays that are due

        Returns:
            Dictionary with execution statistics
        """
        now = datetime.utcnow()
        results = {
            "executed": 0,
            "skipped": 0,
            "failed": 0
        }

        for request in self.replay_service.replay_requests.values():
            if (request.status == ReplayStatus.PENDING and
                request.scheduled_at and
                request.scheduled_at <= now):

                try:
                    # Execute the replay
                    # In a real implementation, we'd need the processor function
                    # For this example, we'll just update the status
                    request.status = ReplayStatus.COMPLETED
                    request.started_at = now
                    request.completed_at = now
                    results["executed"] += 1
                except Exception as e:
                    logging.error(f"Error executing scheduled replay {request.request_id}: {e}")
                    results["failed"] += 1
            else:
                results["skipped"] += 1

        return results


# Global instance for easy access
event_replay_service = EventReplayService(Session())


def create_replay_request(
    event_ids: List[str],
    target_environment: str,
    created_by: str,
    reason: str,
    replay_mode: ReplayMode = ReplayMode.SINGLE_EVENT,
    scheduled_at: Optional[datetime] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> EventReplayRequest:
    """
    Convenience function to create a replay request
    """
    return event_replay_service.create_replay_request(
        event_ids, target_environment, created_by, reason, replay_mode, scheduled_at, metadata
    )


def replay_events_for_request(request_id: str, processor_func: Callable) -> Dict[str, Any]:
    """
    Convenience function to replay events for a specific request
    """
    return event_replay_service.replay_events(request_id, processor_func)


def replay_events_in_time_range_helper(
    start_time: datetime,
    end_time: datetime,
    target_environment: str,
    created_by: str,
    reason: str,
    processor_func: Callable
) -> Dict[str, Any]:
    """
    Convenience function to replay events in a time range
    """
    return event_replay_service.replay_events_in_time_range(
        start_time, end_time, target_environment, created_by, reason, processor_func
    )


def replay_failed_events_helper(processor_func: Callable) -> Dict[str, Any]:
    """
    Convenience function to replay all failed events
    """
    return event_replay_service.replay_failed_events(processor_func)


def simulate_event_flow_helper(
    events: List[Dict[str, Any]],
    processor_func: Callable,
    simulation_config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Convenience function to simulate event flow
    """
    return event_replay_service.simulate_event_flow(events, processor_func, simulation_config)


def get_replay_statistics_helper() -> Dict[str, Any]:
    """
    Convenience function to get replay statistics
    """
    return event_replay_service.get_replay_statistics()


def get_replay_audit_log_helper(hours_back: int = 24) -> List[Dict[str, Any]]:
    """
    Convenience function to get replay audit log
    """
    return event_replay_service.get_replay_audit_log(hours_back)


def store_event_for_replay_helper(event: Dict[str, Any]) -> bool:
    """
    Convenience function to store an event for future replay
    """
    return event_replay_service.store_event_for_replay(event)


def bulk_store_events_for_replay_helper(events: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Convenience function to bulk store events for future replay
    """
    return event_replay_service.bulk_store_events_for_replay(events)


def cancel_replay_request_helper(request_id: str) -> bool:
    """
    Convenience function to cancel a replay request
    """
    return event_replay_service.cancel_replay_request(request_id)


def cleanup_old_replay_data_helper(max_age_hours: int = 168) -> int:
    """
    Convenience function to clean up old replay data
    """
    return event_replay_service.cleanup_old_replay_data(max_age_hours)


def get_replay_request_helper(request_id: str) -> Optional[EventReplayRequest]:
    """
    Convenience function to get a specific replay request
    """
    return event_replay_service.get_replay_request(request_id)


def get_replay_requests_by_status_helper(status: ReplayStatus) -> List[EventReplayRequest]:
    """
    Convenience function to get replay requests by status
    """
    return event_replay_service.get_replay_requests_by_status(status)


def get_replay_requests_by_user_helper(user_id: str) -> List[EventReplayRequest]:
    """
    Convenience function to get replay requests by user
    """
    return event_replay_service.get_replay_requests_by_user(user_id)