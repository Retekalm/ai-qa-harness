"""
Evaluation Service.

Wraps the existing evaluator.py to provide evaluation results.
"""

import json
import subprocess
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, asdict


@dataclass
class CoverageResult:
    """Coverage result for a single AC."""
    ac_id: str
    required_scenarios: int
    actual_scenarios: int
    covered: bool
    scenario_ids: List[str]


@dataclass
class EvaluationResult:
    """Evaluation result for a single story."""
    story_id: str
    coverage_score: float
    completeness_score: float
    bonus_score: float
    total_score: float
    grade: str
    passed: bool
    recommendations: List[str]
    coverage_results: List[CoverageResult] = None
    timestamp: str = ""
    
    def to_dict(self):
        d = asdict(self)
        if self.coverage_results:
            d['coverage_results'] = [asdict(cr) for cr in self.coverage_results]
        return d


@dataclass
class EvaluationSummary:
    """Summary of all evaluations."""
    total_stories: int
    passed_stories: int
    average_score: float
    pass_rate: float
    grades: dict  # grade -> count
    results: List[EvaluationResult]
    
    def to_dict(self):
        return {
            "total_stories": self.total_stories,
            "passed_stories": self.passed_stories,
            "average_score": round(self.average_score, 1),
            "pass_rate": round(self.pass_rate, 1),
            "grades": self.grades,
            "results": [r.to_dict() for r in self.results]
        }


class EvalService:
    """Service for running and retrieving evaluations."""
    
    def __init__(self, project_root: Path, evaluation_results_dir: Path, venv_python: Path = None):
        self.project_root = project_root
        self.evaluation_results_dir = evaluation_results_dir
        self.venv_python = venv_python or (project_root / ".venv" / "bin" / "python")
    
    def get_evaluations(self) -> EvaluationSummary:
        """Get cached evaluation results for all stories."""
        results = self._load_cached_results()
        
        if not results:
            return EvaluationSummary(
                total_stories=0,
                passed_stories=0,
                average_score=0.0,
                pass_rate=0.0,
                grades={},
                results=[]
            )
        
        # Calculate summary
        total = len(results)
        passed = sum(1 for r in results if r.passed)
        avg_score = sum(r.total_score for r in results) / total if total > 0 else 0
        pass_rate = (passed / total * 100) if total > 0 else 0
        
        grades = {}
        for r in results:
            grades[r.grade] = grades.get(r.grade, 0) + 1
        
        return EvaluationSummary(
            total_stories=total,
            passed_stories=passed,
            average_score=avg_score,
            pass_rate=pass_rate,
            grades=grades,
            results=results
        )
    
    def run_evaluation(self) -> EvaluationSummary:
        """Re-run evaluation and return results."""
        # Run the evaluation script
        cmd = [
            str(self.venv_python),
            "src/evaluation/run_all.py",
            "."
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=120,
                env={"PYTHONPATH": "", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"Evaluation failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            raise RuntimeError("Evaluation timed out after 120 seconds")
        except FileNotFoundError as e:
            raise RuntimeError(f"Python interpreter not found: {e}")
        
        # Reload and return results
        return self.get_evaluations()
    
    def _load_cached_results(self) -> List[EvaluationResult]:
        """Load evaluation results from JSON cache."""
        results_file = self.evaluation_results_dir / "full-evaluation.json"
        
        if not results_file.exists():
            return []
        
        try:
            data = json.loads(results_file.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            return []
        
        results = []
        for story_id, eval_data in data.items():
            # Parse coverage results if present
            coverage_results = []
            for cr in eval_data.get("coverage_results", []):
                coverage_results.append(CoverageResult(
                    ac_id=cr.get("ac_id", ""),
                    required_scenarios=cr.get("required_scenarios", 0),
                    actual_scenarios=cr.get("actual_scenarios", 0),
                    covered=cr.get("covered", False),
                    scenario_ids=cr.get("scenario_ids", [])
                ))
            
            results.append(EvaluationResult(
                story_id=eval_data.get("story_id", story_id),
                coverage_score=eval_data.get("coverage_score", 0),
                completeness_score=eval_data.get("completeness_score", 0),
                bonus_score=eval_data.get("bonus_score", 0),
                total_score=eval_data.get("total_score", 0),
                grade=eval_data.get("grade", "unknown"),
                passed=eval_data.get("passed", False),
                recommendations=eval_data.get("recommendations", []),
                coverage_results=coverage_results if coverage_results else None,
                timestamp=eval_data.get("timestamp", "")
            ))
        
        return sorted(results, key=lambda r: r.story_id)
