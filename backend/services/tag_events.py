from typing import Dict, Any, List
from datetime import datetime
from .event_publisher import publish_event, publish_event_dapr
from ..models.task_models import Task
from ..models.tag_model import Tag


class TagEventPublisher:
    """
    Service class to publish tag-related events
    """

    @staticmethod
    def publish_tag_created(tag: Tag) -> bool:
        """
        Publish an event when a tag is created
        """
        event_data = {
            "event_type": "tag_created",
            "tag_id": str(tag.id),
            "user_id": tag.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag.name,
                "description": tag.description,
                "color": tag.color,
                "is_active": tag.is_active,
                "created_at": tag.created_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_updated(tag: Tag) -> bool:
        """
        Publish an event when a tag is updated
        """
        event_data = {
            "event_type": "tag_updated",
            "tag_id": str(tag.id),
            "user_id": tag.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag.name,
                "description": tag.description,
                "color": tag.color,
                "is_active": tag.is_active,
                "updated_at": tag.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_deleted(tag_id: int, user_id: str, tag_name: str) -> bool:
        """
        Publish an event when a tag is deleted
        """
        event_data = {
            "event_type": "tag_deleted",
            "tag_id": str(tag_id),
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag_name,
                "deleted_at": datetime.utcnow().isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tags_assigned_to_task(task: Task, tag_names: List[str], assigned_by: str) -> bool:
        """
        Publish an event when tags are assigned to a task
        """
        event_data = {
            "event_type": "tags_assigned_to_task",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "task_title": task.title,
                "assigned_tags": tag_names,
                "assigned_by": assigned_by,
                "tag_count": len(tag_names)
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tags_removed_from_task(task: Task, tag_names: List[str], removed_by: str) -> bool:
        """
        Publish an event when tags are removed from a task
        """
        event_data = {
            "event_type": "tags_removed_from_task",
            "task_id": str(task.id),
            "user_id": task.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "task_title": task.title,
                "removed_tags": tag_names,
                "removed_by": removed_by,
                "tag_count": len(tag_names)
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_usage_statistics(user_id: str, stats: Dict[str, Any]) -> bool:
        """
        Publish an event with tag usage statistics
        """
        event_data = {
            "event_type": "tag_usage_statistics",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": stats
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_merged(original_tag: Tag, merged_into_tag: Tag, merged_by: str) -> bool:
        """
        Publish an event when tags are merged
        """
        event_data = {
            "event_type": "tag_merged",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "original_tag": {
                    "id": original_tag.id,
                    "name": original_tag.name
                },
                "merged_into_tag": {
                    "id": merged_into_tag.id,
                    "name": merged_into_tag.name
                },
                "merged_by": merged_by
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_renamed(tag: Tag, old_name: str, new_name: str, renamed_by: str) -> bool:
        """
        Publish an event when a tag is renamed
        """
        event_data = {
            "event_type": "tag_renamed",
            "tag_id": str(tag.id),
            "user_id": tag.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "old_name": old_name,
                "new_name": new_name,
                "renamed_by": renamed_by,
                "updated_at": tag.updated_at.isoformat()
            }
        }

        return publish_event(event_data)

    @staticmethod
    def publish_tag_color_changed(tag: Tag, old_color: str, new_color: str, changed_by: str) -> bool:
        """
        Publish an event when a tag's color is changed
        """
        event_data = {
            "event_type": "tag_color_changed",
            "tag_id": str(tag.id),
            "user_id": tag.user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag.name,
                "old_color": old_color,
                "new_color": new_color,
                "changed_by": changed_by,
                "updated_at": tag.updated_at.isoformat()
            }
        }

        return publish_event(event_data)


# Convenience functions for common event publishing
def publish_tag_created_event(tag: Tag) -> bool:
    return TagEventPublisher.publish_tag_created(tag)


def publish_tag_updated_event(tag: Tag) -> bool:
    return TagEventPublisher.publish_tag_updated(tag)


def publish_tag_deleted_event(tag_id: int, user_id: str, tag_name: str) -> bool:
    return TagEventPublisher.publish_tag_deleted(tag_id, user_id, tag_name)


def publish_tags_assigned_to_task_event(task: Task, tag_names: List[str], assigned_by: str) -> bool:
    return TagEventPublisher.publish_tags_assigned_to_task(task, tag_names, assigned_by)


def publish_tags_removed_from_task_event(task: Task, tag_names: List[str], removed_by: str) -> bool:
    return TagEventPublisher.publish_tags_removed_from_task(task, tag_names, removed_by)


def publish_tag_usage_statistics_event(user_id: str, stats: Dict[str, Any]) -> bool:
    return TagEventPublisher.publish_tag_usage_statistics(user_id, stats)


def publish_tag_merged_event(original_tag: Tag, merged_into_tag: Tag, merged_by: str) -> bool:
    return TagEventPublisher.publish_tag_merged(original_tag, merged_into_tag, merged_by)


def publish_tag_renamed_event(tag: Tag, old_name: str, new_name: str, renamed_by: str) -> bool:
    return TagEventPublisher.publish_tag_renamed(tag, old_name, new_name, renamed_by)


def publish_tag_color_changed_event(tag: Tag, old_color: str, new_color: str, changed_by: str) -> bool:
    return TagEventPublisher.publish_tag_color_changed(tag, old_color, new_color, changed_by)


class TagEventService:
    """
    Service class to handle tag events and their business logic
    """

    @staticmethod
    def process_tag_creation(tag: Tag) -> bool:
        """
        Process a tag creation and publish appropriate events
        """
        return publish_tag_created_event(tag)

    @staticmethod
    def process_tag_update(tag: Tag, changes: Dict[str, Any]) -> bool:
        """
        Process a tag update and publish appropriate events
        """
        # Determine what changed and publish specific events
        success = True

        if "name" in changes:
            success = success and publish_tag_renamed_event(
                tag,
                changes["name"]["old"],
                changes["name"]["new"],
                changes.get("updated_by", "system")
            )

        if "color" in changes:
            success = success and publish_tag_color_changed_event(
                tag,
                changes["color"]["old"],
                changes["color"]["new"],
                changes.get("updated_by", "system")
            )

        # For any update, also publish a general update event
        success = success and publish_tag_updated_event(tag)

        return success

    @staticmethod
    def process_tag_deletion(tag_id: int, user_id: str, tag_name: str) -> bool:
        """
        Process a tag deletion and publish appropriate events
        """
        return publish_tag_deleted_event(tag_id, user_id, tag_name)

    @staticmethod
    def process_tags_assigned_to_task(task: Task, tag_names: List[str], assigned_by: str) -> bool:
        """
        Process tags being assigned to a task and publish appropriate events
        """
        success = publish_tags_assigned_to_task_event(task, tag_names, assigned_by)

        # Publish individual tag usage events if needed
        for tag_name in tag_names:
            # In a real system, you might want to track individual tag usage
            pass

        return success

    @staticmethod
    def process_tags_removed_from_task(task: Task, tag_names: List[str], removed_by: str) -> bool:
        """
        Process tags being removed from a task and publish appropriate events
        """
        return publish_tags_removed_from_task_event(task, tag_names, removed_by)

    @staticmethod
    def process_tag_merge_operation(original_tag: Tag, merged_into_tag: Tag, merged_by: str) -> bool:
        """
        Process a tag merge operation and publish appropriate events
        """
        return publish_tag_merged_event(original_tag, merged_into_tag, merged_by)

    @staticmethod
    def generate_and_publish_tag_statistics(user_id: str, db_session) -> Dict[str, Any]:
        """
        Generate tag usage statistics and publish as an event
        """
        from ..models.tag_model import TagService

        tag_service = TagService(db_session)
        stats = tag_service.get_popular_tags(user_id, limit=20)

        # Format the statistics for the event
        formatted_stats = {
            "user_id": user_id,
            "generated_at": datetime.utcnow().isoformat(),
            "top_tags": [
                {
                    "name": item["tag"].name,
                    "id": item["tag"].id,
                    "usage_count": item["usage_count"],
                    "color": item["tag"].color
                }
                for item in stats
            ],
            "total_unique_tags": len(stats),
            "calculation_period": "overall"
        }

        # Publish the statistics event
        publish_tag_usage_statistics_event(user_id, formatted_stats)

        return formatted_stats

    @staticmethod
    def process_batch_tag_operations(operations: List[Dict[str, Any]], user_id: str) -> Dict[str, int]:
        """
        Process a batch of tag operations and publish events for each

        Args:
            operations: List of tag operations to process
            user_id: User ID performing the operations

        Returns:
            Dictionary with counts of successful and failed operations
        """
        results = {
            "successful": 0,
            "failed": 0,
            "total": len(operations)
        }

        for operation in operations:
            try:
                op_type = operation.get("type")
                success = False

                if op_type == "create_tag":
                    tag = operation.get("tag")
                    success = TagEventService.process_tag_creation(tag)
                elif op_type == "update_tag":
                    tag = operation.get("tag")
                    changes = operation.get("changes", {})
                    success = TagEventService.process_tag_update(tag, changes)
                elif op_type == "delete_tag":
                    tag_id = operation.get("tag_id")
                    tag_name = operation.get("tag_name")
                    success = TagEventService.process_tag_deletion(tag_id, user_id, tag_name)
                elif op_type == "assign_tags_to_task":
                    task = operation.get("task")
                    tag_names = operation.get("tag_names", [])
                    assigned_by = operation.get("assigned_by", user_id)
                    success = TagEventService.process_tags_assigned_to_task(task, tag_names, assigned_by)
                elif op_type == "remove_tags_from_task":
                    task = operation.get("task")
                    tag_names = operation.get("tag_names", [])
                    removed_by = operation.get("removed_by", user_id)
                    success = TagEventService.process_tags_removed_from_task(task, tag_names, removed_by)
                elif op_type == "merge_tags":
                    original_tag = operation.get("original_tag")
                    merged_into_tag = operation.get("merged_into_tag")
                    merged_by = operation.get("merged_by", user_id)
                    success = TagEventService.process_tag_merge_operation(original_tag, merged_into_tag, merged_by)
                else:
                    print(f"Unknown operation type: {op_type}")

                if success:
                    results["successful"] += 1
                else:
                    results["failed"] += 1

            except Exception as e:
                print(f"Error processing tag operation: {e}")
                results["failed"] += 1

        return results

    @staticmethod
    def monitor_tag_trends(user_id: str, db_session, time_window_hours: int = 24) -> Dict[str, Any]:
        """
        Monitor tag usage trends and publish relevant events

        Args:
            user_id: User ID to monitor
            db_session: Database session
            time_window_hours: Time window in hours to analyze

        Returns:
            Dictionary with trend analysis results
        """
        from datetime import timedelta
        from ..models.tag_model import TaskTagLink

        analysis = {
            "user_id": user_id,
            "analysis_period_hours": time_window_hours,
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "trending_tags": [],
            "newly_popular_tags": [],
            "declining_tags": []
        }

        # In a real implementation, you would query the database for tag usage
        # within the specified time window and analyze trends
        # For now, we'll return the skeleton structure

        # This would typically involve:
        # 1. Querying TaskTagLink table for recent associations
        # 2. Calculating usage frequency over time
        # 3. Comparing to previous periods to identify trends
        # 4. Publishing events for significant trends

        return analysis

    @staticmethod
    def process_tag_normalization(old_name: str, new_name: str, user_id: str, normalized_by: str) -> bool:
        """
        Process a tag normalization event and publish appropriate events

        Args:
            old_name: Original tag name
            new_name: Normalized tag name
            user_id: User ID who owns the tags
            normalized_by: Who performed the normalization

        Returns:
            Boolean indicating success
        """
        # In a real system, this might involve renaming tags or merging duplicates
        # For now, we'll just log this as a potential rename event
        # (since normalization might involve renaming a tag to a standard form)

        # If this is treated as a rename, we'd need Tag objects to publish the event
        # For now, we'll just return True to indicate the process completed
        return True


# Background job functions
def run_tag_analytics_job(db_session, user_id: str = None):
    """
    Run a background job to analyze tag usage and publish statistics
    """
    try:
        if user_id:
            # Analyze for specific user
            stats = TagEventService.generate_and_publish_tag_statistics(user_id, db_session)
            return stats
        else:
            # Analyze for all users (admin function)
            # This would involve iterating through all users
            # For now, return a placeholder result
            return {"message": "Analytics job completed for all users", "timestamp": datetime.utcnow().isoformat()}

    except Exception as e:
        print(f"Error in tag analytics job: {e}")
        return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}


def run_tag_trend_monitoring_job(db_session, user_id: str = None):
    """
    Run a background job to monitor tag usage trends
    """
    try:
        if user_id:
            trends = TagEventService.monitor_tag_trends(user_id, db_session)
            return trends
        else:
            # Monitor trends for all users
            return {"message": "Trend monitoring job completed for all users", "timestamp": datetime.utcnow().isoformat()}

    except Exception as e:
        print(f"Error in tag trend monitoring job: {e}")
        return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}