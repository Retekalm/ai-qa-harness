"""
Human Review Workflow Service

Manages the review process for AI-generated scenarios and tests.
Tracks review status, edits, and history.
"""
import json
import uuid
from datetime import datetime
from typing import Optional, List

from . import db_service


# ============ Review Status Constants ============

REVIEW_STATUSES = {
    "draft": "Initial AI-generated state, not yet submitted for review",
    "pending": "Submitted and awaiting review",
    "approved": "Reviewed and approved, ready for test generation",
    "rejected": "Rejected, needs regeneration or manual fix",
    "needs_changes": "Requires modifications before approval",
    "modified": "Approved with modifications"
}


# ============ Database Helpers ============

def _get_review(scenario_id: str) -> Optional[dict]:
    """Get review record for a scenario."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM scenario_reviews WHERE scenario_id = ?
            ORDER BY created_at DESC LIMIT 1
        """, (scenario_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            # Parse JSON fields
            if result.get("edit_history"):
                try:
                    result["edit_history"] = json.loads(result["edit_history"])
                except:
                    result["edit_history"] = []
            return result
        return None


def _create_review(scenario_id: str, story_id: str, original_scenario: dict) -> str:
    """Create a new review record."""
    review_id = str(uuid.uuid4())[:8]
    
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO scenario_reviews (
                id, scenario_id, story_id, status,
                original_scenario, created_at
            ) VALUES (?, ?, ?, 'draft', ?, ?)
        """, (
            review_id, scenario_id, story_id,
            json.dumps(original_scenario),
            datetime.utcnow().isoformat()
        ))
    
    return review_id


def _update_review(
    scenario_id: str,
    status: str,
    reviewer: str = None,
    review_comments: str = None,
    modified_scenario: dict = None,
    changes_made: str = None
) -> bool:
    """Update a review record."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        updates = ["status = ?", "updated_at = ?"]
        params = [status, datetime.utcnow().isoformat()]
        
        if reviewer:
            updates.append("reviewer = ?")
            params.append(reviewer)
            updates.append("reviewed_at = ?")
            params.append(datetime.utcnow().isoformat())
        
        if review_comments:
            updates.append("review_comments = ?")
            params.append(review_comments)
        
        if modified_scenario:
            updates.append("modified_scenario = ?")
            params.append(json.dumps(modified_scenario))
        
        if changes_made:
            updates.append("changes_made = ?")
            params.append(changes_made)
        
        params.append(scenario_id)
        
        cursor.execute(f"""
            UPDATE scenario_reviews 
            SET {', '.join(updates)}
            WHERE scenario_id = ?
        """, params)
        
        return cursor.rowcount > 0


def _add_to_edit_history(scenario_id: str, action: str, old_value: dict, new_value: dict, editor: str = "user"):
    """Append an entry to the edit history."""
    review = _get_review(scenario_id)
    if not review:
        return
    
    history = review.get("edit_history", []) or []
    history.append({
        "timestamp": datetime.utcnow().isoformat(),
        "action": action,
        "editor": editor,
        "old_value": old_value,
        "new_value": new_value
    })
    
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE scenario_reviews SET edit_history = ? WHERE scenario_id = ?
        """, (json.dumps(history), scenario_id))


# ============ Main Review Actions ============

def submit_for_review(scenario_id: str, story_id: str, scenario_data: dict) -> dict:
    """
    Submit a scenario for human review.
    
    Creates a review record if one doesn't exist, otherwise updates status.
    """
    existing = _get_review(scenario_id)
    
    if not existing:
        review_id = _create_review(scenario_id, story_id, scenario_data)
    
    _update_review(scenario_id, status="pending")
    
    return {
        "scenario_id": scenario_id,
        "status": "pending",
        "message": "Scenario submitted for review"
    }


def approve_scenario(
    scenario_id: str,
    reviewer: str = "user",
    comments: str = None
) -> dict:
    """
    Approve a scenario for test generation.
    """
    review = _get_review(scenario_id)
    if not review:
        return {"error": "No review found for this scenario"}
    
    if review["status"] not in ["pending", "needs_changes"]:
        return {"error": f"Cannot approve scenario in '{review['status']}' status"}
    
    _update_review(
        scenario_id,
        status="approved",
        reviewer=reviewer,
        review_comments=comments
    )
    
    _add_to_edit_history(scenario_id, "approved", {"status": review["status"]}, {"status": "approved"}, reviewer)
    
    return {
        "scenario_id": scenario_id,
        "status": "approved",
        "reviewer": reviewer,
        "message": "Scenario approved for test generation"
    }


def reject_scenario(
    scenario_id: str,
    reason: str,
    reviewer: str = "user"
) -> dict:
    """
    Reject a scenario.
    """
    review = _get_review(scenario_id)
    if not review:
        return {"error": "No review found for this scenario"}
    
    _update_review(
        scenario_id,
        status="rejected",
        reviewer=reviewer,
        review_comments=reason
    )
    
    _add_to_edit_history(scenario_id, "rejected", {"status": review["status"]}, {"status": "rejected", "reason": reason}, reviewer)
    
    return {
        "scenario_id": scenario_id,
        "status": "rejected",
        "reason": reason,
        "message": "Scenario rejected"
    }


def request_changes(
    scenario_id: str,
    changes_requested: str,
    reviewer: str = "user"
) -> dict:
    """
    Request changes to a scenario before approval.
    """
    review = _get_review(scenario_id)
    if not review:
        return {"error": "No review found for this scenario"}
    
    _update_review(
        scenario_id,
        status="needs_changes",
        reviewer=reviewer,
        review_comments=changes_requested
    )
    
    _add_to_edit_history(scenario_id, "changes_requested", {"status": review["status"]}, {"status": "needs_changes", "changes": changes_requested}, reviewer)
    
    return {
        "scenario_id": scenario_id,
        "status": "needs_changes",
        "changes_requested": changes_requested,
        "message": "Changes requested"
    }


def edit_scenario(
    scenario_id: str,
    modified_data: dict,
    changes_description: str,
    editor: str = "user"
) -> dict:
    """
    Edit a scenario and optionally approve with modifications.
    """
    review = _get_review(scenario_id)
    if not review:
        return {"error": "No review found for this scenario"}
    
    # Store original for diff
    original = json.loads(review["original_scenario"]) if review.get("original_scenario") else {}
    
    _update_review(
        scenario_id,
        status="modified",
        reviewer=editor,
        modified_scenario=modified_data,
        changes_made=changes_description
    )
    
    _add_to_edit_history(scenario_id, "edited", original, modified_data, editor)
    
    return {
        "scenario_id": scenario_id,
        "status": "modified",
        "changes_made": changes_description,
        "message": "Scenario edited and approved with modifications"
    }


# ============ Query Functions ============

def get_pending_reviews(story_id: str = None, limit: int = 50) -> List[dict]:
    """Get all scenarios pending review."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        if story_id:
            cursor.execute("""
                SELECT * FROM scenario_reviews 
                WHERE status IN ('pending', 'needs_changes') AND story_id = ?
                ORDER BY created_at ASC
                LIMIT ?
            """, (story_id, limit))
        else:
            cursor.execute("""
                SELECT * FROM scenario_reviews 
                WHERE status IN ('pending', 'needs_changes')
                ORDER BY created_at ASC
                LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]


def get_review_stats() -> dict:
    """Get review statistics."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        # By status
        cursor.execute("""
            SELECT status, COUNT(*) as count FROM scenario_reviews GROUP BY status
        """)
        by_status = {row["status"]: row["count"] for row in cursor.fetchall()}
        
        # By story
        cursor.execute("""
            SELECT story_id, 
                   COUNT(*) as total,
                   SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) as approved,
                   SUM(CASE WHEN status IN ('pending', 'needs_changes') THEN 1 ELSE 0 END) as pending
            FROM scenario_reviews
            GROUP BY story_id
        """)
        by_story = [dict(row) for row in cursor.fetchall()]
        
        return {
            "total": sum(by_status.values()),
            "by_status": by_status,
            "by_story": by_story,
            "pending_count": by_status.get("pending", 0) + by_status.get("needs_changes", 0),
            "approval_rate": round(
                by_status.get("approved", 0) / max(sum(by_status.values()), 1) * 100, 1
            )
        }


def get_review_history(scenario_id: str) -> List[dict]:
    """Get the edit history for a scenario."""
    review = _get_review(scenario_id)
    if not review:
        return []
    return review.get("edit_history", []) or []


def get_scenario_diff(scenario_id: str) -> dict:
    """Get the diff between original and modified scenario."""
    review = _get_review(scenario_id)
    if not review:
        return {"error": "No review found"}
    
    original = json.loads(review.get("original_scenario") or "{}")
    modified = json.loads(review.get("modified_scenario") or "{}") if review.get("modified_scenario") else original
    
    # Compute simple diff
    changes = []
    for key in set(list(original.keys()) + list(modified.keys())):
        orig_val = original.get(key)
        mod_val = modified.get(key)
        if orig_val != mod_val:
            changes.append({
                "field": key,
                "original": orig_val,
                "modified": mod_val
            })
    
    return {
        "scenario_id": scenario_id,
        "original": original,
        "modified": modified,
        "changes": changes,
        "has_changes": len(changes) > 0
    }


# ============ Bulk Operations ============

def bulk_approve(scenario_ids: List[str], reviewer: str = "user") -> dict:
    """Approve multiple scenarios at once."""
    approved = 0
    errors = []
    
    for scenario_id in scenario_ids:
        result = approve_scenario(scenario_id, reviewer)
        if "error" in result:
            errors.append({"scenario_id": scenario_id, "error": result["error"]})
        else:
            approved += 1
    
    return {
        "approved": approved,
        "errors": errors,
        "total": len(scenario_ids)
    }


def bulk_submit(story_id: str, scenarios: List[dict]) -> dict:
    """Submit multiple scenarios for review."""
    submitted = 0
    
    for scenario in scenarios:
        scenario_id = scenario.get("id") or scenario.get("scenario_id")
        if scenario_id:
            submit_for_review(scenario_id, story_id, scenario)
            submitted += 1
    
    return {
        "submitted": submitted,
        "story_id": story_id
    }


# ============ Test Generation Gate ============

def can_generate_test(scenario_id: str) -> dict:
    """
    Check if a scenario is approved for test generation.
    
    Returns approval status and reason.
    """
    review = _get_review(scenario_id)
    
    if not review:
        # No review record = not submitted = default to approved (legacy behavior)
        return {
            "can_generate": True,
            "status": "no_review",
            "reason": "Scenario has no review record (legacy mode)"
        }
    
    if review["status"] in ["approved", "modified"]:
        return {
            "can_generate": True,
            "status": review["status"],
            "reason": "Scenario approved for test generation"
        }
    
    return {
        "can_generate": False,
        "status": review["status"],
        "reason": f"Scenario is '{review['status']}', must be 'approved' or 'modified'"
    }


def mark_test_generated(scenario_id: str) -> bool:
    """Mark that a test has been generated for this scenario."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE scenario_reviews 
            SET test_generated_at = ?
            WHERE scenario_id = ?
        """, (datetime.utcnow().isoformat(), scenario_id))
        return cursor.rowcount > 0


def is_test_stale(scenario_id: str) -> dict:
    """
    Check if the generated test is stale (scenario modified after test generation).
    """
    review = _get_review(scenario_id)
    
    if not review:
        return {"is_stale": False, "reason": "No review record"}
    
    test_generated_at = review.get("test_generated_at")
    updated_at = review.get("updated_at")
    
    if not test_generated_at:
        return {"is_stale": False, "reason": "No test generated yet"}
    
    if updated_at and updated_at > test_generated_at:
        return {
            "is_stale": True,
            "reason": f"Scenario updated at {updated_at} after test generated at {test_generated_at}",
            "test_generated_at": test_generated_at,
            "scenario_updated_at": updated_at
        }
    
    return {"is_stale": False, "test_generated_at": test_generated_at}
