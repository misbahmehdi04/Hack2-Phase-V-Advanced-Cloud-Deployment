# Import all CRUD operations for easy access
from .recurring_task_crud import (
    get_recurring_task_by_id,
    get_recurring_tasks,
    get_active_recurring_tasks_by_user,
    get_all_active_recurring_tasks,
    get_all_recurring_tasks,
    get_task_by_parent_and_date,
    get_instance_count_for_recurring_task
)

# Import other CRUD operations
from .task_crud import (
    get_task,
    get_tasks,
    create_task,
    update_task,
    delete_task
)

# Export all functions
__all__ = [
    # Recurring task operations
    "get_recurring_task_by_id",
    "get_recurring_tasks",
    "get_active_recurring_tasks_by_user",
    "get_all_active_recurring_tasks",
    "get_all_recurring_tasks",
    "get_task_by_parent_and_date",
    "get_instance_count_for_recurring_task",

    # Task operations
    "get_task",
    "get_tasks",
    "create_task",
    "update_task",
    "delete_task"
]