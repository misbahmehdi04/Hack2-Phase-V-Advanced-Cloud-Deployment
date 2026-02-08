from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session, select, func
from typing import List, Optional
from backend.db import get_session
from backend.models import Task, User
from backend.auth import get_current_user
from backend.schemas.task import TaskCreate, TaskUpdate, TaskResponse
from backend.schemas.response import StandardResponse, PaginatedResponse
from backend.utils.errors import TaskNotFoundError, UnauthorizedError
import uuid

router = APIRouter()


@router.post("/", response_model=TaskResponse)
def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new task for the current user"""
    task = Task(
        title=task_data.title,
        description=task_data.description,
        status=task_data.status or "todo",
        priority=task_data.priority or "medium",
        due_date=task_data.due_date,
        user_id=current_user.id
    )
    session.add(task)
    session.commit()
    session.refresh(task)

    return TaskResponse.from_orm(task)


@router.get("/", response_model=PaginatedResponse)
def get_tasks(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    status_filter: Optional[str] = Query(None, description="Filter by status: todo, done"),
    priority_filter: Optional[str] = Query(None, description="Filter by priority: low, medium, high"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Get all tasks for the current user with optional filtering and pagination"""
    # Count total tasks for pagination metadata
    count_query = select(func.count(Task.id)).where(Task.user_id == current_user.id)

    # Apply filters to count query
    if status_filter:
        count_query = count_query.where(Task.status == status_filter)
    if priority_filter:
        count_query = count_query.where(Task.priority == priority_filter)

    total = session.exec(count_query).one()

    # Build main query
    query = select(Task).where(Task.user_id == current_user.id)

    # Apply filters
    if status_filter:
        query = query.where(Task.status == status_filter)
    if priority_filter:
        query = query.where(Task.priority == priority_filter)

    # Apply pagination
    query = query.offset(offset).limit(limit).order_by(Task.created_at.desc())

    tasks = session.exec(query).all()

    # Convert to response format
    task_responses = [TaskResponse.from_orm(task) for task in tasks]

    # Calculate if there are more results
    has_next = (offset + limit) < total

    return PaginatedResponse(
        success=True,
        data=task_responses,
        total=total,
        limit=limit,
        offset=offset,
        has_next=has_next
    )


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get a specific task by ID if owned by current user"""
    task = session.get(Task, task_id)

    if not task:
        raise TaskNotFoundError(str(task_id))

    if task.user_id != current_user.id:
        raise UnauthorizedError()

    return TaskResponse.from_orm(task)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: uuid.UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Update a specific task if owned by current user"""
    task = session.get(Task, task_id)

    if not task:
        raise TaskNotFoundError(str(task_id))

    if task.user_id != current_user.id:
        raise UnauthorizedError()

    # Update task fields
    for field, value in task_data.dict(exclude_unset=True).items():
        setattr(task, field, value)

    session.add(task)
    session.commit()
    session.refresh(task)

    return TaskResponse.from_orm(task)


@router.delete("/{task_id}", response_model=StandardResponse)
def delete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a specific task if owned by current user"""
    task = session.get(Task, task_id)

    if not task:
        raise TaskNotFoundError(str(task_id))

    if task.user_id != current_user.id:
        raise UnauthorizedError()

    session.delete(task)
    session.commit()

    return StandardResponse(
        success=True,
        message="Task deleted successfully"
    )