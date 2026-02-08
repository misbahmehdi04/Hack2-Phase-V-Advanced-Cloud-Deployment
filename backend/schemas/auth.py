from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import uuid


class UserCreate(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    name: Optional[str] = None
    token: str
    created_at: datetime

    class Config:
        from_attributes = True