from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json

from ...database import get_db
from ...models.recurring_task_model import RecurringTask, RecurringTaskService
from ...schemas.recurring_task_schemas import RecurringTaskCreate, RecurringTaskResponse, RecurringTaskUpdate
from ... import crud
from ...core.security import get_current_user
from ...services.event_publisher import publish_event

router = APIRouter(prefix="/recurring-tasks", tags=["recurring-tasks"])

@router.post("/", response_model=RecurringTaskResponse)
def create_recurring_task(
    recurring_task: RecurringTaskCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new recurring task template
    """
    # Validate the RRULE string
    if not RecurringTaskService.validate_rrule(recurring_task.recurrence_rule):
        raise HTTPException(
            status_code=400,
            detail="Invalid recurrence rule format. Must follow RRULE standard."
        )

    # Calculate the next occurrence
    next_occurrence = RecurringTaskService.generate_next_occurrence(
        recurring_task.recurrence_rule,
        recurring_task.due_date_template or datetime.utcnow()
    )

    # Prepare the database object
    db_recurring_task = RecurringTask(
        title=recurring_task.title,
        description=recurring_task.description,
        recurrence_rule=recurring_task.recurrence_rule,
        user_id=current_user["id"],
        due_date_template=recurring_task.due_date_template,
        priority_template=recurring_task.priority_template,
        tags_template=json.dumps(recurring_task.tags_template) if recurring_task.tags_template else None,
        is_active=recurring_task.is_active,
        next_occurrence=next_occurrence
    )

    # Save to database
    db.add(db_recurring_task)
    db.commit()
    db.refresh(db_recurring_task)

    # Publish event
    event_data = {
        "event_type": "recurring_task_created",
        "recurring_task_id": db_recurring_task.id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "title": db_recurring_task.title,
            "recurrence_rule": db_recurring_task.recurrence_rule,
            "due_date_template": db_recurring_task.due_date_template.isoformat() if db_recurring_task.due_date_template else None,
            "next_occurrence": db_recurring_task.next_occurrence.isoformat() if db_recurring_task.next_occurrence else None
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return db_recurring_task


@router.get("/{recurring_task_id}", response_model=RecurringTaskResponse)
def get_recurring_task(
    recurring_task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a specific recurring task by ID
    """
    recurring_task = crud.get_recurring_task_by_id(db, recurring_task_id)

    if not recurring_task:
        raise HTTPException(status_code=404, detail="Recurring task not found")

    if recurring_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this recurring task")

    return recurring_task


@router.get("/", response_model=List[RecurringTaskResponse])
def get_recurring_tasks(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all recurring tasks for the current user
    """
    recurring_tasks = crud.get_recurring_tasks(
        db,
        user_id=current_user["id"],
        skip=skip,
        limit=limit,
        is_active=is_active
    )

    return recurring_tasks


@router.put("/{recurring_task_id}", response_model=RecurringTaskResponse)
def update_recurring_task(
    recurring_task_id: int,
    recurring_task_update: RecurringTaskUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update an existing recurring task
    """
    db_recurring_task = crud.get_recurring_task_by_id(db, recurring_task_id)

    if not db_recurring_task:
        raise HTTPException(status_code=404, detail="Recurring task not found")

    if db_recurring_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this recurring task")

    # Update fields if provided
    if recurring_task_update.title is not None:
        db_recurring_task.title = recurring_task_update.title
    if recurring_task_update.description is not None:
        db_recurring_task.description = recurring_task_update.description
    if recurring_task_update.recurrence_rule is not None:
        # Validate the RRULE string
        if not RecurringTaskService.validate_rrule(recurring_task_update.recurrence_rule):
            raise HTTPException(
                status_code=400,
                detail="Invalid recurrence rule format. Must follow RRULE standard."
            )
        db_recurring_task.recurrence_rule = recurring_task_update.recurrence_rule
    if recurring_task_update.due_date_template is not None:
        db_recurring_task.due_date_template = recurring_task_update.due_date_template
    if recurring_task_update.priority_template is not None:
        db_recurring_task.priority_template = recurring_task_update.priority_template
    if recurring_task_update.tags_template is not None:
        db_recurring_task.tags_template = json.dumps(recurring_task_update.tags_template)
    if recurring_task_update.is_active is not None:
        db_recurring_task.is_active = recurring_task_update.is_active

    # Update the next occurrence if recurrence rule changed
    if recurring_task_update.recurrence_rule is not None:
        db_recurring_task.next_occurrence = RecurringTaskService.generate_next_occurrence(
            db_recurring_task.recurrence_rule,
            db_recurring_task.due_date_template or datetime.utcnow()
        )

    db.commit()
    db.refresh(db_recurring_task)

    # Publish event
    event_data = {
        "event_type": "recurring_task_updated",
        "recurring_task_id": db_recurring_task.id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "title": db_recurring_task.title,
            "recurrence_rule": db_recurring_task.recurrence_rule,
            "is_active": db_recurring_task.is_active,
            "next_occurrence": db_recurring_task.next_occurrence.isoformat() if db_recurring_task.next_occurrence else None
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return db_recurring_task


@router.delete("/{recurring_task_id}")
def delete_recurring_task(
    recurring_task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a recurring task
    """
    db_recurring_task = crud.get_recurring_task_by_id(db, recurring_task_id)

    if not db_recurring_task:
        raise HTTPException(status_code=404, detail="Recurring task not found")

    if db_recurring_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this recurring task")

    # Mark as inactive instead of hard delete
    db_recurring_task.is_active = False
    db.commit()

    # Publish event
    event_data = {
        "event_type": "recurring_task_deleted",
        "recurring_task_id": db_recurring_task.id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "title": db_recurring_task.title
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {"message": "Recurring task marked as deleted"}


@router.post("/{recurring_task_id}/generate-next")
def generate_next_instance(
    recurring_task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Manually generate the next instance for a recurring task
    """
    db_recurring_task = crud.get_recurring_task_by_id(db, recurring_task_id)

    if not db_recurring_task:
        raise HTTPException(status_code=404, detail="Recurring task not found")

    if db_recurring_task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this recurring task")

    if not db_recurring_task.is_active:
        raise HTTPException(status_code=400, detail="Cannot generate instance for inactive recurring task")

    # Calculate the next occurrence
    next_occurrence = RecurringTaskService.generate_next_occurrence(
        db_recurring_task.recurrence_rule,
        db_recurring_task.due_date_template or datetime.utcnow(),
        after=db_recurring_task.next_occurrence
    )

    if next_occurrence:
        db_recurring_task.next_occurrence = next_occurrence
        db_recurring_task.last_generated = datetime.utcnow()
        db.commit()
        db.refresh(db_recurring_task)

        return {
            "message": "Next instance generated successfully",
            "next_occurrence": next_occurrence.isoformat()
        }
    else:
        raise HTTPException(status_code=400, detail="Could not calculate next occurrence")