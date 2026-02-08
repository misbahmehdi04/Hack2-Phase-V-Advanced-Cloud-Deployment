from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json

from ...database import get_db
from ...models.task_models import Task
from ...schemas.task_schemas import TaskCreate, TaskUpdate, TaskResponse
from ... import crud
from ...core.security import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.get("/", response_model=List[TaskResponse])
def get_tasks(
    skip: int = 0,
    limit: int = 100,
    completed: Optional[bool] = None,
    due_after: Optional[datetime] = None,
    due_before: Optional[datetime] = None,
    priority: Optional[int] = None,
    tag: Optional[str] = None,
    include_recurring: bool = True,
    include_instances: bool = True,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tasks for the current user with optional filtering
    """
    # Build query based on filters
    query_filters = {"user_id": current_user["id"], "skip": skip, "limit": limit}

    if completed is not None:
        query_filters["completed"] = completed
    if due_after:
        query_filters["due_after"] = due_after
    if due_before:
        query_filters["due_before"] = due_before
    if priority is not None:
        query_filters["priority"] = priority
    if tag:
        query_filters["tag"] = tag

    # Filter for recurring tasks vs instances
    if not include_recurring:
        query_filters["parent_task_id_is_null"] = True
    elif not include_instances:
        # Only master tasks (those that are not instances of recurring tasks)
        query_filters["is_recurring_template"] = True

    tasks = crud.get_filtered_tasks(db, **query_filters)

    return tasks


@router.get("/recurring", response_model=List[TaskResponse])
def get_recurring_related_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tasks related to recurring tasks (both templates and instances)
    """
    # Get recurring task templates
    templates = crud.get_tasks_by_parent_null(db, current_user["id"])

    # Get recurring task instances
    instances = crud.get_tasks_by_parent_not_null(db, current_user["id"])

    # Combine and return
    all_tasks = templates + instances

    return all_tasks


@router.get("/master-tasks", response_model=List[TaskResponse])
def get_master_tasks(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get only master tasks (recurring task templates, not instances)
    """
    tasks = crud.get_tasks_by_parent_null(
        db,
        current_user["id"],
        skip=skip,
        limit=limit
    )

    return tasks


@router.get("/instances", response_model=List[TaskResponse])
def get_task_instances(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get only task instances (generated from recurring templates)
    """
    tasks = crud.get_tasks_by_parent_not_null(
        db,
        current_user["id"],
        skip=skip,
        limit=limit
    )

    return tasks


@router.get("/grouped", response_model=dict)
def get_grouped_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get tasks grouped by recurring templates and their instances
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Group by parent_task_id
    grouped_tasks = {}

    # Group master tasks separately
    master_tasks = [task for task in all_tasks if task.parent_task_id is None]
    grouped_tasks["master_tasks"] = master_tasks

    # Group instances by their parent
    instances_by_parent = {}
    for task in all_tasks:
        if task.parent_task_id is not None:
            if task.parent_task_id not in instances_by_parent:
                instances_by_parent[task.parent_task_id] = []
            instances_by_parent[task.parent_task_id].append(task)

    grouped_tasks["instances_by_parent"] = instances_by_parent

    return grouped_tasks


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a specific task by ID
    """
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")

    return task


@router.post("/", response_model=TaskResponse)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new task
    """
    # Prepare the database object
    db_task = Task(
        title=task.title,
        description=task.description,
        user_id=current_user["id"],
        due_date=task.due_date,
        priority=task.priority,
        tags=json.dumps(task.tags) if task.tags else None,
        recurrence_rule=task.recurrence_rule,
        next_occurrence=task.next_occurrence,
        completed=task.completed or False
    )

    # Save to database
    db_task = crud.create_task(db, db_task)

    return db_task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_update: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update an existing task
    """
    db_task = crud.get_task(db, task_id)

    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    if db_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this task")

    # Update fields if provided
    if task_update.title is not None:
        db_task.title = task_update.title
    if task_update.description is not None:
        db_task.description = task_update.description
    if task_update.completed is not None:
        db_task.completed = task_update.completed
    if task_update.due_date is not None:
        db_task.due_date = task_update.due_date
    if task_update.priority is not None:
        db_task.priority = task_update.priority
    if task_update.tags is not None:
        db_task.tags = json.dumps(task_update.tags)
    if task_update.recurrence_rule is not None:
        db_task.recurrence_rule = task_update.recurrence_rule
    if task_update.next_occurrence is not None:
        db_task.next_occurrence = task_update.next_occurrence

    db.commit()
    db.refresh(db_task)

    return db_task


@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a task
    """
    db_task = crud.get_task(db, task_id)

    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    if db_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this task")

    success = crud.delete_task(db, task_id)

    if not success:
        raise HTTPException(status_code=400, detail="Could not delete task")

    return {"message": "Task deleted successfully"}