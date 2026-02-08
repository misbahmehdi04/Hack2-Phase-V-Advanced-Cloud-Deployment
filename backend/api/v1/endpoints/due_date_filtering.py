from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import json

from ...database import get_db
from ...models.task_models import Task
from ... import crud
from ...core.security import get_current_user
from ...utils.due_date_validator import DueDateValidator

router = APIRouter(prefix="/due-date-filtering", tags=["due-date-filtering"])

@router.get("/tasks")
def get_filtered_tasks_by_due_date(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    sort_by: str = Query("due_date", description="Sort by due_date, priority, or created_at"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    include_no_due_date: bool = Query(True, description="Include tasks without due dates"),
    status_filter: str = Query("", description="Filter by status: overdue, due_today, due_tomorrow, due_this_week, future"),
    priority_filter: Optional[int] = Query(None, description="Filter by priority level (0-3)"),
    skip: int = 0,
    limit: int = 100
):
    """
    Get tasks filtered by due date with various sorting and filtering options
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)  # Get all to filter

    # Apply due date filters
    filtered_tasks = []

    for task in all_tasks:
        # Check due date filters
        if due_after and task.due_date and task.due_date < due_after:
            continue
        if due_before and task.due_date and task.due_date > due_before:
            continue

        # Check if task has no due date
        has_due_date = task.due_date is not None
        if not include_no_due_date and not has_due_date:
            continue

        # Check status filter
        if status_filter:
            if not has_due_date and status_filter != "no_due_date":
                continue

            if has_due_date:
                now = datetime.utcnow()

                if status_filter == "overdue" and task.due_date >= now:
                    continue
                elif status_filter == "due_today":
                    if not (task.due_date.date() == now.date()):
                        continue
                elif status_filter == "due_tomorrow":
                    tomorrow = now.date() + timedelta(days=1)
                    if not (task.due_date.date() == tomorrow):
                        continue
                elif status_filter == "due_this_week":
                    next_week = now.date() + timedelta(days=7)
                    if not (now.date() < task.due_date.date() <= next_week):
                        continue
                elif status_filter == "future":
                    if not (task.due_date > now):
                        continue

        # Check priority filter
        if priority_filter is not None and task.priority != priority_filter:
            continue

        filtered_tasks.append(task)

    # Apply pagination after filtering
    start_idx = skip
    end_idx = min(skip + limit, len(filtered_tasks))
    paginated_tasks = filtered_tasks[start_idx:end_idx]

    # Sort the tasks
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "due_date":
        paginated_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
    elif sort_by == "priority":
        paginated_tasks.sort(key=lambda t: (t.priority is None, t.priority), reverse=reverse_sort)
    elif sort_by == "created_at":
        paginated_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
    else:  # Default to due_date
        paginated_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)

    return {
        "tasks": paginated_tasks,
        "total_count": len(filtered_tasks),
        "filtered_count": len(paginated_tasks),
        "skip": skip,
        "limit": limit
    }


@router.get("/tasks/grouped-by-due-date")
def get_tasks_grouped_by_due_date(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    group_by: str = Query("day", description="Group by: day, week, month, quarter, year"),
    include_overdue: bool = Query(True, description="Include overdue tasks"),
    include_no_due_date: bool = Query(True, description="Include tasks without due dates")
):
    """
    Get tasks grouped by due date intervals
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Group tasks by due date
    grouped_tasks = {}
    now = datetime.utcnow()

    for task in all_tasks:
        # Skip tasks without due dates if not included
        if not task.due_date and not include_no_due_date:
            continue

        # Skip overdue tasks if not included
        if task.due_date and task.due_date < now and not include_overdue:
            continue

        # Determine the group key based on the group_by parameter
        if not task.due_date:
            group_key = "no_due_date"
        elif group_by == "day":
            group_key = task.due_date.strftime("%Y-%m-%d")
        elif group_by == "week":
            # Get the Monday of the week
            week_start = task.due_date - timedelta(days=task.due_date.weekday())
            group_key = week_start.strftime("%Y-%W")
        elif group_by == "month":
            group_key = task.due_date.strftime("%Y-%m")
        elif group_by == "quarter":
            quarter = (task.due_date.month - 1) // 3 + 1
            group_key = f"{task.due_date.year}-Q{quarter}"
        elif group_by == "year":
            group_key = str(task.due_date.year)
        else:
            group_key = task.due_date.strftime("%Y-%m-%d")  # Default to day

        # Add task to the appropriate group
        if group_key not in grouped_tasks:
            grouped_tasks[group_key] = []
        grouped_tasks[group_key].append(task)

    # Sort tasks within each group by due date
    for group in grouped_tasks.values():
        group.sort(key=lambda t: (t.due_date is None, t.due_date))

    return {
        "grouping_type": group_by,
        "groups": grouped_tasks,
        "total_tasks": sum(len(tasks) for tasks in grouped_tasks.values()),
        "num_groups": len(grouped_tasks)
    }


@router.get("/tasks/due-date-summary")
def get_due_date_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get a summary of tasks by due date categories
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    now = datetime.utcnow()
    summary = {
        "total_tasks": len(all_tasks),
        "tasks_with_due_date": 0,
        "tasks_without_due_date": 0,
        "overdue": 0,
        "due_today": 0,
        "due_tomorrow": 0,
        "due_within_7_days": 0,
        "due_within_30_days": 0,
        "due_future": 0
    }

    for task in all_tasks:
        if not task.due_date:
            summary["tasks_without_due_date"] += 1
            continue

        summary["tasks_with_due_date"] += 1

        # Calculate days difference
        days_diff = (task.due_date.date() - now.date()).days

        if task.due_date < now:
            summary["overdue"] += 1
        elif days_diff == 0:
            summary["due_today"] += 1
        elif days_diff == 1:
            summary["due_tomorrow"] += 1
        elif days_diff <= 7:
            summary["due_within_7_days"] += 1
        elif days_diff <= 30:
            summary["due_within_30_days"] += 1
        else:
            summary["due_future"] += 1

    # Add calculated fields
    summary["due_within_7_days_total"] = summary["due_today"] + summary["due_tomorrow"] + summary["due_within_7_days"]
    summary["due_soon"] = summary["due_today"] + summary["due_tomorrow"] + summary["due_within_7_days"]

    return summary


@router.get("/tasks/sorted")
def get_sorted_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at, title"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    priority_filter: Optional[int] = Query(None, description="Filter by priority level (0-3)"),
    completed_filter: Optional[bool] = Query(None, description="Filter by completion status"),
    skip: int = 0,
    limit: int = 100
):
    """
    Get tasks sorted by various criteria with optional filtering
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Apply filters
    filtered_tasks = []
    for task in all_tasks:
        # Priority filter
        if priority_filter is not None and task.priority != priority_filter:
            continue

        # Completion filter
        if completed_filter is not None and task.completed != completed_filter:
            continue

        filtered_tasks.append(task)

    # Sort the tasks
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "due_date":
        filtered_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
    elif sort_by == "priority":
        filtered_tasks.sort(key=lambda t: (t.priority is None, t.priority), reverse=reverse_sort)
    elif sort_by == "created_at":
        filtered_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
    elif sort_by == "title":
        filtered_tasks.sort(key=lambda t: (t.title is None, t.title.lower()), reverse=reverse_sort)
    else:  # Default to due_date
        filtered_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)

    # Apply pagination
    start_idx = skip
    end_idx = min(skip + limit, len(filtered_tasks))
    paginated_tasks = filtered_tasks[start_idx:end_idx]

    return {
        "tasks": paginated_tasks,
        "total_count": len(filtered_tasks),
        "sorted_by": sort_by,
        "sort_order": sort_order,
        "skip": skip,
        "limit": limit
    }


@router.get("/tasks/search-by-due-date")
def search_tasks_by_due_date_pattern(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    date_pattern: str = Query(..., description="Date pattern to search for (e.g., '2023-12', '2023-W50')"),
    search_type: str = Query("contains", description="Type of search: contains, starts_with, ends_with")
):
    """
    Search tasks by due date patterns
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Filter tasks based on date pattern
    matching_tasks = []
    for task in all_tasks:
        if not task.due_date:
            continue

        date_str = task.due_date.strftime("%Y-%m-%d %H:%M:%S")

        if search_type == "contains" and date_pattern in date_str:
            matching_tasks.append(task)
        elif search_type == "starts_with" and date_str.startswith(date_pattern):
            matching_tasks.append(task)
        elif search_type == "ends_with" and date_str.endswith(date_pattern):
            matching_tasks.append(task)

    return {
        "tasks": matching_tasks,
        "pattern": date_pattern,
        "search_type": search_type,
        "match_count": len(matching_tasks)
    }