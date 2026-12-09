"""
History and analytics API routes.
Provides execution history, coverage analysis, and analytics endpoints.
"""
from fastapi import APIRouter, Query
from typing import Optional
from ..services import db_service, coverage_service

router = APIRouter(prefix="/api", tags=["history", "analytics"])


# ============ Execution History ============

@router.get("/history")
async def get_execution_history(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    days: Optional[int] = Query(None, ge=1, le=365)
):
    """Get execution history with optional time filter."""
    executions = db_service.get_executions(limit=limit, offset=offset, days=days)
    total = db_service.get_execution_count(days=days)
    
    return {
        "executions": executions,
        "total": total,
        "limit": limit,
        "offset": offset,
        "days_filter": days
    }


@router.get("/history/{execution_id}")
async def get_execution_details(execution_id: str):
    """Get detailed results for a specific execution."""
    execution = db_service.get_execution(execution_id)
    if not execution:
        return {"error": "Execution not found", "execution_id": execution_id}
    
    results = db_service.get_test_results(execution_id)
    
    return {
        "execution": execution,
        "results": results,
        "result_count": len(results)
    }


@router.get("/history/recent/results")
async def get_recent_test_results(limit: int = Query(20, ge=1, le=100)):
    """Get most recent test results across all executions."""
    results = db_service.get_recent_results(limit=limit)
    return {"results": results, "count": len(results)}


# ============ Coverage ============

@router.get("/coverage")
async def get_coverage(days: int = Query(30, ge=1, le=365)):
    """Get combined scenario and execution coverage."""
    return coverage_service.get_combined_coverage(days=days)


@router.get("/coverage/scenarios")
async def get_scenario_coverage():
    """Get binary scenario coverage (which ACs have scenarios)."""
    return coverage_service.get_scenario_coverage()


@router.get("/coverage/execution")
async def get_execution_coverage(days: int = Query(30, ge=1, le=365)):
    """Get execution-based coverage (which ACs have passing tests)."""
    return coverage_service.get_execution_coverage(days=days)


@router.get("/coverage/chart")
async def get_coverage_chart():
    """Get coverage data formatted for donut chart."""
    return coverage_service.get_coverage_for_chart()


# ============ Analytics ============

@router.get("/analytics/summary")
async def get_analytics_summary(days: int = Query(30, ge=1, le=365)):
    """Get summary statistics for the dashboard."""
    return db_service.get_summary_stats(days=days)


@router.get("/analytics/flaky")
async def get_flaky_tests(
    min_runs: int = Query(3, ge=2, le=100),
    days: int = Query(30, ge=1, le=365)
):
    """
    Find flaky tests - tests with inconsistent results.
    Returns tests that sometimes pass and sometimes fail.
    """
    flaky = db_service.get_flaky_tests(min_runs=min_runs, days=days)
    return {
        "flaky_tests": flaky,
        "count": len(flaky),
        "min_runs_threshold": min_runs,
        "days": days
    }


@router.get("/analytics/slow")
async def get_slow_tests(
    threshold: float = Query(5.0, ge=0.1),
    days: int = Query(30, ge=1, le=365)
):
    """Find tests slower than the threshold."""
    slow = db_service.get_slow_tests(threshold_seconds=threshold, days=days)
    return {
        "slow_tests": slow,
        "count": len(slow),
        "threshold_seconds": threshold,
        "days": days
    }


@router.get("/analytics/trends/duration")
async def get_duration_trends(
    test_name: Optional[str] = None,
    days: int = Query(30, ge=1, le=365)
):
    """Get duration trends over time."""
    trends = db_service.get_duration_trends(test_name=test_name, days=days)
    return {
        "trends": trends,
        "test_name": test_name,
        "days": days
    }


@router.get("/analytics/trends/pass-rate")
async def get_pass_rate_trends(days: int = Query(30, ge=1, le=365)):
    """Get daily pass rate trends."""
    trends = db_service.get_pass_rate_trends(days=days)
    return {"trends": trends, "days": days}


@router.get("/analytics/weekly")
async def get_weekly_stats(weeks: int = Query(12, ge=1, le=52)):
    """Get weekly execution stats for stacked bar chart."""
    stats = db_service.get_weekly_execution_stats(weeks=weeks)
    return {"weekly_stats": stats, "weeks": weeks}


@router.get("/analytics/hotspots")
async def get_failure_hotspots(
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(10, ge=1, le=50)
):
    """Find tests/scenarios with most failures."""
    hotspots = db_service.get_failure_hotspots(days=days, limit=limit)
    return {
        "hotspots": hotspots,
        "count": len(hotspots),
        "days": days
    }


@router.get("/analytics/stories")
async def get_story_stats(days: int = Query(30, ge=1, le=365)):
    """Get aggregated stats per story."""
    stats = db_service.get_story_stats(days=days)
    return {"story_stats": stats, "days": days}
