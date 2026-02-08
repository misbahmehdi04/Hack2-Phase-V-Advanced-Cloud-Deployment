from sqlmodel import Session, select
from typing import List
from ..models.task_models import Task


def get_task(db: Session, task_id: int):
    """
    Get a task by its ID
    """
    return db.exec(select(Task).where(Task.id == task_id)).first()


def get_tasks(db: Session, user_id: str, skip: int = 0, limit: int = 100):
    """
    Get all tasks for a user with pagination
    """
    return db.exec(
        select(Task)
        .where(Task.user_id == user_id)
        .offset(skip)
        .limit(limit)
    ).all()


def create_task(db: Session, task):
    """
    Create a new task
    """
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, task_id: int, task_data):
    """
    Update a task with new data
    """
    task = db.exec(select(Task).where(Task.id == task_id)).first()
    if task:
        # Update fields
        for key, value in task_data.dict(exclude_unset=True).items():
            setattr(task, key, value)

        db.commit()
        db.refresh(task)
    return task


def delete_task(db: Session, task_id: int):
    """
    Delete a task by its ID
    """
    task = db.exec(select(Task).where(Task.id == task_id)).first()
    if task:
        db.delete(task)
        db.commit()
        return True
    return False