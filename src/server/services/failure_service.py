"""
Failure Analysis Service

Classifies, analyzes, and suggests fixes for test failures.
Integrates with Hermes for deep AI analysis via prompt generation.
"""
import re
from pathlib import Path
from typing import Optional
from datetime import datetime

from . import db_service


# ============ Failure Classification ============

FAILURE_PATTERNS = {
    "timeout": [
        r"TimeoutError",
        r"Timeout \d+ms exceeded",
        r"waiting for.*timed out",
        r"Navigation timeout",
        r"page\.wait.*timeout"
    ],
    "element_not_found": [
        r"Element not found",
        r"Locator.*resolved to.*elements",
        r"waiting for locator",
        r"No element matches selector",
        r"strict mode violation"
    ],
    "assertion": [
        r"AssertionError",
        r"expect\(.*\)\.to_",
        r"Expected.*but got",
        r"to have text.*Received",
        r"to be visible.*element is not visible"
    ],
    "network": [
        r"net::ERR_",
        r"NetworkError",
        r"Failed to fetch",
        r"ECONNREFUSED",
        r"ENOTFOUND",
        r"Request failed"
    ],
    "script_error": [
        r"JavaScript error",
        r"TypeError:",
        r"ReferenceError:",
        r"SyntaxError:",
        r"Uncaught exception"
    ],
    "authentication": [
        r"401",
        r"403",
        r"Unauthorized",
        r"Forbidden",
        r"Access denied"
    ]
}

SEVERITY_RULES = {
    "critical": ["authentication", "network"],
    "high": ["element_not_found", "script_error"],
    "medium": ["assertion", "timeout"],
    "low": []
}

COMPONENT_MAPPING = {
    "timeout": "timing",
    "element_not_found": "selector",
    "assertion": "data",
    "network": "environment",
    "script_error": "application_bug",
    "authentication": "environment"
}


def classify_failure(error_message: str, stack_trace: str = None) -> dict:
    """
    Classify a failure based on error message patterns.
    
    Returns:
        {
            "failure_type": str,
            "severity": str,
            "affected_component": str,
            "confidence": float
        }
    """
    text = f"{error_message or ''} {stack_trace or ''}".lower()
    
    for failure_type, patterns in FAILURE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern.lower(), text):
                severity = "low"
                for sev, types in SEVERITY_RULES.items():
                    if failure_type in types:
                        severity = sev
                        break
                
                return {
                    "failure_type": failure_type,
                    "severity": severity,
                    "affected_component": COMPONENT_MAPPING.get(failure_type, "unknown"),
                    "confidence": 0.85
                }
    
    # Unknown failure type
    return {
        "failure_type": "unknown",
        "severity": "medium",
        "affected_component": "unknown",
        "confidence": 0.3
    }


# ============ Fix Suggestions ============

FIX_SUGGESTIONS = {
    "timeout": {
        "test_fix": "Increase timeout or add explicit wait for element/network. Consider page.wait_for_load_state('networkidle').",
        "app_fix": "Page load time exceeds acceptable threshold. Consider performance optimization."
    },
    "element_not_found": {
        "test_fix": "Verify selector is correct. Check if element is inside iframe or shadow DOM. Add wait_for_selector before interaction.",
        "app_fix": "Element may have been removed or selector changed. Verify UI hasn't changed."
    },
    "assertion": {
        "test_fix": "Verify expected value is correct. Check test data freshness. Ensure page state is as expected.",
        "app_fix": "Application may be returning incorrect data. Verify business logic."
    },
    "network": {
        "test_fix": "Check test environment connectivity. Verify target URL is accessible. Add retry logic for flaky networks.",
        "app_fix": "Server may be down or unreachable. Check server health and DNS."
    },
    "script_error": {
        "test_fix": "Review test code for errors. Check browser console for JS errors from the application.",
        "app_fix": "JavaScript error in the application. Review application logs and fix frontend bug."
    },
    "authentication": {
        "test_fix": "Verify test credentials are valid. Check if session/cookies are properly set.",
        "app_fix": "Authentication system may have changed. Verify credentials and auth flow."
    },
    "unknown": {
        "test_fix": "Review the full error message and stack trace. Check test logic and application state.",
        "app_fix": "Unknown error - requires manual investigation."
    }
}


def suggest_fix(failure_type: str, error_message: str = None) -> dict:
    """Get fix suggestions based on failure type."""
    suggestions = FIX_SUGGESTIONS.get(failure_type, FIX_SUGGESTIONS["unknown"])
    return {
        "suggested_fix": suggestions["test_fix"],
        "suggested_app_fix": suggestions["app_fix"]
    }


# ============ Root Cause Analysis ============

def analyze_root_cause(
    failure_type: str,
    error_message: str,
    test_name: str = None,
    page_url: str = None,
    selector_used: str = None
) -> str:
    """Generate a root cause description."""
    causes = {
        "timeout": f"The test timed out waiting for a response. This could be due to slow page load, missing element, or network latency.",
        "element_not_found": f"The selector '{selector_used or 'unknown'}' did not match any element on the page. The element may not exist, may not be visible, or the selector may be incorrect.",
        "assertion": f"An assertion failed - the actual value did not match the expected value. This indicates either a test data issue or an application bug.",
        "network": f"A network error occurred when trying to reach the application. The server may be down or there may be connectivity issues.",
        "script_error": f"A JavaScript error occurred in the application, causing the test to fail. This is likely an application bug.",
        "authentication": f"The test failed due to authentication issues. Credentials may be invalid or the session may have expired.",
        "unknown": f"An unexpected error occurred. Manual investigation is needed."
    }
    
    base_cause = causes.get(failure_type, causes["unknown"])
    
    # Add context if available
    if page_url:
        base_cause += f" Page: {page_url}"
    
    return base_cause


# ============ Full Analysis Flow ============

def analyze_failure(test_result_id: int) -> dict:
    """
    Perform full analysis of a failed test.
    
    1. Get test result details
    2. Classify the failure
    3. Determine root cause
    4. Generate fix suggestions
    5. Store analysis in database
    6. Detect patterns
    """
    # Get the test result
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM test_results WHERE id = ?
        """, (test_result_id,))
        result = cursor.fetchone()
        
        if not result:
            return {"error": "Test result not found"}
        
        result = dict(result)
    
    # Only analyze failures
    if result["status"] != "failed":
        return {"error": "Test did not fail"}
    
    # Check if already analyzed
    existing = db_service.get_failure_by_test_result(test_result_id)
    if existing:
        return existing
    
    error_message = result.get("error_message", "")
    stack_trace = result.get("stack_trace", "")
    
    # Classify
    classification = classify_failure(error_message, stack_trace)
    
    # Root cause
    root_cause = analyze_root_cause(
        classification["failure_type"],
        error_message,
        result.get("test_name"),
        result.get("page_url"),
        result.get("selector_used")
    )
    
    # Fix suggestions
    fixes = suggest_fix(classification["failure_type"], error_message)
    
    # Create analysis record
    analysis_id = db_service.create_failure_analysis(
        test_result_id=test_result_id,
        execution_id=result["execution_id"],
        failure_type=classification["failure_type"],
        severity=classification["severity"],
        error_message=error_message,
        stack_trace=stack_trace,
        screenshot_path=result.get("screenshot_path"),
        page_url=result.get("page_url"),
        selector_used=result.get("selector_used")
    )
    
    # Update with analysis results
    db_service.update_failure_analysis(
        analysis_id=analysis_id,
        root_cause=root_cause,
        affected_component=classification["affected_component"],
        suggested_fix=fixes["suggested_fix"],
        suggested_app_fix=fixes["suggested_app_fix"],
        confidence=classification["confidence"]
    )
    
    # Detect and record patterns
    _detect_and_record_pattern(result, classification)
    
    return db_service.get_failure_analysis(analysis_id)


def _detect_and_record_pattern(test_result: dict, classification: dict):
    """Detect failure patterns and record them."""
    test_name = test_result.get("test_name", "")
    story_id = test_result.get("story_id", "")
    error_message = test_result.get("error_message", "")
    failure_type = classification["failure_type"]
    
    # Check for recurring failure on same test
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) as count FROM test_results 
            WHERE test_name = ? AND status = 'failed'
        """, (test_name,))
        failure_count = cursor.fetchone()["count"]
    
    if failure_count >= 3:
        # Recurring failure pattern
        pattern_name = f"Recurring: {test_name[:50]}"
        db_service.upsert_failure_pattern(
            pattern_name=pattern_name,
            pattern_type="recurring",
            affected_tests=[test_name],
            affected_stories=[story_id] if story_id else [],
            common_error=error_message[:200] if error_message else "",
            suggested_action=f"Test '{test_name}' has failed {failure_count} times. Consider fixing or marking as flaky."
        )
    
    # Check for same error type across tests
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT test_name, story_id FROM failure_analyses
            WHERE failure_type = ? AND created_at >= datetime('now', '-7 days')
        """, (failure_type,))
        affected = cursor.fetchall()
    
    if len(affected) >= 3:
        # Same failure type across multiple tests
        pattern_name = f"Pattern: {failure_type} errors"
        db_service.upsert_failure_pattern(
            pattern_name=pattern_name,
            pattern_type="systematic",
            affected_tests=[a["test_name"] for a in affected],
            affected_stories=list(set(a["story_id"] for a in affected if a["story_id"])),
            common_error=f"Multiple tests failing with {failure_type} errors",
            suggested_action=f"Systematic {failure_type} failures detected. May indicate environment or application issue."
        )


# ============ Bulk Analysis ============

def analyze_all_unanalyzed() -> dict:
    """Analyze all failed tests that haven't been analyzed yet."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tr.id FROM test_results tr
            LEFT JOIN failure_analyses fa ON tr.id = fa.test_result_id
            WHERE tr.status = 'failed' AND fa.id IS NULL
            ORDER BY tr.created_at DESC
            LIMIT 100
        """)
        unanalyzed = [row["id"] for row in cursor.fetchall()]
    
    analyzed = 0
    errors = 0
    
    for test_result_id in unanalyzed:
        try:
            analyze_failure(test_result_id)
            analyzed += 1
        except Exception as e:
            errors += 1
            print(f"Error analyzing {test_result_id}: {e}")
    
    return {
        "total_unanalyzed": len(unanalyzed),
        "analyzed": analyzed,
        "errors": errors
    }


# ============ Hermes Prompt Generation ============

def generate_hermes_prompt(test_result_id: int) -> str:
    """
    Generate a detailed prompt for Hermes to perform deep AI analysis.
    """
    # Get analysis if exists
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tr.*, fa.failure_type, fa.root_cause, fa.suggested_fix
            FROM test_results tr
            LEFT JOIN failure_analyses fa ON tr.id = fa.test_result_id
            WHERE tr.id = ?
        """, (test_result_id,))
        result = cursor.fetchone()
        
        if not result:
            return "Error: Test result not found"
        
        result = dict(result)
    
    # Try to get test source code
    test_file = result.get("test_file", "")
    test_code = ""
    if test_file:
        test_path = Path(__file__).parent.parent.parent.parent / "tests" / "generated" / Path(test_file).name
        if test_path.exists():
            try:
                test_code = test_path.read_text()[:2000]  # Limit to first 2000 chars
            except:
                pass
    
    prompt = f"""Analyze this test failure and provide detailed recommendations:

## Test Information
- **Test Name:** {result.get('test_name', 'Unknown')}
- **Test File:** {result.get('test_file', 'Unknown')}
- **Story ID:** {result.get('story_id', 'Unknown')}
- **Scenario ID:** {result.get('scenario_id', 'Unknown')}

## Error Details
- **Failure Type:** {result.get('failure_type', 'Not classified')}
- **Error Message:**
```
{result.get('error_message', 'No error message')}
```

- **Stack Trace:**
```
{result.get('stack_trace', 'No stack trace')[:1000]}
```

## Initial Analysis
- **Root Cause:** {result.get('root_cause', 'Not analyzed')}
- **Suggested Fix:** {result.get('suggested_fix', 'Not available')}

## Test Code (excerpt)
```python
{test_code if test_code else 'Test code not available'}
```

## Questions to Answer
1. What is the most likely root cause of this failure?
2. Is this a test issue or an application bug?
3. What specific code changes would fix this?
4. Are there any patterns that suggest this might be flaky?
5. What additional logging or assertions would help diagnose similar failures?

Please provide actionable recommendations."""

    return prompt


# ============ Summary Stats ============

def get_failure_summary() -> dict:
    """Get failure analysis summary stats."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        # By status
        cursor.execute("""
            SELECT resolution_status, COUNT(*) as count 
            FROM failure_analyses 
            GROUP BY resolution_status
        """)
        by_status = {row["resolution_status"]: row["count"] for row in cursor.fetchall()}
        
        # By type
        cursor.execute("""
            SELECT failure_type, COUNT(*) as count 
            FROM failure_analyses 
            GROUP BY failure_type
            ORDER BY count DESC
        """)
        by_type = {row["failure_type"]: row["count"] for row in cursor.fetchall()}
        
        # By severity
        cursor.execute("""
            SELECT severity, COUNT(*) as count 
            FROM failure_analyses 
            GROUP BY severity
        """)
        by_severity = {row["severity"]: row["count"] for row in cursor.fetchall()}
        
        return {
            "total": sum(by_status.values()),
            "open": by_status.get("open", 0),
            "resolved": sum(v for k, v in by_status.items() if k != "open"),
            "by_status": by_status,
            "by_type": by_type,
            "by_severity": by_severity
        }
