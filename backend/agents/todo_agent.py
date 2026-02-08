import os
from openai import OpenAI
from typing import Dict, Any, List
from sqlmodel import Session, select
from backend.models import Task, User
from backend.db import get_session
from dotenv import load_dotenv
import logging
from datetime import datetime
import json
import uuid

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

def add_task(title: str, description: str = None, user_id: str = None) -> Dict[str, Any]:
    """
    Add a new task to the database using the main app's model
    """
    try:
        # Get a database session from the generator
        session_gen = get_session()
        session = next(session_gen)

        try:
            # Convert the user_id string to UUID to match the Task model requirement
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

            # Create a new task instance using the main app's Task model
            task = Task(
                title=title,
                description=description,
                user_id=user_uuid,  # Convert to UUID to match model expectation
                status="todo",  # Default status for new tasks
                priority="medium"  # Default priority
            )

            # Add the task to the session and commit
            session.add(task)
            session.commit()
            session.refresh(task)

            logger.info(f"Task added successfully: ID={task.id}, Title='{task.title}', User='{task.user_id}'")

            # Return the created task data
            return {
                "id": str(task.id),  # Convert UUID to string
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "user_id": str(task.user_id),  # Convert UUID to string
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            }
        finally:
            # Close the session
            session.close()
    except Exception as e:
        logger.error(f"Error adding task: {str(e)}")
        raise e

def list_tasks(user_id: str) -> Dict[str, Any]:
    """
    List all tasks for the user using the main app's model
    """
    try:
        # Get a database session from the generator
        session_gen = get_session()
        session = next(session_gen)

        try:
            # Convert the user_id string to UUID to match the Task model requirement
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

            # Query tasks for the user
            statement = select(Task).where(Task.user_id == user_uuid)
            tasks = session.exec(statement).all()

            logger.info(f"Found {len(tasks)} tasks for user {user_id}")

            # Convert tasks to dictionaries
            tasks_data = []
            for task in tasks:
                tasks_data.append({
                    "id": str(task.id),  # Convert UUID to string
                    "title": task.title,
                    "description": task.description,
                    "status": task.status,
                    "priority": task.priority,
                    "due_date": task.due_date.isoformat() if task.due_date else None,
                    "user_id": str(task.user_id),  # Convert UUID to string
                    "created_at": task.created_at.isoformat(),
                    "updated_at": task.updated_at.isoformat()
                })

            return {
                "tasks": tasks_data,
                "count": len(tasks_data)
            }
        finally:
            # Close the session
            session.close()
    except Exception as e:
        logger.error(f"Error listing tasks: {str(e)}")
        raise e

def update_task(task_id: str, user_id: str, title: str = None, description: str = None, status: str = None, priority: str = None) -> Dict[str, Any]:
    """
    Update an existing task using the main app's model
    """
    try:
        # Get a database session from the generator
        session_gen = get_session()
        session = next(session_gen)

        try:
            # Convert the user_id string to UUID to match the Task model requirement
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

            # Find the task by ID and user_id
            statement = select(Task).where(Task.id == task_id, Task.user_id == user_uuid)
            task = session.exec(statement).first()

            if not task:
                raise ValueError(f"Task with ID {task_id} not found for user {user_id}")

            # Update task fields if provided
            if title is not None:
                task.title = title
            if description is not None:
                task.description = description
            if status is not None:
                task.status = status
            if priority is not None:
                task.priority = priority

            # Update the updated_at timestamp
            task.updated_at = datetime.utcnow()

            # Commit the changes
            session.add(task)
            session.commit()
            session.refresh(task)

            logger.info(f"Task updated successfully: ID={task.id}, Title='{task.title}'")

            # Return the updated task data
            return {
                "id": str(task.id),  # Convert UUID to string
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "user_id": str(task.user_id),  # Convert UUID to string
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            }
        finally:
            # Close the session
            session.close()
    except Exception as e:
        logger.error(f"Error updating task: {str(e)}")
        raise e

def complete_task(task_id: str, user_id: str) -> Dict[str, Any]:
    """
    Mark a task as completed using the main app's model
    """
    try:
        # Get a database session from the generator
        session_gen = get_session()
        session = next(session_gen)

        try:
            # Convert the user_id string to UUID to match the Task model requirement
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

            # Find the task by ID and user_id
            statement = select(Task).where(Task.id == task_id, Task.user_id == user_uuid)
            task = session.exec(statement).first()

            if not task:
                raise ValueError(f"Task with ID {task_id} not found for user {user_id}")

            # Update task status to 'done'
            task.status = "done"
            # Update the updated_at timestamp
            task.updated_at = datetime.utcnow()

            # Commit the changes
            session.add(task)
            session.commit()
            session.refresh(task)

            logger.info(f"Task marked as completed: ID={task.id}, Title='{task.title}'")

            # Return the updated task data
            return {
                "id": str(task.id),  # Convert UUID to string
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "user_id": str(task.user_id),  # Convert UUID to string
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            }
        finally:
            # Close the session
            session.close()
    except Exception as e:
        logger.error(f"Error completing task: {str(e)}")
        raise e

def delete_task(task_id: str, user_id: str) -> Dict[str, Any]:
    """
    Delete a task using the main app's model
    """
    try:
        # Get a database session from the generator
        session_gen = get_session()
        session = next(session_gen)

        try:
            # Convert the user_id string to UUID to match the Task model requirement
            user_uuid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

            # Find the task by ID and user_id
            statement = select(Task).where(Task.id == task_id, Task.user_id == user_uuid)
            task = session.exec(statement).first()

            if not task:
                raise ValueError(f"Task with ID {task_id} not found for user {user_id}")

            # Delete the task
            session.delete(task)
            session.commit()

            logger.info(f"Task deleted successfully: ID={task.id}")

            # Return success confirmation
            return {
                "success": True,
                "deleted_task_id": str(task.id),  # Convert UUID to string
                "message": "Task deleted successfully"
            }
        finally:
            # Close the session
            session.close()
    except Exception as e:
        logger.error(f"Error deleting task: {str(e)}")
        raise e

class TodoAgent:
    """
    AI agent for handling todo management through natural language using the main app's models
    """
    def __init__(self):
        # Initialize OpenAI client with OpenRouter
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY")
        )

        # Define available tools that use the main app's models
        self.tools_map = {
            "add_task": add_task,
            "list_tasks": list_tasks,
            "update_task": update_task,
            "complete_task": complete_task,
            "delete_task": delete_task
        }

        # Define tool definitions for the AI model
        self.tool_definitions = [
            {
                "type": "function",
                "function": {
                    "name": "add_task",
                    "description": "Add a new task to the user's todo list",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "The title of the task"},
                            "description": {"type": "string", "description": "Optional description of the task"},
                            "user_id": {"type": "string", "description": "The ID of the user who owns the task"}
                        },
                        "required": ["title", "user_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_tasks",
                    "description": "List all tasks for the user",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {"type": "string", "description": "The ID of the user whose tasks to list"}
                        },
                        "required": ["user_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "update_task",
                    "description": "Update an existing task",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "The ID of the task to update"},
                            "user_id": {"type": "string", "description": "The ID of the user who owns the task"},
                            "title": {"type": "string", "description": "New title for the task (optional)"},
                            "description": {"type": "string", "description": "New description for the task (optional)"},
                            "status": {"type": "string", "description": "New status for the task (todo/done) (optional)"},
                            "priority": {"type": "string", "description": "New priority for the task (low/medium/high) (optional)"}
                        },
                        "required": ["task_id", "user_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "complete_task",
                    "description": "Mark a task as completed",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "The ID of the task to mark as completed"},
                            "user_id": {"type": "string", "description": "The ID of the user who owns the task"}
                        },
                        "required": ["task_id", "user_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_task",
                    "description": "Delete a task",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "The ID of the task to delete"},
                            "user_id": {"type": "string", "description": "The ID of the user who owns the task"}
                        },
                        "required": ["task_id", "user_id"]
                    }
                }
            }
        ]

    def process_request(self, user_message: str, user_id: str, conversation_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Process a natural language request from the user and return an appropriate response

        Args:
            user_message: The user's natural language request
            user_id: The ID of the authenticated user
            conversation_history: Previous conversation messages for context

        Returns:
            Dictionary containing the AI response and any tool calls made
        """
        try:
            # Prepare the messages for the AI
            messages = []

            # Add system message to set the behavior
            messages.append({
                "role": "system",
                "content": "You are a helpful todo management assistant. You can help users manage their tasks by adding, listing, updating, completing, and deleting tasks. Use the provided tools when appropriate based on the user's request. The main statuses are 'todo' and 'done'. Priorities are 'low', 'medium', and 'high'. Always respond in natural, conversational language to the user's request, incorporating the results of any tool calls you make. Don't say 'I've processed your request using the appropriate tools' - instead, provide a natural response that addresses what the user asked."
            })

            # Add conversation history if provided
            if conversation_history:
                for msg in conversation_history:
                    messages.append(msg)

            # Add the current user message
            messages.append({
                "role": "user",
                "content": user_message
            })

            # Call the OpenAI API with function calling
            try:
                response = self.client.chat.completions.create(
                    model="openai/gpt-3.5-turbo",  # Using a compatible model via OpenRouter
                    messages=messages,
                    tools=self.tool_definitions,
                    tool_choice="auto"
                )

                # Process the response
                response_message = response.choices[0].message
                tool_calls = response_message.tool_calls

                tool_results = []
                ai_response = ""

                # Execute tool calls if any were made
                if tool_calls:
                    for tool_call in tool_calls:
                        function_name = tool_call.function.name
                        # Use json.loads instead of eval for security
                        import json
                        function_args = json.loads(tool_call.function.arguments)

                        # Ensure user_id is included in function calls
                        if 'user_id' not in function_args:
                            function_args['user_id'] = user_id

                        # Execute the tool
                        logger.info(f"Executing tool: {function_name} with args: {function_args}")

                        try:
                            tool_result = self.tools_map[function_name](**function_args)

                            tool_results.append({
                                "tool_name": function_name,
                                "arguments": function_args,
                                "result": tool_result
                            })

                            logger.info(f"Tool {function_name} executed successfully")
                        except Exception as e:
                            logger.error(f"Error executing tool {function_name}: {str(e)}")

                            tool_results.append({
                                "tool_name": function_name,
                                "arguments": function_args,
                                "result": {"error": str(e)}
                            })

                    # Get the AI's final response after tool execution
                    if hasattr(response_message, 'content') and response_message.content:
                        ai_response = response_message.content
                    else:
                        # If there's no content in the response, generate a contextual response based on tools called
                        if tool_calls:
                            # Generate a contextual response based on what tools were called
                            tool_names = [tc.function.name for tc in tool_calls]
                            if 'add_task' in tool_names:
                                ai_response = "I've added the task for you!"
                            elif 'list_tasks' in tool_names:
                                ai_response = "Here are your tasks!"
                            elif 'complete_task' in tool_names:
                                ai_response = "I've marked the task as completed!"
                            elif 'update_task' in tool_names:
                                ai_response = "I've updated your task!"
                            elif 'delete_task' in tool_names:
                                ai_response = "I've deleted the task for you."
                            else:
                                ai_response = "I've processed your request."
                        else:
                            ai_response = "I processed your request."
                else:
                    # If no tools were called, just return the AI's response
                    ai_response = response_message.content if response_message.content else "I processed your request."

                # Return the response with tool call information
                return {
                    "response": ai_response,
                    "tool_calls": tool_results,
                    "conversation_id": None  # This would typically come from the database
                }

            except Exception as api_error:
                logger.error(f"OpenAI API call failed: {str(api_error)}", exc_info=True)
                # Return a helpful response to the user
                return {
                    "response": "Sorry, I'm having trouble connecting to the AI service right now. Please try again later.",
                    "tool_calls": [],
                    "conversation_id": None
                }
        except Exception as e:
            logger.error(f"Error processing request: {str(e)}")
            raise e


# Global instance of the TodoAgent
todo_agent = TodoAgent()