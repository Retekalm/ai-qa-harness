"""
Test Execution API routes.

Endpoints:
    POST /api/run           - Start test execution
    GET /api/run/{id}       - Get execution status/results
    GET /api/run/latest     - Get most recent execution
    DELETE /api/run/{id}    - Cancel running execution
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from pydantic import BaseModel

from ..config import get_config
from ..services.test_runner import TestRunner, ExecutionStatus

router = APIRouter(prefix="/run", tags=["execution"])

# Singleton test runner instance
_test_runner: Optional[TestRunner] = None


def get_test_runner() -> TestRunner:
    """Get or create the test runner singleton."""
    global _test_runner
    if _test_runner is None:
        config = get_config()
        _test_runner = TestRunner(
            project_root=config.project_root,
            venv_python=config.venv_python,
            tests_dir=config.tests_dir
        )
    return _test_runner


class RunRequest(BaseModel):
    """Request body for starting a test run."""
    stories: Optional[List[str]] = None      # Run specific stories
    scenarios: Optional[List[str]] = None    # Run specific scenarios


@router.post("", response_model=None)
async def start_run(
    request: RunRequest = None,
    runner: TestRunner = Depends(get_test_runner)
) -> dict:
    """Start a new test execution."""
    try:
        stories = request.stories if request else None
        scenarios = request.scenarios if request else None
        
        execution = runner.start(stories=stories, scenarios=scenarios)
        
        return {
            "execution_id": execution.id,
            "status": execution.status.value,
            "message": "Test execution started"
        }
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/latest", response_model=None)
async def get_latest_run(runner: TestRunner = Depends(get_test_runner)) -> dict:
    """Get the most recent test execution."""
    execution = runner.get_latest()
    
    if not execution:
        raise HTTPException(status_code=404, detail="No executions found")
    
    return execution.to_dict()


@router.get("/{execution_id}", response_model=None)
async def get_run_status(
    execution_id: str,
    runner: TestRunner = Depends(get_test_runner)
) -> dict:
    """Get status and results of a specific execution."""
    execution = runner.get_status(execution_id)
    
    if not execution:
        raise HTTPException(status_code=404, detail=f"Execution {execution_id} not found")
    
    return execution.to_dict()


@router.delete("/{execution_id}", response_model=None)
async def cancel_run(
    execution_id: str,
    runner: TestRunner = Depends(get_test_runner)
) -> dict:
    """Cancel a running execution."""
    execution = runner.get_status(execution_id)
    
    if not execution:
        raise HTTPException(status_code=404, detail=f"Execution {execution_id} not found")
    
    if execution.status != ExecutionStatus.RUNNING:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot cancel execution in '{execution.status.value}' state"
        )
    
    success = runner.cancel(execution_id)
    
    if success:
        return {
            "execution_id": execution_id,
            "status": "cancelled",
            "message": "Execution cancelled"
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to cancel execution")
