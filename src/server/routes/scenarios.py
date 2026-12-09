"""
Test Scenarios API routes.

Endpoints:
    GET /api/scenarios            - List all scenarios (filterable by story)
    GET /api/scenarios/{id}       - Get single scenario details
    GET /api/scenarios/counts     - Get scenario counts by type/story
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List

from ..config import get_config
from ..services.scenario_service import ScenarioService, Scenario

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


def get_scenario_service() -> ScenarioService:
    """Dependency to get scenario service instance."""
    config = get_config()
    return ScenarioService(
        scenarios_dir=config.generated_scenarios_dir,
        tests_dir=config.tests_dir
    )


@router.get("/counts", response_model=None)
async def get_scenario_counts(service: ScenarioService = Depends(get_scenario_service)) -> dict:
    """Get counts of scenarios by type and story."""
    return service.get_scenario_counts()


@router.get("", response_model=None)
async def list_scenarios(
    story: Optional[str] = Query(None, description="Filter by story ID"),
    service: ScenarioService = Depends(get_scenario_service)
) -> List[dict]:
    """List all test scenarios, optionally filtered by story."""
    scenarios = service.list_scenarios(story_id=story)
    return [s.to_dict() for s in scenarios]


@router.get("/{scenario_id}", response_model=None)
async def get_scenario(
    scenario_id: str, 
    service: ScenarioService = Depends(get_scenario_service)
) -> dict:
    """Get full details for a single scenario."""
    scenario = service.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    return scenario.to_dict()
