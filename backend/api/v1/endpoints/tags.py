from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json

from ...database import get_db
from ...models.tag_model import Tag, TagService, create_tags_from_names, assign_tags_to_task
from ...models.task_models import Task
from ... import crud
from ...core.security import get_current_user
from ...services.event_publisher import publish_event

router = APIRouter(prefix="/tags", tags=["tags"])

@router.post("/", response_model=Tag)
def create_tag(
    name: str = Query(..., description="Name of the tag"),
    description: Optional[str] = Query(None, description="Description of the tag"),
    color: str = Query("#000000", description="Color code for the tag in hex format"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new tag for the current user
    """
    tag_service = TagService(db)

    try:
        tag = tag_service.create_tag(
            name=name,
            user_id=current_user["id"],
            description=description,
            color=color
        )

        if not tag:
            raise HTTPException(status_code=400, detail="Failed to create tag")

        # Publish event
        event_data = {
            "event_type": "tag_created",
            "tag_id": tag.id,
            "user_id": current_user["id"],
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag.name,
                "description": tag.description,
                "color": tag.color
            }
        }

        try:
            publish_event(event_data)
        except Exception as e:
            # Log the error but don't fail the request
            print(f"Failed to publish event: {e}")

        return tag

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/", response_model=List[Tag])
def get_user_tags(
    include_inactive: bool = Query(False, description="Include inactive tags"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tags for the current user
    """
    tag_service = TagService(db)
    tags = tag_service.get_user_tags(current_user["id"], include_inactive=include_inactive)

    return tags


@router.get("/{tag_id}", response_model=Tag)
def get_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a specific tag by ID
    """
    tag_service = TagService(db)
    tag = tag_service.get_tag_by_id(tag_id, current_user["id"])

    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

    return tag


@router.put("/{tag_id}", response_model=Tag)
def update_tag(
    tag_id: int,
    name: Optional[str] = Query(None, description="New name for the tag"),
    description: Optional[str] = Query(None, description="New description for the tag"),
    color: Optional[str] = Query(None, description="New color code for the tag"),
    is_active: Optional[bool] = Query(None, description="Set tag as active/inactive"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update a tag's properties
    """
    tag_service = TagService(db)

    # Prepare updates
    updates = {}
    if name is not None:
        updates["name"] = name
    if description is not None:
        updates["description"] = description
    if color is not None:
        updates["color"] = color
    if is_active is not None:
        updates["is_active"] = is_active

    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided")

    try:
        tag = tag_service.update_tag(tag_id, current_user["id"], **updates)

        if not tag:
            raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

        # Publish event
        event_data = {
            "event_type": "tag_updated",
            "tag_id": tag.id,
            "user_id": current_user["id"],
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "name": tag.name,
                "description": tag.description,
                "color": tag.color,
                "is_active": tag.is_active
            }
        }

        try:
            publish_event(event_data)
        except Exception as e:
            # Log the error but don't fail the request
            print(f"Failed to publish event: {e}")

        return tag

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{tag_id}")
def delete_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Mark a tag as inactive (soft delete)
    """
    tag_service = TagService(db)
    success = tag_service.delete_tag(tag_id, current_user["id"])

    if not success:
        raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

    # Publish event
    event_data = {
        "event_type": "tag_deleted",
        "tag_id": tag_id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "message": "Tag marked as inactive"
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {"message": "Tag marked as inactive successfully"}


@router.get("/search", response_model=List[Tag])
def search_tags(
    q: str = Query(..., description="Search term for tags"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results to return"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Search tags by name for the current user
    """
    tag_service = TagService(db)
    tags = tag_service.search_tags(current_user["id"], q, limit)

    return tags


@router.get("/{tag_id}/tasks", response_model=List[Task])
def get_tasks_by_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tasks associated with a specific tag
    """
    # First verify the tag belongs to the user
    tag_service = TagService(db)
    tag = tag_service.get_tag_by_id(tag_id, current_user["id"])

    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

    # Get tasks associated with this tag
    # This requires joining through the TaskTagLink association table
    from sqlalchemy import select
    from ...models.tag_model import TaskTagLink

    # Get all task IDs associated with this tag
    task_tag_links = db.query(TaskTagLink).filter(TaskTagLink.tag_id == tag_id).all()
    task_ids = [link.task_id for link in task_tag_links]

    if not task_ids:
        return []

    # Get the tasks
    tasks = db.query(Task).filter(
        Task.id.in_(task_ids),
        Task.user_id == current_user["id"]  # Ensure tasks belong to the user
    ).all()

    return tasks


@router.post("/tasks/{task_id}/assign")
def assign_tags_to_task_endpoint(
    task_id: int,
    tag_names: List[str] = Query(..., description="List of tag names to assign to the task"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Assign multiple tags to a task by tag names
    """
    # Verify the task belongs to the user
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this task")

    # Assign tags to the task
    success = assign_tags_to_task(db, task_id, tag_names, current_user["id"])

    if not success:
        raise HTTPException(status_code=500, detail="Failed to assign tags to task")

    # Publish event
    event_data = {
        "event_type": "tags_assigned_to_task",
        "task_id": task_id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "tag_names": tag_names,
            "assigned_by": current_user["id"],
            "task_title": task.title
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {
        "message": f"Successfully assigned {len(tag_names)} tags to task",
        "task_id": task_id,
        "assigned_tags": tag_names
    }


@router.delete("/tasks/{task_id}/remove")
def remove_tags_from_task(
    task_id: int,
    tag_ids: List[int] = Query(..., description="List of tag IDs to remove from the task"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Remove multiple tags from a task
    """
    # Verify the task belongs to the user
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this task")

    tag_service = TagService(db)
    removed_count = 0

    for tag_id in tag_ids:
        success = tag_service.remove_tag_from_task(task_id, tag_id)
        if success:
            removed_count += 1

    return {
        "message": f"Successfully removed {removed_count} tags from task",
        "task_id": task_id,
        "tags_requested_removal": len(tag_ids),
        "tags_actually_removed": removed_count
    }


@router.get("/tasks/{task_id}/tags", response_model=List[Tag])
def get_tags_for_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tags associated with a specific task
    """
    # Verify the task belongs to the user
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")

    tag_service = TagService(db)
    tags = tag_service.get_tags_for_task(task_id)

    return tags


@router.get("/suggestions", response_model=List[Tag])
def get_tag_suggestions(
    input_text: str = Query(..., description="Input text to get tag suggestions for"),
    threshold: float = Query(0.8, ge=0.0, le=1.0, description="Similarity threshold for suggestions"),
    limit: int = Query(5, ge=1, le=20, description="Maximum number of suggestions to return"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get tag suggestions based on input text similarity
    """
    tag_service = TagService(db)
    suggestions = tag_service.get_suggested_tags(input_text, current_user["id"], threshold)

    # Limit the results
    return suggestions[:limit]


@router.get("/popular", response_model=List[dict])
def get_popular_tags(
    limit: int = Query(10, ge=1, le=50, description="Number of popular tags to return"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get popular tags for the current user based on usage frequency
    """
    tag_service = TagService(db)
    popular_tags_data = tag_service.get_popular_tags(current_user["id"], limit)

    # Format the response
    result = []
    for item in popular_tags_data:
        result.append({
            "tag": item["tag"],
            "usage_count": item["usage_count"]
        })

    return result


@router.post("/{tag_id}/rename")
def rename_tag(
    tag_id: int,
    new_name: str = Query(..., description="New name for the tag"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Rename a tag
    """
    tag_service = TagService(db)

    try:
        tag = tag_service.update_tag(tag_id, current_user["id"], name=new_name)

        if not tag:
            raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

        # Publish event
        event_data = {
            "event_type": "tag_renamed",
            "tag_id": tag.id,
            "user_id": current_user["id"],
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "old_name": tag.name,  # This would be the old name before update
                "new_name": new_name,
                "description": tag.description,
                "color": tag.color
            }
        }

        try:
            publish_event(event_data)
        except Exception as e:
            # Log the error but don't fail the request
            print(f"Failed to publish event: {e}")

        return {
            "message": "Tag renamed successfully",
            "tag_id": tag.id,
            "new_name": new_name
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{tag_id}/usage-stats")
def get_tag_usage_stats(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get usage statistics for a specific tag
    """
    # First verify the tag belongs to the user
    tag_service = TagService(db)
    tag = tag_service.get_tag_by_id(tag_id, current_user["id"])

    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

    # Get usage count
    from sqlalchemy import func
    from ...models.tag_model import TaskTagLink

    usage_count = db.query(func.count(TaskTagLink.task_id)).filter(
        TaskTagLink.tag_id == tag_id
    ).scalar()

    # Get tasks associated with this tag
    tasks = tag_service.get_tags_for_task(tag_id)

    return {
        "tag_id": tag_id,
        "tag_name": tag.name,
        "usage_count": usage_count,
        "associated_tasks": len(tasks),
        "created_at": tag.created_at,
        "updated_at": tag.updated_at
    }