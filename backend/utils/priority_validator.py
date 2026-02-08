from typing import Optional, Dict, Any, List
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


class PriorityValidationError(Exception):
    """Custom exception for priority validation errors"""
    pass


class PriorityRule:
    """Enumeration of priority validation rules"""
    INVALID_VALUE = "Priority value must be between 0 and 3"
    TOO_MANY_HIGH_PRIORITY = "Too many high priority tasks in a short period"
    INVALID_TRANSITION = "Priority cannot be decreased below completed threshold"
    URGENT_LIMIT_EXCEEDED = "Too many urgent priority tasks assigned"
    PRIORITY_DUE_DATE_MISMATCH = "Priority level does not match due date urgency"


class PriorityValidator:
    """
    Validator class for priority configurations and operations
    """

    # Constants for validation
    MIN_PRIORITY_VALUE = 0
    MAX_PRIORITY_VALUE = 3
    MAX_HIGH_PRIORITY_TASKS_PER_USER = 10  # Maximum HIGH priority tasks per user
    MAX_URGENT_TASKS_PER_USER = 3  # Maximum URGENT priority tasks per user
    MAX_HIGH_PRIORITY_TASKS_PER_DAY = 5  # Maximum HIGH priority tasks that can be created per day per user

    @classmethod
    def validate_priority_value(cls, priority: int) -> Dict[str, Any]:
        """
        Validate a priority value against acceptable range

        Args:
            priority: Priority value to validate

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if not isinstance(priority, int):
            validation_result['is_valid'] = False
            validation_result['errors'].append("Priority must be an integer")
            return validation_result

        if priority < cls.MIN_PRIORITY_VALUE or priority > cls.MAX_PRIORITY_VALUE:
            validation_result['is_valid'] = False
            validation_result['errors'].append(PriorityRule.INVALID_VALUE.value)

        return validation_result

    @classmethod
    def validate_priority_assignment(
        cls,
        priority: int,
        user_id: str,
        current_high_tasks_count: int = 0,
        current_urgent_tasks_count: int = 0,
        due_date: Optional[datetime] = None,
        current_priority: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Validate priority assignment with business rules

        Args:
            priority: Priority value to assign
            user_id: User ID for whom the task is being created
            current_high_tasks_count: Number of HIGH priority tasks the user currently has
            current_urgent_tasks_count: Number of URGENT priority tasks the user currently has
            due_date: Due date of the task (for validation)
            current_priority: Current priority of the task (for transition validation)

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # Validate the priority value itself
        value_validation = cls.validate_priority_value(priority)
        if not value_validation['is_valid']:
            validation_result.update(value_validation)
            return validation_result

        # Check if there are too many high priority tasks for this user
        if priority >= PriorityEnum.HIGH:
            if priority == PriorityEnum.HIGH and current_high_tasks_count >= cls.MAX_HIGH_PRIORITY_TASKS_PER_USER:
                validation_result['is_valid'] = False
                validation_result['errors'].append(
                    f"User cannot have more than {cls.MAX_HIGH_PRIORITY_TASKS_PER_USER} HIGH priority tasks"
                )
            elif priority == PriorityEnum.URGENT and current_urgent_tasks_count >= cls.MAX_URGENT_TASKS_PER_USER:
                validation_result['is_valid'] = False
                validation_result['errors'].append(
                    f"User cannot have more than {cls.MAX_URGENT_TASKS_PER_USER} URGENT priority tasks"
                )

        # Check priority transitions (cannot decrease priority of completed tasks)
        if current_priority is not None and current_priority >= PriorityEnum.HIGH:
            # In a real system, we might want to prevent decreasing priority of high-priority tasks
            # For now, we'll just add a warning
            if priority < current_priority and priority < PriorityEnum.HIGH:
                validation_result['warnings'].append(
                    f"Decreasing priority from {PriorityEnum(current_priority).name} to {PriorityEnum(priority).name} "
                    f"for an already high-priority task"
                )

        # Check if priority level matches due date urgency
        if due_date:
            now = datetime.utcnow()
            time_diff = (due_date - now).total_seconds()
            days_until_due = time_diff / (24 * 3600)

            # If due date is very soon, suggest higher priority
            if days_until_due <= 1 and priority < PriorityEnum.HIGH:
                validation_result['warnings'].append(
                    f"Task is due soon (in {days_until_due:.1f} days) but has low priority. Consider setting to HIGH or URGENT."
                )
                validation_result['suggestions'].append("Consider increasing priority to HIGH or URGENT")

            # If due date is far in the future, suggest lower priority
            elif days_until_due > 30 and priority >= PriorityEnum.HIGH:
                validation_result['warnings'].append(
                    f"Task is due in {days_until_due:.1f} days but has high priority. Consider setting to MEDIUM or LOW."
                )
                validation_result['suggestions'].append("Consider lowering priority to MEDIUM or LOW")

        return validation_result

    @classmethod
    def validate_priority_batch_assignment(
        cls,
        priorities: List[int],
        user_id: str,
        current_high_tasks_count: int = 0,
        current_urgent_tasks_count: int = 0
    ) -> Dict[str, Any]:
        """
        Validate a batch of priority assignments

        Args:
            priorities: List of priority values to validate
            user_id: User ID for whom the tasks are being created
            current_high_tasks_count: Number of HIGH priority tasks the user currently has
            current_urgent_tasks_count: Number of URGENT priority tasks the user currently has

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': [],
            'individual_results': []
        }

        # Validate each priority individually
        for i, priority in enumerate(priorities):
            individual_result = cls.validate_priority_value(priority)
            validation_result['individual_results'].append(individual_result)

            if not individual_result['is_valid']:
                validation_result['is_valid'] = False

        # Check overall counts
        high_count = sum(1 for p in priorities if p == PriorityEnum.HIGH)
        urgent_count = sum(1 for p in priorities if p == PriorityEnum.URGENT)

        total_high_after_assignment = current_high_tasks_count + high_count
        total_urgent_after_assignment = current_urgent_tasks_count + urgent_count

        if total_high_after_assignment > cls.MAX_HIGH_PRIORITY_TASKS_PER_USER:
            validation_result['is_valid'] = False
            validation_result['errors'].append(
                f"Assignment would result in {total_high_after_assignment} HIGH priority tasks, "
                f"exceeding the limit of {cls.MAX_HIGH_PRIORITY_TASKS_PER_USER}"
            )

        if total_urgent_after_assignment > cls.MAX_URGENT_TASKS_PER_USER:
            validation_result['is_valid'] = False
            validation_result['errors'].append(
                f"Assignment would result in {total_urgent_after_assignment} URGENT priority tasks, "
                f"exceeding the limit of {cls.MAX_URGENT_TASKS_PER_USER}"
            )

        return validation_result

    @classmethod
    def validate_priority_transition(
        cls,
        old_priority: int,
        new_priority: int,
        task_completed: bool = False,
        task_has_dependencies: bool = False
    ) -> Dict[str, Any]:
        """
        Validate a priority transition for an existing task

        Args:
            old_priority: Current priority of the task
            new_priority: New priority to assign
            task_completed: Whether the task is already completed
            task_has_dependencies: Whether the task has dependencies

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # Validate the new priority value
        new_priority_validation = cls.validate_priority_value(new_priority)
        if not new_priority_validation['is_valid']:
            validation_result.update(new_priority_validation)
            return validation_result

        # Validate the old priority value
        old_priority_validation = cls.validate_priority_value(old_priority)
        if not old_priority_validation['is_valid']:
            validation_result['is_valid'] = False
            validation_result['errors'].extend(old_priority_validation['errors'])
            return validation_result

        # Cannot change priority of completed tasks (unless it's to acknowledge completion)
        if task_completed and old_priority != new_priority:
            validation_result['is_valid'] = False
            validation_result['errors'].append(
                "Cannot change priority of completed tasks"
            )

        # Warn about changing priority of tasks with dependencies
        if task_has_dependencies and old_priority != new_priority:
            validation_result['warnings'].append(
                f"Changing priority of task with dependencies from {PriorityEnum(old_priority).name} "
                f"to {PriorityEnum(new_priority).name}. This may affect dependent tasks."
            )

        # Warn about decreasing priority significantly
        if new_priority < old_priority and abs(new_priority - old_priority) >= 2:
            validation_result['warnings'].append(
                f"Significant priority decrease from {PriorityEnum(old_priority).name} "
                f"to {PriorityEnum(new_priority).name}. Verify this change is intentional."
            )

        # Warn about increasing priority significantly
        if new_priority > old_priority and abs(new_priority - old_priority) >= 2:
            validation_result['warnings'].append(
                f"Significant priority increase from {PriorityEnum(old_priority).name} "
                f"to {PriorityEnum(new_priority).name}. Verify this change is intentional."
            )

        return validation_result

    @classmethod
    def validate_priority_rules_consistency(
        cls,
        tasks: List[Any],
        user_id: str
    ) -> Dict[str, Any]:
        """
        Validate that a set of tasks follows priority rules consistently

        Args:
            tasks: List of task objects with priority attributes
            user_id: User ID whose tasks are being validated

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # Count tasks by priority level
        priority_counts = {PriorityEnum.LOW: 0, PriorityEnum.MEDIUM: 0, PriorityEnum.HIGH: 0, PriorityEnum.URGENT: 0}
        for task in tasks:
            if hasattr(task, 'priority') and isinstance(task.priority, (int, PriorityEnum)):
                priority_value = int(task.priority)
                if cls.MIN_PRIORITY_VALUE <= priority_value <= cls.MAX_PRIORITY_VALUE:
                    priority_counts[PriorityEnum(priority_value)] += 1

        # Check if there are too many high/urgent priority tasks
        if priority_counts[PriorityEnum.HIGH] > cls.MAX_HIGH_PRIORITY_TASKS_PER_USER:
            validation_result['warnings'].append(
                f"User has {priority_counts[PriorityEnum.HIGH]} HIGH priority tasks, "
                f"which is more than the recommended limit of {cls.MAX_HIGH_PRIORITY_TASKS_PER_USER}"
            )
            validation_result['suggestions'].append(
                "Consider reviewing HIGH priority tasks and reducing some to MEDIUM or LOW priority"
            )

        if priority_counts[PriorityEnum.URGENT] > cls.MAX_URGENT_TASKS_PER_USER:
            validation_result['warnings'].append(
                f"User has {priority_counts[PriorityEnum.URGENT]} URGENT priority tasks, "
                f"which is more than the recommended limit of {cls.MAX_URGENT_TASKS_PER_USER}"
            )
            validation_result['suggestions'].append(
                "Consider reviewing URGENT priority tasks and reducing some to HIGH or lower priority"
            )

        # Check for imbalanced priority distribution
        total_tasks = len(tasks)
        if total_tasks > 0:
            high_percentage = (priority_counts[PriorityEnum.HIGH] + priority_counts[PriorityEnum.URGENT]) / total_tasks * 100
            if high_percentage > 50:
                validation_result['warnings'].append(
                    f"High priority tasks ({high_percentage:.1f}%) make up more than half of all tasks. "
                    f"This may reduce the effectiveness of priority differentiation."
                )
                validation_result['suggestions'].append(
                    "Consider adjusting some HIGH/URGENT tasks to MEDIUM or LOW priority to improve priority effectiveness"
                )

        return validation_result

    @classmethod
    def get_priority_recommendation(
        cls,
        due_date: Optional[datetime] = None,
        task_complexity: str = "medium",  # low, medium, high
        task_impact: str = "medium",  # low, medium, high
        current_workload: int = 0  # Number of tasks user currently has
    ) -> Dict[str, Any]:
        """
        Get a recommendation for priority level based on task characteristics

        Args:
            due_date: Due date of the task
            task_complexity: Complexity level of the task
            task_impact: Impact level of the task
            current_workload: Number of tasks the user currently has

        Returns:
            Dictionary containing priority recommendation and reasoning
        """
        recommendation = {
            'recommended_priority': PriorityEnum.MEDIUM,
            'confidence': 'medium',
            'reasoning': [],
            'factors_considered': []
        }

        if due_date:
            now = datetime.utcnow()
            time_diff = (due_date - now).total_seconds()
            days_until_due = time_diff / (24 * 3600)

            recommendation['factors_considered'].append(f"Due date: {days_until_due:.1f} days")

            if days_until_due <= 0:
                # Overdue task
                recommendation['recommended_priority'] = PriorityEnum.URGENT
                recommendation['confidence'] = 'high'
                recommendation['reasoning'].append("Task is overdue, assigning URGENT priority")
            elif days_until_due <= 1:
                # Due today or tomorrow
                recommendation['recommended_priority'] = PriorityEnum.HIGH
                recommendation['confidence'] = 'high'
                recommendation['reasoning'].append("Task is due very soon, assigning HIGH priority")
            elif days_until_due <= 3:
                # Due in next few days
                recommendation['recommended_priority'] = PriorityEnum.HIGH
                recommendation['confidence'] = 'medium'
                recommendation['reasoning'].append("Task is due soon, assigning HIGH priority")
            elif days_until_due <= 7:
                # Due within a week
                recommendation['recommended_priority'] = PriorityEnum.MEDIUM
                recommendation['confidence'] = 'medium'
                recommendation['reasoning'].append("Task is due within a week, assigning MEDIUM priority")
            else:
                # Due in more than a week
                recommendation['recommended_priority'] = PriorityEnum.MEDIUM
                recommendation['confidence'] = 'low'
                recommendation['reasoning'].append("Task is due in the future, assigning MEDIUM priority")

        # Adjust based on task complexity
        complexity_adjustment = {
            'low': -1,   # Lower priority for low complexity
            'medium': 0, # No adjustment for medium complexity
            'high': 1    # Higher priority for high complexity
        }.get(task_complexity, 0)

        # Adjust based on task impact
        impact_adjustment = {
            'low': -1,   # Lower priority for low impact
            'medium': 0, # No adjustment for medium impact
            'high': 1    # Higher priority for high impact
        }.get(task_impact, 0)

        # Calculate final priority with adjustments
        base_priority = int(recommendation['recommended_priority'])
        adjusted_priority = max(
            cls.MIN_PRIORITY_VALUE,
            min(
                cls.MAX_PRIORITY_VALUE,
                base_priority + complexity_adjustment + impact_adjustment
            )
        )

        recommendation['recommended_priority'] = PriorityEnum(adjusted_priority)

        # Adjust confidence based on number of factors
        if len(recommendation['factors_considered']) >= 3:
            recommendation['confidence'] = 'high'
        elif len(recommendation['factors_considered']) >= 1:
            recommendation['confidence'] = 'medium'

        # Consider user workload
        if current_workload > 10:
            recommendation['reasoning'].append("User has high current workload, consider if this task can be delayed")
        elif current_workload < 3:
            higher_priority might be acceptable if user has capacity")

        return recommendation

    @classmethod
    def get_priority_business_rules(cls) -> Dict[str, Any]:
        """
        Get all priority business rules as a reference
        """
        return {
            'valid_range': f'{cls.MIN_PRIORITY_VALUE} to {cls.MAX_PRIORITY_VALUE}',
            'limits': {
                'max_high_priority_per_user': cls.MAX_HIGH_PRIORITY_TASKS_PER_USER,
                'max_urgent_priority_per_user': cls.MAX_URGENT_TASKS_PER_USER,
                'max_high_priority_per_day': cls.MAX_HIGH_PRIORITY_TASKS_PER_DAY
            },
            'recommendations': {
                'high_priority_tasks_percentage': 'Should not exceed 50% of total tasks',
                'urgent_priority_tasks_percentage': 'Should not exceed 10% of total tasks'
            }
        }


# Convenience functions
def validate_priority_value(priority: int) -> bool:
    """
    Validate a priority value, returning True if valid, False otherwise
    """
    try:
        result = PriorityValidator.validate_priority_value(priority)
        return result['is_valid']
    except Exception:
        return False


def validate_priority_assignment(priority: int, user_id: str, **kwargs) -> bool:
    """
    Validate a priority assignment with business rules, returning True if valid, False otherwise
    """
    try:
        result = PriorityValidator.validate_priority_assignment(priority, user_id, **kwargs)
        return result['is_valid']
    except Exception:
        return False


def validate_priority_transition(old_priority: int, new_priority: int, **kwargs) -> bool:
    """
    Validate a priority transition, returning True if valid, False otherwise
    """
    try:
        result = PriorityValidator.validate_priority_transition(old_priority, new_priority, **kwargs)
        return result['is_valid']
    except Exception:
        return False


def get_priority_recommendation(**kwargs) -> Dict[str, Any]:
    """
    Get a priority recommendation based on task characteristics
    """
    return PriorityValidator.get_priority_recommendation(**kwargs)


def validate_priority_rules_consistency(tasks: List[Any], user_id: str) -> bool:
    """
    Validate that tasks follow priority rules consistently, returning True if valid, False otherwise
    """
    try:
        result = PriorityValidator.validate_priority_rules_consistency(tasks, user_id)
        return result['is_valid']
    except Exception:
        return False