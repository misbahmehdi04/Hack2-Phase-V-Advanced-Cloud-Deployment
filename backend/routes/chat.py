from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from backend.auth.dependencies import get_current_user
from backend.agents.todo_agent import todo_agent
import logging
import time

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
    tool_calls: List[Dict[str, Any]]
    conversation_id: Optional[str]
    timestamp: str


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Main chat endpoint for interacting with the AI todo management assistant
    """
    try:
        # Verify that the user_id in the request matches the authenticated user
        authenticated_user_id = str(current_user.id)  # Use the actual user ID from the User object

        if str(request.user_id) != authenticated_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User ID in request does not match authenticated user"
            )

        # Process the user's message with the AI agent
        # For now, we'll use an empty conversation history, but in a real implementation
        # we would fetch the user's conversation history from the database
        result = todo_agent.process_request(
            user_message=request.message,
            user_id=authenticated_user_id,
            conversation_history=[]  # Could be populated from DB in future
        )

        # Prepare the response
        response = ChatResponse(
            response=result["response"],
            tool_calls=result["tool_calls"],
            conversation_id=result["conversation_id"],
            timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ')
        )

        logger.info(f"Chat request processed successfully for user {request.user_id}")
        return response

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error processing chat request for user {request.user_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An internal server error occurred: {str(e)}"
        )