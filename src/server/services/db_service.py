"""
SQLite database service for execution history and analytics.
Enables learning from past test runs to detect flaky tests, trends, and patterns.
"""
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from contextlib import contextmanager

# Database path
DB_PATH = Path(__file__).parent.parent.parent.parent / "data" / "history.db"


def get_db_path() -> Path:
    """Get database path, ensuring directory exists."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return DB_PATH


@contextmanager
def get_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row  # Enable dict-like access
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_database():
    """Initialize database schema."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Execution runs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS executions (
                id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                total INTEGER DEFAULT 0,
                passed INTEGER DEFAULT 0,
                failed INTEGER DEFAULT 0,
                skipped INTEGER DEFAULT 0,
                error INTEGER DEFAULT 0,
                duration_seconds REAL,
                trigger TEXT DEFAULT 'manual',
                status TEXT DEFAULT 'running'
            )
        """)
        
        # Individual test results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT NOT NULL,
                test_file TEXT,
                test_name TEXT NOT NULL,
                test_id TEXT,
                scenario_id TEXT,
                story_id TEXT,
                ac_ids TEXT,
                status TEXT NOT NULL,
                duration_seconds REAL,
                error_message TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (execution_id) REFERENCES executions(id)
            )
        """)
        
        # AI insights cache table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS insights_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                insight_type TEXT NOT NULL,
                content TEXT NOT NULL,
                data_hash TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT
            )
        """)
        
        # Failure analyses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS failure_analyses (
                id TEXT PRIMARY KEY,
                test_result_id INTEGER NOT NULL,
                execution_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                
                -- Classification
                failure_type TEXT,
                severity TEXT DEFAULT 'medium',
                
                -- Analysis
                root_cause TEXT,
                affected_component TEXT,
                
                -- Context
                error_message TEXT,
                stack_trace TEXT,
                screenshot_path TEXT,
                page_url TEXT,
                selector_used TEXT,
                
                -- AI Suggestions
                suggested_fix TEXT,
                suggested_app_fix TEXT,
                confidence REAL DEFAULT 0.0,
                
                -- Resolution
                resolution_status TEXT DEFAULT 'open',
                resolution_notes TEXT,
                resolved_at TEXT,
                resolved_by TEXT,
                
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                FOREIGN KEY (execution_id) REFERENCES executions(id)
            )
        """)
        
        # Failure patterns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS failure_patterns (
                id TEXT PRIMARY KEY,
                pattern_name TEXT NOT NULL,
                pattern_type TEXT,
                first_seen TEXT,
                last_seen TEXT,
                occurrence_count INTEGER DEFAULT 1,
                affected_tests TEXT,
                affected_stories TEXT,
                common_error TEXT,
                suggested_action TEXT,
                status TEXT DEFAULT 'active'
            )
        """)
        
        # Scenario reviews table (for human review workflow)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scenario_reviews (
                id TEXT PRIMARY KEY,
                scenario_id TEXT NOT NULL,
                story_id TEXT NOT NULL,
                
                -- Review state
                status TEXT DEFAULT 'draft',
                
                -- Review details
                reviewer TEXT,
                reviewed_at TEXT,
                review_comments TEXT,
                
                -- Change tracking
                original_scenario TEXT,
                modified_scenario TEXT,
                edit_history TEXT,
                changes_made TEXT,
                
                -- Timestamps
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                test_generated_at TEXT
            )
        """)
        
        # Add columns to test_results if not exist (for failure context)
        try:
            cursor.execute("ALTER TABLE test_results ADD COLUMN line_number INTEGER")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        try:
            cursor.execute("ALTER TABLE test_results ADD COLUMN screenshot_path TEXT")
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute("ALTER TABLE test_results ADD COLUMN stack_trace TEXT")
        except sqlite3.OperationalError:
            pass
        
        # Create indexes for fast queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_execution ON test_results(execution_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_test_name ON test_results(test_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_status ON test_results(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_scenario ON test_results(scenario_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_story ON test_results(story_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_executions_started ON executions(started_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_failure_analyses_status ON failure_analyses(resolution_status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_failure_analyses_type ON failure_analyses(failure_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_scenario_reviews_status ON scenario_reviews(status)")
        
        conn.commit()


# ============ Execution CRUD ============

def create_execution(execution_id: str, trigger: str = "manual") -> dict:
    """Create a new execution record."""
    with get_connection() as conn:
        cursor = conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute("""
            INSERT INTO executions (id, started_at, trigger, status)
            VALUES (?, ?, ?, 'running')
        """, (execution_id, now, trigger))
        return {
            "id": execution_id,
            "started_at": now,
            "trigger": trigger,
            "status": "running"
        }


def update_execution(execution_id: str, **kwargs) -> bool:
    """Update execution record with results."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Build dynamic update
        fields = []
        values = []
        for key, value in kwargs.items():
            if key in ('total', 'passed', 'failed', 'skipped', 'error', 
                       'duration_seconds', 'status', 'completed_at'):
                fields.append(f"{key} = ?")
                values.append(value)
        
        if not fields:
            return False
        
        values.append(execution_id)
        cursor.execute(f"""
            UPDATE executions SET {', '.join(fields)} WHERE id = ?
        """, values)
        return cursor.rowcount > 0


def get_execution(execution_id: str) -> Optional[dict]:
    """Get execution by ID."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM executions WHERE id = ?", (execution_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_executions(limit: int = 50, offset: int = 0, days: int = None) -> list:
    """Get execution history."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        query = "SELECT * FROM executions"
        params = []
        
        if days:
            cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
            query += " WHERE started_at >= ?"
            params.append(cutoff)
        
        query += " ORDER BY started_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def get_execution_count(days: int = None) -> int:
    """Get total execution count."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        if days:
            cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
            cursor.execute("SELECT COUNT(*) FROM executions WHERE started_at >= ?", (cutoff,))
        else:
            cursor.execute("SELECT COUNT(*) FROM executions")
        
        return cursor.fetchone()[0]


# ============ Test Results CRUD ============

def add_test_result(
    execution_id: str,
    test_name: str,
    status: str,
    test_file: str = None,
    test_id: str = None,
    scenario_id: str = None,
    story_id: str = None,
    ac_ids: list = None,
    duration_seconds: float = None,
    error_message: str = None
) -> int:
    """Add a test result."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO test_results 
            (execution_id, test_file, test_name, test_id, scenario_id, story_id, 
             ac_ids, status, duration_seconds, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            execution_id, test_file, test_name, test_id, scenario_id, story_id,
            ','.join(ac_ids) if ac_ids else None, status, duration_seconds, error_message
        ))
        return cursor.lastrowid


def add_test_results_batch(execution_id: str, results: list) -> int:
    """Add multiple test results efficiently."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        rows = []
        for r in results:
            rows.append((
                execution_id,
                r.get('test_file'),
                r.get('test_name'),
                r.get('test_id'),
                r.get('scenario_id'),
                r.get('story_id'),
                ','.join(r.get('ac_ids', [])) if r.get('ac_ids') else None,
                r.get('status'),
                r.get('duration_seconds'),
                r.get('error_message')
            ))
        
        cursor.executemany("""
            INSERT INTO test_results 
            (execution_id, test_file, test_name, test_id, scenario_id, story_id,
             ac_ids, status, duration_seconds, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)
        
        return len(rows)


def get_test_results(execution_id: str) -> list:
    """Get all test results for an execution."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM test_results WHERE execution_id = ? ORDER BY id
        """, (execution_id,))
        return [dict(row) for row in cursor.fetchall()]


def get_recent_results(limit: int = 20) -> list:
    """Get most recent test results across all executions."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tr.*, e.started_at as execution_time
            FROM test_results tr
            JOIN executions e ON tr.execution_id = e.id
            ORDER BY tr.created_at DESC
            LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]


# ============ Analytics Queries ============

def get_flaky_tests(min_runs: int = 3, days: int = 30) -> list:
    """
    Find flaky tests - tests that sometimes pass and sometimes fail.
    Returns tests with both passes and fails in recent history.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute("""
            SELECT 
                test_name,
                scenario_id,
                story_id,
                COUNT(*) as total_runs,
                SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passes,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as fails,
                ROUND(
                    CAST(SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) AS FLOAT) / 
                    COUNT(*) * 100, 1
                ) as pass_rate,
                AVG(duration_seconds) as avg_duration
            FROM test_results
            WHERE created_at >= ?
            GROUP BY test_name
            HAVING total_runs >= ? AND passes > 0 AND fails > 0
            ORDER BY fails DESC
        """, (cutoff, min_runs))
        
        return [dict(row) for row in cursor.fetchall()]


def get_slow_tests(threshold_seconds: float = 5.0, days: int = 30) -> list:
    """Find tests that are slower than threshold."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute("""
            SELECT 
                test_name,
                scenario_id,
                story_id,
                COUNT(*) as runs,
                ROUND(AVG(duration_seconds), 2) as avg_duration,
                ROUND(MAX(duration_seconds), 2) as max_duration,
                ROUND(MIN(duration_seconds), 2) as min_duration
            FROM test_results
            WHERE created_at >= ? AND duration_seconds IS NOT NULL
            GROUP BY test_name
            HAVING avg_duration >= ?
            ORDER BY avg_duration DESC
        """, (cutoff, threshold_seconds))
        
        return [dict(row) for row in cursor.fetchall()]


def get_duration_trends(test_name: str = None, days: int = 30) -> list:
    """Get duration trends over time, optionally for a specific test."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        if test_name:
            cursor.execute("""
                SELECT 
                    DATE(created_at) as date,
                    ROUND(AVG(duration_seconds), 2) as avg_duration,
                    COUNT(*) as runs
                FROM test_results
                WHERE created_at >= ? AND test_name = ? AND duration_seconds IS NOT NULL
                GROUP BY DATE(created_at)
                ORDER BY date
            """, (cutoff, test_name))
        else:
            cursor.execute("""
                SELECT 
                    DATE(created_at) as date,
                    ROUND(AVG(duration_seconds), 2) as avg_duration,
                    COUNT(*) as runs
                FROM test_results
                WHERE created_at >= ? AND duration_seconds IS NOT NULL
                GROUP BY DATE(created_at)
                ORDER BY date
            """, (cutoff,))
        
        return [dict(row) for row in cursor.fetchall()]


def get_pass_rate_trends(days: int = 30) -> list:
    """Get daily pass rate trends."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute("""
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as total,
                SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped,
                ROUND(
                    CAST(SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) AS FLOAT) / 
                    COUNT(*) * 100, 1
                ) as pass_rate
            FROM test_results
            WHERE created_at >= ?
            GROUP BY DATE(created_at)
            ORDER BY date
        """, (cutoff,))
        
        return [dict(row) for row in cursor.fetchall()]


def get_weekly_execution_stats(weeks: int = 12) -> list:
    """Get weekly execution stats for the stacked bar chart."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(weeks=weeks)).isoformat()
        
        cursor.execute("""
            SELECT 
                strftime('%Y-W%W', created_at) as week,
                SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped,
                SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) as blocked,
                COUNT(*) as total
            FROM test_results
            WHERE created_at >= ?
            GROUP BY week
            ORDER BY week
        """, (cutoff,))
        
        return [dict(row) for row in cursor.fetchall()]


def get_failure_hotspots(days: int = 30, limit: int = 10) -> list:
    """Find tests/scenarios/stories with most failures."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute("""
            SELECT 
                test_name,
                scenario_id,
                story_id,
                COUNT(*) as total_runs,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failures,
                ROUND(
                    CAST(SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS FLOAT) / 
                    COUNT(*) * 100, 1
                ) as failure_rate,
                GROUP_CONCAT(DISTINCT error_message) as error_messages
            FROM test_results
            WHERE created_at >= ?
            GROUP BY test_name
            HAVING failures > 0
            ORDER BY failures DESC, failure_rate DESC
            LIMIT ?
        """, (cutoff, limit))
        
        return [dict(row) for row in cursor.fetchall()]


def get_story_stats(days: int = 30) -> list:
    """Get aggregated stats per story."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute("""
            SELECT 
                story_id,
                COUNT(DISTINCT test_name) as unique_tests,
                COUNT(*) as total_runs,
                SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                ROUND(
                    CAST(SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) AS FLOAT) / 
                    COUNT(*) * 100, 1
                ) as pass_rate,
                ROUND(AVG(duration_seconds), 2) as avg_duration
            FROM test_results
            WHERE created_at >= ? AND story_id IS NOT NULL
            GROUP BY story_id
            ORDER BY story_id
        """, (cutoff,))
        
        return [dict(row) for row in cursor.fetchall()]


# ============ Summary Stats ============

def get_summary_stats(days: int = 30) -> dict:
    """Get summary statistics for the dashboard."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        # Execution counts
        cursor.execute("""
            SELECT 
                COUNT(*) as total_runs,
                SUM(passed) as total_passed,
                SUM(failed) as total_failed,
                SUM(skipped) as total_skipped,
                ROUND(AVG(duration_seconds), 2) as avg_duration
            FROM executions
            WHERE started_at >= ? AND status = 'complete'
        """, (cutoff,))
        exec_row = cursor.fetchone()
        
        # Test result counts
        cursor.execute("""
            SELECT 
                COUNT(*) as total_tests_run,
                COUNT(DISTINCT test_name) as unique_tests,
                COUNT(DISTINCT scenario_id) as unique_scenarios,
                COUNT(DISTINCT story_id) as unique_stories
            FROM test_results
            WHERE created_at >= ?
        """, (cutoff,))
        test_row = cursor.fetchone()
        
        # Flaky test count
        flaky = get_flaky_tests(min_runs=2, days=days)
        
        return {
            "period_days": days,
            "executions": {
                "total_runs": exec_row["total_runs"] or 0,
                "total_passed": exec_row["total_passed"] or 0,
                "total_failed": exec_row["total_failed"] or 0,
                "total_skipped": exec_row["total_skipped"] or 0,
                "avg_duration": exec_row["avg_duration"] or 0
            },
            "tests": {
                "total_runs": test_row["total_tests_run"] or 0,
                "unique_tests": test_row["unique_tests"] or 0,
                "unique_scenarios": test_row["unique_scenarios"] or 0,
                "unique_stories": test_row["unique_stories"] or 0
            },
            "flaky_count": len(flaky),
            "flaky_tests": flaky[:5]  # Top 5 flaky tests
        }


# ============ Failure Analysis CRUD ============

def create_failure_analysis(
    test_result_id: int,
    execution_id: str,
    failure_type: str,
    severity: str,
    error_message: str,
    stack_trace: str = None,
    screenshot_path: str = None,
    page_url: str = None,
    selector_used: str = None
) -> str:
    """Create a failure analysis record."""
    import uuid
    analysis_id = str(uuid.uuid4())[:8]
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO failure_analyses (
                id, test_result_id, execution_id, created_at,
                failure_type, severity, error_message, stack_trace,
                screenshot_path, page_url, selector_used
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            analysis_id, test_result_id, execution_id,
            datetime.utcnow().isoformat(),
            failure_type, severity, error_message, stack_trace,
            screenshot_path, page_url, selector_used
        ))
    
    return analysis_id


def get_failure_analysis(analysis_id: str) -> Optional[dict]:
    """Get a specific failure analysis."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT fa.*, tr.test_name, tr.test_file, tr.scenario_id, tr.story_id
            FROM failure_analyses fa
            JOIN test_results tr ON fa.test_result_id = tr.id
            WHERE fa.id = ?
        """, (analysis_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_failure_by_test_result(test_result_id: int) -> Optional[dict]:
    """Get failure analysis for a test result."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM failure_analyses WHERE test_result_id = ?
        """, (test_result_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_failures(
    status: str = None,
    failure_type: str = None,
    days: int = 30,
    limit: int = 50,
    offset: int = 0
) -> dict:
    """Get paginated failure analyses with optional filters."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        where_clauses = ["fa.created_at >= ?"]
        params = [cutoff]
        
        if status:
            where_clauses.append("fa.resolution_status = ?")
            params.append(status)
        
        if failure_type:
            where_clauses.append("fa.failure_type = ?")
            params.append(failure_type)
        
        where_sql = " AND ".join(where_clauses)
        
        # Get total count
        cursor.execute(f"""
            SELECT COUNT(*) FROM failure_analyses fa WHERE {where_sql}
        """, params)
        total = cursor.fetchone()[0]
        
        # Get paginated results
        cursor.execute(f"""
            SELECT fa.*, tr.test_name, tr.test_file, tr.scenario_id, tr.story_id
            FROM failure_analyses fa
            JOIN test_results tr ON fa.test_result_id = tr.id
            WHERE {where_sql}
            ORDER BY fa.created_at DESC
            LIMIT ? OFFSET ?
        """, params + [limit, offset])
        
        failures = [dict(row) for row in cursor.fetchall()]
        
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "failures": failures
        }


def update_failure_analysis(
    analysis_id: str,
    root_cause: str = None,
    affected_component: str = None,
    suggested_fix: str = None,
    suggested_app_fix: str = None,
    confidence: float = None
) -> bool:
    """Update failure analysis with AI-generated insights."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if root_cause is not None:
            updates.append("root_cause = ?")
            params.append(root_cause)
        if affected_component is not None:
            updates.append("affected_component = ?")
            params.append(affected_component)
        if suggested_fix is not None:
            updates.append("suggested_fix = ?")
            params.append(suggested_fix)
        if suggested_app_fix is not None:
            updates.append("suggested_app_fix = ?")
            params.append(suggested_app_fix)
        if confidence is not None:
            updates.append("confidence = ?")
            params.append(confidence)
        
        if not updates:
            return False
        
        params.append(analysis_id)
        cursor.execute(f"""
            UPDATE failure_analyses SET {', '.join(updates)} WHERE id = ?
        """, params)
        
        return cursor.rowcount > 0


def resolve_failure(
    analysis_id: str,
    resolution_status: str,
    resolution_notes: str = None,
    resolved_by: str = "user"
) -> bool:
    """Mark a failure as resolved."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE failure_analyses 
            SET resolution_status = ?, resolution_notes = ?, 
                resolved_at = ?, resolved_by = ?
            WHERE id = ?
        """, (
            resolution_status, resolution_notes,
            datetime.utcnow().isoformat(), resolved_by,
            analysis_id
        ))
        return cursor.rowcount > 0


def get_open_failures_count() -> int:
    """Get count of open (unresolved) failures."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM failure_analyses WHERE resolution_status = 'open'
        """)
        return cursor.fetchone()[0]


# ============ Failure Patterns ============

def upsert_failure_pattern(
    pattern_name: str,
    pattern_type: str,
    affected_tests: list,
    affected_stories: list,
    common_error: str,
    suggested_action: str = None
) -> str:
    """Create or update a failure pattern."""
    import uuid
    import json
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Check if pattern exists
        cursor.execute("""
            SELECT id, occurrence_count FROM failure_patterns WHERE pattern_name = ?
        """, (pattern_name,))
        existing = cursor.fetchone()
        
        now = datetime.utcnow().isoformat()
        
        if existing:
            # Update existing pattern
            cursor.execute("""
                UPDATE failure_patterns SET
                    last_seen = ?,
                    occurrence_count = occurrence_count + 1,
                    affected_tests = ?,
                    affected_stories = ?,
                    common_error = ?,
                    suggested_action = COALESCE(?, suggested_action)
                WHERE id = ?
            """, (
                now, json.dumps(affected_tests), json.dumps(affected_stories),
                common_error, suggested_action, existing["id"]
            ))
            return existing["id"]
        else:
            # Create new pattern
            pattern_id = str(uuid.uuid4())[:8]
            cursor.execute("""
                INSERT INTO failure_patterns (
                    id, pattern_name, pattern_type, first_seen, last_seen,
                    occurrence_count, affected_tests, affected_stories,
                    common_error, suggested_action
                ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
            """, (
                pattern_id, pattern_name, pattern_type, now, now,
                json.dumps(affected_tests), json.dumps(affected_stories),
                common_error, suggested_action
            ))
            return pattern_id


def get_failure_patterns(status: str = "active", limit: int = 20) -> list:
    """Get failure patterns."""
    import json
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM failure_patterns 
            WHERE status = ?
            ORDER BY occurrence_count DESC, last_seen DESC
            LIMIT ?
        """, (status, limit))
        
        patterns = []
        for row in cursor.fetchall():
            p = dict(row)
            p["affected_tests"] = json.loads(p["affected_tests"]) if p["affected_tests"] else []
            p["affected_stories"] = json.loads(p["affected_stories"]) if p["affected_stories"] else []
            patterns.append(p)
        
        return patterns


# Initialize database on import
init_database()
