from typing import List, Dict, Any, Callable
from enum import IntEnum
from datetime import datetime
from functools import cmp_to_key


class PriorityEnum(IntEnum):
    """
    Enumeration of priority levels for tasks
    """
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    URGENT = 3


class PrioritySorter:
    """
    Utility class for sorting tasks by priority with various sorting strategies
    """

    @staticmethod
    def sort_by_priority(tasks: List[Any], ascending: bool = False) -> List[Any]:
        """
        Sort tasks by priority level only

        Args:
            tasks: List of task objects with a priority attribute
            ascending: Sort in ascending order if True, descending if False

        Returns:
            List of tasks sorted by priority
        """
        return sorted(tasks, key=lambda task: int(task.priority), reverse=not ascending)

    @staticmethod
    def sort_by_priority_then_due_date(tasks: List[Any], priority_ascending: bool = False, due_date_ascending: bool = True) -> List[Any]:
        """
        Sort tasks by priority first, then by due date as secondary criteria

        Args:
            tasks: List of task objects with priority and due_date attributes
            priority_ascending: Sort priority in ascending order if True, descending if False
            due_date_ascending: Sort due_date in ascending order if True (earlier first), descending if False (later first)

        Returns:
            List of tasks sorted by priority, then by due date
        """
        def compare_tasks(task1, task2):
            # Compare by priority first
            priority_cmp = int(task1.priority) - int(task2.priority)

            if priority_cmp != 0:
                return priority_cmp if not priority_ascending else -priority_cmp

            # If priorities are equal, compare by due date
            if task1.due_date is None and task2.due_date is None:
                return 0
            elif task1.due_date is None:
                return 1 if due_date_ascending else -1
            elif task2.due_date is None:
                return -1 if due_date_ascending else 1
            else:
                due_diff = (task1.due_date - task2.due_date).total_seconds()
                return int(due_diff) if due_date_ascending else -int(due_diff)

        return sorted(tasks, key=cmp_to_key(compare_tasks))

    @staticmethod
    def sort_by_priority_then_created_date(tasks: List[Any], priority_ascending: bool = False, created_date_ascending: bool = True) -> List[Any]:
        """
        Sort tasks by priority first, then by creation date as secondary criteria

        Args:
            tasks: List of task objects with priority and created_at attributes
            priority_ascending: Sort priority in ascending order if True, descending if False
            created_date_ascending: Sort created_at in ascending order if True (older first), descending if False (newer first)

        Returns:
            List of tasks sorted by priority, then by creation date
        """
        def compare_tasks(task1, task2):
            # Compare by priority first
            priority_cmp = int(task1.priority) - int(task2.priority)

            if priority_cmp != 0:
                return priority_cmp if not priority_ascending else -priority_cmp

            # If priorities are equal, compare by creation date
            if task1.created_at is None and task2.created_at is None:
                return 0
            elif task1.created_at is None:
                return 1 if created_date_ascending else -1
            elif task2.created_at is None:
                return -1 if created_date_ascending else 1
            else:
                date_diff = (task1.created_at - task2.created_at).total_seconds()
                return int(date_diff) if created_date_ascending else -int(date_diff)

        return sorted(tasks, key=cmp_to_key(compare_tasks))

    @staticmethod
    def sort_by_urgency_score(tasks: List[Any], include_due_date: bool = True) -> List[Any]:
        """
        Sort tasks by urgency score, which combines priority level and due date proximity

        Args:
            tasks: List of task objects with priority and optional due_date attributes
            include_due_date: Whether to factor in due date when calculating urgency

        Returns:
            List of tasks sorted by urgency score (highest first)
        """
        from .priority_model import PriorityService

        def get_urgency_score(task):
            return PriorityService.calculate_priority_score(task.priority, task.due_date if include_due_date else None)

        return sorted(tasks, key=get_urgency_score, reverse=True)

    @staticmethod
    def sort_by_priority_categories(tasks: List[Any], category_order: List[str] = None) -> Dict[str, List[Any]]:
        """
        Group and sort tasks by priority categories

        Args:
            tasks: List of task objects with priority attributes
            category_order: Order of categories (default: ["critical", "high", "normal"])

        Returns:
            Dictionary with category names as keys and sorted lists of tasks as values
        """
        if category_order is None:
            category_order = ["critical", "high", "normal"]

        from .priority_model import PriorityService

        # Group tasks by category
        categorized_tasks = {}
        for task in tasks:
            category = PriorityService.get_priority_category(task.priority)
            if category not in categorized_tasks:
                categorized_tasks[category] = []
            categorized_tasks[category].append(task)

        # Sort each category by priority
        for category, category_tasks in categorized_tasks.items():
            categorized_tasks[category] = PrioritySorter.sort_by_priority(category_tasks, ascending=False)

        # Reorder according to category_order
        ordered_categories = {}
        for category in category_order:
            if category in categorized_tasks:
                ordered_categories[category] = categorized_tasks[category]

        # Add any remaining categories not in the specified order
        for category in categorized_tasks:
            if category not in ordered_categories:
                ordered_categories[category] = categorized_tasks[category]

        return ordered_categories

    @staticmethod
    def filter_by_priority_range(tasks: List[Any], min_priority: PriorityEnum = None, max_priority: PriorityEnum = None) -> List[Any]:
        """
        Filter tasks by a priority range

        Args:
            tasks: List of task objects with priority attributes
            min_priority: Minimum priority level (inclusive)
            max_priority: Maximum priority level (inclusive)

        Returns:
            List of tasks within the specified priority range
        """
        from .priority_model import PriorityService

        return PriorityService.filter_tasks_by_priority(tasks, min_priority, max_priority)

    @staticmethod
    def get_priority_distribution(tasks: List[Any]) -> Dict[str, int]:
        """
        Get a count of tasks by priority level

        Args:
            tasks: List of task objects with priority attributes

        Returns:
            Dictionary with priority labels as keys and counts as values
        """
        distribution = {
            "low": 0,
            "medium": 0,
            "high": 0,
            "urgent": 0
        }

        for task in tasks:
            if task.priority == PriorityEnum.LOW:
                distribution["low"] += 1
            elif task.priority == PriorityEnum.MEDIUM:
                distribution["medium"] += 1
            elif task.priority == PriorityEnum.HIGH:
                distribution["high"] += 1
            elif task.priority == PriorityEnum.URGENT:
                distribution["urgent"] += 1

        return distribution

    @staticmethod
    def sort_tasks_for_dashboard_view(tasks: List[Any]) -> Dict[str, List[Any]]:
        """
        Sort tasks specifically for a dashboard view, grouping by priority and urgency

        Args:
            tasks: List of task objects with priority and due_date attributes

        Returns:
            Dictionary with dashboard sections as keys and sorted lists of tasks as values
        """
        urgent_tasks = []
        high_tasks = []
        medium_tasks = []
        low_tasks = []
        overdue_tasks = []

        now = datetime.utcnow()

        for task in tasks:
            # Separate overdue tasks
            if task.due_date and task.due_date < now and not task.completed:
                overdue_tasks.append(task)
            elif task.priority == PriorityEnum.URGENT:
                urgent_tasks.append(task)
            elif task.priority == PriorityEnum.HIGH:
                high_tasks.append(task)
            elif task.priority == PriorityEnum.MEDIUM:
                medium_tasks.append(task)
            elif task.priority == PriorityEnum.LOW:
                low_tasks.append(task)

        # Sort each group by due date (urgent tasks get additional sorting by urgency score)
        from .priority_model import PriorityService

        overdue_tasks.sort(key=lambda t: t.due_date or datetime.max)
        urgent_tasks.sort(key=lambda t: PriorityService.calculate_priority_score(t.priority, t.due_date), reverse=True)
        high_tasks.sort(key=lambda t: t.due_date or datetime.max)
        medium_tasks.sort(key=lambda t: t.due_date or datetime.max)
        low_tasks.sort(key=lambda t: t.due_date or datetime.max)

        return {
            "overdue": overdue_tasks,
            "urgent": urgent_tasks,
            "high": high_tasks,
            "medium": medium_tasks,
            "low": low_tasks
        }

    @staticmethod
    def sort_by_custom_priority_scheme(
        tasks: List[Any],
        priority_weight: float = 0.7,
        due_date_weight: float = 0.3,
        completed_last: bool = True
    ) -> List[Any]:
        """
        Sort tasks by a custom weighted combination of priority and due date urgency

        Args:
            tasks: List of task objects with priority, due_date, and completed attributes
            priority_weight: Weight for priority in the scoring (0.0 to 1.0)
            due_date_weight: Weight for due date urgency in the scoring (0.0 to 1.0)
            completed_last: Whether to put completed tasks at the end of the list

        Returns:
            List of tasks sorted by the custom weighted score
        """
        from .priority_model import PriorityService
        import math

        def calculate_custom_score(task):
            # Calculate priority component (0-3 scale)
            priority_score = float(task.priority) / 3.0 if task.priority is not None else 0.0

            # Calculate due date urgency component
            if task.due_date:
                time_diff = (task.due_date - datetime.utcnow()).total_seconds()
                # Normalize to 0-1 scale where closer to due date = higher urgency
                # Tasks due in 1 day have max urgency, tasks far in future have low urgency
                max_urgency_days = 30.0  # Consider tasks within 30 days as potentially urgent
                if time_diff <= 0:
                    # Overdue or due today
                    due_urgency = 1.0
                elif time_diff <= 86400:  # 1 day in seconds
                    # Due today
                    due_urgency = 1.0
                elif time_diff <= 86400 * 7:  # 7 days
                    # Due within a week
                    due_urgency = 0.8
                elif time_diff <= 86400 * 30:  # 30 days
                    # Due within 30 days
                    due_urgency = 0.5
                else:
                    # Far in the future
                    due_urgency = 0.1
            else:
                # No due date - lowest urgency
                due_urgency = 0.0

            # Calculate weighted score
            weighted_score = (priority_score * priority_weight) + (due_urgency * due_date_weight)

            # Adjust for completion status
            if completed_last and task.completed:
                return -1.0  # Put completed tasks at the end
            else:
                return weighted_score

        return sorted(tasks, key=calculate_custom_score, reverse=True)


class PriorityDisplayLogic:
    """
    Utility class for determining how to display priority information
    """

    @staticmethod
    def get_priority_badge_props(priority: PriorityEnum) -> Dict[str, Any]:
        """
        Get properties for displaying a priority badge

        Args:
            priority: PriorityEnum value

        Returns:
            Dictionary with display properties
        """
        priority_colors = {
            PriorityEnum.LOW: {"color": "success", "bgColor": "#90EE90"},
            PriorityEnum.MEDIUM: {"color": "warning", "bgColor": "#FFD700"},
            PriorityEnum.HIGH: {"color": "error", "bgColor": "#FF8C00"},
            PriorityEnum.URGENT: {"color": "error", "bgColor": "#FF4500"}
        }

        priority_labels = {
            PriorityEnum.LOW: "Low",
            PriorityEnum.MEDIUM: "Medium",
            PriorityEnum.HIGH: "High",
            PriorityEnum.URGENT: "Urgent"
        }

        return {
            "color": priority_colors[priority]["color"],
            "bgColor": priority_colors[priority]["bgColor"],
            "label": priority_labels[priority],
            "severity": "low" if priority == PriorityEnum.LOW else
                       "medium" if priority == PriorityEnum.MEDIUM else
                       "high" if priority == PriorityEnum.HIGH else "urgent"
        }

    @staticmethod
    def get_priority_icon(priority: PriorityEnum) -> str:
        """
        Get an appropriate icon for the priority level

        Args:
            priority: PriorityEnum value

        Returns:
            String representing an icon or icon class
        """
        icons = {
            PriorityEnum.LOW: "🟢",  # Green circle
            PriorityEnum.MEDIUM: "🟡",  # Yellow circle
            PriorityEnum.HIGH: "🔴",  # Red circle
            PriorityEnum.URGENT: "🚨"  # Alarm
        }
        return icons[priority]

    @staticmethod
    def should_highlight_task(priority: PriorityEnum, is_overdue: bool = False) -> bool:
        """
        Determine if a task should be visually highlighted based on priority and status

        Args:
            priority: PriorityEnum value
            is_overdue: Whether the task is overdue

        Returns:
            Boolean indicating if the task should be highlighted
        """
        return priority >= PriorityEnum.HIGH or is_overdue

    @staticmethod
    def get_visual_hierarchy(tasks: List[Any]) -> List[Dict[str, Any]]:
        """
        Get tasks with visual hierarchy information for display

        Args:
            tasks: List of task objects with priority attributes

        Returns:
            List of dictionaries with tasks and their visual hierarchy properties
        """
        result = []

        for task in tasks:
            priority_props = PriorityDisplayLogic.get_priority_badge_props(task.priority)
            result.append({
                "task": task,
                "priority_display": priority_props,
                "icon": PriorityDisplayLogic.get_priority_icon(task.priority),
                "should_highlight": PriorityDisplayLogic.should_highlight_task(
                    task.priority,
                    getattr(task, 'is_overdue', False)
                ),
                "visual_index": int(task.priority) * 1000  # Higher priority = higher index
            })

        return result


# Convenience functions
def sort_tasks_by_priority(tasks: List[Any], ascending: bool = False) -> List[Any]:
    """Convenience function to sort tasks by priority"""
    return PrioritySorter.sort_by_priority(tasks, ascending)


def sort_tasks_by_priority_then_due_date(tasks: List[Any], priority_ascending: bool = False, due_date_ascending: bool = True) -> List[Any]:
    """Convenience function to sort tasks by priority then due date"""
    return PrioritySorter.sort_by_priority_then_due_date(tasks, priority_ascending, due_date_ascending)


def sort_tasks_by_urgency_score(tasks: List[Any], include_due_date: bool = True) -> List[Any]:
    """Convenience function to sort tasks by urgency score"""
    return PrioritySorter.sort_by_urgency_score(tasks, include_due_date)


def get_priority_distribution_for_display(tasks: List[Any]) -> Dict[str, Any]:
    """Convenience function to get priority distribution with display formatting"""
    distribution = PrioritySorter.get_priority_distribution(tasks)

    total_tasks = sum(distribution.values())
    percentage_distribution = {}

    for priority, count in distribution.items():
        percentage_distribution[f"{priority}_percentage"] = (count / total_tasks * 100) if total_tasks > 0 else 0
        percentage_distribution[f"{priority}_count"] = count

    return {**distribution, **percentage_distribution}