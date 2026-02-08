from sqlmodel import SQLModel, Field
from typing import Optional
from enum import IntEnum
from datetime import datetime


class PriorityEnum(IntEnum):
    """
    Enumeration of priority levels for tasks
    """
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    URGENT = 3

    def to_string(self) -> str:
        """Convert priority enum to string representation"""
        return self.name.lower().capitalize()

    def to_color(self) -> str:
        """Get color representation for UI"""
        color_map = {
            PriorityEnum.LOW: "#90EE90",      # Light green
            PriorityEnum.MEDIUM: "#FFD700",   # Gold
            PriorityEnum.HIGH: "#FF8C00",     # Dark orange
            PriorityEnum.URGENT: "#FF4500"    # Orange red
        }
        return color_map[self]

    def description(self) -> str:
        """Get description of the priority level"""
        descriptions = {
            PriorityEnum.LOW: "Low priority - can be done when convenient",
            PriorityEnum.MEDIUM: "Medium priority - should be done soon",
            PriorityEnum.HIGH: "High priority - important to complete soon",
            PriorityEnum.URGENT: "Urgent priority - requires immediate attention"
        }
        return descriptions[self]


class PriorityMixin:
    """
    Mixin class to add priority functionality to models
    """
    priority: PriorityEnum = Field(default=PriorityEnum.MEDIUM)

    def set_priority(self, priority: PriorityEnum):
        """Set the priority of the task"""
        if isinstance(priority, (int, str)):
            priority = PriorityEnum(int(priority))
        self.priority = priority

    def get_priority_label(self) -> str:
        """Get the string label for the priority"""
        return self.priority.to_string()

    def get_priority_color(self) -> str:
        """Get the color code for the priority"""
        return self.priority.to_color()

    def get_priority_description(self) -> str:
        """Get the description for the priority"""
        return self.priority.description()

    def is_high_priority(self) -> bool:
        """Check if the task is high priority or urgent"""
        return self.priority in [PriorityEnum.HIGH, PriorityEnum.URGENT]

    def is_urgent(self) -> bool:
        """Check if the task is urgent priority"""
        return self.priority == PriorityEnum.URGENT


class PriorityService:
    """
    Service class for handling priority operations
    """

    @staticmethod
    def validate_priority(priority: int) -> bool:
        """
        Validate that a priority value is valid
        """
        try:
            PriorityEnum(priority)
            return True
        except ValueError:
            return False

    @staticmethod
    def get_priority_enum(priority: int) -> PriorityEnum:
        """
        Get the PriorityEnum for a given priority value
        """
        return PriorityEnum(priority)

    @staticmethod
    def get_priority_display_info(priority: PriorityEnum) -> dict:
        """
        Get all display information for a priority level
        """
        return {
            "value": int(priority),
            "label": priority.to_string(),
            "color": priority.to_color(),
            "description": priority.description()
        }

    @staticmethod
    def get_all_priorities_info() -> list:
        """
        Get information for all priority levels
        """
        return [PriorityService.get_priority_display_info(priority) for priority in PriorityEnum]

    @staticmethod
    def sort_tasks_by_priority(tasks, ascending: bool = False):
        """
        Sort a list of tasks by priority
        """
        return sorted(tasks, key=lambda task: task.priority, reverse=not ascending)

    @staticmethod
    def filter_tasks_by_priority(tasks, min_priority: PriorityEnum = None, max_priority: PriorityEnum = None):
        """
        Filter tasks by priority range
        """
        filtered_tasks = []

        for task in tasks:
            if min_priority is not None and task.priority < min_priority:
                continue
            if max_priority is not None and task.priority > max_priority:
                continue
            filtered_tasks.append(task)

        return filtered_tasks

    @staticmethod
    def calculate_priority_score(priority: PriorityEnum, due_date: Optional[datetime] = None) -> float:
        """
        Calculate a priority score that combines priority level and urgency based on due date
        Higher scores indicate higher priority
        """
        base_score = int(priority)  # 0-3 for priority level

        if due_date:
            # Add urgency based on proximity to due date
            from datetime import datetime, timedelta
            now = datetime.utcnow()

            if due_date < now:
                # Overdue tasks get maximum urgency boost
                urgency_boost = 5.0
            else:
                # Calculate days until due date (with fractional days)
                time_diff = due_date - now
                days_until_due = time_diff.total_seconds() / (24 * 3600)

                # Higher urgency as due date approaches
                # Tasks due within 1 day get higher urgency
                if days_until_due <= 1:
                    urgency_boost = 3.0
                elif days_until_due <= 3:
                    urgency_boost = 2.0
                elif days_until_due <= 7:
                    urgency_boost = 1.0
                else:
                    urgency_boost = 0.0
        else:
            # Tasks without due dates have lower urgency
            urgency_boost = 0.0

        return base_score + urgency_boost

    @staticmethod
    def get_priority_category(priority: PriorityEnum) -> str:
        """
        Get a broader category for the priority level
        """
        if priority in [PriorityEnum.LOW, PriorityEnum.MEDIUM]:
            return "normal"
        elif priority in [PriorityEnum.HIGH]:
            return "high"
        else:  # URGENT
            return "critical"


class PriorityFilter:
    """
    Utility class for filtering tasks by priority
    """

    @staticmethod
    def filter_by_minimum_priority(tasks, min_priority: PriorityEnum):
        """
        Filter tasks that have at least the specified priority
        """
        return [task for task in tasks if task.priority >= min_priority]

    @staticmethod
    def filter_by_exact_priority(tasks, priority: PriorityEnum):
        """
        Filter tasks that have the exact specified priority
        """
        return [task for task in tasks if task.priority == priority]

    @staticmethod
    def group_tasks_by_priority(tasks):
        """
        Group tasks by their priority level
        """
        grouped = {priority: [] for priority in PriorityEnum}

        for task in tasks:
            grouped[task.priority].append(task)

        return grouped

    @staticmethod
    def get_top_priority_tasks(tasks, count: int = 5):
        """
        Get the top N highest priority tasks
        """
        sorted_tasks = PriorityService.sort_tasks_by_priority(tasks, ascending=False)
        return sorted_tasks[:count]


# Backward compatibility constants
PRIORITY_LOW = PriorityEnum.LOW
PRIORITY_MEDIUM = PriorityEnum.MEDIUM
PRIORITY_HIGH = PriorityEnum.HIGH
PRIORITY_URGENT = PriorityEnum.URGENT

# Default priority
DEFAULT_PRIORITY = PriorityEnum.MEDIUM