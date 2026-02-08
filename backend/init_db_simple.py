import logging
from sqlmodel import SQLModel
from .db import engine


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_db_and_tables():
    """
    Create database tables if they don't exist
    """
    logger.info("Creating database tables...")

    # Import models here to register them with SQLModel
    from .models.user_models import User
    from .models.task_models import Task
    from .models.tag_model import Tag, TaskTagLink
    from .models.conversation import Conversation
    from .models.message import Message
    from .models.notification_model import Notification
    from .models.recurring_task_model import RecurringTask

    # Create all tables defined in the models
    SQLModel.metadata.create_all(bind=engine)

    logger.info("Database tables created successfully!")


def test_db_connection():
    """
    Test the database connection
    """
    try:
        from sqlalchemy import text

        with engine.connect() as conn:
            # Execute a simple query to test the connection
            result = conn.execute(text("SELECT 1"))
            row = result.fetchone()

            if row and row[0] == 1:
                logger.info("Database connection test successful!")
                return True
            else:
                raise Exception("Database connection test failed - unexpected result")

    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False


def initialize_database():
    """
    Initialize the database with tables and sample data
    """
    logger.info("Starting database initialization...")

    # Test database connection
    if not test_db_connection():
        raise Exception("Database connection test failed - cannot proceed with initialization")

    # Create tables
    create_db_and_tables()

    logger.info("Database initialization completed successfully!")


if __name__ == "__main__":
    initialize_database()