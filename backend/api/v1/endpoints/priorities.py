from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from enum import IntEnum
from datetime import datetime

from ...database import get_db
from ...models.task_models import Task
from ... import crud
from ...core.security import get_current_user
from ...services.event_publisher import publish_event
from ...models.priority_model import PriorityEnum, PriorityService

router = APIRouter(prefix="/priorities", tags=["priorities"])

@router.patch("/tasks/{task_id}/priority")
def update_task_priority(
    task_id: int,
    priority: int = Query(..., ge=0, le=3, description="Priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update the priority of a specific task
    """
    # Get the task from the database
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this task")

    # Validate the priority value
    if not PriorityService.validate_priority(priority):
        raise HTTPException(status_code=400, detail="Invalid priority value. Must be 0 (Low), 1 (Medium), 2 (High), or 3 (Urgent)")

    # Update the task with the new priority
    old_priority = task.priority
    task.priority = priority
    task.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(task)

    # Publish event
    event_data = {
        "event_type": "task_priority_updated",
        "task_id": task_id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "old_priority": int(old_priority),
            "new_priority": priority,
            "task_title": task.title,
            "priority_label": PriorityEnum(priority).to_string()
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {
        "message": "Priority updated successfully",
        "task_id": task_id,
        "old_priority": int(old_priority),
        "new_priority": priority,
        "task": task
    }


@router.get("/tasks/{task_id}/priority")
def get_task_priority(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get the priority of a specific task
    """
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")

    return {
        "task_id": task_id,
        "priority": int(task.priority),
        "priority_label": task.get_priority_label(),
        "priority_color": task.get_priority_color(),
        "priority_description": task.get_priority_description(),
        "is_high_priority": task.is_high_priority(),
        "is_urgent": task.is_urgent()
    }


@router.get("/priorities/info")
def get_priority_information():
    """
    Get information about all priority levels
    """
    return {
        "priorities": PriorityService.get_all_priorities_info(),
        "priority_enum_values": {
            "LOW": 0,
            "MEDIUM": 1,
            "HIGH": 2,
            "URGENT": 3
        }
    }


@router.get("/tasks")
def get_tasks_by_priority(
    priority: int = Query(None, ge=0, le=3, description="Filter by priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    min_priority: int = Query(None, ge=0, le=3, description="Minimum priority level (inclusive)"),
    max_priority: int = Query(None, ge=0, le=3, description="Maximum priority level (inclusive)"),
    sort_by: str = Query("priority", description="Sort by: priority, due_date, created_at"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get tasks filtered by priority with optional sorting
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Apply priority filters
    filtered_tasks = []

    for task in all_tasks:
        include_task = True

        # Exact priority filter
        if priority is not None:
            if int(task.priority) != priority:
                include_task = False

        # Minimum priority filter
        if min_priority is not None:
            if int(task.priority) < min_priority:
                include_task = False

        # Maximum priority filter
        if max_priority is not None:
            if int(task.priority) > max_priority:
                include_task = False

        if include_task:
            filtered_tasks.append(task)

    # Sort the tasks
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "priority":
        filtered_tasks.sort(key=lambda t: int(t.priority), reverse=reverse_sort)
    elif sort_by == "due_date":
        filtered_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
    elif sort_by == "created_at":
        filtered_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
    else:  # Default to priority
        filtered_tasks.sort(key=lambda t: int(t.priority), reverse=reverse_sort)

    return {
        "tasks": filtered_tasks,
        "total_count": len(filtered_tasks),
        "filters_applied": {
            "priority": priority,
            "min_priority": min_priority,
            "max_priority": max_priority
        },
        "sorting": {
            "by": sort_by,
            "order": sort_order
        }
    }


@router.get("/tasks/priority-summary")
def get_priority_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a summary of tasks by priority level
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Count tasks by priority
    summary = {
        "low_priority": 0,
        "medium_priority": 0,
        "high_priority": 0,
        "urgent_priority": 0,
        "total_tasks": len(all_tasks),
        "high_priority_tasks": [],  # Tasks with HIGH or URGENT priority
        "urgent_tasks": []          # Tasks with URGENT priority
    }

    for task in all_tasks:
        if task.priority == PriorityEnum.LOW:
            summary["low_priority"] += 1
        elif task.priority == PriorityEnum.MEDIUM:
            summary["medium_priority"] += 1
        elif task.priority == PriorityEnum.HIGH:
            summary["high_priority"] += 1
            summary["high_priority_tasks"].append(task)
        elif task.priority == PriorityEnum.URGENT:
            summary["urgent_priority"] += 1
            summary["urgent_tasks"].append(task)

    # Sort the high priority and urgent tasks by due date
    summary["high_priority_tasks"].sort(key=lambda t: (t.due_date is None, t.due_date))
    summary["urgent_tasks"].sort(key=lambda t: (t.due_date is None, t.due_date))

    return summary


@router.post("/tasks/batch-priority-update")
def batch_update_task_priority(
    task_ids: List[int] = Query(..., description="List of task IDs to update"),
    priority: int = Query(..., ge=0, le=3, description="New priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update the priority for multiple tasks at once
    """
    # Validate the priority value
    if not PriorityService.validate_priority(priority):
        raise HTTPException(status_code=400, detail="Invalid priority value. Must be 0 (Low), 1 (Medium), 2 (High), or 3 (Urgent)")

    # Get all tasks that belong to the user
    updated_tasks = []
    failed_updates = []

    for task_id in task_ids:
        try:
            # Get the task from the database
            task = crud.get_task(db, task_id)

            if not task:
                failed_updates.append({"task_id": task_id, "reason": "Task not found"})
                continue

            if task.user_id != current_user["id"]:
                failed_updates.append({"task_id": task_id, "reason": "Not authorized"})
                continue

            # Update the priority
            old_priority = task.priority
            task.priority = priority
            task.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(task)
            updated_tasks.append({
                "task_id": task_id,
                "old_priority": int(old_priority),
                "new_priority": priority,
                "title": task.title
            })

            # Publish event for each task
            event_data = {
                "event_type": "task_priority_updated",
                "task_id": task_id,
                "user_id": current_user["id"],
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "old_priority": int(old_priority),
                    "new_priority": priority,
                    "task_title": task.title,
                    "priority_label": PriorityEnum(priority).to_string()
                }
            }

            try:
                publish_event(event_data)
            except Exception as e:
                print(f"Failed to publish event for task {task_id}: {e}")

        except Exception as e:
            failed_updates.append({"task_id": task_id, "reason": str(e)})

    return {
        "message": f"Batch update completed. {len(updated_tasks)} tasks updated, {len(failed_updates)} failed.",
        "updated_tasks": updated_tasks,
        "failed_updates": failed_updates
    }


@router.get("/tasks/high-priority")
def get_high_priority_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    include_urgent: bool = Query(True, description="Include urgent tasks in the result"),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at"),
    sort_order: str = Query("asc", description="Sort order: asc or desc")
):
    """
    Get all high priority tasks (and optionally urgent tasks)
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Filter for high priority tasks
    high_priority_tasks = []

    for task in all_tasks:
        if task.priority == PriorityEnum.HIGH or (include_urgent and task.priority == PriorityEnum.URGENT):
            high_priority_tasks.append(task)

    # Sort the tasks
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "priority":
        high_priority_tasks.sort(key=lambda t: int(t.priority), reverse=reverse_sort)
    elif sort_by == "due_date":
        high_priority_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
    elif sort_by == "created_at":
        high_priority_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
    else:  # Default to due_date
        high_priority_tasks.sort(key=lambda t: (t.due_date is None, t.due_date))

    return {
        "tasks": high_priority_tasks,
        "total_count": len(high_priority_tasks),
        "include_urgent": include_urgent,
        "sorting": {
            "by": sort_by,
            "order": sort_order
        }
    }