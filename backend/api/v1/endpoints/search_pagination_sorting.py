from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import json

from ...database import get_db
from ...models.task_models import Task
from ...models.tag_model import TagService
from ... import crud
from ...core.security import get_current_user
from ...services.search_service import SearchService
from ...models.priority_model import PriorityEnum

router = APIRouter(prefix="/search-pagination-sorting", tags=["search-pagination-sorting"])

@router.get("/tasks")
def search_and_paginate_tasks(
    q: str = Query("", description="Search query string"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tags: List[str] = Query([], description="Filter tasks by tags (OR logic)"),
    all_tags: List[str] = Query([], description="Filter tasks that have ALL of these tags (AND logic)"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    sort_by: str = Query("relevance", description="Sort by: relevance, due_date, priority, created_at, updated_at, title"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items per page"),
    include_pagination_metadata: bool = Query(True, description="Include pagination metadata in response")
):
    """
    Search tasks with pagination and sorting capabilities
    """
    # Calculate offset from page and page_size
    offset = (page - 1) * page_size

    # Use the search service for search and filtering
    search_service = SearchService(db)

    # Prepare filters
    filters = {
        "due_date_range": {
            "after": due_after,
            "before": due_before
        },
        "priority_range": {
            "min": priority_min,
            "max": priority_max
        },
        "exclude_completed": completed is False,
        "tags": tags
    }

    # Perform search
    search_results = search_service.advanced_search(
        query=q,
        user_id=current_user["id"],
        filters=filters,
        fuzzy=False,
        limit=page_size,
        offset=offset
    )

    # Apply additional filtering for all_tags (AND logic)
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
            for task in search_results["results"]:
                task_tags = db.query(TaskTagLink).filter(
                    TaskTagLink.task_id == task.id,
                    TaskTagLink.tag_id.in_(all_tag_ids)
                ).all()

                # Task must have ALL the specified tags
                if len(task_tags) == len(all_tag_ids):
                    final_results.append(task)

            search_results["results"] = final_results
            search_results["total_count"] = len(final_results)

    # Apply sorting if not relevance (as relevance is already applied by the search service)
    if sort_by != "relevance":
        reverse_sort = sort_order.lower() == "desc"

        if sort_by == "due_date":
            search_results["results"].sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
        elif sort_by == "priority":
            search_results["results"].sort(key=lambda t: int(t.priority), reverse=reverse_sort)
        elif sort_by == "created_at":
            search_results["results"].sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
        elif sort_by == "updated_at":
            search_results["results"].sort(key=lambda t: (t.updated_at is None, t.updated_at), reverse=reverse_sort)
        elif sort_by == "title":
            search_results["results"].sort(key=lambda t: (t.title is None, t.title.lower()), reverse=reverse_sort)

    # Calculate pagination metadata
    total_items = search_results.get("total_count", len(search_results["results"]))
    total_pages = (total_items + page_size - 1) // page_size  # Ceiling division

    response_data = {
        "tasks": search_results["results"],
        "total_items": total_items,
        "current_page": page,
        "total_pages": total_pages,
        "page_size": page_size,
        "has_previous": page > 1,
        "has_next": page < total_pages,
        "sort_by": sort_by,
        "sort_order": sort_order,
        "query": q
    }

    # Add pagination metadata if requested
    if include_pagination_metadata:
        response_data["pagination"] = {
            "current_page": page,
            "total_pages": total_pages,
            "page_size": page_size,
            "total_items": total_items,
            "has_previous": page > 1,
            "has_next": page < total_pages,
            "previous_page": page > 1 and page - 1 or None,
            "next_page": page < total_pages and page + 1 or None
        }

    # Add filter information
    response_data["filters_applied"] = {
        "search_query": q,
        "tags": tags,
        "all_tags": all_tags,
        "due_after": due_after.isoformat() if due_after else None,
        "due_before": due_before.isoformat() if due_before else None,
        "priority_min": priority_min,
        "priority_max": priority_max,
        "completed": completed
    }

    return response_data


@router.get("/tasks/sort-options")
def get_sorting_options():
    """
    Get available sorting options for tasks
    """
    sort_options = [
        {
            "value": "relevance",
            "label": "Relevance",
            "description": "Sort by search relevance score"
        },
        {
            "value": "due_date",
            "label": "Due Date",
            "description": "Sort by due date (earliest first if ascending)"
        },
        {
            "value": "priority",
            "label": "Priority",
            "description": "Sort by priority level (lowest first if ascending)"
        },
        {
            "value": "created_at",
            "label": "Created Date",
            "description": "Sort by creation date (oldest first if ascending)"
        },
        {
            "value": "updated_at",
            "label": "Updated Date",
            "description": "Sort by last updated date (oldest first if ascending)"
        },
        {
            "value": "title",
            "label": "Title",
            "description": "Sort alphabetically by title"
        }
    ]

    return {
        "sort_options": sort_options,
        "default_sort": "relevance",
        "default_order": "desc"
    }


@router.get("/tasks/paginated")
def get_paginated_tasks(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tags: List[str] = Query([], description="Filter tasks by tags (OR logic)"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at, updated_at, title"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items per page")
):
    """
    Get tasks with pagination, filtering, and sorting (without search)
    """
    # Calculate offset
    offset = (page - 1) * page_size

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

    # Get total count
    total_items = query.count()

    # Apply pagination
    results = query.offset(offset).limit(page_size).all()

    # Calculate pagination metadata
    total_pages = (total_items + page_size - 1) // page_size  # Ceiling division

    return {
        "tasks": results,
        "pagination": {
            "current_page": page,
            "total_pages": total_pages,
            "page_size": page_size,
            "total_items": total_items,
            "has_previous": page > 1,
            "has_next": page < total_pages,
            "previous_page": page > 1 and page - 1 or None,
            "next_page": page < total_pages and page + 1 or None
        },
        "sort_by": sort_by,
        "sort_order": sort_order,
        "filters_applied": {
            "tags": tags,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority_min": priority_min,
            "priority_max": priority_max,
            "completed": completed
        }
    }


@router.get("/tasks/pagination-info")
def get_pagination_info(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    q: str = Query("", description="Search query string"),
    tags: List[str] = Query([], description="Filter tasks by tags"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority_min: Optional[int] = Query(None, ge=0, le=3, description="Minimum priority level"),
    priority_max: Optional[int] = Query(None, ge=0, le=3, description="Maximum priority level"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items per page")
):
    """
    Get pagination information without returning the actual data
    """
    # Build the base query
    query = db.query(Task).filter(Task.user_id == current_user["id"])

    # Apply search if provided
    if q:
        query = query.filter(
            Task.title.ilike(f'%{q}%') |
            Task.description.ilike(f'%{q}%')
        )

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

    # Get total count
    total_items = query.count()
    total_pages = (total_items + page_size - 1) // page_size  # Ceiling division

    return {
        "total_items": total_items,
        "total_pages": total_pages,
        "page_size": page_size,
        "items_remaining": total_items,
        "filters_applied": {
            "search_query": q,
            "tags": tags,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority_min": priority_min,
            "priority_max": priority_max,
            "completed": completed
        }
    }


@router.get("/tasks/sorted-by-priority")
def get_tasks_sorted_by_priority(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items per page")
):
    """
    Get tasks sorted by priority level (high to low) with pagination
    """
    # Calculate offset
    offset = (page - 1) * page_size

    # Build the base query
    query = db.query(Task).filter(Task.user_id == current_user["id"])

    # Apply completion filter
    if completed is not None:
        query = query.filter(Task.completed == completed)

    # Sort by priority (high to low) then by due date
    query = query.order_by(Task.priority.desc(), Task.due_date.asc().nullslast())

    # Get total count
    total_items = query.count()

    # Apply pagination
    results = query.offset(offset).limit(page_size).all()

    # Calculate pagination metadata
    total_pages = (total_items + page_size - 1) // page_size  # Ceiling division

    # Group by priority for better organization
    grouped_tasks = {}
    for priority_value in range(3, -1, -1):  # From 3 (Urgent) to 0 (Low)
        priority_label = PriorityEnum(priority_value).to_string()
        grouped_tasks[priority_label] = [
            task for task in results if int(task.priority) == priority_value
        ]

    return {
        "grouped_tasks": grouped_tasks,
        "all_tasks": results,
        "pagination": {
            "current_page": page,
            "total_pages": total_pages,
            "page_size": page_size,
            "total_items": total_items,
            "has_previous": page > 1,
            "has_next": page < total_pages
        },
        "sort_info": {
            "sorted_by": "priority",
            "order": "high_to_low",
            "then_by": "due_date_ascending"
        }
    }


@router.get("/tasks/sorted-by-due-date")
def get_tasks_sorted_by_due_date(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    include_no_due_date: bool = Query(True, description="Include tasks with no due date"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items per page")
):
    """
    Get tasks sorted by due date with pagination, handling null dates appropriately
    """
    # Calculate offset
    offset = (page - 1) * page_size

    # Build the base query
    query = db.query(Task).filter(Task.user_id == current_user["id"])

    # Apply completion filter
    if completed is not None:
        query = query.filter(Task.completed == completed)

    # Apply due date inclusion filter
    if not include_no_due_date:
        query = query.filter(Task.due_date.isnot(None))

    # Sort by due date, with nulls last
    query = query.order_by(Task.due_date.asc().nullslast())

    # Get total count
    total_items = query.count()

    # Apply pagination
    results = query.offset(offset).limit(page_size).all()

    # Calculate pagination metadata
    total_pages = (total_items + page_size - 1) // page_size  # Ceiling division

    # Group by due date categories
    now = datetime.utcnow()
    grouped_tasks = {
        "overdue": [],
        "due_today": [],
        "due_tomorrow": [],
        "due_this_week": [],
        "due_future": [],
        "no_due_date": []
    }

    for task in results:
        if not task.due_date:
            grouped_tasks["no_due_date"].append(task)
        elif task.due_date < now:
            grouped_tasks["overdue"].append(task)
        elif task.due_date.date() == now.date():
            grouped_tasks["due_today"].append(task)
        elif task.due_date.date() == (now + timedelta(days=1)).date():
            grouped_tasks["due_tomorrow"].append(task)
        elif task.due_date.date() <= (now + timedelta(days=7)).date():
            grouped_tasks["due_this_week"].append(task)
        else:
            grouped_tasks["due_future"].append(task)

    return {
        "grouped_tasks": grouped_tasks,
        "all_tasks": results,
        "pagination": {
            "current_page": page,
            "total_pages": total_pages,
            "page_size": page_size,
            "total_items": total_items,
            "has_previous": page > 1,
            "has_next": page < total_pages
        },
        "sort_info": {
            "sorted_by": "due_date",
            "order": "ascending_with_nulls_last"
        }
    }