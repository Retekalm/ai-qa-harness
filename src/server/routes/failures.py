"""
Failure Analysis API Routes

Endpoints for failure classification, analysis, resolution, and pattern detection.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List

from ..services import db_service, failure_service


router = APIRouter(prefix="/api/failures", tags=["Failure Analysis"])


# ============ Request/Response Models ============

class ResolveRequest(BaseModel):
    resolution_status: str = "resolved"  # resolved, wont_fix, duplicate, invalid
    resolution_notes: Optional[str] = None
    resolved_by: Optional[str] = "user"


class AnalysisUpdateRequest(BaseModel):
    root_cause: Optional[str] = None
    affected_component: Optional[str] = None
    suggested_fix: Optional[str] = None
    suggested_app_fix: Optional[str] = None


# ============ List & Get Endpoints ============

@router.get("")
async def list_failures(
    status: Optional[str] = Query(None, description="Filter by status: open, resolved, wont_fix, etc."),
    failure_type: Optional[str] = Query(None, description="Filter by type: timeout, element_not_found, assertion, etc."),
    days: int = Query(30, description="Number of days to look back"),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0)
):
    """
    List failure analyses with optional filters.
    
    **Filter options:**
    - `status`: open, resolved, wont_fix, duplicate, invalid
    - `failure_type`: timeout, element_not_found, assertion, network, script_error, authentication, unknown
    """
    return db_service.get_failures(
        status=status,
        failure_type=failure_type,
        days=days,
        limit=limit,
        offset=offset
    )


@router.get("/summary")
async def get_failure_summary():
    """Get failure analysis summary statistics."""
    return failure_service.get_failure_summary()


@router.get("/patterns")
async def get_failure_patterns(
    status: str = Query("active", description="Pattern status: active, resolved"),
    limit: int = Query(20, le=50)
):
    """
    Get detected failure patterns.
    
    Patterns are automatically detected when:
    - Same test fails 3+ times (recurring)
    - Same failure type occurs across 3+ different tests (systematic)
    """
    patterns = db_service.get_failure_patterns(status=status, limit=limit)
    return {"patterns": patterns, "total": len(patterns)}


@router.get("/{analysis_id}")
async def get_failure_detail(analysis_id: str):
    """Get detailed information about a specific failure analysis."""
    analysis = db_service.get_failure_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Failure analysis not found")
    return analysis


@router.get("/test-result/{test_result_id}")
async def get_failure_by_test(test_result_id: int):
    """Get failure analysis for a specific test result."""
    analysis = db_service.get_failure_by_test_result(test_result_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="No failure analysis for this test result")
    return analysis


# ============ Analysis Endpoints ============

@router.post("/{test_result_id}/analyze")
async def analyze_test_failure(test_result_id: int):
    """
    Trigger failure analysis for a specific test result.
    
    This will:
    1. Classify the failure type
    2. Determine severity
    3. Identify affected component
    4. Generate root cause analysis
    5. Suggest fixes
    6. Detect patterns
    """
    result = failure_service.analyze_failure(test_result_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/analyze-all")
async def analyze_all_failures():
    """
    Analyze all failed tests that haven't been analyzed yet.
    
    Returns count of newly analyzed failures.
    """
    return failure_service.analyze_all_unanalyzed()


@router.put("/{analysis_id}")
async def update_analysis(analysis_id: str, request: AnalysisUpdateRequest):
    """Update failure analysis with custom insights."""
    # Verify exists
    existing = db_service.get_failure_analysis(analysis_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Failure analysis not found")
    
    success = db_service.update_failure_analysis(
        analysis_id=analysis_id,
        root_cause=request.root_cause,
        affected_component=request.affected_component,
        suggested_fix=request.suggested_fix,
        suggested_app_fix=request.suggested_app_fix
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="No updates provided")
    
    return db_service.get_failure_analysis(analysis_id)


# ============ Resolution Endpoints ============

@router.post("/{analysis_id}/resolve")
async def resolve_failure(analysis_id: str, request: ResolveRequest):
    """
    Mark a failure as resolved.
    
    **Resolution statuses:**
    - `resolved`: Fixed and verified
    - `wont_fix`: Acceptable or low priority
    - `duplicate`: Same as another failure
    - `invalid`: Not a real failure
    """
    # Verify exists
    existing = db_service.get_failure_analysis(analysis_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Failure analysis not found")
    
    success = db_service.resolve_failure(
        analysis_id=analysis_id,
        resolution_status=request.resolution_status,
        resolution_notes=request.resolution_notes,
        resolved_by=request.resolved_by
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update resolution")
    
    return db_service.get_failure_analysis(analysis_id)


@router.post("/{analysis_id}/reopen")
async def reopen_failure(analysis_id: str):
    """Reopen a resolved failure."""
    existing = db_service.get_failure_analysis(analysis_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Failure analysis not found")
    
    db_service.resolve_failure(
        analysis_id=analysis_id,
        resolution_status="open",
        resolution_notes=None,
        resolved_by=None
    )
    
    return db_service.get_failure_analysis(analysis_id)


# ============ Hermes Integration ============

@router.get("/prompt/{test_result_id}")
async def get_hermes_prompt(test_result_id: int):
    """
    Get a detailed prompt for Hermes to perform deep AI analysis.
    
    Use this when automated analysis isn't sufficient.
    Copy the prompt and ask Hermes directly for deeper analysis.
    """
    prompt = failure_service.generate_hermes_prompt(test_result_id)
    if prompt.startswith("Error:"):
        raise HTTPException(status_code=404, detail=prompt)
    
    return {
        "test_result_id": test_result_id,
        "prompt": prompt,
        "usage": "Copy this prompt and paste it to Hermes for detailed AI analysis."
    }


# ============ Classification Reference ============

@router.get("/reference/types")
async def get_failure_types():
    """Get reference of all failure types and their patterns."""
    return {
        "failure_types": {
            "timeout": {
                "description": "Test timed out waiting for response",
                "severity": "medium",
                "component": "timing",
                "patterns": failure_service.FAILURE_PATTERNS["timeout"]
            },
            "element_not_found": {
                "description": "Selector did not match any element",
                "severity": "high",
                "component": "selector",
                "patterns": failure_service.FAILURE_PATTERNS["element_not_found"]
            },
            "assertion": {
                "description": "Assertion failed - actual != expected",
                "severity": "medium",
                "component": "data",
                "patterns": failure_service.FAILURE_PATTERNS["assertion"]
            },
            "network": {
                "description": "Network connectivity issue",
                "severity": "critical",
                "component": "environment",
                "patterns": failure_service.FAILURE_PATTERNS["network"]
            },
            "script_error": {
                "description": "JavaScript error in application",
                "severity": "high",
                "component": "application_bug",
                "patterns": failure_service.FAILURE_PATTERNS["script_error"]
            },
            "authentication": {
                "description": "Authentication or authorization failure",
                "severity": "critical",
                "component": "environment",
                "patterns": failure_service.FAILURE_PATTERNS["authentication"]
            }
        },
        "severities": ["critical", "high", "medium", "low"],
        "components": ["timing", "selector", "data", "environment", "application_bug", "unknown"],
        "resolution_statuses": ["open", "resolved", "wont_fix", "duplicate", "invalid"]
    }
