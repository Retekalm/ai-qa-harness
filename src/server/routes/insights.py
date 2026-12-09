"""
AI Insights API routes.
Provides endpoints for AI-driven test analysis and optimization suggestions.
"""
from fastapi import APIRouter, Query
from ..services import insights_service

router = APIRouter(prefix="/api/insights", tags=["insights"])


@router.get("")
async def get_all_insights(days: int = Query(30, ge=1, le=365)):
    """Get all AI insights in a single response."""
    return insights_service.get_all_insights(days=days)


@router.get("/flaky")
async def get_flaky_insights(
    min_runs: int = Query(3, ge=2, le=100),
    days: int = Query(30, ge=1, le=365)
):
    """Get flaky test predictions and recommendations."""
    return insights_service.get_flaky_test_insights(min_runs=min_runs, days=days)


@router.get("/slow")
async def get_slow_insights(
    threshold: float = Query(5.0, ge=0.1),
    days: int = Query(30, ge=1, le=365)
):
    """Get slow test analysis and optimization suggestions."""
    return insights_service.get_slow_test_insights(
        threshold_seconds=threshold, 
        days=days
    )


@router.get("/coverage")
async def get_coverage_insights():
    """Get coverage gap analysis and risk assessment."""
    return insights_service.get_coverage_gap_insights()


@router.get("/failures")
async def get_failure_insights(days: int = Query(30, ge=1, le=365)):
    """Get failure pattern analysis."""
    return insights_service.get_failure_pattern_insights(days=days)


@router.get("/suggestions")
async def get_optimization_suggestions(days: int = Query(30, ge=1, le=365)):
    """Get AI-driven optimization suggestions."""
    return insights_service.get_optimization_suggestions(days=days)


@router.get("/health-score")
async def get_health_score(days: int = Query(30, ge=1, le=365)):
    """Get overall test suite health score (0-100)."""
    suggestions = insights_service.get_optimization_suggestions(days=days)
    return {
        "health_score": suggestions["health_score"],
        "period_days": days,
        "summary": suggestions["summary"]
    }


@router.get("/prompt/{insight_type}")
async def get_hermes_prompt(insight_type: str):
    """
    Get a Hermes prompt for deeper AI analysis.
    
    Types: optimization, flaky, coverage
    
    Returns a prompt that can be sent to Hermes for detailed analysis.
    """
    if insight_type not in ["optimization", "flaky", "coverage"]:
        return {
            "error": f"Unknown insight type: {insight_type}",
            "valid_types": ["optimization", "flaky", "coverage"]
        }
    
    prompt = insights_service.generate_hermes_prompt(insight_type)
    return {
        "insight_type": insight_type,
        "prompt": prompt,
        "instructions": "Copy this prompt and send it to Hermes for detailed AI analysis."
    }


@router.get("/dashboard")
async def get_dashboard_insights(days: int = Query(30, ge=1, le=365)):
    """
    Get insights formatted for the dashboard cards.
    Returns counts and top items for each insight type.
    """
    all_insights = insights_service.get_all_insights(days=days)
    
    return {
        "generated_at": all_insights["generated_at"],
        "period_days": days,
        "cards": {
            "flaky_tests": {
                "count": all_insights["flaky_tests"]["count"],
                "severity": all_insights["flaky_tests"]["severity"],
                "top_items": [t["test_name"] for t in all_insights["flaky_tests"]["tests"][:3]]
            },
            "optimization_suggestions": {
                "count": len(all_insights["optimization"]["suggestions"]),
                "health_score": all_insights["optimization"]["health_score"],
                "quick_wins": len(all_insights["optimization"]["quick_wins"])
            },
            "coverage_gaps": {
                "not_covered": all_insights["coverage_gaps"]["not_covered_count"],
                "partially_covered": all_insights["coverage_gaps"]["partially_covered_count"],
                "risk_score": all_insights["coverage_gaps"]["risk_score"],
                "severity": all_insights["coverage_gaps"]["severity"]
            },
            "failure_hotspots": {
                "count": all_insights["failure_patterns"]["hotspot_count"],
                "severity": all_insights["failure_patterns"]["severity"],
                "unhealthy_stories": len([
                    s for s in all_insights["failure_patterns"]["story_health"] 
                    if s["health"] != "healthy"
                ])
            }
        },
        "quick_actions": all_insights["optimization"]["quick_wins"][:3]
    }
