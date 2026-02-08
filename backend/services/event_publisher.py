import asyncio
import json
from typing import Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

try:
    from kafka import KafkaProducer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logger.warning("Kafka library not available. Event publishing will be simulated.")

class EventPublisher:
    """
    Service class to publish events to Kafka/Redpanda
    """
    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.producer = None

        if KAFKA_AVAILABLE:
            try:
                self.producer = KafkaProducer(
                    bootstrap_servers=[bootstrap_servers],
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    key_serializer=lambda k: k.encode('utf-8') if k else None
                )
            except Exception as e:
                logger.error(f"Failed to connect to Kafka: {e}")
                self.producer = None
        else:
            logger.info("Using simulated event publisher")

    def publish(self, event_data: Dict[str, Any]) -> bool:
        """
        Publish an event to the appropriate Kafka topic
        """
        try:
            event_type = event_data.get("event_type", "unknown")
            topic = self._get_topic_for_event(event_type)

            # Add timestamp if not present
            if "timestamp" not in event_data:
                event_data["timestamp"] = datetime.utcnow().isoformat()

            if self.producer:
                # Send to Kafka
                future = self.producer.send(topic, value=event_data, key=event_data.get("user_id"))

                # Wait for the message to be sent
                record_metadata = future.get(timeout=10)
                logger.info(f"Event published to {topic}, partition {record_metadata.partition}, offset {record_metadata.offset}")
                return True
            else:
                # Simulate publishing
                logger.info(f"Simulated event publish to {topic}: {event_data}")
                return True

        except Exception as e:
            logger.error(f"Failed to publish event: {e}")
            return False

    def _get_topic_for_event(self, event_type: str) -> str:
        """
        Map event type to appropriate Kafka topic
        """
        topic_mapping = {
            "task_created": "task-events",
            "task_updated": "task-events",
            "task_completed": "task-events",
            "task_deleted": "task-events",
            "reminder_due": "reminder-events",
            "recurring_task_generated": "recurring-task-events",
            "recurring_task_created": "recurring-task-events",
            "recurring_task_updated": "recurring-task-events",
            "recurring_task_deleted": "recurring-task-events",
            "notification_requested": "notification-events",
            "notification_sent": "notification-events",
            "notification_failed": "notification-events"
        }

        return topic_mapping.get(event_type, "task-events")

    def close(self):
        """
        Close the Kafka producer connection
        """
        if self.producer:
            self.producer.close()


# Global instance for easy access
_event_publisher = None

def get_event_publisher(bootstrap_servers: str = "localhost:9092") -> EventPublisher:
    """
    Get or create the global event publisher instance
    """
    global _event_publisher
    if _event_publisher is None:
        _event_publisher = EventPublisher(bootstrap_servers)
    return _event_publisher


def publish_event(event_data: Dict[str, Any]) -> bool:
    """
    Convenience function to publish an event
    """
    publisher = get_event_publisher()
    return publisher.publish(event_data)


# Dapr integration
def publish_event_dapr(event_data: Dict[str, Any]) -> bool:
    """
    Alternative function to publish events using Dapr
    This would be used when Dapr sidecar is available
    """
    try:
        import requests
        import json

        # Dapr sidecar address
        dapr_url = "http://localhost:3500/v1.0/publish/pubsub/"

        event_type = event_data.get("event_type", "unknown")
        topic = get_event_publisher()._get_topic_for_event(event_type)

        # Add timestamp if not present
        if "timestamp" not in event_data:
            event_data["timestamp"] = datetime.utcnow().isoformat()

        # Publish to Dapr pubsub
        response = requests.post(
            f"{dapr_url}{topic}",
            json=event_data,
            headers={"Content-Type": "application/json"}
        )

        if response.status_code == 200:
            logger.info(f"Event published via Dapr to {topic}: {event_data}")
            return True
        else:
            logger.error(f"Dapr publish failed with status {response.status_code}: {response.text}")
            return False

    except Exception as e:
        logger.error(f"Failed to publish event via Dapr: {e}")
        # Fallback to regular publisher
        return publish_event(event_data)


# Context manager for proper cleanup
class EventPublisherContext:
    def __enter__(self):
        return get_event_publisher()

    def __exit__(self, exc_type, exc_val, exc_tb):
        if _event_publisher:
            _event_publisher.close()


# Initialize the event publisher at module level
def initialize_event_publisher(bootstrap_servers: str = "localhost:9092"):
    """
    Initialize the event publisher with the given bootstrap servers
    """
    global _event_publisher
    _event_publisher = EventPublisher(bootstrap_servers)


# Initialize with default settings
initialize_event_publisher()