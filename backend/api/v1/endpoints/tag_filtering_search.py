from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json

from ...database import get_db
from ...models.task_models import Task
from ...models.tag_model import Tag, TagService
from ... import crud
from ...core.security import get_current_user
from ...utils.tag_validator import TagValidator

router = APIRouter(prefix="/tag-filtering-search", tags=["tag-filtering-search"])

@router.get("/tasks")
def get_tasks_with_tag_filtering(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tag_names: List[str] = Query([], description="Filter tasks by tag names (OR logic)"),
    all_tags: List[str] = Query([], description="Filter tasks that have ALL of these tags (AND logic)"),
    exclude_tags: List[str] = Query([], description="Exclude tasks with these tags"),
    title_contains: str = Query("", description="Search in task title"),
    description_contains: str = Query("", description="Search in task description"),
    due_after: Optional[datetime] = Query(None, description="Filter tasks with due date after this time"),
    due_before: Optional[datetime] = Query(None, description="Filter tasks with due date before this time"),
    priority: Optional[int] = Query(None, ge=0, le=3, description="Filter by priority level: 0=Low, 1=Medium, 2=High, 3=Urgent"),
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    sort_by: str = Query("due_date", description="Sort by: due_date, priority, created_at, title"),
    sort_order: str = Query("asc", description="Sort order: asc or desc"),
    skip: int = 0,
    limit: int = 100
):
    """
    Get tasks with tag-based filtering and search capabilities
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)  # Get all to filter

    # Apply text-based search first
    filtered_tasks = []

    for task in all_tasks:
        # Check title search
        if title_contains and title_contains.lower() not in task.title.lower():
            continue

        # Check description search
        if description_contains and task.description and description_contains.lower() not in task.description.lower():
            continue

        # Check due date filters
        if due_after and task.due_date and task.due_date < due_after:
            continue
        if due_before and task.due_date and task.due_date > due_before:
            continue

        # Check priority filter
        if priority is not None and int(task.priority) != priority:
            continue

        # Check completion filter
        if completed is not None and task.completed != completed:
            continue

        filtered_tasks.append(task)

    # Apply tag-based filtering
    if tag_names or all_tags or exclude_tags:
        # Get tag service
        tag_service = TagService(db)

        # Get tag IDs for the specified tag names
        tag_ids = []
        if tag_names:
            for tag_name in tag_names:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    tag_ids.append(tag.id)

        # Get tag IDs for the "all tags" requirement
        all_tag_ids = []
        if all_tags:
            for tag_name in all_tags:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    all_tag_ids.append(tag.id)

        # Get tag IDs to exclude
        exclude_tag_ids = []
        if exclude_tags:
            for tag_name in exclude_tags:
                tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
                if tag:
                    exclude_tag_ids.append(tag.id)

        # Apply tag filters
        final_tasks = []
        for task in filtered_tasks:
            # Get tags for this task
            task_tags = tag_service.get_tags_for_task(task.id)

            # Check OR logic for tag_names
            has_any_tag = False
            if tag_names:
                for tag_id in tag_ids:
                    if any(tag.id == tag_id for tag in task_tags):
                        has_any_tag = True
                        break

            # Check AND logic for all_tags
            has_all_tags = True
            if all_tag_ids:
                for tag_id in all_tag_ids:
                    if not any(tag.id == tag_id for tag in task_tags):
                        has_all_tags = False
                        break

            # Check exclusion
            has_excluded_tag = False
            if exclude_tag_ids:
                for tag_id in exclude_tag_ids:
                    if any(tag.id == tag_id for tag in task_tags):
                        has_excluded_tag = True
                        break

            # Apply logic
            include_task = True

            # If tag_names specified, task must have at least one of them
            if tag_names and not has_any_tag:
                include_task = False

            # If all_tags specified, task must have all of them
            if all_tags and not has_all_tags:
                include_task = False

            # If exclude_tags specified, task must not have any of them
            if exclude_tags and has_excluded_tag:
                include_task = False

            if include_task:
                final_tasks.append(task)

        filtered_tasks = final_tasks

    # Apply pagination after filtering
    start_idx = skip
    end_idx = min(skip + limit, len(filtered_tasks))
    paginated_tasks = filtered_tasks[start_idx:end_idx]

    # Sort the tasks
    reverse_sort = sort_order.lower() == "desc"

    if sort_by == "due_date":
        paginated_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
    elif sort_by == "priority":
        paginated_tasks.sort(key=lambda t: int(t.priority), reverse=reverse_sort)
    elif sort_by == "created_at":
        paginated_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)
    elif sort_by == "title":
        paginated_tasks.sort(key=lambda t: (t.title is None, t.title.lower()), reverse=reverse_sort)
    else:  # Default to due_date
        paginated_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)

    return {
        "tasks": paginated_tasks,
        "total_count": len(filtered_tasks),
        "filtered_count": len(paginated_tasks),
        "skip": skip,
        "limit": limit,
        "filters_applied": {
            "tag_names": tag_names,
            "all_tags": all_tags,
            "exclude_tags": exclude_tags,
            "title_contains": title_contains,
            "description_contains": description_contains,
            "due_after": due_after.isoformat() if due_after else None,
            "due_before": due_before.isoformat() if due_before else None,
            "priority": priority,
            "completed": completed
        }
    }


@router.get("/tasks/search")
def search_tasks_by_tags_and_content(
    q: str = Query(..., description="Search query string"),
    tag_names: List[str] = Query([], description="Also filter by specific tags"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    sort_by: str = Query("relevance", description="Sort by: relevance, due_date, priority, created_at"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
    skip: int = 0,
    limit: int = 100
):
    """
    Search tasks by tags and content with relevance ranking
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Split query into words
    query_words = [word.lower() for word in q.split()]

    # Score each task based on relevance
    scored_tasks = []
    for task in all_tasks:
        score = 0

        # Score based on title matches
        title_lower = task.title.lower()
        for word in query_words:
            if word in title_lower:
                score += 10  # Higher weight for title matches

        # Score based on description matches
        if task.description:
            description_lower = task.description.lower()
            for word in query_words:
                if word in description_lower:
                    score += 5  # Lower weight for description matches

        # Score based on tag matches
        tag_service = TagService(db)
        task_tags = tag_service.get_tags_for_task(task.id)
        for tag in task_tags:
            tag_name_lower = tag.name.lower()
            for word in query_words:
                if word in tag_name_lower:
                    score += 8  # Medium weight for tag matches

        # Only include tasks with a positive score
        if score > 0:
            scored_tasks.append((task, score))

    # Apply tag filter if specified
    if tag_names:
        tag_service = TagService(db)
        tag_ids = []
        for tag_name in tag_names:
            tag = tag_service.get_tag_by_name(tag_name, current_user["id"])
            if tag:
                tag_ids.append(tag.id)

        filtered_scored_tasks = []
        for task, score in scored_tasks:
            task_tags = tag_service.get_tags_for_task(task.id)
            has_required_tags = all(
                any(tag.id == tag_id for tag in task_tags)
                for tag_id in tag_ids
            )
            if has_required_tags:
                filtered_scored_tasks.append((task, score))

        scored_tasks = filtered_scored_tasks

    # Sort based on score and other criteria
    if sort_by == "relevance":
        scored_tasks.sort(key=lambda x: x[1], reverse=sort_order.lower() == "desc")
        sorted_tasks = [task for task, score in scored_tasks]
    else:
        # First apply the text-based filtering, then sort by other criteria
        sorted_tasks = [task for task, score in scored_tasks]

        reverse_sort = sort_order.lower() == "desc"
        if sort_by == "due_date":
            sorted_tasks.sort(key=lambda t: (t.due_date is None, t.due_date), reverse=reverse_sort)
        elif sort_by == "priority":
            sorted_tasks.sort(key=lambda t: int(t.priority), reverse=reverse_sort)
        elif sort_by == "created_at":
            sorted_tasks.sort(key=lambda t: (t.created_at is None, t.created_at), reverse=reverse_sort)

    # Apply pagination
    start_idx = skip
    end_idx = min(skip + limit, len(sorted_tasks))
    paginated_tasks = sorted_tasks[start_idx:end_idx]

    return {
        "tasks": paginated_tasks,
        "total_count": len(sorted_tasks),
        "search_query": q,
        "tag_filters": tag_names,
        "sort_by": sort_by,
        "sort_order": sort_order,
        "skip": skip,
        "limit": limit
    }


@router.get("/tags/autocomplete")
def get_tag_autocomplete_suggestions(
    q: str = Query(..., description="Query string for tag autocompletion"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of suggestions to return"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get tag suggestions for autocomplete functionality
    """
    tag_service = TagService(db)

    # Search for tags that match the query
    suggestions = tag_service.search_tags(current_user["id"], q, limit)

    return {
        "suggestions": suggestions,
        "query": q,
        "limit": limit,
        "count": len(suggestions)
    }


@router.get("/tags/popular")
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

    return {
        "popular_tags": [
            {
                "tag": {
                    "id": item["tag"].id,
                    "name": item["tag"].name,
                    "color": item["tag"].color,
                    "description": item["tag"].description
                },
                "usage_count": item["usage_count"]
            }
            for item in popular_tags_data
        ],
        "limit": limit,
        "user_id": current_user["id"]
    }


@router.get("/tags/frequency-analysis")
def get_tag_frequency_analysis(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get frequency analysis of tags across all user tasks
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Count tag frequencies
    tag_service = TagService(db)
    tag_frequency = {}

    for task in all_tasks:
        task_tags = tag_service.get_tags_for_task(task.id)
        for tag in task_tags:
            if tag.name not in tag_frequency:
                tag_frequency[tag.name] = {
                    "tag_id": tag.id,
                    "name": tag.name,
                    "color": tag.color,
                    "count": 0,
                    "tasks": []
                }
            tag_frequency[tag.name]["count"] += 1
            tag_frequency[tag.name]["tasks"].append({
                "task_id": task.id,
                "title": task.title,
                "completed": task.completed,
                "due_date": task.due_date.isoformat() if task.due_date else None
            })

    # Sort by frequency (descending)
    sorted_tags = sorted(
        tag_frequency.values(),
        key=lambda x: x["count"],
        reverse=True
    )

    return {
        "tag_frequencies": sorted_tags,
        "total_unique_tags": len(tag_frequency),
        "total_tag_assignments": sum(item["count"] for item in tag_frequency.values()),
        "user_id": current_user["id"]
    }


@router.get("/tasks/grouped-by-tags")
def get_tasks_grouped_by_tags(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    include_untagged: bool = Query(True, description="Include tasks without any tags"),
    limit_per_group: int = Query(20, description="Maximum number of tasks per tag group")
):
    """
    Get tasks grouped by their tags
    """
    # Get all tasks for the user
    all_tasks = crud.get_tasks(db, current_user["id"], skip=0, limit=1000)

    # Group tasks by tags
    tag_service = TagService(db)
    grouped_tasks = {}
    untagged_tasks = []

    for task in all_tasks:
        task_tags = tag_service.get_tags_for_task(task.id)

        if not task_tags:
            if include_untagged:
                untagged_tasks.append(task)
        else:
            # Group by the first tag for simplicity
            # In a more complex implementation, you might want to handle tasks with multiple tags differently
            primary_tag = task_tags[0]

            if primary_tag.name not in grouped_tasks:
                grouped_tasks[primary_tag.name] = {
                    "tag": {
                        "id": primary_tag.id,
                        "name": primary_tag.name,
                        "color": primary_tag.color,
                        "description": primary_tag.description
                    },
                    "tasks": []
                }

            if len(grouped_tasks[primary_tag.name]["tasks"]) < limit_per_group:
                grouped_tasks[primary_tag.name]["tasks"].append(task)

    result = {
        "grouped_tasks": grouped_tasks,
        "tag_count": len(grouped_tasks),
        "user_id": current_user["id"]
    }

    if include_untagged:
        result["untagged_tasks"] = untagged_tasks[:limit_per_group]
        result["untagged_count"] = len(untagged_tasks)

    return result


@router.get("/tags/related")
def get_related_tags(
    tag_name: str = Query(..., description="Base tag to find related tags for"),
    limit: int = Query(10, ge=1, le=50, description="Number of related tags to return"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get tags that are commonly used together with the specified tag
    """
    # Get the base tag
    tag_service = TagService(db)
    base_tag = tag_service.get_tag_by_name(tag_name, current_user["id"])

    if not base_tag:
        raise HTTPException(status_code=404, detail="Tag not found or does not belong to user")

    # Get all tasks that have the base tag
    from sqlalchemy import select
    from ...models.tag_model import TaskTagLink

    # Get task IDs that have the base tag
    base_task_ids = db.query(TaskTagLink.task_id).filter(
        TaskTagLink.tag_id == base_tag.id
    ).subquery()

    # Get all tags associated with those tasks
    related_tag_ids = db.query(
        TaskTagLink.tag_id
    ).filter(
        TaskTagLink.task_id.in_(select(base_task_ids.c.task_id))
    ).filter(
        TaskTagLink.tag_id != base_tag.id  # Exclude the base tag itself
    ).distinct()

    # Count occurrences of each related tag
    from sqlalchemy import func
    related_tag_counts = db.query(
        TaskTagLink.tag_id,
        func.count(TaskTagLink.task_id).label('count')
    ).filter(
        TaskTagLink.task_id.in_(select(base_task_ids.c.task_id))
    ).filter(
        TaskTagLink.tag_id != base_tag.id
    ).group_by(
        TaskTagLink.tag_id
    ).order_by(
        func.count(TaskTagLink.task_id).desc()
    ).limit(limit).all()

    # Get the tag objects
    related_tags = []
    for tag_id, count in related_tag_counts:
        tag_obj = tag_service.get_tag_by_id(tag_id, current_user["id"])
        if tag_obj:
            related_tags.append({
                "tag": tag_obj,
                "cooccurrence_count": count
            })

    return {
        "base_tag": base_tag,
        "related_tags": related_tags,
        "limit": limit,
        "user_id": current_user["id"]
    }