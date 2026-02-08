from sqlmodel import SQLModel, Field, Relationship, create_engine, Session
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
import json
from enum import Enum

if TYPE_CHECKING:
    from .task_models import Task


class TagBase(SQLModel):
    """
    Base class for Tag model with common fields
    """
    name: str = Field(index=True)
    user_id: str = Field(index=True)
    description: Optional[str] = None
    color: Optional[str] = Field(default="#000000")  # Default to black
    is_active: bool = Field(default=True)


class Tag(TagBase, table=True):
    """
    Tag model for categorizing tasks
    """
    __tablename__ = "tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship to tasks through the association table
    tasks: List["Task"] = Relationship(
        back_populates="tags",
        link_model="TaskTagLink",
        sa_relationship_kwargs={
            "primaryjoin": "Tag.id == TaskTagLink.tag_id",
            "secondaryjoin": "Task.id == TaskTagLink.task_id"
        }
    )


class TaskTagLink(SQLModel, table=True):
    """
    Association table for the many-to-many relationship between Task and Tag
    """
    __tablename__ = "task_tag_links"

    task_id: int = Field(foreign_key="tasks.id", primary_key=True)
    tag_id: int = Field(foreign_key="tags.id", primary_key=True)
    assigned_at: datetime = Field(default_factory=datetime.utcnow)
    assigned_by: Optional[str] = None  # User ID of who assigned the tag


class TagGroup(SQLModel, table=True):
    """
    Optional model to group related tags together
    """
    __tablename__ = "tag_groups"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    user_id: str = Field(index=True)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Tags that belong to this group
    tags: List["Tag"] = Relationship(back_populates="group")


# Add the group relationship to the Tag model
Tag.group_id: Optional[int] = Field(default=None, foreign_key="tag_groups.id")
Tag.group: Optional[TagGroup] = Relationship(back_populates="tags")


class TagMixin:
    """
    Mixin class to add tagging functionality to models
    """
    # This would be used in conjunction with tasks, but the relationship
    # is defined in the Task model for better organization

    def add_tag(self, tag: Tag):
        """
        Add a tag to the model instance
        """
        if not hasattr(self, 'tags'):
            self.tags = []
        if tag not in self.tags:
            self.tags.append(tag)

    def remove_tag(self, tag: Tag):
        """
        Remove a tag from the model instance
        """
        if hasattr(self, 'tags') and tag in self.tags:
            self.tags.remove(tag)

    def has_tag(self, tag_name: str) -> bool:
        """
        Check if the model instance has a specific tag
        """
        if not hasattr(self, 'tags') or not self.tags:
            return False
        return any(tag.name.lower() == tag_name.lower() for tag in self.tags)

    def get_tags_by_category(self, category: str) -> List[Tag]:
        """
        Get tags that belong to a specific category/group
        """
        if not hasattr(self, 'tags') or not self.tags:
            return []
        return [tag for tag in self.tags if tag.group and tag.group.name.lower() == category.lower()]

    def get_tag_names(self) -> List[str]:
        """
        Get a list of tag names associated with this instance
        """
        if not hasattr(self, 'tags') or not self.tags:
            return []
        return [tag.name for tag in self.tags]


class TagValidator:
    """
    Validator class for tag-related operations
    """

    @staticmethod
    def validate_tag_name(name: str) -> bool:
        """
        Validate a tag name based on business rules
        """
        if not name or not isinstance(name, str):
            return False

        # Remove leading/trailing whitespace
        name = name.strip()

        # Check length
        if len(name) < 1 or len(name) > 50:
            return False

        # Check for invalid characters (allow alphanumeric, spaces, hyphens, underscores)
        import re
        if not re.match(r'^[a-zA-Z0-9\s\-_]+$', name):
            return False

        return True

    @staticmethod
    def validate_tag_color(color: str) -> bool:
        """
        Validate a color code (hex format)
        """
        if not color or not isinstance(color, str):
            return False

        # Check if it's a valid hex color code (#XXX or #XXXXXX format)
        import re
        return bool(re.match(r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$', color))

    @staticmethod
    def normalize_tag_name(name: str) -> str:
        """
        Normalize a tag name for consistent storage and retrieval
        """
        if not name:
            return ""

        # Convert to lowercase and strip whitespace
        normalized = name.lower().strip()

        # Replace multiple spaces with single space
        import re
        normalized = re.sub(r'\s+', ' ', normalized)

        return normalized

    @staticmethod
    def suggest_similar_tags(input_name: str, existing_tags: List[Tag], threshold: float = 0.8) -> List[Tag]:
        """
        Suggest existing tags that are similar to the input name
        """
        if not input_name or not existing_tags:
            return []

        input_normalized = TagValidator.normalize_tag_name(input_name)
        suggestions = []

        for tag in existing_tags:
            tag_normalized = TagValidator.normalize_tag_name(tag.name)

            # Calculate similarity (simple ratio based on common characters)
            similarity = TagValidator._calculate_similarity(input_normalized, tag_normalized)

            if similarity >= threshold:
                suggestions.append((tag, similarity))

        # Sort by similarity score (descending)
        suggestions.sort(key=lambda x: x[1], reverse=True)

        # Return just the tags, not the similarity scores
        return [tag for tag, score in suggestions]

    @staticmethod
    def _calculate_similarity(str1: str, str2: str) -> float:
        """
        Calculate similarity between two strings (helper function)
        """
        # Simple similarity calculation based on common characters
        # This is a basic implementation; for more accurate results,
        # consider using difflib.SequenceMatcher or similar
        set1 = set(str1)
        set2 = set(str2)

        intersection = set1.intersection(set2)
        union = set1.union(set2)

        if len(union) == 0:
            return 1.0  # Both strings are empty

        return len(intersection) / len(union)


class TagService:
    """
    Service class for tag-related operations
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def create_tag(self, name: str, user_id: str, description: Optional[str] = None, color: Optional[str] = "#000000") -> Optional[Tag]:
        """
        Create a new tag for a user
        """
        # Validate inputs
        if not TagValidator.validate_tag_name(name):
            raise ValueError(f"Invalid tag name: {name}")

        if color and not TagValidator.validate_tag_color(color):
            raise ValueError(f"Invalid color code: {color}")

        # Normalize the tag name
        normalized_name = TagValidator.normalize_tag_name(name)

        # Check if tag already exists for this user
        existing_tag = self.db.query(Tag).filter(
            Tag.user_id == user_id,
            Tag.name.ilike(normalized_name)  # Case-insensitive comparison
        ).first()

        if existing_tag:
            return existing_tag  # Return existing tag instead of creating duplicate

        # Create new tag
        tag = Tag(
            name=normalized_name,
            user_id=user_id,
            description=description,
            color=color
        )

        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)

        return tag

    def get_user_tags(self, user_id: str, include_inactive: bool = False) -> List[Tag]:
        """
        Get all tags for a user
        """
        query = self.db.query(Tag).filter(Tag.user_id == user_id)

        if not include_inactive:
            query = query.filter(Tag.is_active == True)

        return query.all()

    def get_tag_by_name(self, name: str, user_id: str) -> Optional[Tag]:
        """
        Get a tag by name and user ID
        """
        normalized_name = TagValidator.normalize_tag_name(name)
        return self.db.query(Tag).filter(
            Tag.user_id == user_id,
            Tag.name.ilike(normalized_name)
        ).first()

    def get_tag_by_id(self, tag_id: int, user_id: str) -> Optional[Tag]:
        """
        Get a tag by ID and user ID (for security)
        """
        return self.db.query(Tag).filter(
            Tag.id == tag_id,
            Tag.user_id == user_id
        ).first()

    def update_tag(self, tag_id: int, user_id: str, **updates) -> Optional[Tag]:
        """
        Update a tag's properties
        """
        tag = self.get_tag_by_id(tag_id, user_id)

        if not tag:
            return None

        # Validate updates if they're provided
        if "name" in updates:
            if not TagValidator.validate_tag_name(updates["name"]):
                raise ValueError(f"Invalid tag name: {updates['name']}")
            updates["name"] = TagValidator.normalize_tag_name(updates["name"])

        if "color" in updates:
            if not TagValidator.validate_tag_color(updates["color"]):
                raise ValueError(f"Invalid color code: {updates['color']}")

        # Apply updates
        for field, value in updates.items():
            if hasattr(tag, field):
                setattr(tag, field, value)

        tag.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(tag)

        return tag

    def delete_tag(self, tag_id: int, user_id: str) -> bool:
        """
        Mark a tag as inactive (soft delete)
        """
        tag = self.get_tag_by_id(tag_id, user_id)

        if not tag:
            return False

        tag.is_active = False
        tag.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    def get_suggested_tags(self, input_name: str, user_id: str, threshold: float = 0.8) -> List[Tag]:
        """
        Get suggested tags similar to the input name
        """
        user_tags = self.get_user_tags(user_id)
        return TagValidator.suggest_similar_tags(input_name, user_tags, threshold)

    def get_popular_tags(self, user_id: str, limit: int = 10) -> List[dict]:
        """
        Get popular tags for a user based on usage frequency
        """
        from sqlalchemy import func

        # Join tasks, task-tag links, and tags to count usage
        popular_tags = self.db.query(
            Tag,
            func.count(TaskTagLink.task_id).label('usage_count')
        ).join(
            TaskTagLink, Tag.id == TaskTagLink.tag_id
        ).join(
            "tasks"  # This refers to the tasks relationship in Tag
        ).filter(
            Tag.user_id == user_id,
            Tag.is_active == True
        ).group_by(
            Tag.id
        ).order_by(
            func.count(TaskTagLink.task_id).desc()
        ).limit(
            limit
        ).all()

        return [{"tag": tag, "usage_count": usage_count} for tag, usage_count in popular_tags]

    def assign_tag_to_task(self, task_id: int, tag_id: int, assigned_by_user_id: str) -> bool:
        """
        Assign a tag to a task
        """
        # Verify that the tag belongs to the same user as the task
        # (Need to get the task's user_id to verify)
        from .task_models import Task
        task = self.db.query(Task).filter(Task.id == task_id).first()
        tag = self.db.query(Tag).filter(Tag.id == tag_id).first()

        if not task or not tag:
            return False

        if task.user_id != tag.user_id:
            # Security check: tag must belong to same user as task
            return False

        # Check if the association already exists
        existing_link = self.db.query(TaskTagLink).filter(
            TaskTagLink.task_id == task_id,
            TaskTagLink.tag_id == tag_id
        ).first()

        if existing_link:
            # Already assigned, return success
            return True

        # Create the association
        link = TaskTagLink(
            task_id=task_id,
            tag_id=tag_id,
            assigned_by=assigned_by_user_id
        )

        self.db.add(link)
        self.db.commit()
        return True

    def remove_tag_from_task(self, task_id: int, tag_id: int) -> bool:
        """
        Remove a tag from a task
        """
        link = self.db.query(TaskTagLink).filter(
            TaskTagLink.task_id == task_id,
            TaskTagLink.tag_id == tag_id
        ).first()

        if not link:
            return False

        self.db.delete(link)
        self.db.commit()
        return True

    def get_tags_for_task(self, task_id: int) -> List[Tag]:
        """
        Get all tags associated with a specific task
        """
        tags = self.db.query(Tag).join(
            TaskTagLink, Tag.id == TaskTagLink.tag_id
        ).filter(
            TaskTagLink.task_id == task_id
        ).all()

        return tags

    def search_tags(self, user_id: str, search_term: str, limit: int = 10) -> List[Tag]:
        """
        Search tags by name for a specific user
        """
        normalized_search = f"%{TagValidator.normalize_tag_name(search_term)}%"

        return self.db.query(Tag).filter(
            Tag.user_id == user_id,
            Tag.is_active == True,
            Tag.name.ilike(normalized_search)
        ).limit(limit).all()


# Helper function to create tags from a list of tag names
def create_tags_from_names(db_session: Session, tag_names: List[str], user_id: str) -> List[Tag]:
    """
    Helper function to create or retrieve tags from a list of names
    """
    tag_service = TagService(db_session)
    tags = []

    for tag_name in tag_names:
        tag = tag_service.create_tag(tag_name, user_id)
        if tag:
            tags.append(tag)

    return tags


# Helper function to assign tags to a task
def assign_tags_to_task(db_session: Session, task_id: int, tag_names: List[str], assigned_by_user_id: str) -> bool:
    """
    Helper function to assign multiple tags to a task by tag names
    """
    tag_service = TagService(db_session)

    for tag_name in tag_names:
        # Get or create the tag
        tag = tag_service.create_tag(tag_name, assigned_by_user_id)
        if tag:
            # Assign the tag to the task
            tag_service.assign_tag_to_task(task_id, tag.id, assigned_by_user_id)

    return True