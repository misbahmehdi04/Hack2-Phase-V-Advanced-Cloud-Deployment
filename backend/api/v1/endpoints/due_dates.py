from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import json

from ...database import get_db
from ...models.task_models import Task
from ... import crud
from ...core.security import get_current_user
from ...services.event_publisher import publish_event
from ...models.due_date_model import DueDateService

router = APIRouter(prefix="/due-dates", tags=["due-dates"])

@router.patch("/tasks/{task_id}/due-date")
def update_task_due_date(
    task_id: int,
    due_date: datetime = Query(..., description="New due date for the task"),
    timezone: str = Query("UTC", description="Timezone for the due date"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Update the due date for a specific task
    """
    # Get the task from the database
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this task")

    # Convert the due date to the specified timezone
    try:
        timezone_aware_date = DueDateService.get_timezone_aware_datetime(due_date, timezone)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid timezone or date format: {str(e)}")

    # Validate the due date
    if not DueDateService.validate_due_date(timezone_aware_date):
        raise HTTPException(status_code=400, detail="Due date cannot be in the past")

    # Update the task with the new due date
    task.due_date = timezone_aware_date
    task.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(task)

    # Publish event
    event_data = {
        "event_type": "task_due_date_updated",
        "task_id": task_id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "due_date": timezone_aware_date.isoformat(),
            "timezone": timezone,
            "task_title": task.title
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {"message": "Due date updated successfully", "task": task}


@router.get("/tasks/{task_id}/due-date-status")
def get_task_due_date_status(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get the due date status for a specific task
    """
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")

    if not task.due_date:
        return {"status": "no_due_date", "summary": "No due date set"}

    # Create a temporary object with the due_date_mixin methods
    class TempTask:
        def __init__(self, due_date):
            self.due_date = due_date

    temp_task = TempTask(task.due_date)

    # Check if the task is overdue
    current_time = datetime.now(task.due_date.tzinfo)
    is_overdue = task.due_date < current_time

    # Calculate days until due
    due_date_only = task.due_date.date()
    current_date = current_time.date()
    days_diff = (due_date_only - current_date).days

    # Determine status
    if is_overdue:
        status = "overdue"
        summary = f"Overdue by {abs(days_diff)} day(s)"
    elif days_diff == 0:
        status = "due_today"
        summary = "Due today"
    elif days_diff == 1:
        status = "due_tomorrow"
        summary = "Due tomorrow"
    elif days_diff <= 7:
        status = "due_soon"
        summary = f"Due in {days_diff} day(s)"
    else:
        status = "due_future"
        summary = f"Due in {days_diff} day(s)"

    return {
        "status": status,
        "summary": summary,
        "due_date": task.due_date.isoformat(),
        "days_until_due": days_diff if not is_overdue else -abs(days_diff),
        "is_overdue": is_overdue
    }


@router.get("/upcoming-tasks")
def get_upcoming_tasks(
    days_ahead: int = Query(7, ge=1, le=365, description="Number of days ahead to check for due tasks"),
    timezone: str = Query("UTC", description="Timezone to use for calculations"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all tasks due within the specified number of days
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Filter for tasks with due dates
    tasks_with_due_dates = [task for task in all_tasks if task.due_date is not None]

    # Filter for tasks due within the specified number of days
    upcoming_tasks = []
    now = datetime.now(pytz.timezone(timezone))

    for task in tasks_with_due_dates:
        # Convert task due date to the specified timezone for comparison
        task_due_date_localized = task.due_date.astimezone(pytz.timezone(timezone))
        current_date = now.date()
        due_date = task_due_date_localized.date()

        days_diff = (due_date - current_date).days

        if 0 <= days_diff <= days_ahead:
            # Add additional info to the task
            task.days_until_due = days_diff
            task.is_overdue = days_diff < 0
            upcoming_tasks.append(task)

    # Sort by due date
    upcoming_tasks.sort(key=lambda t: t.due_date)

    return {
        "upcoming_tasks": upcoming_tasks,
        "count": len(upcoming_tasks),
        "days_ahead": days_ahead,
        "timezone": timezone
    }


@router.get("/overdue-tasks")
def get_overdue_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all overdue tasks for the current user
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Filter for tasks with due dates that are in the past
    overdue_tasks = []
    now = datetime.utcnow()

    for task in all_tasks:
        if task.due_date and task.due_date < now:
            # Add overdue info to the task
            days_overdue = (now.date() - task.due_date.date()).days
            task.days_overdue = days_overdue
            overdue_tasks.append(task)

    # Sort by how overdue they are (most overdue first)
    overdue_tasks.sort(key=lambda t: t.due_date)

    return {
        "overdue_tasks": overdue_tasks,
        "count": len(overdue_tasks)
    }


@router.get("/due-date-summary")
def get_due_date_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a summary of due date status for all tasks
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Categorize tasks by due date status
    now = datetime.utcnow()
    no_due_date = 0
    overdue = 0
    due_today = 0
    due_tomorrow = 0
    due_this_week = 0
    due_future = 0

    for task in all_tasks:
        if not task.due_date:
            no_due_date += 1
        elif task.due_date < now:
            overdue += 1
        else:
            # Task is not overdue, categorize by date
            due_date = task.due_date.date()
            current_date = now.date()
            days_diff = (due_date - current_date).days

            if days_diff == 0:
                due_today += 1
            elif days_diff == 1:
                due_tomorrow += 1
            elif days_diff <= 7:
                due_this_week += 1
            else:
                due_future += 1

    return {
        "total_tasks": len(all_tasks),
        "no_due_date": no_due_date,
        "overdue": overdue,
        "due_today": due_today,
        "due_tomorrow": due_tomorrow,
        "due_this_week": due_this_week,
        "due_future": due_future
    }


@router.post("/tasks/{task_id}/schedule-reminder")
def schedule_due_date_reminder(
    task_id: int,
    reminder_hours_before: int = Query(24, ge=1, le=168, description="Hours before due date to send reminder"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Schedule a reminder for a task before its due date
    """
    task = crud.get_task(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")

    if not task.due_date:
        raise HTTPException(status_code=400, detail="Task has no due date")

    # Calculate when the reminder should be sent
    reminder_time = task.due_date - timedelta(hours=reminder_hours_before)

    # In a real implementation, this would schedule a background task
    # For now, we'll just return the calculated reminder time
    event_data = {
        "event_type": "reminder_scheduled",
        "task_id": task_id,
        "user_id": current_user["id"],
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "due_date": task.due_date.isoformat(),
            "reminder_time": reminder_time.isoformat(),
            "hours_before": reminder_hours_before,
            "task_title": task.title
        }
    }

    try:
        publish_event(event_data)
    except Exception as e:
        # Log the error but don't fail the request
        print(f"Failed to publish event: {e}")

    return {
        "message": "Reminder scheduled successfully",
        "task_id": task_id,
        "due_date": task.due_date.isoformat(),
        "reminder_time": reminder_time.isoformat(),
        "hours_before": reminder_hours_before
    }