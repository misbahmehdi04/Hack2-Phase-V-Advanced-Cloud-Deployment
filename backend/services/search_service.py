from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
import json

from ..models.task_models import Task
from ..models.tag_model import Tag, TagService
from .. import crud


class SearchService:
    """
    Service class for full-text search functionality
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def full_text_search(
        self,
        query: str,
        user_id: str,
        tags: Optional[List[str]] = None,
        due_after: Optional[datetime] = None,
        due_before: Optional[datetime] = None,
        priority: Optional[int] = None,
        completed: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Perform full-text search across tasks with optional filters

        Args:
            query: Search query string
            user_id: User ID to search within
            tags: Optional list of tags to filter by
            due_after: Filter tasks with due date after this
            due_before: Filter tasks with due date before this
            priority: Filter by priority level
            completed: Filter by completion status
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Dictionary containing search results and metadata
        """
        # Build the base query for the user's tasks
        base_query = self.db.query(Task).filter(Task.user_id == user_id)

        # Apply filters
        if due_after:
            base_query = base_query.filter(Task.due_date >= due_after)
        if due_before:
            base_query = base_query.filter(Task.due_date <= due_before)
        if priority is not None:
            base_query = base_query.filter(Task.priority == priority)
        if completed is not None:
            base_query = base_query.filter(Task.completed == completed)

        # Apply tag filtering if specified
        if tags:
            tag_service = TagService(self.db)
            tag_objects = []
            for tag_name in tags:
                tag_obj = tag_service.get_tag_by_name(tag_name, user_id)
                if tag_obj:
                    tag_objects.append(tag_obj)

            if tag_objects:
                # Join with tags to filter tasks that have all specified tags
                from ..models.tag_model import TaskTagLink
                for tag_obj in tag_objects:
                    base_query = base_query.join(
                        TaskTagLink, Task.id == TaskTagLink.task_id
                    ).filter(TaskTagLink.tag_id == tag_obj.id)

        # Apply full-text search
        if query:
            # Search in title and description
            search_condition = or_(
                Task.title.ilike(f'%{query}%'),
                Task.description.ilike(f'%{query}%')
            )

            # Also search in associated tags if query is a tag name
            tag_service = TagService(self.db)
            potential_tag = tag_service.get_tag_by_name(query, user_id)
            if potential_tag:
                # If the query matches a tag name, include tasks with that tag
                from ..models.tag_model import TaskTagLink
                tag_query = self.db.query(Task.id).join(
                    TaskTagLink, Task.id == TaskTagLink.task_id
                ).filter(TaskTagLink.tag_id == potential_tag.id).filter(Task.user_id == user_id)

                search_condition = or_(
                    search_condition,
                    Task.id.in_(tag_query.subquery())
                )

            base_query = base_query.filter(search_condition)

        # Count total results before applying limit/offset
        total_count = base_query.count()

        # Apply ordering and pagination
        results = base_query.order_by(Task.due_date.asc().nulls_last()).offset(offset).limit(limit).all()

        return {
            "results": results,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "query": query,
            "filters": {
                "tags": tags,
                "due_after": due_after.isoformat() if due_after else None,
                "due_before": due_before.isoformat() if due_before else None,
                "priority": priority,
                "completed": completed
            }
        }

    def search_tasks_by_multiple_fields(
        self,
        title_query: Optional[str] = None,
        description_query: Optional[str] = None,
        tags: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Search tasks by multiple fields separately

        Args:
            title_query: Search query for task titles
            description_query: Search query for task descriptions
            tags: List of tags to filter by
            user_id: User ID to search within
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            Dictionary containing search results and metadata
        """
        base_query = self.db.query(Task)

        # Apply user filter if provided
        if user_id:
            base_query = base_query.filter(Task.user_id == user_id)

        # Apply title search
        if title_query:
            base_query = base_query.filter(Task.title.ilike(f'%{title_query}%'))

        # Apply description search
        if description_query:
            base_query = base_query.filter(Task.description.ilike(f'%{description_query}%'))

        # Apply tag filtering
        if tags:
            tag_service = TagService(self.db)
            tag_objects = []
            for tag_name in tags:
                tag_obj = tag_service.get_tag_by_name(tag_name, user_id)
                if tag_obj:
                    tag_objects.append(tag_obj)

            if tag_objects:
                from ..models.tag_model import TaskTagLink
                for tag_obj in tag_objects:
                    base_query = base_query.join(
                        TaskTagLink, Task.id == TaskTagLink.task_id
                    ).filter(TaskTagLink.tag_id == tag_obj.id)

        # Count total results
        total_count = base_query.count()

        # Apply ordering and pagination
        results = base_query.order_by(Task.due_date.asc().nulls_last()).offset(offset).limit(limit).all()

        return {
            "results": results,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "queries": {
                "title": title_query,
                "description": description_query,
                "tags": tags
            }
        }

    def search_with_ranking(
        self,
        query: str,
        user_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Perform search with ranking based on relevance

        Args:
            query: Search query string
            user_id: User ID to search within
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            Dictionary containing ranked search results and metadata
        """
        # Split query into words for more granular matching
        query_words = [word.strip() for word in query.split() if word.strip()]

        # Build query with ranking
        base_query = self.db.query(
            Task,
            self._calculate_relevance_score(Task, query_words).label('relevance_score')
        ).filter(Task.user_id == user_id)

        # Apply search condition
        if query:
            search_condition = or_(
                Task.title.ilike(f'%{query}%'),
                Task.description.ilike(f'%{query}%')
            )
            base_query = base_query.filter(search_condition)

        # Order by relevance score (descending) then by due date
        results_with_scores = base_query.order_by(
            self._calculate_relevance_score(Task, query_words).desc(),
            Task.due_date.asc().nulls_last()
        ).offset(offset).limit(limit).all()

        # Extract tasks and scores
        results = []
        scores = []
        for task, score in results_with_scores:
            results.append(task)
            scores.append(score)

        return {
            "results": results,
            "scores": scores,
            "total_count": len(results),  # This is approximate since we're not counting the full query
            "limit": limit,
            "offset": offset,
            "query": query,
            "query_words": query_words
        }

    def _calculate_relevance_score(self, task_alias, query_words: List[str]):
        """
        Calculate a relevance score for a task based on query words
        """
        from sqlalchemy import case, func

        # Calculate score based on matches in title and description
        score = func.coalesce(func.length(task_alias.title), 0) * 0  # Initialize score

        for word in query_words:
            # Add points for title matches
            title_match = case(
                [(func.lower(task_alias.title).contains(word.lower()), 10)],
                else_=0
            )
            score = score + title_match

            # Add points for description matches
            desc_match = case(
                [(func.lower(task_alias.description).contains(word.lower()) if task_alias.description else False, 5)],
                else_=0
            )
            score = score + desc_match

        return score

    def get_search_suggestions(
        self,
        partial_query: str,
        user_id: str,
        limit: int = 10
    ) -> List[str]:
        """
        Get search suggestions based on partial query

        Args:
            partial_query: Partial search query
            user_id: User ID to get suggestions for
            limit: Maximum number of suggestions

        Returns:
            List of search suggestions
        """
        suggestions = set()

        # Look for matching titles
        title_matches = self.db.query(Task.title).filter(
            Task.user_id == user_id,
            Task.title.ilike(f'%{partial_query}%')
        ).distinct().limit(limit).all()

        for (title,) in title_matches:
            suggestions.add(title)

        # Look for matching descriptions
        desc_matches = self.db.query(Task.description).filter(
            Task.user_id == user_id,
            Task.description.isnot(None),
            Task.description.ilike(f'%{partial_query}%')
        ).distinct().limit(limit).all()

        for (desc,) in desc_matches:
            if desc:
                suggestions.add(desc)

        # Look for matching tags
        tag_service = TagService(self.db)
        tag_matches = tag_service.search_tags(user_id, partial_query, limit)

        for tag in tag_matches:
            suggestions.add(tag.name)

        # Return top suggestions
        suggestions_list = list(suggestions)
        # Sort by relevance (length of match could be a factor)
        suggestions_list.sort(key=lambda x: (len(x), x.lower().startswith(partial_query.lower())), reverse=True)

        return suggestions_list[:limit]

    def advanced_search(
        self,
        query: str,
        user_id: str,
        filters: Dict[str, Any],
        fuzzy: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Perform advanced search with multiple filters and options

        Args:
            query: Search query string
            user_id: User ID to search within
            filters: Dictionary containing various filters
            fuzzy: Whether to use fuzzy matching
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            Dictionary containing search results and metadata
        """
        base_query = self.db.query(Task).filter(Task.user_id == user_id)

        # Apply filters from the filters dictionary
        if filters.get('due_date_range'):
            due_after = filters['due_date_range'].get('after')
            due_before = filters['due_date_range'].get('before')
            if due_after:
                base_query = base_query.filter(Task.due_date >= due_after)
            if due_before:
                base_query = base_query.filter(Task.due_date <= due_before)

        if filters.get('priority_range'):
            min_priority = filters['priority_range'].get('min')
            max_priority = filters['priority_range'].get('max')
            if min_priority is not None:
                base_query = base_query.filter(Task.priority >= min_priority)
            if max_priority is not None:
                base_query = base_query.filter(Task.priority <= max_priority)

        if filters.get('exclude_completed') is True:
            base_query = base_query.filter(Task.completed == False)

        if filters.get('tags'):
            tag_service = TagService(self.db)
            tag_objects = []
            for tag_name in filters['tags']:
                tag_obj = tag_service.get_tag_by_name(tag_name, user_id)
                if tag_obj:
                    tag_objects.append(tag_obj)

            if tag_objects:
                from ..models.tag_model import TaskTagLink
                for tag_obj in tag_objects:
                    base_query = base_query.join(
                        TaskTagLink, Task.id == TaskTagLink.task_id
                    ).filter(TaskTagLink.tag_id == tag_obj.id)

        # Apply search query
        if query:
            if fuzzy:
                # For fuzzy search, we'll use a simpler approach
                search_condition = or_(
                    Task.title.ilike(f'%{query}%'),
                    Task.description.ilike(f'%{query}%')
                )
                base_query = base_query.filter(search_condition)
            else:
                # For exact search, use the query directly
                search_condition = or_(
                    Task.title.contains(query),
                    Task.description.contains(query)
                )
                base_query = base_query.filter(search_condition)

        # Count total results
        total_count = base_query.count()

        # Apply ordering and pagination
        results = base_query.order_by(
            Task.priority.desc(),  # Higher priority first
            Task.due_date.asc().nulls_last()  # Sooner due dates first
        ).offset(offset).limit(limit).all()

        return {
            "results": results,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "query": query,
            "filters": filters,
            "fuzzy": fuzzy
        }

    def search_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        user_id: str,
        include_title_search: Optional[str] = None,
        include_description_search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Search tasks within a specific date range

        Args:
            start_date: Start of the date range
            end_date: End of the date range
            user_id: User ID to search within
            include_title_search: Additional title search query
            include_description_search: Additional description search query
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            Dictionary containing search results and metadata
        """
        base_query = self.db.query(Task).filter(
            Task.user_id == user_id,
            Task.due_date >= start_date,
            Task.due_date <= end_date
        )

        # Apply additional search queries if provided
        if include_title_search:
            base_query = base_query.filter(Task.title.ilike(f'%{include_title_search}%'))

        if include_description_search:
            base_query = base_query.filter(Task.description.ilike(f'%{include_description_search}%'))

        # Count total results
        total_count = base_query.count()

        # Apply ordering and pagination
        results = base_query.order_by(Task.due_date.asc()).offset(offset).limit(limit).all()

        return {
            "results": results,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "additional_searches": {
                "title": include_title_search,
                "description": include_description_search
            }
        }

    def get_popular_search_terms(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get popular search terms for a user (would typically come from search history)

        Args:
            user_id: User ID to get popular searches for
            limit: Maximum number of terms to return

        Returns:
            List of popular search terms with metadata
        """
        # In a real implementation, this would query a search history table
        # For now, we'll return some example popular terms based on user's tasks
        sample_terms = [
            {"term": "urgent", "popularity_score": 0.9},
            {"term": "meeting", "popularity_score": 0.8},
            {"term": "work", "popularity_score": 0.7},
            {"term": "today", "popularity_score": 0.6},
            {"term": "project", "popularity_score": 0.5}
        ]

        return sample_terms[:limit]


# Convenience functions
def perform_full_text_search(
    db_session: Session,
    query: str,
    user_id: str,
    tags: Optional[List[str]] = None,
    due_after: Optional[datetime] = None,
    due_before: Optional[datetime] = None,
    priority: Optional[int] = None,
    completed: Optional[bool] = None,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    """
    Convenience function to perform full-text search
    """
    search_service = SearchService(db_session)
    return search_service.full_text_search(
        query, user_id, tags, due_after, due_before, priority, completed, limit, offset
    )


def perform_advanced_search(
    db_session: Session,
    query: str,
    user_id: str,
    filters: Dict[str, Any],
    fuzzy: bool = False,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    """
    Convenience function to perform advanced search
    """
    search_service = SearchService(db_session)
    return search_service.advanced_search(query, user_id, filters, fuzzy, limit, offset)


def get_search_suggestions_for_query(
    db_session: Session,
    partial_query: str,
    user_id: str,
    limit: int = 10
) -> List[str]:
    """
    Convenience function to get search suggestions
    """
    search_service = SearchService(db_session)
    return search_service.get_search_suggestions(partial_query, user_id, limit)


def search_tasks_in_date_range(
    db_session: Session,
    start_date: datetime,
    end_date: datetime,
    user_id: str,
    include_title_search: Optional[str] = None,
    include_description_search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    """
    Convenience function to search tasks in a date range
    """
    search_service = SearchService(db_session)
    return search_service.search_by_date_range(
        start_date, end_date, user_id, include_title_search,
        include_description_search, limit, offset
    )