"""
AI-QA Harness — Pydantic schemas for structured data
"""

from typing import Optional
from pydantic import BaseModel, Field


# --- User Story Schemas ---

class AcceptanceCriterion(BaseModel):
    id: str
    given: str
    when: str
    then: str
    and_also: Optional[list[str]] = None


class UserStory(BaseModel):
    id: str
    title: str
    as_a: str
    i_want: str
    so_that: str
    target_url: str
    acceptance_criteria: list[AcceptanceCriterion]
    ui_elements: dict[str, str] = {}
    test_data: dict = {}
    priority: str = "medium"
    component: str = ""


# --- Scenario Schemas ---

class TestStep(BaseModel):
    action: str  # navigate, fill, click, wait, assert_*
    target: str  # selector or URL
    value: Optional[str] = None


class Assertion(BaseModel):
    type: str  # url_contains, element_visible, element_text, etc.
    target: str
    expected: Optional[str] = None


class ExpectedOutcome(BaseModel):
    type: str  # success, error, redirect, element_state
    description: str
    assertions: list[Assertion] = []


class TestData(BaseModel):
    description: str
    values: dict = {}


class TestScenario(BaseModel):
    """ISTQB CTFL v4.0 aligned test scenario"""
    id: str  # TS-{story_id}-{number}
    type: str  # positive, negative, boundary, edge, security, accessibility, 
               # performance, usability, state_transition, decision_table, 
               # checklist, regression, confirmation
    technique: Optional[str] = None  # ISTQB code: EP, BVA, DT, STT, EG, ET, CBT
    name: str
    description: str
    preconditions: list[str] = []
    steps: list[TestStep]
    expected_outcome: ExpectedOutcome
    test_data: Optional[TestData] = None
    coverage: list[str] = []  # AC IDs
    priority: str = "medium"  # critical, high, medium, low
    risk: str = ""


class ScenarioGenerationResult(BaseModel):
    story_id: str
    story_title: str
    target_url: str
    scenarios: list[TestScenario]
    coverage_matrix: dict[str, list[str]] = {}
    gaps: list[str] = []
    recommendations: list[str] = []


# --- Failure Analysis Schemas ---

class Classification(BaseModel):
    primary: str  # application_defect, test_defect, etc.
    confidence: float = Field(ge=0.0, le=1.0)
    secondary_possibility: Optional[str] = None


class SelectorAnalysis(BaseModel):
    selector_used: str = ""
    selector_valid: bool = True
    selector_issue: str = ""


class AnalysisDetail(BaseModel):
    error_summary: str
    observation: str
    evidence: list[str] = []
    root_cause_hypothesis: str
    selector_analysis: Optional[SelectorAnalysis] = None


class ScreenshotAnalysis(BaseModel):
    page_state: str
    expected_element_present: bool = False
    unexpected_elements: list[str] = []
    missing_elements: list[str] = []
    visual_anomalies: list[str] = []


class Recommendation(BaseModel):
    type: str  # fix_test, fix_app, investigate, etc.
    priority: str  # critical, high, medium, low
    action: str
    code_suggestion: Optional[str] = None


class DefectReport(BaseModel):
    should_file: bool = False
    severity: str = "minor"
    summary: str = ""
    description: str = ""
    steps_to_reproduce: list[str] = []


class FailureAnalysisResult(BaseModel):
    test_id: str
    scenario_id: str
    classification: Classification
    analysis: AnalysisDetail
    screenshot_analysis: Optional[ScreenshotAnalysis] = None
    recommendations: list[Recommendation] = []
    defect_report: Optional[DefectReport] = None
    additional_investigation_needed: list[str] = []


# --- Execution Result Schemas ---

class TestArtifacts(BaseModel):
    trace: Optional[str] = None
    screenshot_final: Optional[str] = None
    screenshot_failure: Optional[str] = None
    console_log: Optional[str] = None


class TestError(BaseModel):
    type: str
    message: str
    line: Optional[int] = None
    stack_trace: Optional[str] = None


class TestResult(BaseModel):
    test_id: str
    scenario_id: str
    status: str  # passed, failed, skipped, error
    duration_ms: int = 0
    error: Optional[TestError] = None
    artifacts: TestArtifacts = TestArtifacts()
    retry_count: int = 0


class ExecutionSummary(BaseModel):
    total: int
    passed: int
    failed: int
    skipped: int
    error: int = 0
    duration_total_ms: int


class ExecutionResult(BaseModel):
    execution_id: str
    timestamp: str
    story_id: str
    results: list[TestResult]
    summary: ExecutionSummary


# --- Evaluation Schemas ---

class ComponentScore(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    correct: int = 0
    total: int = 0
    notes: str = ""


class EvaluationResult(BaseModel):
    evaluation_id: str
    timestamp: str
    scenario_generator: Optional[ComponentScore] = None
    code_generator: Optional[ComponentScore] = None
    failure_analyzer: Optional[ComponentScore] = None
    overall_quality_score: float = 0.0
    trend: str = ""
