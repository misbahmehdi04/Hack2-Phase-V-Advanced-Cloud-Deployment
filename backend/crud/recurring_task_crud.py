from sqlmodel import Session, select
from typing import List, Optional
from datetime import datetime, date
from ..models.task_models import RecurringTask, Task


def get_recurring_task_by_id(db: Session, recurring_task_id: int):
    """
    Get a recurring task by its ID
    """
    return db.exec(
        select(RecurringTask).where(RecurringTask.id == recurring_task_id)
    ).first()


def get_recurring_tasks(
    db: Session,
    user_id: str,
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None
):
    """
    Get all recurring tasks for a user with optional filtering
    """
    query = select(RecurringTask).where(RecurringTask.user_id == user_id)

    if is_active is not None:
        query = query.where(RecurringTask.is_active == is_active)

    query = query.offset(skip).limit(limit)
    return db.exec(query).all()


def get_active_recurring_tasks_by_user(db: Session, user_id: str) -> List[RecurringTask]:
    """
    Get all active recurring tasks for a specific user
    """
    return db.exec(
        select(RecurringTask)
        .where(RecurringTask.user_id == user_id, RecurringTask.is_active == True)
    ).all()


def get_all_active_recurring_tasks(db: Session) -> List[RecurringTask]:
    """
    Get all active recurring tasks across all users
    """
    return db.exec(
        select(RecurringTask)
        .where(RecurringTask.is_active == True)
    ).all()


def get_all_recurring_tasks(db: Session) -> List[RecurringTask]:
    """
    Get all recurring tasks across all users
    """
    return db.exec(select(RecurringTask)).all()


def get_task_by_parent_and_date(db: Session, parent_task_id: int, target_date: date):
    """
    Get a task instance by its parent recurring task ID and date
    to check if an instance already exists
    """
    from sqlalchemy import func

    # Find tasks where the parent_task_id matches and the date portion of due_date matches
    return db.exec(
        select(Task)
        .where(
            Task.parent_task_id == parent_task_id,
            func.date(Task.due_date) == target_date
        )
    ).first()


def get_instance_count_for_recurring_task(db: Session, recurring_task_id: int) -> int:
    """
    Get the count of instances generated for a recurring task
    """
    return db.exec(
        select(func.count(Task.id))
        .where(Task.parent_task_id == recurring_task_id)
    ).one()