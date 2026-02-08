from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class MessageBase(SQLModel):
    conversation_id: int = Field(foreign_key="conversation.id", nullable=False)
    role: str = Field(regex="^(user|assistant|tool)$")  # Role of the message sender
    content: str = Field(min_length=1)  # The actual message content


class Message(MessageBase, table=True):
    """
    Represents individual messages in a conversation
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MessageCreate(MessageBase):
    """
    Schema for creating a new message
    """
    pass


class MessageRead(MessageBase):
    """
    Schema for returning message data
    """
    id: int
    timestamp: datetime


class MessageUpdate(SQLModel):
    """
    Schema for updating an existing message
    """
    conversation_id: Optional[int] = None
    role: Optional[str] = Field(default=None, regex="^(user|assistant|tool)$")
    content: Optional[str] = None