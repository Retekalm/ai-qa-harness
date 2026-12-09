"""
User Stories API routes.

Endpoints:
    GET /api/stories       - List all user stories
    GET /api/stories/{id}  - Get single story details
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List

from ..config import get_config, Config
from ..services.story_service import StoryService, StorySummary, StoryDetail

router = APIRouter(prefix="/stories", tags=["stories"])


def get_story_service() -> StoryService:
    """Dependency to get story service instance."""
    config = get_config()
    return StoryService(
        stories_dir=config.user_stories_dir,
        scenarios_dir=config.generated_scenarios_dir,
        tests_dir=config.tests_dir
    )


@router.get("", response_model=None)
async def list_stories(service: StoryService = Depends(get_story_service)) -> List[dict]:
    """List all user stories with summary info."""
    stories = service.list_stories()
    return [s.to_dict() for s in stories]


@router.get("/{story_id}", response_model=None)
async def get_story(story_id: str, service: StoryService = Depends(get_story_service)) -> dict:
    """Get full details for a single user story."""
    story = service.get_story(story_id)
    if not story:
        raise HTTPException(status_code=404, detail=f"Story {story_id} not found")
    return story.to_dict()
