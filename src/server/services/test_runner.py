"""
Test Runner Service.

Handles pytest execution as subprocess with status tracking.
Stores results in SQLite for historical analysis and learning.
"""

import re
import os
import signal
import threading
from pathlib import Path
from typing import Optional, List, Dict
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
import subprocess
import uuid

from . import db_service


class ExecutionStatus(Enum):
    """Test execution states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Execution:
    """Test execution state."""
    id: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    output: str = ""
    error: Optional[str] = None
    stories: Optional[List[str]] = None
    scenarios: Optional[List[str]] = None
    
    # Internal tracking (not serialized)
    _process: Optional[subprocess.Popen] = field(default=None, repr=False)
    _output_lines: List[str] = field(default_factory=list, repr=False)
    _test_results: List[Dict] = field(default_factory=list, repr=False)
    _trigger: str = field(default="manual", repr=False)
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "status": self.status.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "skipped": self.skipped,
            "output": self.output,
            "error": self.error,
            "stories": self.stories,
            "scenarios": self.scenarios,
            "progress": f"{self.passed + self.failed}/{self.total}" if self.total > 0 else "0/0"
        }


class TestRunner:
    """Service for running pytest and tracking executions."""
    
    def __init__(self, project_root: Path, venv_python: Path, tests_dir: Path):
        self.project_root = project_root
        self.venv_python = venv_python
        self.tests_dir = tests_dir
        self.executions: Dict[str, Execution] = {}
        self.current_execution: Optional[str] = None
        self._lock = threading.Lock()
    
    def start(
        self, 
        stories: Optional[List[str]] = None,
        scenarios: Optional[List[str]] = None
    ) -> Execution:
        """Start a new test execution. Returns Execution object."""
        with self._lock:
            # Check if already running
            if self.current_execution:
                current = self.executions.get(self.current_execution)
                if current and current.status == ExecutionStatus.RUNNING:
                    raise RuntimeError("Execution already in progress")
            
            # Create new execution
            exec_id = str(uuid.uuid4())[:8]
            execution = Execution(
                id=exec_id,
                status=ExecutionStatus.PENDING,
                started_at=datetime.now(),
                stories=stories,
                scenarios=scenarios
            )
            
            self.executions[exec_id] = execution
            self.current_execution = exec_id
        
        # Create SQLite record
        trigger = "manual"
        if stories:
            trigger = f"stories:{','.join(stories)}"
        execution._trigger = trigger
        db_service.create_execution(exec_id, trigger=trigger)
        
        # Build command
        cmd = self._build_pytest_command(stories, scenarios)
        
        # Start subprocess in background thread
        thread = threading.Thread(target=self._run_subprocess, args=(exec_id, cmd))
        thread.daemon = True
        thread.start()
        
        return execution
    
    def _run_subprocess(self, exec_id: str, cmd: List[str]):
        """Run pytest subprocess and capture output."""
        execution = self.executions[exec_id]
        execution.status = ExecutionStatus.RUNNING
        
        try:
            # Start process
            env = os.environ.copy()
            env["PYTHONPATH"] = ""  # Isolate from Hermes
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(self.project_root),
                env=env
            )
            execution._process = process
            
            # Read output line by line
            output_lines = []
            for line in iter(process.stdout.readline, ''):
                if not line:
                    break
                output_lines.append(line)
                execution._output_lines = output_lines
                execution.output = "".join(output_lines)
                
                # Parse progress from pytest output
                self._parse_progress(execution, line)
            
            # Wait for completion
            process.wait()
            
            execution.completed_at = datetime.now()
            execution.output = "".join(output_lines)
            
            # Parse final results
            self._parse_final_results(execution)
            
            if process.returncode == 0:
                execution.status = ExecutionStatus.COMPLETE
            else:
                execution.status = ExecutionStatus.FAILED
                if process.returncode != 1:  # 1 means test failures, other codes are errors
                    execution.error = f"pytest exited with code {process.returncode}"
            
            # Store results in SQLite (after status is set)
            self._store_results(execution)
                    
        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(e)
            execution.completed_at = datetime.now()
        
        finally:
            execution._process = None
    
    def _parse_progress(self, execution: Execution, line: str):
        """Parse a line of pytest output to update progress."""
        # Match lines like "test_file.py::test_name PASSED" or "test_file.py::test_name FAILED"
        test_match = re.match(r'([^\s]+\.py)::([^\s]+)\s+(PASSED|FAILED|SKIPPED|ERROR)', line)
        if test_match:
            test_file = test_match.group(1)
            test_name = test_match.group(2)
            status = test_match.group(3).lower()
            
            # Extract story and scenario IDs from test name
            story_id = None
            scenario_id = None
            if 'US' in test_file.upper():
                story_match = re.search(r'US(\d{3})', test_file.upper())
                if story_match:
                    story_id = f"US-{story_match.group(1)}"
            if 'TS' in test_name.upper():
                scenario_match = re.search(r'TS_(\d{3})_(\d{2})', test_name.upper())
                if scenario_match:
                    scenario_id = f"TS-{scenario_match.group(1)}-{scenario_match.group(2)}"
            
            # Store test result for later
            execution._test_results.append({
                'test_file': test_file,
                'test_name': test_name,
                'scenario_id': scenario_id,
                'story_id': story_id,
                'status': status,
                'error_message': None
            })
            
            # Update counters
            if status == 'passed':
                execution.passed += 1
            elif status == 'failed':
                execution.failed += 1
            elif status == 'skipped':
                execution.skipped += 1
            return
        
        # Legacy parsing for lines without full match
        if " PASSED" in line:
            execution.passed += 1
        elif " FAILED" in line:
            execution.failed += 1
        elif " SKIPPED" in line:
            execution.skipped += 1
        
        # Match collection line like "collected 52 items"
        match = re.search(r"collected (\d+) items?", line)
        if match:
            execution.total = int(match.group(1))
    
    def _parse_final_results(self, execution: Execution):
        """Parse final pytest summary line."""
        # Match summary like "52 passed in 101.39s"
        # or "50 passed, 2 failed in 95.23s"
        output = execution.output
        
        # Look for the summary line
        match = re.search(
            r"=+ ([\d\w\s,]+) in [\d.]+s =+",
            output
        )
        if match:
            summary = match.group(1)
            
            passed_match = re.search(r"(\d+) passed", summary)
            failed_match = re.search(r"(\d+) failed", summary)
            skipped_match = re.search(r"(\d+) skipped", summary)
            
            if passed_match:
                execution.passed = int(passed_match.group(1))
            if failed_match:
                execution.failed = int(failed_match.group(1))
            if skipped_match:
                execution.skipped = int(skipped_match.group(1))
            
            execution.total = execution.passed + execution.failed + execution.skipped
    
    def get_status(self, execution_id: str) -> Optional[Execution]:
        """Get current status of an execution."""
        return self.executions.get(execution_id)
    
    def get_latest(self) -> Optional[Execution]:
        """Get the most recent execution."""
        if not self.executions:
            return None
        
        # Return most recently started
        return max(self.executions.values(), key=lambda e: e.started_at)
    
    def cancel(self, execution_id: str) -> bool:
        """Cancel a running execution."""
        execution = self.executions.get(execution_id)
        if not execution:
            return False
        
        if execution.status != ExecutionStatus.RUNNING:
            return False
        
        if execution._process:
            try:
                # Send SIGTERM for graceful shutdown
                execution._process.terminate()
                # Give it a moment, then force kill if needed
                try:
                    execution._process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    execution._process.kill()
            except Exception:
                pass
        
        execution.status = ExecutionStatus.CANCELLED
        execution.completed_at = datetime.now()
        return True
    
    def _build_pytest_command(
        self,
        stories: Optional[List[str]] = None,
        scenarios: Optional[List[str]] = None
    ) -> List[str]:
        """Build the pytest command with appropriate filters."""
        cmd = [
            str(self.venv_python),
            "-m", "pytest",
            str(self.tests_dir),
            "-v",
            "--tb=short"
        ]
        
        # Filter by story (test files are named test_US001_*.py)
        if stories:
            # Build a pattern to match specific story test files
            story_patterns = []
            for story_id in stories:
                # US-001 -> US001
                normalized = story_id.replace("-", "")
                story_patterns.append(f"test_{normalized}*.py")
            
            # Use pytest's -k option for filtering
            # Actually, better to specify files directly
            cmd = [
                str(self.venv_python),
                "-m", "pytest",
                "-v",
                "--tb=short"
            ]
            for story_id in stories:
                normalized = story_id.replace("-", "")
                for test_file in self.tests_dir.glob(f"test_{normalized}*.py"):
                    cmd.append(str(test_file))
        
        return cmd
    
    def _store_results(self, execution: Execution):
        """Store execution results in SQLite for historical analysis."""
        try:
            # Calculate duration
            duration = None
            if execution.started_at and execution.completed_at:
                duration = (execution.completed_at - execution.started_at).total_seconds()
            
            # Update execution record
            db_service.update_execution(
                execution.id,
                total=execution.total,
                passed=execution.passed,
                failed=execution.failed,
                skipped=execution.skipped,
                duration_seconds=duration,
                status=execution.status.value,
                completed_at=execution.completed_at.isoformat() if execution.completed_at else None
            )
            
            # Store individual test results
            if execution._test_results:
                db_service.add_test_results_batch(execution.id, execution._test_results)
        except Exception as e:
            # Log but don't fail the execution
            print(f"Warning: Failed to store results in database: {e}")
