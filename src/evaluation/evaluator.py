"""
AI-QA Harness — Evaluation Engine

Compares AI-generated test scenarios against human-verified golden datasets
to measure and track AI accuracy over time.
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field, asdict


@dataclass
class ScenarioMatch:
    """Result of matching a generated scenario to a golden requirement."""
    golden_id: str
    generated_id: str
    matched: bool
    match_type: str  # 'name', 'coverage', 'type'
    confidence: float
    notes: str = ""


@dataclass
class CoverageResult:
    """Coverage analysis for a single acceptance criterion."""
    ac_id: str
    required_scenarios: int
    actual_scenarios: int
    covered: bool
    scenario_ids: list = field(default_factory=list)


@dataclass
class EvaluationResult:
    """Complete evaluation results."""
    story_id: str
    timestamp: str
    
    # Scores
    coverage_score: float
    completeness_score: float
    bonus_score: float
    total_score: float
    
    # Thresholds
    passing_threshold: float
    passed: bool
    grade: str  # 'failing', 'passing', 'good', 'excellent'
    
    # Details
    coverage_results: list
    required_matches: list
    expected_matches: list
    optional_matches: list
    
    # Counts
    total_generated: int
    required_found: int
    required_total: int
    expected_found: int
    expected_total: int
    optional_found: int
    optional_total: int
    
    # Gaps
    missing_coverage: list
    recommendations: list


class ScenarioEvaluator:
    """Evaluates AI-generated scenarios against golden datasets."""
    
    def __init__(self, golden_path: str, generated_path: str):
        self.golden_path = Path(golden_path)
        self.generated_path = Path(generated_path)
        self.golden_data = None
        self.generated_data = None
    
    def load_data(self) -> bool:
        """Load golden and generated data files."""
        try:
            with open(self.golden_path) as f:
                self.golden_data = json.load(f)
            with open(self.generated_path) as f:
                self.generated_data = json.load(f)
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def _match_scenario_to_golden(self, scenario: dict, golden_req: dict) -> Optional[ScenarioMatch]:
        """Check if a generated scenario matches a golden requirement."""
        
        scenario_name = scenario.get('name', '').lower()
        scenario_type = scenario.get('type', '').lower()
        scenario_coverage = [c.lower() for c in scenario.get('coverage', [])]
        
        # Check type match
        if golden_req.get('type', '').lower() != scenario_type:
            return None
        
        # Check name pattern match
        name_pattern = golden_req.get('name_pattern', '')
        if name_pattern:
            if re.search(name_pattern, scenario_name, re.IGNORECASE):
                return ScenarioMatch(
                    golden_id=golden_req['id'],
                    generated_id=scenario['id'],
                    matched=True,
                    match_type='name',
                    confidence=0.9,
                    notes=f"Name '{scenario_name}' matches pattern '{name_pattern}'"
                )
        
        # Check coverage match
        must_cover = golden_req.get('must_cover', [])
        if must_cover:
            covered = [ac.lower() for ac in must_cover]
            if any(ac in scenario_coverage for ac in covered):
                return ScenarioMatch(
                    golden_id=golden_req['id'],
                    generated_id=scenario['id'],
                    matched=True,
                    match_type='coverage',
                    confidence=0.8,
                    notes=f"Coverage overlap: {must_cover}"
                )
        
        return None
    
    def evaluate_coverage(self) -> list[CoverageResult]:
        """Check if all acceptance criteria are covered."""
        results = []
        coverage_reqs = self.golden_data.get('coverage_requirements', {})
        scenarios = self.generated_data.get('scenarios', [])
        
        for ac_id, req in coverage_reqs.items():
            min_required = req.get('min_scenarios', 1)
            required_types = req.get('types', [])
            
            # Find scenarios covering this AC
            covering = []
            for s in scenarios:
                s_coverage = [c.upper() for c in s.get('coverage', [])]
                s_type = s.get('type', '').lower()
                
                if ac_id.upper() in s_coverage:
                    if not required_types or s_type in required_types:
                        covering.append(s['id'])
            
            results.append(CoverageResult(
                ac_id=ac_id,
                required_scenarios=min_required,
                actual_scenarios=len(covering),
                covered=len(covering) >= min_required,
                scenario_ids=covering
            ))
        
        return results
    
    def evaluate_scenarios(self) -> EvaluationResult:
        """Full evaluation comparing generated scenarios to golden dataset."""
        
        if not self.golden_data or not self.generated_data:
            raise ValueError("Data not loaded. Call load_data() first.")
        
        scenarios = self.generated_data.get('scenarios', [])
        scoring = self.golden_data.get('scoring', {})
        
        # Evaluate coverage
        coverage_results = self.evaluate_coverage()
        acs_covered = sum(1 for c in coverage_results if c.covered)
        total_acs = len(coverage_results)
        coverage_score = (acs_covered / total_acs * 100) if total_acs > 0 else 0
        
        # Match required scenarios
        required = self.golden_data.get('required_scenarios', [])
        required_matches = []
        required_found = 0
        
        for req in required:
            matched = False
            for scenario in scenarios:
                match = self._match_scenario_to_golden(scenario, req)
                if match:
                    required_matches.append(asdict(match))
                    required_found += 1
                    matched = True
                    break
            if not matched:
                required_matches.append({
                    'golden_id': req['id'],
                    'generated_id': None,
                    'matched': False,
                    'match_type': 'none',
                    'confidence': 0,
                    'notes': f"Missing required scenario: {req.get('name_pattern', req['id'])}"
                })
        
        completeness_score = (required_found / len(required) * 100) if required else 100
        
        # Match expected scenarios
        expected = self.golden_data.get('expected_scenarios', [])
        expected_matches = []
        expected_found = 0
        
        for exp in expected:
            for scenario in scenarios:
                match = self._match_scenario_to_golden(scenario, exp)
                if match:
                    expected_matches.append(asdict(match))
                    expected_found += 1
                    break
        
        # Match optional scenarios
        optional = self.golden_data.get('optional_scenarios', [])
        optional_matches = []
        optional_found = 0
        
        for opt in optional:
            for scenario in scenarios:
                match = self._match_scenario_to_golden(scenario, opt)
                if match:
                    optional_matches.append(asdict(match))
                    optional_found += 1
                    break
        
        bonus_score = (optional_found / len(optional) * 20) if optional else 0
        
        # Calculate total score
        cw = scoring.get('coverage_weight', 0.5)
        cmw = scoring.get('completeness_weight', 0.4)
        bw = scoring.get('bonus_weight', 0.1)
        
        total_score = (coverage_score * cw) + (completeness_score * cmw) + (bonus_score * bw)
        
        # Determine grade
        passing = scoring.get('passing_threshold', 70)
        good = scoring.get('good_threshold', 85)
        excellent = scoring.get('excellent_threshold', 95)
        
        if total_score >= excellent:
            grade = 'excellent'
        elif total_score >= good:
            grade = 'good'
        elif total_score >= passing:
            grade = 'passing'
        else:
            grade = 'failing'
        
        # Find gaps
        missing_coverage = [c.ac_id for c in coverage_results if not c.covered]
        
        # Generate recommendations
        recommendations = []
        if missing_coverage:
            recommendations.append(f"Add tests for uncovered ACs: {', '.join(missing_coverage)}")
        if required_found < len(required):
            missing_req = [m['golden_id'] for m in required_matches if not m['matched']]
            recommendations.append(f"Missing required scenarios: {', '.join(missing_req)}")
        if expected_found < len(expected):
            recommendations.append(f"Consider adding more expected scenario types (found {expected_found}/{len(expected)})")
        
        return EvaluationResult(
            story_id=self.golden_data.get('story_id', 'unknown'),
            timestamp=datetime.now().isoformat(),
            coverage_score=round(coverage_score, 2),
            completeness_score=round(completeness_score, 2),
            bonus_score=round(bonus_score, 2),
            total_score=round(total_score, 2),
            passing_threshold=passing,
            passed=total_score >= passing,
            grade=grade,
            coverage_results=[asdict(c) for c in coverage_results],
            required_matches=required_matches,
            expected_matches=expected_matches,
            optional_matches=optional_matches,
            total_generated=len(scenarios),
            required_found=required_found,
            required_total=len(required),
            expected_found=expected_found,
            expected_total=len(expected),
            optional_found=optional_found,
            optional_total=len(optional),
            missing_coverage=missing_coverage,
            recommendations=recommendations
        )


def evaluate_story(story_id: str, project_root: str = ".") -> EvaluationResult:
    """Convenience function to evaluate a single story."""
    root = Path(project_root)
    golden_path = root / f"test-data/golden-dataset/scenarios/{story_id}-golden.json"
    generated_path = root / f"test-data/generated/{story_id}-scenarios.json"
    
    evaluator = ScenarioEvaluator(str(golden_path), str(generated_path))
    if not evaluator.load_data():
        raise FileNotFoundError(f"Could not load data for {story_id}")
    
    return evaluator.evaluate_scenarios()


def print_evaluation_report(result: EvaluationResult):
    """Print a human-readable evaluation report."""
    print(f"\n{'='*60}")
    print(f"EVALUATION REPORT: {result.story_id}")
    print(f"{'='*60}")
    print(f"Timestamp: {result.timestamp}")
    print()
    
    # Score summary
    print(f"SCORES:")
    print(f"  Coverage:     {result.coverage_score:5.1f}% (weight: 50%)")
    print(f"  Completeness: {result.completeness_score:5.1f}% (weight: 40%)")
    print(f"  Bonus:        {result.bonus_score:5.1f}% (weight: 10%)")
    print(f"  ─────────────────────")
    print(f"  TOTAL:        {result.total_score:5.1f}%")
    print()
    
    # Grade
    grade_emoji = {'excellent': '🌟', 'good': '✅', 'passing': '👍', 'failing': '❌'}
    print(f"GRADE: {grade_emoji.get(result.grade, '')} {result.grade.upper()}")
    print(f"  Threshold: {result.passing_threshold}% | {'PASSED' if result.passed else 'FAILED'}")
    print()
    
    # Coverage details
    print(f"COVERAGE ({len([c for c in result.coverage_results if c['covered']])}/{len(result.coverage_results)} ACs):")
    for cov in result.coverage_results:
        status = "✅" if cov['covered'] else "❌"
        print(f"  {status} {cov['ac_id']}: {cov['actual_scenarios']}/{cov['required_scenarios']} scenarios")
    print()
    
    # Scenario matching
    print(f"SCENARIO MATCHING:")
    print(f"  Required: {result.required_found}/{result.required_total}")
    print(f"  Expected: {result.expected_found}/{result.expected_total}")
    print(f"  Optional: {result.optional_found}/{result.optional_total}")
    print(f"  Total generated: {result.total_generated}")
    print()
    
    # Recommendations
    if result.recommendations:
        print(f"RECOMMENDATIONS:")
        for rec in result.recommendations:
            print(f"  • {rec}")
    print()
    print(f"{'='*60}\n")


if __name__ == "__main__":
    import sys
    
    story_id = sys.argv[1] if len(sys.argv) > 1 else "US-001"
    project_root = sys.argv[2] if len(sys.argv) > 2 else "."
    
    try:
        result = evaluate_story(story_id, project_root)
        print_evaluation_report(result)
        
        # Save result
        output_path = Path(project_root) / f"test-data/golden-dataset/evaluation-results/{story_id}-eval.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(asdict(result), f, indent=2)
        print(f"Results saved to: {output_path}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
