"""
API Routes package.
"""

from fastapi import APIRouter

# Main router that combines all sub-routers
api_router = APIRouter(prefix="/api")
