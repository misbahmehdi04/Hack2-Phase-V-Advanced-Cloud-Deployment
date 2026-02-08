import asyncio
import json
from typing import Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

try:
    from kafka import KafkaConsumer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logger.warning("Kafka library not available. Consumer will not function.")

from .recurring_task_service import RecurringTaskGenerationService
from ..database import SessionLocal
from ..models.task_models import Task, RecurringTask
from .recurring_task_events import publish_recurring_task_instance_generated_event


class RecurringTaskEventConsumer:
    """
    Service class to consume recurring task events and generate instances
    """
    def __init__(self, bootstrap_servers: str = "localhost:9092", group_id: str = "recurring-task-group"):
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.consumer = None

        if KAFKA_AVAILABLE:
            try:
                self.consumer = KafkaConsumer(
                    'recurring-task-events',
                    bootstrap_servers=[bootstrap_servers],
                    group_id=group_id,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    auto_offset_reset='earliest'
                )
            except Exception as e:
                logger.error(f"Failed to connect to Kafka: {e}")
                self.consumer = None
        else:
            logger.info("Kafka not available - using simulated consumer")

    def consume_events(self):
        """
        Consume events from the recurring task topic
        """
        if not self.consumer:
            logger.warning("No Kafka consumer available, using simulated processing")
            return

        logger.info("Starting to consume recurring task events...")

        for message in self.consumer:
            try:
                event_data = message.value
                logger.info(f"Received event: {event_data}")

                # Process the event based on its type
                event_type = event_data.get("event_type")

                if event_type == "recurring_task_next_scheduled":
                    self._handle_recurring_task_next_scheduled(event_data)
                elif event_type == "recurring_task_created":
                    self._handle_recurring_task_created(event_data)
                elif event_type == "recurring_task_updated":
                    self._handle_recurring_task_updated(event_data)
                else:
                    logger.warning(f"Unknown event type: {event_type}")

            except Exception as e:
                logger.error(f"Error processing message: {e}")
                # In a real implementation, you might want to send to a dead letter queue
                continue

    def _handle_recurring_task_next_scheduled(self, event_data: Dict[str, Any]):
        """
        Handle the recurring task next scheduled event
        """
        try:
            recurring_task_id = int(event_data["recurring_task_id"])
            user_id = event_data["user_id"]

            # Get the recurring task from the database
            db = SessionLocal()
            try:
                recurring_task = db.query(RecurringTask).filter(RecurringTask.id == recurring_task_id).first()

                if not recurring_task:
                    logger.error(f"Recurring task {recurring_task_id} not found")
                    return

                # Generate the next instance if needed
                service = RecurringTaskGenerationService(db)

                # Check if the next occurrence is due
                if recurring_task.next_occurrence and recurring_task.next_occurrence <= datetime.utcnow():
                    instances = service._generate_instances_for_single_task(recurring_task, check_range_days=1)

                    for instance in instances:
                        # Publish an event for each generated instance
                        publish_recurring_task_instance_generated_event(instance, recurring_task)

                    logger.info(f"Generated {len(instances)} instance(s) for recurring task {recurring_task_id}")

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Error handling recurring task next scheduled event: {e}")

    def _handle_recurring_task_created(self, event_data: Dict[str, Any]):
        """
        Handle the recurring task created event
        """
        try:
            recurring_task_id = int(event_data["recurring_task_id"])
            user_id = event_data["user_id"]

            # This handler could be used to set up additional processing
            # for newly created recurring tasks
            logger.info(f"Processing recurring task creation for ID: {recurring_task_id}")

            # We might want to pre-generate the first few instances
            db = SessionLocal()
            try:
                recurring_task = db.query(RecurringTask).filter(RecurringTask.id == recurring_task_id).first()

                if recurring_task:
                    service = RecurringTaskGenerationService(db)
                    instances = service._generate_instances_for_single_task(recurring_task, check_range_days=7)

                    for instance in instances:
                        # Publish an event for each generated instance
                        publish_recurring_task_instance_generated_event(instance, recurring_task)

                    logger.info(f"Pre-generated {len(instances)} instance(s) for new recurring task {recurring_task_id}")

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Error handling recurring task created event: {e}")

    def _handle_recurring_task_updated(self, event_data: Dict[str, Any]):
        """
        Handle the recurring task updated event
        """
        try:
            recurring_task_id = int(event_data["recurring_task_id"])
            user_id = event_data["user_id"]

            # When a recurring task is updated, we might need to regenerate future instances
            # depending on what was changed
            data = event_data.get("data", {})
            recurrence_rule_changed = "recurrence_rule" in data

            if recurrence_rule_changed:
                logger.info(f"Recurrence rule changed for task {recurring_task_id}, regenerating future instances")

                db = SessionLocal()
                try:
                    recurring_task = db.query(RecurringTask).filter(RecurringTask.id == recurring_task_id).first()

                    if recurring_task:
                        # In a real scenario, we might want to regenerate future instances
                        # or clear existing future instances and regenerate
                        service = RecurringTaskGenerationService(db)
                        instances = service._generate_instances_for_single_task(recurring_task, check_range_days=30)

                        for instance in instances:
                            # Publish an event for each generated instance
                            publish_recurring_task_instance_generated_event(instance, recurring_task)

                        logger.info(f"Regenerated {len(instances)} instance(s) for updated recurring task {recurring_task_id}")

                finally:
                    db.close()

        except Exception as e:
            logger.error(f"Error handling recurring task updated event: {e}")


# Dapr integration for consuming events
def consume_recurring_task_events_dapr():
    """
    Alternative function to consume events using Dapr
    This would be used when Dapr sidecar is available
    """
    try:
        from dapr.ext import runtime
        import grpc

        # This would set up a Dapr pubsub subscription
        # In practice, this would be more complex and involve setting up
        # Dapr to subscribe to the appropriate topic

        logger.info("Setting up Dapr-based recurring task event consumer")

        # Dapr pubsub would handle the actual consumption
        # This is a placeholder for the actual Dapr implementation

    except ImportError:
        logger.warning("Dapr not available, falling back to Kafka consumer")


# Background task runner
async def run_recurring_task_consumer():
    """
    Background task to run the recurring task event consumer
    """
    consumer = RecurringTaskEventConsumer()

    # In a real implementation, this would run continuously
    # For this example, we'll just process a few messages then exit
    try:
        consumer.consume_events()
    except KeyboardInterrupt:
        logger.info("Shutting down recurring task consumer")
    except Exception as e:
        logger.error(f"Error in recurring task consumer: {e}")


# Function to start the consumer in a separate thread
def start_recurring_task_consumer():
    """
    Start the recurring task event consumer in a separate thread
    """
    import threading

    def run_consumer():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run_recurring_task_consumer())

    consumer_thread = threading.Thread(target=run_consumer, daemon=True)
    consumer_thread.start()

    logger.info("Recurring task consumer started in background thread")
    return consumer_thread


# Global consumer instance
_recurring_task_consumer = None


def get_recurring_task_consumer() -> RecurringTaskEventConsumer:
    """
    Get or create the global recurring task consumer instance
    """
    global _recurring_task_consumer
    if _recurring_task_consumer is None:
        _recurring_task_consumer = RecurringTaskEventConsumer()
    return _recurring_task_consumer


# Initialize consumer at module level
def initialize_recurring_task_consumer(bootstrap_servers: str = "localhost:9092"):
    """
    Initialize the recurring task consumer with the given bootstrap servers
    """
    global _recurring_task_consumer
    _recurring_task_consumer = RecurringTaskEventConsumer(bootstrap_servers)


# Initialize with default settings
initialize_recurring_task_consumer()