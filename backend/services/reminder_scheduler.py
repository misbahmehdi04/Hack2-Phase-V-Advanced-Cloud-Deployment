from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.job import Job

from ..models.task_models import Task
from ..models.notification_model import Notification, NotificationType, NotificationChannel
from .. import crud
from .notification_service import NotificationService
from ..utils.due_date_validator import validate_due_date


class ReminderScheduler:
    """
    Service class for scheduling and managing task reminders
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.scheduler = AsyncIOScheduler()
        self.notification_service = NotificationService(db_session)
        self.reminder_intervals = [
            timedelta(minutes=5),
            timedelta(minutes=15),
            timedelta(hours=1),
            timedelta(hours=24),  # 1 day before
            timedelta(days=7)     # 1 week before
        ]

    def start(self):
        """
        Start the reminder scheduler
        """
        if not self.scheduler.running:
            self.scheduler.start()
            logging.info("Reminder scheduler started")

            # Schedule a recurring job to check for upcoming tasks periodically
            self.scheduler.add_job(
                self.check_and_schedule_reminders,
                CronTrigger(minute="*/10"),  # Check every 10 minutes
                id="check_upcoming_tasks",
                name="Check for upcoming tasks and schedule reminders"
            )

    def stop(self):
        """
        Stop the reminder scheduler
        """
        if self.scheduler.running:
            self.scheduler.shutdown()
            logging.info("Reminder scheduler stopped")

    def schedule_reminders_for_task(self, task: Task, user_preferences: Optional[Dict] = None) -> List[Job]:
        """
        Schedule all appropriate reminders for a given task based on due date and user preferences

        Args:
            task: The task to schedule reminders for
            user_preferences: User's notification preferences (if available)

        Returns:
            List of scheduled job objects
        """
        if not task.due_date:
            logging.info(f"No due date for task {task.id}, skipping reminder scheduling")
            return []

        scheduled_jobs = []

        # Determine reminder intervals based on user preferences or defaults
        intervals_to_use = self._get_user_reminder_intervals(task.user_id, user_preferences)

        for interval in intervals_to_use:
            reminder_time = task.due_date - interval

            # Only schedule if the reminder time is in the future
            if reminder_time > datetime.utcnow():
                job = self._schedule_single_reminder(task, reminder_time, interval)
                if job:
                    scheduled_jobs.append(job)

        # Also schedule an overdue reminder for after the due date
        overdue_time = task.due_date + timedelta(minutes=5)  # Check 5 minutes after due
        overdue_job = self._schedule_overdue_reminder(task, overdue_time)
        if overdue_job:
            scheduled_jobs.append(overdue_job)

        logging.info(f"Scheduled {len(scheduled_jobs)} reminders for task {task.id}")

        return scheduled_jobs

    def _get_user_reminder_intervals(self, user_id: str, user_preferences: Optional[Dict] = None) -> List[timedelta]:
        """
        Get appropriate reminder intervals for a user based on their preferences
        """
        if user_preferences:
            # If user has specific preferences, use them
            custom_intervals = user_preferences.get('reminder_intervals', [])
            if custom_intervals:
                return [timedelta(minutes=interval) for interval in custom_intervals]

        # Otherwise use default intervals
        return self.reminder_intervals

    def _schedule_single_reminder(self, task: Task, reminder_time: datetime, interval: timedelta) -> Optional[Job]:
        """
        Schedule a single reminder for a task
        """
        # Check if user wants reminders for this task priority
        if not self._should_send_reminder_for_task(task):
            return None

        # Create notification for this reminder
        notification = self._create_reminder_notification(task, interval)
        if not notification:
            return None

        # Schedule the job
        job_id = f"reminder_{task.id}_{interval.total_seconds()}"

        job = self.scheduler.add_job(
            self._send_reminder,
            'date',
            run_date=reminder_time,
            id=job_id,
            name=f"Reminder for task {task.id} at {reminder_time}",
            kwargs={'task_id': task.id, 'notification_id': notification.id}
        )

        logging.info(f"Scheduled reminder for task {task.id} at {reminder_time} (interval: {interval})")

        return job

    def _schedule_overdue_reminder(self, task: Task, overdue_time: datetime) -> Optional[Job]:
        """
        Schedule a reminder to check if a task has become overdue
        """
        if overdue_time <= datetime.utcnow():
            # If the time is already in the past, trigger immediately or skip
            return None

        job_id = f"overdue_check_{task.id}"

        job = self.scheduler.add_job(
            self._check_overdue_task,
            'date',
            run_date=overdue_time,
            id=job_id,
            name=f"Overdue check for task {task.id}",
            kwargs={'task_id': task.id}
        )

        logging.info(f"Scheduled overdue check for task {task.id} at {overdue_time}")

        return job

    async def _send_reminder(self, task_id: int, notification_id: int):
        """
        Callback function to send a reminder when the scheduled time arrives
        """
        try:
            # Retrieve the task and notification
            task = crud.get_task(self.db, task_id)
            notification = self.db.query(Notification).filter(Notification.id == notification_id).first()

            if not task or not notification:
                logging.warning(f"Task {task_id} or notification {notification_id} not found for reminder")
                return

            # Check if the task is still incomplete
            if task.completed:
                logging.info(f"Task {task_id} is already completed, skipping reminder")
                return

            # Send the notification
            success = await self.notification_service.send_notification(notification)

            if success:
                logging.info(f"Successfully sent reminder for task {task_id}")
            else:
                logging.error(f"Failed to send reminder for task {task_id}")

        except Exception as e:
            logging.error(f"Error sending reminder for task {task_id}: {e}")

    async def _check_overdue_task(self, task_id: int):
        """
        Callback function to check if a task has become overdue
        """
        try:
            task = crud.get_task(self.db, task_id)

            if not task:
                logging.warning(f"Task {task_id} not found for overdue check")
                return

            # Check if the task is now overdue (not completed and due date passed)
            now = datetime.utcnow()
            if not task.completed and task.due_date and task.due_date < now:
                # Create overdue notification
                overdue_notification = self._create_overdue_notification(task)

                if overdue_notification:
                    success = await self.notification_service.send_notification(overdue_notification)

                    if success:
                        logging.info(f"Successfully sent overdue notification for task {task_id}")
                    else:
                        logging.error(f"Failed to send overdue notification for task {task_id}")

        except Exception as e:
            logging.error(f"Error checking overdue status for task {task_id}: {e}")

    def _create_reminder_notification(self, task: Task, interval: timedelta) -> Optional[Notification]:
        """
        Create a notification object for a reminder
        """
        # Check user preferences for this type of notification
        if not self.notification_service.can_send_notification(
            task.user_id,
            NotificationType.REMINDER,
            NotificationChannel.IN_APP  # Default channel, will be updated based on preferences
        ):
            return None

        # Determine the appropriate channel based on user preferences
        channel = self._get_notification_channel_for_user(task.user_id, NotificationType.REMINDER)

        # Create reminder message based on interval
        interval_desc = self._get_interval_description(interval)
        message = f"Reminder: Your task '{task.title}' is due {interval_desc}. Complete it soon!"

        # Create notification data
        notification_data = {
            "user_id": task.user_id,
            "task_id": task.id,
            "type": NotificationType.REMINDER.value,
            "channel": channel.value,
            "title": f"Upcoming Task: {task.title}",
            "message": message,
            "data": {
                "task_id": task.id,
                "task_title": task.title,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "interval": interval.total_seconds()
            },
            "scheduled_at": datetime.utcnow()  # This will be sent immediately when the job runs
        }

        # Create notification in database
        db_notification = Notification(**notification_data)
        self.db.add(db_notification)
        self.db.commit()
        self.db.refresh(db_notification)

        return db_notification

    def _create_overdue_notification(self, task: Task) -> Optional[Notification]:
        """
        Create a notification for an overdue task
        """
        # Check user preferences
        if not self.notification_service.can_send_notification(
            task.user_id,
            NotificationType.TASK_OVERDUE,
            NotificationChannel.IN_APP
        ):
            return None

        channel = self._get_notification_channel_for_user(task.user_id, NotificationType.TASK_OVERDUE)

        message = f"Your task '{task.title}' is now overdue. Please complete it as soon as possible."

        notification_data = {
            "user_id": task.user_id,
            "task_id": task.id,
            "type": NotificationType.TASK_OVERDUE.value,
            "channel": channel.value,
            "title": f"Overdue Task: {task.title}",
            "message": message,
            "data": {
                "task_id": task.id,
                "task_title": task.title,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "time_overdue": (datetime.utcnow() - task.due_date).total_seconds() if task.due_date else None
            },
            "scheduled_at": datetime.utcnow()
        }

        db_notification = Notification(**notification_data)
        self.db.add(db_notification)
        self.db.commit()
        self.db.refresh(db_notification)

        return db_notification

    def _get_notification_channel_for_user(self, user_id: str, notification_type: NotificationType) -> NotificationChannel:
        """
        Get the preferred notification channel for a user and notification type
        """
        # In a real implementation, this would query the user's notification preferences
        # For now, we'll return a default channel
        return NotificationChannel.IN_APP

    def _get_interval_description(self, interval: timedelta) -> str:
        """
        Get a human-readable description of the reminder interval
        """
        seconds = int(interval.total_seconds())

        if seconds < 60:
            return f"in {seconds} seconds"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"in {minutes} minute{'s' if minutes != 1 else ''}"
        elif seconds < 86400:
            hours = seconds // 3600
            return f"in {hours} hour{'s' if hours != 1 else ''}"
        else:
            days = seconds // 86400
            return f"in {days} day{'s' if days != 1 else ''}"

    def _should_send_reminder_for_task(self, task: Task) -> bool:
        """
        Determine if a reminder should be sent for a specific task based on its properties
        """
        # Don't send reminders for completed tasks
        if task.completed:
            return False

        # Don't send reminders for tasks without due dates
        if not task.due_date:
            return False

        # In a real implementation, you might have additional logic here
        # such as checking the task priority or user preferences
        return True

    async def check_and_schedule_reminders(self):
        """
        Periodic job to check for upcoming tasks and schedule reminders
        This is run by the scheduler periodically
        """
        logging.info("Checking for upcoming tasks to schedule reminders...")

        # Get tasks that have due dates in the future and don't have reminders scheduled yet
        # (or need additional reminders based on their due time)
        now = datetime.utcnow()
        future_tasks = self.db.query(Task).filter(
            Task.due_date > now,
            Task.completed == False,
            Task.user_id.isnot(None)  # Ensure the task has an assigned user
        ).all()

        newly_scheduled_count = 0

        for task in future_tasks:
            # Check if reminders are already scheduled for this task
            # In a real implementation, you might track scheduled reminders differently
            # For now, we'll just try to schedule reminders for all eligible tasks
            try:
                jobs = self.schedule_reminders_for_task(task)
                newly_scheduled_count += len(jobs)
            except Exception as e:
                logging.error(f"Error scheduling reminders for task {task.id}: {e}")

        logging.info(f"Checked {len(future_tasks)} tasks and scheduled reminders for {newly_scheduled_count} of them")

    def cancel_reminders_for_task(self, task_id: int):
        """
        Cancel all scheduled reminders for a specific task
        """
        # Find all jobs related to this task
        all_jobs = self.scheduler.get_jobs()
        task_jobs = [job for job in all_jobs if f"_{task_id}_" in job.id]

        cancelled_count = 0
        for job in task_jobs:
            try:
                job.remove()
                cancelled_count += 1
                logging.info(f"Cancelled reminder job {job.id} for task {task_id}")
            except Exception as e:
                logging.error(f"Error cancelling job {job.id} for task {task_id}: {e}")

        return cancelled_count

    def get_scheduled_reminders_for_task(self, task_id: int) -> List[Dict[str, Any]]:
        """
        Get information about scheduled reminders for a specific task
        """
        all_jobs = self.scheduler.get_jobs()
        task_jobs = [job for job in all_jobs if f"_{task_id}_" in job.id]

        job_info = []
        for job in task_jobs:
            job_info.append({
                "job_id": job.id,
                "name": job.name,
                "scheduled_time": job.next_run_time,
                "task_id": task_id
            })

        return job_info

    def reschedule_reminders_for_task(self, task: Task) -> int:
        """
        Reschedule reminders for a task when its due date changes
        """
        # Cancel existing reminders
        cancelled_count = self.cancel_reminders_for_task(task.id)

        # Schedule new reminders based on the updated task
        new_jobs = self.schedule_reminders_for_task(task)

        logging.info(f"Rescheduled reminders for task {task.id}: cancelled {cancelled_count}, scheduled {len(new_jobs)}")

        return len(new_jobs)

    def get_upcoming_reminders(self, user_id: str, hours_ahead: int = 24) -> List[Dict[str, Any]]:
        """
        Get information about upcoming reminders for a user
        """
        all_jobs = self.scheduler.get_jobs()

        # Filter jobs for the specific user by looking at associated tasks
        user_reminders = []

        # First get the user's tasks that have scheduled reminders
        from ..models.notification_model import Notification
        user_notifications = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.type == NotificationType.REMINDER.value
        ).all()

        for notification in user_notifications:
            # Find associated scheduled jobs
            task_jobs = [job for job in all_jobs if f"_{notification.task_id}_" in job.id]

            for job in task_jobs:
                if job.next_run_time and job.next_run_time <= (datetime.utcnow() + timedelta(hours=hours_ahead)):
                    user_reminders.append({
                        "job_id": job.id,
                        "task_id": notification.task_id,
                        "task_title": notification.title,
                        "scheduled_time": job.next_run_time,
                        "notification_id": notification.id
                    })

        # Sort by scheduled time
        user_reminders.sort(key=lambda x: x["scheduled_time"])

        return user_reminders

    def schedule_recurring_task_reminders(self, task: Task) -> List[Job]:
        """
        Schedule reminders for recurring tasks (for upcoming occurrences)
        """
        if not hasattr(task, 'recurrence_rule') or not task.recurrence_rule:
            # This is not a recurring task
            return []

        # For recurring tasks, we need to schedule reminders for each upcoming occurrence
        # This would require parsing the recurrence rule and scheduling for each occurrence
        # For now, we'll implement a simplified version

        scheduled_jobs = []

        # Get the next few occurrences based on the recurrence rule
        # In a real implementation, you would parse the RRULE and generate occurrences
        # For this example, we'll just schedule for the next 3 occurrences

        # This is a simplified implementation - a full implementation would require
        # a proper RRULE parser to determine future occurrence dates
        from dateutil.rrule import rrule, parse
        try:
            # Parse the recurrence rule
            rule = parse(task.recurrence_rule)

            # Generate next few occurrences
            next_occurrences = list(rrule(
                freq=rule.freq,
                dtstart=task.due_date or datetime.utcnow(),
                until=datetime.utcnow() + timedelta(days=90)  # Look ahead 3 months
            ))[:3]  # Limit to next 3 occurrences

            for occurrence in next_occurrences:
                # Create a temporary task-like object for this occurrence
                occurrence_task = type('TempTask', (), {
                    'id': task.id,
                    'title': task.title,
                    'due_date': occurrence,
                    'user_id': task.user_id,
                    'completed': False
                })()

                # Schedule reminders for this occurrence
                occurrence_jobs = self.schedule_reminders_for_task(occurrence_task)
                scheduled_jobs.extend(occurrence_jobs)

        except Exception as e:
            logging.error(f"Error scheduling recurring reminders for task {task.id}: {e}")
            # If RRULE parsing fails, just schedule for the current task instance
            return self.schedule_reminders_for_task(task)

        return scheduled_jobs

    def bulk_schedule_reminders(self, tasks: List[Task]) -> Dict[str, int]:
        """
        Schedule reminders for multiple tasks efficiently
        """
        results = {
            "total_processed": 0,
            "reminders_scheduled": 0,
            "errors": 0
        }

        for task in tasks:
            try:
                jobs = self.schedule_reminders_for_task(task)
                results["total_processed"] += 1
                results["reminders_scheduled"] += len(jobs)
            except Exception as e:
                logging.error(f"Error scheduling reminders for task {task.id}: {e}")
                results["errors"] += 1

        return results

    def get_reminder_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about scheduled reminders
        """
        all_jobs = self.scheduler.get_jobs()

        # Count different types of reminder jobs
        reminder_jobs = [job for job in all_jobs if "reminder" in job.id.lower()]
        overdue_jobs = [job for job in all_jobs if "overdue" in job.id.lower()]

        # Group by time until execution
        now = datetime.utcnow()
        immediate = []  # Next 1 hour
        short_term = []  # Next 24 hours
        long_term = []   # Beyond 24 hours

        for job in reminder_jobs:
            if not job.next_run_time:
                continue

            time_diff = job.next_run_time - now
            hours_diff = time_diff.total_seconds() / 3600

            if hours_diff <= 1:
                immediate.append(job)
            elif hours_diff <= 24:
                short_term.append(job)
            else:
                long_term.append(job)

        return {
            "total_reminder_jobs": len(reminder_jobs),
            "total_overdue_checks": len(overdue_jobs),
            "immediate_reminders": len(immediate),  # Due in next hour
            "short_term_reminders": len(short_term),  # Due in next 24 hours
            "long_term_reminders": len(long_term),  # Due beyond 24 hours
            "next_execution_times": [
                job.next_run_time.isoformat() for job in sorted(
                    reminder_jobs,
                    key=lambda x: x.next_run_time or datetime.max
                )[:5] if job.next_run_time
            ]
        }


class ReminderSchedulerService:
    """
    Higher-level service that encapsulates reminder scheduling functionality
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.scheduler = ReminderScheduler(db_session)

    async def initialize_user_reminders(self, user_id: str):
        """
    Initialize reminders for all of a user's tasks
    """
        # Get all incomplete tasks for the user that have due dates
        user_tasks = self.db.query(Task).filter(
            Task.user_id == user_id,
            Task.completed == False,
            Task.due_date.isnot(None)
        ).all()

        results = self.scheduler.bulk_schedule_reminders(user_tasks)

        logging.info(f"Initialized reminders for user {user_id}: {results}")

        return results

    async def update_task_reminders(self, task: Task, old_due_date: Optional[datetime] = None):
        """
        Update reminders for a task when it's modified
        """
        if old_due_date and old_due_date != task.due_date:
            # Due date changed, reschedule reminders
            return self.scheduler.reschedule_reminders_for_task(task)
        elif not old_due_date and task.due_date:
            # New due date added, schedule reminders
            return self.scheduler.schedule_reminders_for_task(task)
        else:
            # Due date unchanged, no action needed
            return []

    async def remove_task_reminders(self, task_id: int):
        """
        Remove all scheduled reminders for a task
        """
        cancelled_count = self.scheduler.cancel_reminders_for_task(task_id)
        logging.info(f"Cancelled {cancelled_count} reminders for task {task_id}")
        return cancelled_count

    def get_user_reminder_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Get a user's reminder and notification preferences
        """
        # In a real implementation, this would query the user preferences from the database
        # For now, return default preferences
        return {
            "user_id": user_id,
            "default_reminder_intervals": [1440, 180, 15],  # 1 day, 3 hours, 15 minutes before
            "notification_channels": {
                "email": True,
                "push": True,
                "in_app": True
            },
            "task_types_to_remind": ["high_priority", "due_soon", "recurring"],
            "quiet_hours": {
                "enabled": True,
                "start": "22:00",
                "end": "07:00"
            }
        }

    async def process_task_due_date_change(self, task_id: int, old_due_date: datetime, new_due_date: datetime):
        """
        Process a task's due date change and update reminders accordingly
        """
        task = crud.get_task(self.db, task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        # Cancel existing reminders
        cancelled_count = self.scheduler.cancel_reminders_for_task(task_id)

        # Schedule new reminders based on the new due date
        new_jobs = self.scheduler.schedule_reminders_for_task(task)

        return {
            "task_id": task_id,
            "cancelled_reminders": cancelled_count,
            "scheduled_reminders": len(new_jobs),
            "old_due_date": old_due_date,
            "new_due_date": new_due_date
        }

    async def process_task_completion(self, task_id: int):
        """
        Process a task completion and cancel any future reminders
        """
        # Cancel any remaining reminders for this task
        cancelled_count = self.scheduler.cancel_reminders_for_task(task_id)

        logging.info(f"Cancelled {cancelled_count} reminders for completed task {task_id}")

        return {
            "task_id": task_id,
            "cancelled_reminders": cancelled_count,
            "action": "cancelled_reminders_for_completed_task"
        }

    async def process_recurring_task_occurrence(self, parent_task_id: int, occurrence_task_id: int, occurrence_due_date: datetime):
        """
        Process a new occurrence of a recurring task and schedule reminders for it
        """
        # Get the occurrence task
        occurrence_task = crud.get_task(self.db, occurrence_task_id)
        if not occurrence_task:
            raise ValueError(f"Occurrence task {occurrence_task_id} not found")

        # Schedule reminders for this occurrence
        jobs = self.scheduler.schedule_reminders_for_task(occurrence_task)

        return {
            "parent_task_id": parent_task_id,
            "occurrence_task_id": occurrence_task_id,
            "occurrence_due_date": occurrence_due_date,
            "scheduled_reminders": len(jobs)
        }

    def get_user_upcoming_reminders(self, user_id: str, hours_ahead: int = 24) -> List[Dict[str, Any]]:
        """
        Get upcoming reminders for a specific user
        """
        return self.scheduler.get_upcoming_reminders(user_id, hours_ahead)

    def get_system_reminder_statistics(self) -> Dict[str, Any]:
        """
        Get system-wide reminder statistics
        """
        return self.scheduler.get_reminder_statistics()


# Global instance for easy access
_reminder_scheduler_service = None


def get_reminder_scheduler_service(db_session: Session) -> ReminderSchedulerService:
    """
    Get or create the global reminder scheduler service instance
    """
    global _reminder_scheduler_service
    if _reminder_scheduler_service is None:
        _reminder_scheduler_service = ReminderSchedulerService(db_session)
    return _reminder_scheduler_service


def initialize_reminder_scheduler(db_session: Session):
    """
    Initialize the reminder scheduler service
    """
    global _reminder_scheduler_service
    _reminder_scheduler_service = ReminderSchedulerService(db_session)
    _reminder_scheduler_service.scheduler.start()


# Background task functions
async def run_reminder_scheduler():
    """
    Background task to run the reminder scheduler
    """
    # This would typically be run as a separate process or in a task queue
    # For now, this is just a placeholder
    pass


# Startup/shutdown functions
def start_reminder_scheduler(db_session: Session):
    """
    Start the reminder scheduler as part of application startup
    """
    service = get_reminder_scheduler_service(db_session)
    service.scheduler.start()
    return service


def stop_reminder_scheduler():
    """
    Stop the reminder scheduler as part of application shutdown
    """
    global _reminder_scheduler_service
    if _reminder_scheduler_service:
        _reminder_scheduler_service.scheduler.stop()
        _reminder_scheduler_service = None