from fastapi import APIRouter
from typing import Dict
from datetime import datetime

router = APIRouter()


@router.get("/health", summary="Health check endpoint")
def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Todo App Backend"
    }


@router.get("/ready", summary="Readiness check endpoint")
def readiness_check():
    """Readiness check endpoint for deployment readiness"""
    # Here you would check database connections, external services, etc.
    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Todo App Backend"
    }