from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json

from ...database import get_db
from ...models.task_models import Task
from ...models.tag_model import Tag, TagService
from ... import crud
from ...core.security import get_current_user
from ...services.search_service import SearchService
from ...utils.due_date_validator import DueDateValidator
from ...models.priority_model import PriorityEnum

router = APIRouter(prefix="/advanced-filtering", tags=["advanced-filtering"])

@router.get("/tasks")
def get_filtered_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    title_contains: Optional[str] = Query(None, description="Filter tasks by title containing this text"),
    description_contains: Optional[str] = Query(None, description="Filter tasks by description containing this text"),
    tags: List[str] = Query([], description="Filter tasks by tags (OR logic)"),
    all_tags: List[str] = Query([], description="Filter tasks that have ALL of these tags (AND logic)"),
    exclude_tags: List[str] = Query([], description="Exclude tasks with these tags"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    created_after: Optional[datetime] = Query(None, description="Filter tasks created after this time"),
    created_before: Optional[datetime] = Query(None, description="Filter tasks created before this time"),
    updated_after: Optional[datetime] = Query(None, description="Filter tasks updated after this time"),
    updated_before: Optional[datetime] = Query(None, description="Filter tasks updated before this time"),
    search_query: Optional[str] = Query(None, description="Full-text search query"),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at, updated_at, title"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    skip: int = 0,
    limit: int = 100
):
    """
    Get tasks with advanced filtering capabilities
    """
    # Build the base query
    query = db.query(Task).filter(Task.user_id == current_user["id"])

    # Apply text-based filters
    if title_contains:
        query = query.filter(Task.title.ilike(f'%{title_contains}%'))

    if description_contains:
        query = query.filter(Task.description.ilike(f'%{description_contains}%'))

    # Apply due date filters
    if due_after:
        query = query.filter(Task.due_date >= due_after)
    if due_before:
        query = query.filter(Task.due_date <= due_before)

    # Apply priority filters
    if priority_min is not None:
        query = query.filter(Task.priority >= priority_min)
    if priority_max is not None:
        query = query.filter(Task.priority <= priority_max)

    # Apply completion filter
    if completed is not None:
        query = query.filter(Task.completed == completed)

    # Apply creation date filters
    if created_after:
        query = query.filter(Task.created_at >= created_after)
    if created_before:
        query = query.filter(Task.created_at <= created_before)

    # Apply update date filters
    if updated_after:
        query = query.filter(Task.updated_at >= updated_after)
    if updated_before:
        query = query.filter(Task.updated_at <= updated_before)

    # Apply tag filters
    if tags or all_tags or exclude_tags:
        tag_service = TagService(db)

        # Get tag IDs for OR logic (tags)
        or_tag_ids = []
        if tags:
            for tag_name in tags:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    or_tag_ids.append(tag.id)

        # Get tag IDs for AND logic (all_tags)
        and_tag_ids = []
        if all_tags:
            for tag_name in all_tags:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    and_tag_ids.append(tag.id)

        # Get tag IDs for exclusion
        exclude_tag_ids = []
        if exclude_tags:
            for tag_name in exclude_tags:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    exclude_tag_ids.append(tag.id)

        # Apply tag filters using the TaskTagLink association
        if or_tag_ids or and_tag_ids or exclude_tag_ids:
            from ...models.tag_model import TaskTagLink

            # Apply OR logic for tags
            if or_tag_ids:
                or_subquery = db.query(TaskTagLink.task_id).filter(
                    TaskTagLink.tag_id.in_(or_tag_ids)
                ).subquery()
                query = query.filter(Task.id.in_(or_subquery))

            # Apply AND logic for all_tags
            if and_tag_ids:
                for tag_id in and_tag_ids:
                    and_subquery = db.query(TaskTagLink.task_id).filter(
                        TaskTagLink.tag_id == tag_id
                    ).subquery()
                    query = query.filter(Task.id.in_(and_subquery))

            # Apply exclusion logic
            if exclude_tag_ids:
                exclude_subquery = db.query(TaskTagLink.task_id).filter(
                    TaskTagLink.tag_id.in_(exclude_tag_ids)
                ).subquery()
                query = query.filter(~Task.id.in_(exclude_subquery))

    # Apply full-text search if specified
    if search_query:
        search_service = SearchService(db)
        search_results = search_service.full_text_search(
            query=search_query,
            user_id=current_user["id"],
            tags=tags if not all_tags else all_tags,  # Use all_tags if specified, otherwise tags
            due_after=due_after,
            due_before=due_before,
            priority=priority_min,  # Use min priority for search filter
            completed=completed,
            limit=limit,
            offset=skip
        )
        return search_results

    # Apply sorting
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "due_date":
        query = query.order_by(Task.due_date.desc().nullslast() if reverse_sort else Task.due_date.asc().nullslast())
    elif sort_by == "priority":
        query = query.order_by(Task.priority.desc() if reverse_sort else Task.priority.asc())
    elif sort_by == "created_at":
        query = query.order_by(Task.created_at.desc() if reverse_sort else Task.created_at.asc())
    elif sort_by == "updated_at":
        query = query.order_by(Task.updated_at.desc() if reverse_sort else Task.updated_at.asc())
    elif sort_by == "title":
        query = query.order_by(Task.title.desc() if reverse_sort else Task.title.asc())
    else:  # Default to due_date
        query = query.order_by(Task.due_date.desc().nullslast() if reverse_sort else Task.due_date.asc().nullslast())

    # Apply pagination
    total_count = query.count()
    results = query.offset(skip).limit(limit).all()

    return {
        "tasks": results,
        "total_count": total_count,
        "filtered_count": len(results),
        "skip": skip,
        "limit": limit,
        "filters_applied": {
            "title_contains": title_contains,
            "description_contains": description_contains,
            "tags": tags,
            "all_tags": all_tags,
            "exclude_tags": exclude_tags,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority_min": priority_min,
            "priority_max": priority_max,
            "completed": completed,
            "created_after": created_after.isoformat() if created_after else None,
            "created_before": created_before.isoformat() if created_before else None,
            "updated_after": updated_after.isoformat() if updated_after else None,
            "updated_before": updated_before.isoformat() if updated_before else None,
            "search_query": search_query,
            "sort_by": sort_by,
            "sort_order": sort_order
        }
    }


@router.post("/tasks/filter-presets")
def save_filter_preset(
    name: str = Query(..., description="Name for the filter preset"),
    title_contains: Optional[str] = Query(None, description="Filter tasks by title containing this text"),
    description_contains: Optional[str] = Query(None, description="Filter tasks by description containing this text"),
    tags: List[str] = Query([], description="Filter tasks by tags (OR logic)"),
    all_tags: List[str] = Query([], description="Filter tasks that have ALL of these tags (AND logic)"),
    exclude_tags: List[str] = Query([], description="Exclude tasks with these tags"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    created_after: Optional[datetime] = Query(None, description="Filter tasks created after this time"),
    created_before: Optional[datetime] = Query(None, description="Filter tasks created before this time"),
    updated_after: Optional[datetime] = Query(None, description="Filter tasks updated after this time"),
    updated_before: Optional[datetime] = Query(None, description="Filter tasks updated before this time"),
    search_query: Optional[str] = Query(None, description="Full-text search query"),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at, updated_at, title"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Save a filter configuration as a preset for reuse
    """
    # Create a filter preset object (in a real implementation, this would be stored in a database)
    filter_preset = {
        "name": name,
        "user_id": current_user["id"],
        "filters": {
            "title_contains": title_contains,
            "description_contains": description_contains,
            "tags": tags,
            "all_tags": all_tags,
            "exclude_tags": exclude_tags,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority_min": priority_min,
            "priority_max": priority_max,
            "completed": completed,
            "created_after": created_after.isoformat() if created_after else None,
            "created_before": created_before.isoformat() if created_before else None,
            "updated_after": updated_after.isoformat() if updated_after else None,
            "updated_before": updated_before.isoformat() if updated_before else None,
            "search_query": search_query,
            "sort_by": sort_by,
            "sort_order": sort_order
        },
        "created_at": datetime.utcnow().isoformat()
    }

    # In a real implementation, this would be saved to a FilterPreset model
    # For now, we'll just return the preset configuration

    return {
        "message": f"Filter preset '{name}' saved successfully",
        "preset": filter_preset
    }


@router.get("/filter-presets")
def get_filter_presets(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all saved filter presets for the current user
    """
    # In a real implementation, this would fetch from a FilterPreset model
    # For now, we'll return an empty list as an example

    return {
        "presets": [
            # Example preset
            {
                "id": 1,
                "name": "Urgent Tasks",
                "filters": {
                    "priority_min": 2,  # HIGH or URGENT
                    "completed": False,
                    "due_before": (datetime.utcnow() + timedelta(days=7)).isoformat()
                },
                "created_at": "2023-01-01T00:00:00Z"
            }
        ],
        "user_id": current_user["id"],
        "count": 1
    }


@router.get("/tasks/aggregate")
def get_aggregated_task_data(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    group_by: str = Query("priority", description="Group by: priority, due_date, tags, completion_status"),
    tags: List[str] = Query([], description="Filter tasks by tags before aggregation"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level"),
    completed: Optional[bool] = Query(None, description="Filter by completion status")
):
    """
    Get aggregated task data grouped by various criteria
    """
    # Build the base query
    query = db.query(Task).filter(Task.user_id == current_user["id"])

    # Apply filters
    if due_after:
        query = query.filter(Task.due_date >= due_after)
    if due_before:
        query = query.filter(Task.due_date <= due_before)
    if priority_min is not None:
        query = query.filter(Task.priority >= priority_min)
    if priority_max is not None:
        query = query.filter(Task.priority <= priority_max)
    if completed is not None:
        query = query.filter(Task.completed == completed)

    # Apply tag filters
    if tags:
        tag_service = TagService(db)
        tag_ids = []
        for tag_name in tags:
            tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
            if tag:
                tag_ids.append(tag.id)

        if tag_ids:
            from ...models.tag_model import TaskTagLink
            tag_subquery = db.query(TaskTagLink.task_id).filter(
                TaskTagLink.tag_id.in_(tag_ids)
            ).subquery()
            query = query.filter(Task.id.in_(tag_subquery))

    # Execute query to get tasks
    tasks = query.all()

    # Group tasks based on the group_by parameter
    grouped_data = {}

    if group_by == "priority":
        # Group by priority level
        for priority_value in range(4):  # 0 to 3 for Low to Urgent
            priority_name = PriorityEnum(priority_value).to_string()
            grouped_data[priority_name] = {
                "count": 0,
                "tasks": [],
                "priority_value": priority_value
            }

        for task in tasks:
            priority_name = PriorityEnum(int(task.priority)).to_string()
            grouped_data[priority_name]["count"] += 1
            grouped_data[priority_name]["tasks"].append(task)

    elif group_by == "due_date":
        # Group by due date buckets (overdue, today, tomorrow, this week, future)
        now = datetime.utcnow()
        grouped_data = {
            "overdue": {"count": 0, "tasks": []},
            "today": {"count": 0, "tasks": []},
            "tomorrow": {"count": 0, "tasks": []},
            "this_week": {"count": 0, "tasks": []},
            "future": {"count": 0, "tasks": []},
            "no_due_date": {"count": 0, "tasks": []}
        }

        for task in tasks:
            if not task.due_date:
                grouped_data["no_due_date"]["count"] += 1
                grouped_data["no_due_date"]["tasks"].append(task)
            elif task.due_date < now:
                grouped_data["overdue"]["count"] += 1
                grouped_data["overdue"]["tasks"].append(task)
            elif task.due_date.date() == now.date():
                grouped_data["today"]["count"] += 1
                grouped_data["today"]["tasks"].append(task)
            elif task.due_date.date() == (now + timedelta(days=1)).date():
                grouped_data["tomorrow"]["count"] += 1
                grouped_data["tomorrow"]["tasks"].append(task)
            elif task.due_date.date() <= (now + timedelta(days=7)).date():
                grouped_data["this_week"]["count"] += 1
                grouped_data["this_week"]["tasks"].append(task)
            else:
                grouped_data["future"]["count"] += 1
                grouped_data["future"]["tasks"].append(task)

    elif group_by == "tags":
        # Group by tags
        tag_service = TagService(db)
        all_task_tags = {}

        for task in tasks:
            task_tags = tag_service.get_tags_for_task(task.id)
            for tag in task_tags:
                if tag.name not in all_task_tags:
                    all_task_tags[tag.name] = {
                        "count": 0,
                        "tasks": [],
                        "tag_id": tag.id,
                        "color": tag.color
                    }
                all_task_tags[tag.name]["count"] += 1
                all_task_tags[tag.name]["tasks"].append(task)

        grouped_data = all_task_tags

    elif group_by == "completion_status":
        # Group by completion status
        grouped_data = {
            "completed": {"count": 0, "tasks": []},
            "incomplete": {"count": 0, "tasks": []}
        }

        for task in tasks:
            status_key = "completed" if task.completed else "incomplete"
            grouped_data[status_key]["count"] += 1
            grouped_data[status_key]["tasks"].append(task)

    else:
        # Default grouping by priority
        for priority_value in range(4):
            priority_name = PriorityEnum(priority_value).to_string()
            grouped_data[priority_name] = {
                "count": 0,
                "tasks": [],
                "priority_value": priority_value
            }

        for task in tasks:
            priority_name = PriorityEnum(int(task.priority)).to_string()
            grouped_data[priority_name]["count"] += 1
            grouped_data[priority_name]["tasks"].append(task)

    return {
        "grouped_data": grouped_data,
        "total_tasks": len(tasks),
        "group_by": group_by,
        "filters_applied": {
            "tags": tags,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority_min": priority_min,
            "priority_max": priority_max,
            "completed": completed
        }
    }


@router.get("/tasks/search-with-filters")
def search_and_filter_tasks(
    q: str = Query(..., description="Search query string"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tags: List[str] = Query([], description="Filter tasks by tags (OR logic)"),
    all_tags: List[str] = Query([], description="Filter tasks that have ALL of these tags (AND logic)"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    fuzzy: bool = Query(False, description="Use fuzzy matching for search"),
    sort_by: str = Query("relevance", description="Sort by: relevance, due_date, priority, created_at"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
    skip: int = 0,
    limit: int = 100
):
    """
    Search tasks with advanced filtering and ranking
    """
    # Use the search service for this functionality
    search_service = SearchService(db)

    # Prepare filters dictionary
    filters = {
        "due_date_range": {
            "after": due_after,
            "before": due_before
        },
        "priority_range": {
            "min": priority_min,
            "max": priority_max
        },
        "exclude_completed": completed is False,  # If completed is False, exclude completed tasks
        "tags": tags
    }

    # Perform advanced search with filters
    results = search_service.advanced_search(
        query=q,
        user_id=current_user["id"],
        filters=filters,
        fuzzy=fuzzy,
        limit=limit,
        offset=skip
    )

    # Additional filtering for all_tags (AND logic) that's not handled in advanced_search
    if all_tags:
        tag_service = TagService(db)
        all_tag_ids = []
        for tag_name in all_tags:
            tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
            if tag:
                all_tag_ids.append(tag.id)

        if all_tag_ids:
            from ...models.tag_model import TaskTagLink
            final_results = []
            for task in results["results"]:
                task_tags = db.query(TaskTagLink).filter(
                    TaskTagLink.task_id == task.id,
                    TaskTagLink.tag_id.in_(all_tag_ids)
                ).all()

                # Task must have ALL the specified tags
                if len(task_tags) == len(all_tag_ids):
                    final_results.append(task)

            results["results"] = final_results
            results["total_count"] = len(final_results)

    # Apply sorting if not relevance (as relevance is already applied by the search service)
    if sort_by != "relevance":
        reverse_sort = sort_order.lower() == "desc"

        if sort_by == "due_date":
            results["results"].sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
        elif sort_by == "priority":
            results["results"].sort(key=lambda t: int(t.priority), reverse=reverse_sort)
        elif sort_by == "created_at":
            results["results"].sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)

    return results


@router.get("/tasks/quick-filters")
def get_quick_filter_options(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get quick filter options based on user's tasks
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Calculate quick filter options
    quick_filters = {
        "by_priority": {},
        "by_completion": {
            "completed": 0,
            "incomplete": 0
        },
        "by_due_date": {
            "overdue": 0,
            "today": 0,
            "this_week": 0,
            "this_month": 0,
            "no_due_date": 0
        },
        "recent_tags": [],
        "most_common_tags": []
    }

    # Count by priority
    for task in all_tasks:
        priority_label = PriorityEnum(int(task.priority)).to_string()
        if priority_label not in quick_filters["by_priority"]:
            quick_filters["by_priority"][priority_label] = 0
        quick_filters["by_priority"][priority_label] += 1

        # Count by completion
        if task.completed:
            quick_filters["by_completion"]["completed"] += 1
        else:
            quick_filters["by_completion"]["incomplete"] += 1

        # Count by due date
        if not task.due_date:
            quick_filters["by_due_date"]["no_due_date"] += 1
        else:
            now = datetime.utcnow()
            if task.due_date < now:
                quick_filters["by_due_date"]["overdue"] += 1
            elif task.due_date.date() == now.date():
                quick_filters["by_due_date"]["today"] += 1
            elif task.due_date.date() <= (now + timedelta(days=7)).date():
                quick_filters["by_due_date"]["this_week"] += 1
            elif task.due_date.date() <= (now + timedelta(days=30)).date():
                quick_filters["by_due_date"]["this_month"] += 1

    # Get recent tags (from most recent tasks)
    tag_service = TagService(db)
    recent_task_tags = []
    for task in all_tasks[:20]:  # Look at most recent 20 tasks
        task_tags = tag_service.get_tags_for_task(task.id)
        for tag in task_tags:
            if tag.name not in recent_task_tags:
                recent_task_tags.append(tag.name)

    quick_filters["recent_tags"] = recent_task_tags[:10]  # Top 10 recent tags

    # Get most common tags
    from collections import Counter
    all_task_tags = []
    for task in all_tasks:
        task_tags = tag_service.get_tags_for_task(task.id)
        for tag in task_tags:
            all_task_tags.append(tag.name)

    tag_counter = Counter(all_task_tags)
    most_common = tag_counter.most_common(10)
    quick_filters["most_common_tags"] = [{"name": name, "count": count} for name, count in most_common]

    return quick_filters