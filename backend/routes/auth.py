from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from backend.db import get_session
from backend.models import User
from backend.schemas.auth import UserCreate, UserLogin, UserResponse
from backend.schemas.response import StandardResponse
from backend.auth import hash_password, create_access_token, verify_password, get_current_user
from backend.utils.errors import DuplicateEmailError, ValidationError, LoginError
from datetime import timedelta
import uuid

router = APIRouter()


@router.post("/signup", response_model=UserResponse)
def signup(user_data: UserCreate, session: Session = Depends(get_session)):
    """Register a new user"""
    # Check if user already exists
    existing_user = session.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise DuplicateEmailError()

    # Hash the password
    hashed_password = hash_password(user_data.password)

    # Create new user
    user = User(
        email=user_data.email,
        password_hash=hashed_password,
        name=user_data.name
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    # Create access token
    access_token_expires = timedelta(minutes=1440)  # 24 hours
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        token=access_token,
        created_at=user.created_at
    )


@router.post("/login", response_model=UserResponse)
def login(user_data: UserLogin, session: Session = Depends(get_session)):
    """Login existing user"""
    # Find user by email
    user = session.query(User).filter(User.email == user_data.email).first()

    if not user or not verify_password(user_data.password, user.password_hash):
        raise LoginError()

    # Create access token
    access_token_expires = timedelta(minutes=1440)  # 24 hours
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        token=access_token,
        created_at=user.created_at
    )


@router.get("/me")
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current authenticated user info"""
    return {
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
        }
    }