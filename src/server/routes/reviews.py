"""
Human Review Workflow API Routes

Endpoints for scenario review management: submit, approve, reject, edit.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List

from ..services import review_service


router = APIRouter(prefix="/api/reviews", tags=["Human Review Workflow"])


# ============ Request/Response Models ============

class SubmitReviewRequest(BaseModel):
    story_id: str
    scenario_data: dict


class ApproveRequest(BaseModel):
    reviewer: Optional[str] = "user"
    comments: Optional[str] = None


class RejectRequest(BaseModel):
    reason: str
    reviewer: Optional[str] = "user"


class ChangesRequest(BaseModel):
    changes_requested: str
    reviewer: Optional[str] = "user"


class EditRequest(BaseModel):
    modified_data: dict
    changes_description: str
    editor: Optional[str] = "user"


class BulkApproveRequest(BaseModel):
    scenario_ids: List[str]
    reviewer: Optional[str] = "user"


class BulkSubmitRequest(BaseModel):
    story_id: str
    scenarios: List[dict]


# ============ Query Endpoints ============

@router.get("/pending")
async def get_pending_reviews(
    story_id: Optional[str] = Query(None, description="Filter by story ID"),
    limit: int = Query(50, le=100)
):
    """
    Get all scenarios pending review.
    
    Returns scenarios with status 'pending' or 'needs_changes'.
    """
    reviews = review_service.get_pending_reviews(story_id=story_id, limit=limit)
    return {
        "pending": reviews,
        "count": len(reviews)
    }


@router.get("/stats")
async def get_review_stats():
    """
    Get review workflow statistics.
    
    Returns counts by status, by story, and approval rate.
    """
    return review_service.get_review_stats()


@router.get("/scenario/{scenario_id}")
async def get_scenario_review(scenario_id: str):
    """Get review status and details for a specific scenario."""
    review = review_service._get_review(scenario_id)
    if not review:
        raise HTTPException(status_code=404, detail="No review found for this scenario")
    return review


@router.get("/scenario/{scenario_id}/history")
async def get_review_history(scenario_id: str):
    """Get the edit history for a scenario."""
    history = review_service.get_review_history(scenario_id)
    return {
        "scenario_id": scenario_id,
        "history": history
    }


@router.get("/scenario/{scenario_id}/diff")
async def get_scenario_diff(scenario_id: str):
    """
    Get the diff between original and modified scenario.
    
    Shows what changed during the review process.
    """
    return review_service.get_scenario_diff(scenario_id)


@router.get("/scenario/{scenario_id}/can-generate")
async def can_generate_test(scenario_id: str):
    """
    Check if a scenario is approved for test generation.
    
    Use this before generating tests to ensure the scenario has been reviewed.
    """
    return review_service.can_generate_test(scenario_id)


@router.get("/scenario/{scenario_id}/is-stale")
async def is_test_stale(scenario_id: str):
    """
    Check if the generated test is stale.
    
    Returns true if the scenario was modified after the test was generated.
    """
    return review_service.is_test_stale(scenario_id)


# ============ Action Endpoints ============

@router.post("/scenario/{scenario_id}/submit")
async def submit_for_review(scenario_id: str, request: SubmitReviewRequest):
    """
    Submit a scenario for human review.
    
    Changes status from 'draft' to 'pending'.
    """
    return review_service.submit_for_review(
        scenario_id=scenario_id,
        story_id=request.story_id,
        scenario_data=request.scenario_data
    )


@router.post("/scenario/{scenario_id}/approve")
async def approve_scenario(scenario_id: str, request: ApproveRequest):
    """
    Approve a scenario for test generation.
    
    Only scenarios in 'pending' or 'needs_changes' status can be approved.
    """
    result = review_service.approve_scenario(
        scenario_id=scenario_id,
        reviewer=request.reviewer,
        comments=request.comments
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/scenario/{scenario_id}/reject")
async def reject_scenario(scenario_id: str, request: RejectRequest):
    """
    Reject a scenario.
    
    Requires a reason for rejection.
    """
    result = review_service.reject_scenario(
        scenario_id=scenario_id,
        reason=request.reason,
        reviewer=request.reviewer
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/scenario/{scenario_id}/request-changes")
async def request_changes(scenario_id: str, request: ChangesRequest):
    """
    Request changes to a scenario before approval.
    
    Sets status to 'needs_changes'.
    """
    result = review_service.request_changes(
        scenario_id=scenario_id,
        changes_requested=request.changes_requested,
        reviewer=request.reviewer
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.put("/scenario/{scenario_id}/edit")
async def edit_scenario(scenario_id: str, request: EditRequest):
    """
    Edit a scenario and approve with modifications.
    
    Stores the original scenario and the modified version for comparison.
    """
    result = review_service.edit_scenario(
        scenario_id=scenario_id,
        modified_data=request.modified_data,
        changes_description=request.changes_description,
        editor=request.editor
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/scenario/{scenario_id}/mark-generated")
async def mark_test_generated(scenario_id: str):
    """
    Mark that a test has been generated for this scenario.
    
    Used to track stale tests (scenario modified after test generation).
    """
    success = review_service.mark_test_generated(scenario_id)
    return {
        "scenario_id": scenario_id,
        "test_generated_at": "now",
        "success": success
    }


# ============ Bulk Operations ============

@router.post("/bulk/approve")
async def bulk_approve(request: BulkApproveRequest):
    """
    Approve multiple scenarios at once.
    
    Useful for batch approval of AI-generated scenarios.
    """
    return review_service.bulk_approve(
        scenario_ids=request.scenario_ids,
        reviewer=request.reviewer
    )


@router.post("/bulk/submit")
async def bulk_submit(request: BulkSubmitRequest):
    """
    Submit multiple scenarios for review at once.
    """
    return review_service.bulk_submit(
        story_id=request.story_id,
        scenarios=request.scenarios
    )


# ============ Reference Endpoints ============

@router.get("/reference/statuses")
async def get_review_statuses():
    """Get reference of all review statuses and their meanings."""
    return {
        "statuses": review_service.REVIEW_STATUSES,
        "workflow": {
            "happy_path": ["draft", "pending", "approved"],
            "with_changes": ["draft", "pending", "needs_changes", "pending", "approved"],
            "with_edit": ["draft", "pending", "modified"],
            "rejected": ["draft", "pending", "rejected"]
        }
    }
