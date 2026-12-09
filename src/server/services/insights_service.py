"""
AI Insights Service.

Derives insights from execution history and coverage data.
Provides data-driven predictions and suggestions for test optimization.
"""
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path

from . import db_service, coverage_service


def get_flaky_test_insights(min_runs: int = 3, days: int = 30) -> dict:
    """
    Analyze flaky tests and provide insights.
    Flaky = tests that sometimes pass and sometimes fail.
    """
    flaky_tests = db_service.get_flaky_tests(min_runs=min_runs, days=days)
    
    insights = {
        "type": "flaky_tests",
        "title": "Flaky Tests Predicted",
        "count": len(flaky_tests),
        "severity": "high" if len(flaky_tests) > 5 else "medium" if len(flaky_tests) > 0 else "low",
        "tests": [],
        "recommendations": []
    }
    
    for test in flaky_tests:
        pass_rate = test.get("pass_rate", 0)
        flakiness_score = 100 - abs(pass_rate - 50) * 2  # 100 = most flaky (50/50), 0 = consistent
        
        insights["tests"].append({
            "test_name": test["test_name"],
            "scenario_id": test.get("scenario_id"),
            "story_id": test.get("story_id"),
            "total_runs": test["total_runs"],
            "passes": test["passes"],
            "fails": test["fails"],
            "pass_rate": pass_rate,
            "flakiness_score": round(flakiness_score, 1),
            "risk": "high" if flakiness_score > 70 else "medium" if flakiness_score > 40 else "low"
        })
    
    # Generate recommendations
    if len(flaky_tests) > 0:
        insights["recommendations"].append({
            "priority": "high",
            "action": "Investigate timing dependencies",
            "detail": "Flaky tests often fail due to race conditions, timeouts, or external service dependencies. Add explicit waits and retry logic."
        })
        insights["recommendations"].append({
            "priority": "medium",
            "action": "Isolate test environment",
            "detail": "Ensure tests don't share state. Each test should set up and tear down its own data."
        })
        
        # Find most flaky test
        most_flaky = max(insights["tests"], key=lambda t: t["flakiness_score"])
        insights["recommendations"].append({
            "priority": "high",
            "action": f"Focus on: {most_flaky['test_name']}",
            "detail": f"This test has {most_flaky['flakiness_score']}% flakiness score with {most_flaky['passes']} passes and {most_flaky['fails']} fails."
        })
    
    return insights


def get_slow_test_insights(threshold_seconds: float = 5.0, days: int = 30) -> dict:
    """
    Analyze slow tests and suggest optimizations.
    """
    slow_tests = db_service.get_slow_tests(threshold_seconds=threshold_seconds, days=days)
    
    # Calculate total slow time
    total_slow_time = sum(t.get("avg_duration", 0) for t in slow_tests)
    
    insights = {
        "type": "slow_tests",
        "title": "Slow Test Warnings",
        "count": len(slow_tests),
        "total_slow_time": round(total_slow_time, 2),
        "threshold_seconds": threshold_seconds,
        "severity": "high" if len(slow_tests) > 10 else "medium" if len(slow_tests) > 3 else "low",
        "tests": [],
        "recommendations": []
    }
    
    for test in slow_tests:
        insights["tests"].append({
            "test_name": test["test_name"],
            "scenario_id": test.get("scenario_id"),
            "story_id": test.get("story_id"),
            "runs": test["runs"],
            "avg_duration": test["avg_duration"],
            "max_duration": test["max_duration"],
            "min_duration": test["min_duration"],
            "variance": round(test["max_duration"] - test["min_duration"], 2)
        })
    
    if len(slow_tests) > 0:
        insights["recommendations"].append({
            "priority": "medium",
            "action": "Optimize locator strategies",
            "detail": "Use specific selectors (data-testid) instead of complex XPath or CSS selectors."
        })
        insights["recommendations"].append({
            "priority": "medium", 
            "action": "Reduce network waits",
            "detail": "Mock external API calls where possible, or use network interception to speed up responses."
        })
        
        # Find slowest test
        slowest = max(insights["tests"], key=lambda t: t["avg_duration"])
        insights["recommendations"].append({
            "priority": "high",
            "action": f"Profile: {slowest['test_name']}",
            "detail": f"Averaging {slowest['avg_duration']}s (max: {slowest['max_duration']}s). Consider breaking into smaller focused tests."
        })
    
    return insights


def get_coverage_gap_insights() -> dict:
    """
    Analyze coverage gaps and assess risk.
    """
    coverage = coverage_service.get_scenario_coverage()
    
    not_covered = coverage["details"]["not_covered"]
    partially_covered = coverage["details"]["partially_covered"]
    
    # Calculate risk score
    total_acs = coverage["total_acs"]
    not_covered_count = len(not_covered)
    partial_count = len(partially_covered)
    
    # Risk = weighted by coverage gaps
    risk_score = (not_covered_count * 10 + partial_count * 3) / total_acs * 100 if total_acs > 0 else 0
    
    insights = {
        "type": "coverage_gaps",
        "title": "Coverage Risk Assessment",
        "total_acs": total_acs,
        "not_covered_count": not_covered_count,
        "partially_covered_count": partial_count,
        "coverage_percent": coverage["summary"]["coverage_percent"],
        "risk_score": round(risk_score, 1),
        "severity": "high" if risk_score > 30 else "medium" if risk_score > 10 else "low",
        "gaps": [],
        "recommendations": []
    }
    
    # List uncovered ACs
    for ac in not_covered:
        insights["gaps"].append({
            "ac_id": ac["ac_id"],
            "story_id": ac["story_id"],
            "ac_text": ac["ac_text"][:100] + "..." if len(ac["ac_text"]) > 100 else ac["ac_text"],
            "status": "not_covered",
            "risk": "high"
        })
    
    # List partially covered ACs
    for ac in partially_covered:
        insights["gaps"].append({
            "ac_id": ac["ac_id"],
            "story_id": ac["story_id"],
            "ac_text": ac["ac_text"][:100] + "..." if len(ac["ac_text"]) > 100 else ac["ac_text"],
            "scenario_count": ac["scenario_count"],
            "status": "partially_covered",
            "risk": "medium"
        })
    
    # Generate recommendations
    if not_covered_count > 0:
        insights["recommendations"].append({
            "priority": "high",
            "action": f"Add scenarios for {not_covered_count} uncovered ACs",
            "detail": f"ACs without test scenarios: {', '.join(ac['ac_id'] for ac in not_covered[:5])}"
        })
    
    if partial_count > 0:
        insights["recommendations"].append({
            "priority": "medium",
            "action": f"Expand coverage for {partial_count} partially covered ACs",
            "detail": "Add negative, boundary, and edge case scenarios for better coverage."
        })
    
    # Story-level risk
    story_risks = {}
    for gap in insights["gaps"]:
        story_id = gap["story_id"]
        if story_id not in story_risks:
            story_risks[story_id] = {"high": 0, "medium": 0}
        story_risks[story_id][gap["risk"]] += 1
    
    high_risk_stories = [s for s, r in story_risks.items() if r["high"] > 0]
    if high_risk_stories:
        insights["recommendations"].append({
            "priority": "high",
            "action": f"Focus on stories: {', '.join(high_risk_stories)}",
            "detail": "These stories have uncovered acceptance criteria."
        })
    
    return insights


def get_failure_pattern_insights(days: int = 30) -> dict:
    """
    Analyze failure patterns to identify systemic issues.
    """
    hotspots = db_service.get_failure_hotspots(days=days, limit=20)
    story_stats = db_service.get_story_stats(days=days)
    
    insights = {
        "type": "failure_patterns",
        "title": "Failure Pattern Analysis",
        "hotspot_count": len(hotspots),
        "severity": "high" if len(hotspots) > 5 else "medium" if len(hotspots) > 0 else "low",
        "hotspots": [],
        "story_health": [],
        "recommendations": []
    }
    
    # Failure hotspots
    for h in hotspots[:10]:
        insights["hotspots"].append({
            "test_name": h["test_name"],
            "scenario_id": h.get("scenario_id"),
            "story_id": h.get("story_id"),
            "total_runs": h["total_runs"],
            "failures": h["failures"],
            "failure_rate": h["failure_rate"],
            "common_errors": h.get("error_messages", "")[:200] if h.get("error_messages") else None
        })
    
    # Story health
    for stat in story_stats:
        pass_rate = stat.get("pass_rate", 100)
        insights["story_health"].append({
            "story_id": stat["story_id"],
            "unique_tests": stat["unique_tests"],
            "total_runs": stat["total_runs"],
            "passed": stat["passed"],
            "failed": stat["failed"],
            "pass_rate": pass_rate,
            "health": "healthy" if pass_rate >= 95 else "warning" if pass_rate >= 80 else "critical"
        })
    
    # Recommendations based on patterns
    if len(hotspots) > 0:
        # Group by story
        story_failures = {}
        for h in hotspots:
            story = h.get("story_id", "unknown")
            if story not in story_failures:
                story_failures[story] = 0
            story_failures[story] += h["failures"]
        
        worst_story = max(story_failures.items(), key=lambda x: x[1]) if story_failures else None
        if worst_story:
            insights["recommendations"].append({
                "priority": "high",
                "action": f"Investigate {worst_story[0]}",
                "detail": f"This story has {worst_story[1]} total failures across its tests."
            })
        
        # Check for common error patterns
        all_errors = " ".join(h.get("error_messages", "") or "" for h in hotspots)
        if "timeout" in all_errors.lower():
            insights["recommendations"].append({
                "priority": "high",
                "action": "Address timeout issues",
                "detail": "Multiple tests failing with timeouts. Consider increasing wait times or optimizing page load."
            })
        if "selector" in all_errors.lower() or "element" in all_errors.lower():
            insights["recommendations"].append({
                "priority": "medium",
                "action": "Update brittle selectors",
                "detail": "Tests failing on element selection. Use more stable selectors (data-testid, aria-label)."
            })
    
    return insights


def get_optimization_suggestions(days: int = 30) -> dict:
    """
    Generate AI-driven optimization suggestions based on all available data.
    This would be enhanced with Hermes prompts for deeper analysis.
    """
    # Gather all insights
    flaky = get_flaky_test_insights(days=days)
    slow = get_slow_test_insights(days=days)
    coverage = get_coverage_gap_insights()
    failures = get_failure_pattern_insights(days=days)
    
    # Aggregate summary stats
    summary = db_service.get_summary_stats(days=days)
    
    suggestions = {
        "type": "optimization_suggestions",
        "title": "AI Optimization Suggestions",
        "generated_at": datetime.utcnow().isoformat(),
        "period_days": days,
        "summary": {
            "total_executions": summary["executions"]["total_runs"],
            "total_tests_run": summary["tests"]["total_runs"],
            "flaky_tests": flaky["count"],
            "slow_tests": slow["count"],
            "coverage_gaps": coverage["not_covered_count"] + coverage["partially_covered_count"],
            "failure_hotspots": failures["hotspot_count"]
        },
        "health_score": 0,
        "suggestions": [],
        "quick_wins": [],
        "long_term": []
    }
    
    # Calculate overall health score (0-100)
    health = 100
    health -= flaky["count"] * 5  # -5 per flaky test
    health -= slow["count"] * 2   # -2 per slow test
    health -= coverage["not_covered_count"] * 8  # -8 per uncovered AC
    health -= coverage["partially_covered_count"] * 2  # -2 per partial AC
    health -= failures["hotspot_count"] * 3  # -3 per failure hotspot
    suggestions["health_score"] = max(0, min(100, health))
    
    # Prioritized suggestions
    priority_suggestions = []
    
    # From flaky tests
    for rec in flaky["recommendations"]:
        priority_suggestions.append({
            "source": "flaky_tests",
            "priority": rec["priority"],
            "action": rec["action"],
            "detail": rec["detail"],
            "impact": "reliability"
        })
    
    # From slow tests
    for rec in slow["recommendations"]:
        priority_suggestions.append({
            "source": "slow_tests",
            "priority": rec["priority"],
            "action": rec["action"],
            "detail": rec["detail"],
            "impact": "performance"
        })
    
    # From coverage
    for rec in coverage["recommendations"]:
        priority_suggestions.append({
            "source": "coverage_gaps",
            "priority": rec["priority"],
            "action": rec["action"],
            "detail": rec["detail"],
            "impact": "coverage"
        })
    
    # From failures
    for rec in failures["recommendations"]:
        priority_suggestions.append({
            "source": "failure_patterns",
            "priority": rec["priority"],
            "action": rec["action"],
            "detail": rec["detail"],
            "impact": "stability"
        })
    
    # Sort by priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    priority_suggestions.sort(key=lambda x: priority_order.get(x["priority"], 3))
    
    suggestions["suggestions"] = priority_suggestions
    
    # Quick wins (easy fixes)
    suggestions["quick_wins"] = [s for s in priority_suggestions if s["priority"] == "high"][:3]
    
    # Long-term improvements
    suggestions["long_term"] = [
        {
            "action": "Implement test parallelization",
            "detail": "Run independent tests in parallel to reduce total execution time.",
            "impact": "performance"
        },
        {
            "action": "Add visual regression testing",
            "detail": "Catch UI changes that functional tests might miss.",
            "impact": "coverage"
        },
        {
            "action": "Set up continuous monitoring",
            "detail": "Track test health metrics over time to catch degradation early.",
            "impact": "reliability"
        }
    ]
    
    return suggestions


def get_all_insights(days: int = 30) -> dict:
    """
    Get all insights in a single response for the dashboard.
    """
    return {
        "generated_at": datetime.utcnow().isoformat(),
        "period_days": days,
        "flaky_tests": get_flaky_test_insights(days=days),
        "slow_tests": get_slow_test_insights(days=days),
        "coverage_gaps": get_coverage_gap_insights(),
        "failure_patterns": get_failure_pattern_insights(days=days),
        "optimization": get_optimization_suggestions(days=days)
    }


def generate_hermes_prompt(insight_type: str = "optimization") -> str:
    """
    Generate a prompt for Hermes to provide deeper AI analysis.
    Returns the prompt text that the dashboard can display for the user.
    """
    # Get current data
    suggestions = get_optimization_suggestions()
    
    if insight_type == "optimization":
        return f"""Analyze this test suite health data and provide specific optimization recommendations:

## Current Health Score: {suggestions['health_score']}/100

## Summary
- Total test executions: {suggestions['summary']['total_executions']}
- Flaky tests detected: {suggestions['summary']['flaky_tests']}
- Slow tests: {suggestions['summary']['slow_tests']}
- Coverage gaps: {suggestions['summary']['coverage_gaps']} ACs need scenarios
- Failure hotspots: {suggestions['summary']['failure_hotspots']}

## Top Issues
{chr(10).join(f"- [{s['priority'].upper()}] {s['action']}: {s['detail']}" for s in suggestions['suggestions'][:5])}

Please provide:
1. Root cause analysis for the top 3 issues
2. Specific code-level fixes where applicable
3. Testing strategy improvements
4. Priority order for addressing these issues"""

    elif insight_type == "flaky":
        flaky = get_flaky_test_insights()
        return f"""Analyze these flaky tests and suggest fixes:

## Flaky Tests Detected: {flaky['count']}

{chr(10).join(f"- {t['test_name']}: {t['passes']} passes, {t['fails']} fails ({t['pass_rate']}% pass rate)" for t in flaky['tests'][:10])}

Please provide:
1. Likely causes for each flaky test
2. Specific Playwright fixes (waits, selectors, assertions)
3. Test isolation improvements
4. Retry strategy recommendations"""

    elif insight_type == "coverage":
        coverage = get_coverage_gap_insights()
        return f"""Analyze these test coverage gaps:

## Coverage: {coverage['coverage_percent']}%
- Uncovered ACs: {coverage['not_covered_count']}
- Partially covered: {coverage['partially_covered_count']}

## Gaps
{chr(10).join(f"- {g['ac_id']}: {g['ac_text']}" for g in coverage['gaps'][:10])}

Please provide:
1. Suggested test scenarios for each uncovered AC
2. Negative test cases to add
3. Edge cases and boundary conditions to test
4. Priority order based on risk"""

    return "No prompt template for insight type: " + insight_type
