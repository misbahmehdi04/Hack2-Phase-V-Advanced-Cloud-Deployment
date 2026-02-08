from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Generic, TypeVar, List, Any
import uuid


# Base response models for consistent API responses
T = TypeVar('T')

class BaseResponse(BaseModel):
    """Base response model with consistent structure"""
    detail: Optional[str] = None
    status: Optional[int] = None


class StandardResponse(BaseModel):
    """Standard response envelope for all API responses"""
    success: bool = True
    data: Optional[Any] = None
    message: Optional[str] = None
    error: Optional[BaseResponse] = None


class PaginatedResponse(StandardResponse):
    """Response model for paginated data"""
    data: Optional[List[Any]] = None
    total: int = 0
    limit: int = 20
    offset: int = 0
    has_next: bool = False