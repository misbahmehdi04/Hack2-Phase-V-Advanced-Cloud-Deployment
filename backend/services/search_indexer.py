from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import logging
from sqlmodel import Session
from sqlalchemy import create_engine
import json

try:
    from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logging.warning("aiokafka not available. Search indexer will not function.")

from .event_publisher import consume_event
from ..models.task_models import Task
from ..models.tag_model import Tag
from .. import crud
from ..database import engine


class SearchIndexer:
    """
    Service class to handle indexing of tasks for search functionality
    based on events received from Kafka/Redpanda
    """

    def __init__(self, db_engine=None, kafka_bootstrap_servers="localhost:9092"):
        self.engine = db_engine or engine
        self.kafka_servers = kafka_bootstrap_servers
        self.consumer = None
        self.producer = None
        self.running = False

        if KAFKA_AVAILABLE:
            try:
                self.consumer = AIOKafkaConsumer(
                    'task-events',
                    bootstrap_servers=self.kafka_servers,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    auto_offset_reset='earliest',
                    group_id='search-indexer-group'
                )

                self.producer = AIOKafkaProducer(
                    bootstrap_servers=self.kafka_servers,
                    value_serializer=lambda x: json.dumps(x).encode('utf-8')
                )
            except Exception as e:
                logging.error(f"Failed to initialize Kafka: {e}")
                self.consumer = None
                self.producer = None
        else:
            logging.info("Kafka not available - using simulated indexer")

    async def start(self):
        """
        Start the search indexer service
        """
        if not KAFKA_AVAILABLE:
            logging.warning("Kafka not available, using simulated indexing")
            return

        if not self.consumer or not self.producer:
            logging.error("Kafka consumer or producer not initialized")
            return

        await self.consumer.start()
        await self.producer.start()
        self.running = True

        logging.info("Search indexer started successfully")

        try:
            # Start consuming messages
            async for msg in self.consumer:
                await self.handle_event(msg.value)
        except Exception as e:
            logging.error(f"Error in indexer: {e}")
        finally:
            await self.stop()

    async def stop(self):
        """
        Stop the search indexer service
        """
        self.running = False
        if self.consumer:
            await self.consumer.stop()
        if self.producer:
            await self.producer.stop()
        logging.info("Search indexer stopped")

    async def handle_event(self, event_data: Dict[str, Any]):
        """
        Handle incoming events and update search index accordingly
        """
        event_type = event_data.get("event_type", "")
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")

        logging.info(f"Processing event: {event_type} for task {task_id}")

        if event_type == "task_created":
            await self.index_task(task_id, user_id)
        elif event_type == "task_updated":
            await self.update_task_index(task_id, user_id)
        elif event_type == "task_deleted":
            await self.remove_task_from_index(task_id, user_id)
        elif event_type == "task_completed":
            await self.update_task_index(task_id, user_id)
        elif event_type == "task_reopened":
            await self.update_task_index(task_id, user_id)
        elif event_type == "tags_assigned_to_task":
            await self.update_task_index(task_id, user_id)
        elif event_type == "tags_removed_from_task":
            await self.update_task_index(task_id, user_id)
        else:
            logging.info(f"Ignoring unhandled event type: {event_type}")

    async def index_task(self, task_id: str, user_id: str):
        """
        Index a single task in the search system
        """
        try:
            with Session(self.engine) as db:
                task = crud.get_task(db, int(task_id))

                if not task:
                    logging.warning(f"Task {task_id} not found for indexing")
                    return

                # Get associated tags
                from ..models.tag_model import TaskTagLink
                task_tags = db.query(Tag).join(
                    TaskTagLink, Tag.id == TaskTagLink.tag_id
                ).filter(TaskTagLink.task_id == int(task_id)).all()

                tag_names = [tag.name for tag in task_tags]

                # Create search document
                search_doc = {
                    "task_id": task_id,
                    "user_id": user_id,
                    "title": task.title,
                    "description": task.description or "",
                    "due_date": task.due_date.isoformat() if task.due_date else None,
                    "priority": int(task.priority),
                    "completed": task.completed,
                    "tags": tag_names,
                    "created_at": task.created_at.isoformat(),
                    "updated_at": task.updated_at.isoformat()
                }

                # In a real implementation, we would send this to a search service like Elasticsearch
                # For this example, we'll just log it
                logging.info(f"Indexed task {task_id}: {search_doc}")

                # Publish event that indexing was completed
                indexing_complete_event = {
                    "event_type": "task_indexed",
                    "task_id": task_id,
                    "user_id": user_id,
                    "indexed_at": datetime.utcnow().isoformat(),
                    "operation": "create"
                }

                if self.producer:
                    await self.producer.send_and_wait("search-index-events", indexing_complete_event)

        except Exception as e:
            logging.error(f"Error indexing task {task_id}: {e}")

    async def update_task_index(self, task_id: str, user_id: str):
        """
        Update the search index for a task
        """
        await self.index_task(task_id, user_id)

    async def remove_task_from_index(self, task_id: str, user_id: str):
        """
        Remove a task from the search index
        """
        try:
            # In a real implementation, we would remove the document from the search service
            # For this example, we'll just log it
            logging.info(f"Removed task {task_id} from search index")

            # Publish event that removal was completed
            removal_complete_event = {
                "event_type": "task_unindexed",
                "task_id": task_id,
                "user_id": user_id,
                "removed_at": datetime.utcnow().isoformat(),
                "operation": "delete"
            }

            if self.producer:
                await self.producer.send_and_wait("search-index-events", removal_complete_event)

        except Exception as e:
            logging.error(f"Error removing task {task_id} from index: {e}")

    async def batch_index_tasks(self, task_ids: List[str], user_id: str):
        """
        Index multiple tasks in batch
        """
        for task_id in task_ids:
            await self.index_task(task_id, user_id)

    async def reindex_all_user_tasks(self, user_id: str):
        """
        Re-index all tasks for a specific user
        """
        try:
            with Session(self.engine) as db:
                # Get all tasks for the user
                all_tasks = crud.get_tasks_by_user(db, user_id, skip=0, limit=10000)  # Assuming max 10k tasks per user

                task_ids = [str(task.id) for task in all_tasks]
                await self.batch_index_tasks(task_ids, user_id)

                logging.info(f"Re-indexed {len(task_ids)} tasks for user {user_id}")

                # Publish reindexing complete event
                reindex_complete_event = {
                    "event_type": "user_tasks_reindexed",
                    "user_id": user_id,
                    "reindexed_at": datetime.utcnow().isoformat(),
                    "task_count": len(task_ids)
                }

                if self.producer:
                    await self.producer.send_and_wait("search-index-events", reindex_complete_event)

        except Exception as e:
            logging.error(f"Error re-indexing all tasks for user {user_id}: {e}")

    async def handle_tag_event(self, event_data: Dict[str, Any]):
        """
        Handle tag-related events that affect task indexing
        """
        event_type = event_data.get("event_type", "")
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")

        if event_type in ["tags_assigned_to_task", "tags_removed_from_task"]:
            # When tags are changed, update the task index
            await self.update_task_index(task_id, user_id)

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the search indexer
        """
        status = {
            "service": "search_indexer",
            "status": "healthy" if self.running else "stopped",
            "kafka_available": KAFKA_AVAILABLE,
            "consumer_connected": self.consumer is not None,
            "producer_connected": self.producer is not None,
            "timestamp": datetime.utcnow().isoformat()
        }

        # In a real implementation, we would also check search service connectivity
        # For now, we'll just return the basic status

        return status


# Global instance for easy access
_search_indexer = None


def get_search_indexer(kafka_servers: str = "localhost:9092") -> SearchIndexer:
    """
    Get or create the global search indexer instance
    """
    global _search_indexer
    if _search_indexer is None:
        _search_indexer = SearchIndexer(kafka_bootstrap_servers=kafka_servers)
    return _search_indexer


def initialize_search_indexer(kafka_servers: str = "localhost:9092"):
    """
    Initialize the search indexer with the given Kafka servers
    """
    global _search_indexer
    _search_indexer = SearchIndexer(kafka_bootstrap_servers=kafka_servers)


# Background task runner
async def run_search_indexer():
    """
    Background task to run the search indexer
    """
    indexer = get_search_indexer()

    try:
        await indexer.start()
    except KeyboardInterrupt:
        logging.info("Shutting down search indexer...")
        await indexer.stop()
    except Exception as e:
        logging.error(f"Error in search indexer: {e}")
        await indexer.stop()


# Initialize with default settings
initialize_search_indexer()


class SearchIndexerService:
    """
    Service class to handle search indexing operations
    """

    @staticmethod
    async def process_task_event(event_data: Dict[str, Any]):
        """
        Process a task event and update the search index accordingly
        """
        indexer = get_search_indexer()

        if not indexer.running:
            # If indexer is not running, start it temporarily
            # In a real implementation, this would be a permanent service
            pass

        await indexer.handle_event(event_data)

    @staticmethod
    async def index_specific_task(task_id: int, user_id: str):
        """
        Index a specific task (useful for re-indexing operations)
        """
        indexer = get_search_indexer()
        await indexer.index_task(str(task_id), user_id)

    @staticmethod
    async def reindex_user_data(user_id: str):
        """
        Re-index all data for a specific user
        """
        indexer = get_search_indexer()
        await indexer.reindex_all_user_tasks(user_id)

    @staticmethod
    async def get_index_health() -> Dict[str, Any]:
        """
        Get the health status of the search index
        """
        indexer = get_search_indexer()
        return await indexer.health_check()


# Dapr-based alternative implementation
class DaprSearchIndexer:
    """
    Alternative implementation using Dapr for event handling
    """

    def __init__(self, dapr_client=None):
        self.dapr_client = dapr_client
        self.running = False

    async def start(self):
        """
        Start the Dapr-based search indexer
        """
        # In a real implementation, this would register with Dapr
        # to receive pub/sub events
        self.running = True
        logging.info("Dapr-based search indexer started")

    async def handle_dapr_event(self, event_data: Dict[str, Any]):
        """
        Handle an event received via Dapr pub/sub
        """
        # Process the event the same way as the Kafka version
        await self.process_task_event(event_data)

    async def process_task_event(self, event_data: Dict[str, Any]):
        """
        Process a task event and update the search index
        """
        # Same logic as in the Kafka version
        event_type = event_data.get("event_type", "")
        task_id = event_data.get("task_id")
        user_id = event_data.get("user_id")

        if event_type == "task_created":
            await self.index_task(task_id, user_id)
        elif event_type == "task_updated":
            await self.update_task_index(task_id, user_id)
        elif event_type == "task_deleted":
            await self.remove_task_from_index(task_id, user_id)
        # ... handle other event types

    async def index_task(self, task_id: str, user_id: str):
        """
        Index a task in the search system
        """
        # Implementation similar to Kafka version but using Dapr
        # for any internal communication
        pass

    async def update_task_index(self, task_id: str, user_id: str):
        """
        Update the index for a task
        """
        await self.index_task(task_id, user_id)

    async def remove_task_from_index(self, task_id: str, user_id: str):
        """
        Remove a task from the search index
        """
        # Implementation for removing from index
        pass


def get_dapr_search_indexer() -> DaprSearchIndexer:
    """
    Get a Dapr-based search indexer instance
    """
    # In a real implementation, this would get the Dapr client
    # For now, we'll return a basic instance
    return DaprSearchIndexer()


# Convenience functions for common operations
async def process_task_created_event(task_id: int, user_id: str):
    """
    Process a task created event
    """
    indexer = get_search_indexer()
    event_data = {
        "event_type": "task_created",
        "task_id": str(task_id),
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    await indexer.handle_event(event_data)


async def process_task_updated_event(task_id: int, user_id: str):
    """
    Process a task updated event
    """
    indexer = get_search_indexer()
    event_data = {
        "event_type": "task_updated",
        "task_id": str(task_id),
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    await indexer.handle_event(event_data)


async def process_task_deleted_event(task_id: int, user_id: str):
    """
    Process a task deleted event
    """
    indexer = get_search_indexer()
    event_data = {
        "event_type": "task_deleted",
        "task_id": str(task_id),
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    await indexer.handle_event(event_data)


async def reindex_user_tasks(user_id: str):
    """
    Re-index all tasks for a user
    """
    indexer = get_search_indexer()
    await indexer.reindex_all_user_tasks(user_id)


async def health_check() -> Dict[str, Any]:
    """
    Check the health of the search indexing service
    """
    indexer = get_search_indexer()
    return await indexer.health_check()