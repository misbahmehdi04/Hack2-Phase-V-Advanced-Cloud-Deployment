from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List
import logging
import asyncio
from sqlmodel import select

from ..database import get_db
from ..models.task_models import Task, RecurringTask
from ..models.recurring_task_model import RecurringTaskService
from .. import crud
from .event_publisher import publish_event

logger = logging.getLogger(__name__)

class RecurringTaskGenerationService:
    """
    Service class to handle recurring task instance generation
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def generate_instances_for_user(self, user_id: str, check_range_days: int = 7) -> List[Task]:
        """
        Generate task instances for all active recurring tasks of a user
        within the specified date range
        """
        # Get all active recurring tasks for the user
        recurring_tasks = crud.get_active_recurring_tasks_by_user(self.db, user_id)

        generated_instances = []

        for recurring_task in recurring_tasks:
            instances = self._generate_instances_for_single_task(
                recurring_task,
                check_range_days
            )
            generated_instances.extend(instances)

        return generated_instances

    def generate_instances_for_all_users(self, check_range_days: int = 7) -> List[Task]:
        """
        Generate task instances for all active recurring tasks of all users
        within the specified date range
        """
        # Get all active recurring tasks
        recurring_tasks = crud.get_all_active_recurring_tasks(self.db)

        generated_instances = []

        for recurring_task in recurring_tasks:
            instances = self._generate_instances_for_single_task(
                recurring_task,
                check_range_days
            )
            generated_instances.extend(instances)

        return generated_instances

    def _generate_instances_for_single_task(
        self,
        recurring_task: RecurringTask,
        check_range_days: int
    ) -> List[Task]:
        """
        Generate instances for a single recurring task within the date range
        """
        instances = []

        # Determine the start date for checking
        start_check = recurring_task.last_generated or recurring_task.created_at
        end_check = datetime.utcnow() + timedelta(days=check_range_days)

        # Generate all occurrences in the range
        occurrences = RecurringTaskService.generate_occurrences(
            recurring_task.recurrence_rule,
            start_check,
            end_check
        )

        for occurrence in occurrences:
            # Check if a task instance already exists for this occurrence
            existing_task = crud.get_task_by_parent_and_date(
                self.db,
                recurring_task.id,
                occurrence.date()
            )

            if not existing_task:
                # Create a new task instance
                new_task = Task(
                    title=recurring_task.title,
                    description=recurring_task.description,
                    user_id=recurring_task.user_id,
                    due_date=occurrence,
                    priority=recurring_task.priority_template,
                    tags=recurring_task.tags_template,  # This is a JSON string
                    parent_task_id=recurring_task.id
                )

                self.db.add(new_task)
                self.db.flush()  # Get the ID without committing

                # Publish event for the new task
                event_data = {
                    "event_type": "task_created",
                    "task_id": str(new_task.id),
                    "user_id": new_task.user_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "data": {
                        "title": new_task.title,
                        "description": new_task.description,
                        "due_date": new_task.due_date.isoformat() if new_task.due_date else None,
                        "priority": new_task.priority,
                        "tags": new_task.tags,
                        "recurrence_rule": recurring_task.recurrence_rule
                    }
                }

                try:
                    publish_event(event_data)
                except Exception as e:
                    logger.error(f"Failed to publish event for task {new_task.id}: {e}")

                instances.append(new_task)

        # Update the last_generated field
        recurring_task.last_generated = datetime.utcnow()
        if instances:
            # Set next occurrence to the next one after the last generated
            next_occurrence = RecurringTaskService.generate_next_occurrence(
                recurring_task.recurrence_rule,
                recurring_task.due_date_template or datetime.utcnow(),
                after=instances[-1].due_date or datetime.utcnow()
            )
            recurring_task.next_occurrence = next_occurrence

        self.db.commit()

        return instances

    def generate_daily_instances(self) -> int:
        """
        Generate instances for recurring tasks that should occur today or in the near future
        """
        # Get all recurring tasks that have next_occurrence today or in the past
        stmt = select(RecurringTask).where(
            RecurringTask.is_active == True,
            RecurringTask.next_occurrence <= datetime.utcnow() + timedelta(days=1)
        )

        recurring_tasks = self.db.exec(stmt).all()

        total_generated = 0

        for recurring_task in recurring_tasks:
            # Generate instance for this recurring task
            instances = self._generate_instances_for_single_task(
                recurring_task,
                check_range_days=1  # Only check for today
            )
            total_generated += len(instances)

        return total_generated

    def cleanup_expired_templates(self) -> int:
        """
        Remove recurring task templates that have expired (based on COUNT or UNTIL)
        """
        expired_count = 0

        # Get all recurring tasks
        all_recurring_tasks = crud.get_all_recurring_tasks(self.db)

        for task in all_recurring_tasks:
            # Check if the task has reached its count limit
            if task.recurrence_rule and ('COUNT=' in task.recurrence_rule or 'UNTIL=' in task.recurrence_rule):
                # Parse the rule to see if it's expired
                rule_parts = task.recurrence_rule.split(';')

                count_limit = None
                until_date = None

                for part in rule_parts:
                    if part.startswith('COUNT='):
                        count_limit = int(part.split('=')[1])
                    elif part.startswith('UNTIL='):
                        until_date = datetime.fromisoformat(part.split('=')[1])

                # Check if the task has exceeded its limits
                if count_limit:
                    # Count how many instances have been generated
                    generated_count = crud.get_instance_count_for_recurring_task(self.db, task.id)

                    if generated_count >= count_limit:
                        task.is_active = False
                        expired_count += 1

                if until_date and datetime.utcnow() > until_date:
                    task.is_active = False
                    expired_count += 1

        self.db.commit()
        return expired_count


# Background job runner
async def run_recurring_task_generation():
    """
    Background job to periodically generate recurring task instances
    """
    from ..database import engine

    with Session(engine) as db:
        service = RecurringTaskGenerationService(db)

        try:
            # Generate daily instances
            count = service.generate_daily_instances()
            logger.info(f"Generated {count} recurring task instances")

            # Clean up expired templates
            expired_count = service.cleanup_expired_templates()
            if expired_count > 0:
                logger.info(f"Deactivated {expired_count} expired recurring task templates")

        except Exception as e:
            logger.error(f"Error in recurring task generation: {e}")
            db.rollback()


# Utility function to run the service manually
def generate_recurring_instances_manually(user_id: str = None):
    """
    Manual function to generate recurring instances for a specific user or all users
    """
    from ..database import engine

    with Session(engine) as db:
        service = RecurringTaskGenerationService(db)

        if user_id:
            instances = service.generate_instances_for_user(user_id)
            print(f"Generated {len(instances)} instances for user {user_id}")
        else:
            instances = service.generate_instances_for_all_users()
            print(f"Generated {len(instances)} instances for all users")

        return instances