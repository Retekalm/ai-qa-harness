# AI-QA Harness — Architecture Deep Dive

> **Project Goal**: Build a Claude-powered test automation platform that generates, executes, and evaluates software tests from user stories.

> **Portfolio Objective**: Demonstrate AI Quality Engineering capabilities for the Claude Certified Developer – Foundations credential.

---

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           AI-QA HARNESS                                 │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐              │
│  │   INGESTION  │───▶│  GENERATION  │───▶│   REVIEW     │              │
│  │              │    │              │    │   (Human)    │              │
│  │ User Story   │    │ Claude AI    │    │              │              │
│  │ Parser       │    │ Test Designer│    │ Approve/Edit │              │
│  └──────────────┘    └──────────────┘    └──────┬───────┘              │
│                                                  │                      │
│                                                  ▼                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐              │
│  │   REPORTING  │◀───│   ANALYSIS   │◀───│  EXECUTION   │              │
│  │              │    │              │    │              │              │
│  │ QA Summary   │    │ Claude AI    │    │ Playwright   │              │
│  │ Metrics      │    │ Failure      │    │ + NUnit/     │              │
│  │ Azure DevOps │    │ Analyzer     │    │ pytest       │              │
│  └──────────────┘    └──────┬───────┘    └──────────────┘              │
│                             │                                           │
│                             ▼                                           │
│                      ┌──────────────┐                                   │
│                      │  EVALUATION  │                                   │
│                      │              │                                   │
│                      │ Golden       │                                   │
│                      │ Dataset      │                                   │
│                      │ Accuracy     │                                   │
│                      └──────────────┘                                   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Core Principle
> **Claude proposes; deterministic execution verifies.**
> 
> AI-generated tests are NEVER marked as "passed" without actual execution evidence.
> Claude cannot grade its own work without independent verification.

---

## 2. Deployment Modes

### Mode A: Hermes-Native Workflow (Phase 1)
```
User ──▶ Hermes Chat ──▶ AI-QA Skill ──▶ Results in Chat
                              │
                              ├── Reads user story from file
                              ├── Generates scenarios (I am Claude)
                              ├── Writes Playwright tests
                              ├── Executes via terminal
                              ├── Analyzes failures with vision
                              └── Reports back conversationally
```

**Advantages:**
- Zero external dependencies
- Immediate iteration
- Vision-based failure analysis (screenshots)
- Natural language interaction

### Mode B: Standalone CLI (Phase 2)
```
$ ai-qa-harness generate --story user-story.md --output tests/
$ ai-qa-harness run --tests tests/ --report report.json
$ ai-qa-harness analyze --results report.json --output analysis.md
```

**Requires:**
- Claude API key
- Python CLI application
- Can run in CI/CD without Hermes

### Mode C: Hybrid (Phase 3)
```
Hermes orchestrates ──▶ CLI tools execute ──▶ Results back to Hermes
```

---

## 3. Component Specifications

### 3.1 User Story Parser

**Input:** Markdown or plain text user story with acceptance criteria

**Output:** Structured JSON
```json
{
  "id": "US-001",
  "title": "User login with valid credentials",
  "as_a": "registered user",
  "i_want": "to log in with my email and password",
  "so_that": "I can access my account dashboard",
  "acceptance_criteria": [
    {
      "id": "AC-001-1",
      "given": "I am on the login page",
      "when": "I enter valid email and password and click Login",
      "then": "I should be redirected to the dashboard"
    },
    {
      "id": "AC-001-2", 
      "given": "I am on the login page",
      "when": "I enter invalid credentials and click Login",
      "then": "I should see an error message"
    }
  ],
  "metadata": {
    "priority": "high",
    "component": "authentication",
    "source_file": "user-stories/login.md"
  }
}
```

**Implementation Notes:**
- Accept multiple formats: Gherkin, free-form, structured markdown
- Extract implicit criteria (e.g., "login" implies testing invalid credentials)
- Validate completeness before proceeding

---

### 3.2 Test Scenario Generator

**Input:** Parsed user story JSON

**Output:** Test scenarios with coverage classification
```json
{
  "story_id": "US-001",
  "scenarios": [
    {
      "id": "TS-001-1",
      "type": "positive",
      "name": "Successful login with valid credentials",
      "preconditions": ["User exists in database", "User is not locked"],
      "steps": [
        {"action": "navigate", "target": "/login"},
        {"action": "fill", "selector": "#email", "value": "{{valid_email}}"},
        {"action": "fill", "selector": "#password", "value": "{{valid_password}}"},
        {"action": "click", "selector": "button[type=submit]"}
      ],
      "expected_outcome": {
        "url_contains": "/dashboard",
        "element_visible": ".welcome-message"
      },
      "coverage": ["AC-001-1"]
    },
    {
      "id": "TS-001-2",
      "type": "negative",
      "name": "Login fails with wrong password",
      "steps": [...],
      "expected_outcome": {
        "element_visible": ".error-message",
        "element_text_contains": ["invalid", "incorrect"]
      },
      "coverage": ["AC-001-2"]
    },
    {
      "id": "TS-001-3",
      "type": "boundary",
      "name": "Login with maximum length password",
      "steps": [...],
      "coverage": ["implicit"]
    },
    {
      "id": "TS-001-4",
      "type": "edge",
      "name": "Login with SQL injection attempt in email",
      "steps": [...],
      "coverage": ["security"]
    }
  ],
  "coverage_matrix": {
    "AC-001-1": ["TS-001-1"],
    "AC-001-2": ["TS-001-2", "TS-001-3"],
    "implicit": ["TS-001-3", "TS-001-4"]
  }
}
```

**Scenario Types Generated:**
| Type | Description |
|------|-------------|
| positive | Happy path, expected behavior |
| negative | Invalid input, error handling |
| boundary | Min/max values, length limits |
| edge | Unusual but valid cases |
| security | Injection, XSS, auth bypass attempts |
| accessibility | Screen reader, keyboard navigation |
| performance | Load time, concurrent users (flagged, not executed) |

**🎓 Certification Note (Prompt & Context Engineering, 11%):**
> This component teaches system prompt design. The prompt must:
> - Define scenario types clearly
> - Provide examples (few-shot)
> - Enforce output schema
> - Handle ambiguous requirements

---

### 3.3 Test Code Generator

**Input:** Test scenarios JSON + target framework

**Output:** Executable test code

```python
# Generated: tests/test_login.py
import pytest
from playwright.sync_api import Page, expect

class TestLogin:
    """
    Generated from: US-001 - User login with valid credentials
    Generated by: AI-QA Harness v0.1
    Reviewed: PENDING
    """
    
    @pytest.fixture(autouse=True)
    def setup(self, page: Page):
        self.page = page
        
    def test_successful_login_with_valid_credentials(self):
        """TS-001-1: Positive test - Successful login"""
        # Arrange
        self.page.goto("/login")
        
        # Act
        self.page.fill("#email", "test@example.com")
        self.page.fill("#password", "ValidPass123!")
        self.page.click("button[type=submit]")
        
        # Assert
        expect(self.page).to_have_url_containing("/dashboard")
        expect(self.page.locator(".welcome-message")).to_be_visible()
        
    def test_login_fails_with_wrong_password(self):
        """TS-001-2: Negative test - Wrong password"""
        self.page.goto("/login")
        self.page.fill("#email", "test@example.com")
        self.page.fill("#password", "WrongPassword!")
        self.page.click("button[type=submit]")
        
        expect(self.page.locator(".error-message")).to_be_visible()
```

**Code Generation Rules:**
1. Always include docstrings linking back to scenario ID
2. Use Page Object Model for maintainability
3. Include `# REVIEW: AI-generated` comments on assertions
4. Never hardcode secrets — use fixtures/environment variables
5. Generate readable selectors; flag fragile ones

---

### 3.4 Test Executor

**Input:** Test files + configuration

**Output:** Execution results with artifacts

```json
{
  "execution_id": "run-20261208-143022",
  "timestamp": "2026-12-08T14:30:22Z",
  "results": [
    {
      "test_id": "test_successful_login_with_valid_credentials",
      "scenario_id": "TS-001-1",
      "status": "passed",
      "duration_ms": 2341,
      "artifacts": {
        "trace": "traces/TS-001-1-trace.zip",
        "screenshot_final": "screenshots/TS-001-1-final.png"
      }
    },
    {
      "test_id": "test_login_fails_with_wrong_password",
      "scenario_id": "TS-001-2",
      "status": "failed",
      "duration_ms": 1823,
      "error": {
        "type": "AssertionError",
        "message": "Locator('.error-message') expected to be visible",
        "line": 42
      },
      "artifacts": {
        "trace": "traces/TS-001-2-trace.zip",
        "screenshot_failure": "screenshots/TS-001-2-failure.png",
        "console_log": "logs/TS-001-2-console.txt"
      }
    }
  ],
  "summary": {
    "total": 4,
    "passed": 2,
    "failed": 1,
    "skipped": 1,
    "duration_total_ms": 8234
  }
}
```

**Execution Environment:**
- Playwright with tracing enabled
- Headless by default, headed for debugging
- Configurable base URL
- Timeout management
- Retry logic for flaky tests (max 2 retries)

---

### 3.5 Failure Analyzer

**Input:** Failed test results + artifacts (screenshots, traces, logs)

**Output:** Classified failure with recommendations

```json
{
  "test_id": "test_login_fails_with_wrong_password",
  "scenario_id": "TS-001-2",
  "classification": {
    "primary": "application_defect",
    "confidence": 0.85,
    "secondary_possibility": "test_defect"
  },
  "analysis": {
    "observation": "The error message element exists but has class 'error-hidden' instead of being visible",
    "evidence": [
      "Screenshot shows login form still displayed",
      "No network errors in console",
      "Element .error-message present in DOM but display:none"
    ],
    "root_cause_hypothesis": "Application may not be removing 'hidden' class on validation failure",
    "selector_valid": true
  },
  "recommendations": [
    {
      "type": "investigate",
      "priority": "high",
      "action": "Check CSS rules for .error-message visibility toggle"
    },
    {
      "type": "test_improvement",
      "priority": "medium",  
      "action": "Consider waiting for error animation to complete"
    }
  ],
  "linked_artifacts": {
    "screenshot_annotated": "analysis/TS-001-2-annotated.png",
    "trace_summary": "analysis/TS-001-2-trace-summary.md"
  }
}
```

**Classification Categories:**
| Category | Description | Action |
|----------|-------------|--------|
| `application_defect` | Bug in the application under test | File defect |
| `test_defect` | Bug in the test code (wrong selector, bad assertion) | Fix test |
| `environment_issue` | Network, server, config problem | Retry/investigate infra |
| `flaky` | Intermittent failure, often timing-related | Add retry/wait logic |
| `inconclusive` | Cannot determine cause | Human review required |

**🎓 Certification Note (Applications & Integration, 33.1%):**
> This demonstrates multi-modal input (text + images). The analyzer:
> - Uses vision to examine screenshots
> - Correlates visual state with error messages
> - Structures output for downstream processing

---

### 3.6 Evaluation Engine

**Purpose:** Measure how well Claude's AI components perform

**What We Evaluate:**

| Component | Metric | How Measured |
|-----------|--------|--------------|
| Scenario Generator | Requirement Coverage | % of acceptance criteria with tests |
| Scenario Generator | Validity Rate | % of scenarios that compile and run |
| Scenario Generator | Completeness | Did it find obvious edge cases? |
| Test Code Generator | Syntax Correctness | Does code parse without errors? |
| Test Code Generator | Selector Accuracy | Do selectors find elements? |
| Failure Analyzer | Classification Accuracy | % correct vs human labels |
| Failure Analyzer | Root Cause Accuracy | Did it identify actual issue? |

**Golden Dataset Structure:**
```
test-data/
├── golden-dataset/
│   ├── user-stories/
│   │   ├── login.md
│   │   └── login.expected-scenarios.json  # Human-verified scenarios
│   ├── failures/
│   │   ├── case-001/
│   │   │   ├── screenshot.png
│   │   │   ├── error.txt
│   │   │   └── expected-classification.json
│   │   └── case-002/
│   │       └── ...
│   └── evaluation-results/
│       └── run-YYYYMMDD.json
```

**Evaluation Output:**
```json
{
  "evaluation_id": "eval-20261208",
  "components": {
    "scenario_generator": {
      "coverage_score": 0.92,
      "validity_score": 0.88,
      "completeness_score": 0.75,
      "notes": "Missed SQL injection edge case in 2/10 stories"
    },
    "failure_analyzer": {
      "classification_accuracy": 0.80,
      "root_cause_accuracy": 0.65,
      "confusion_matrix": {
        "application_defect": {"correct": 8, "misclassified_as": {"test_defect": 2}},
        "test_defect": {"correct": 5, "misclassified_as": {"inconclusive": 1}}
      }
    }
  },
  "overall_quality_score": 0.82,
  "trend": "+0.05 from previous run"
}
```

**🎓 Certification Note (Evaluation, Testing & Debugging, 2.6%):**
> While only 2.6% of the exam, this is YOUR differentiator as an SDET.
> Most developers skip evaluation. You're building an LLM quality gate.

---

### 3.7 Reporter

**Output Formats:**
1. **Console** — Real-time progress
2. **Markdown** — Human-readable summary
3. **JSON** — Machine-parseable
4. **Azure DevOps** — Work item integration (future)

**Sample Markdown Report:**
```markdown
# AI-QA Harness Report
**Run:** 2026-12-08 14:30:22  
**Story:** US-001 - User login with valid credentials

## Summary
| Metric | Value |
|--------|-------|
| Scenarios Generated | 6 |
| Tests Executed | 6 |
| Passed | 4 |
| Failed | 1 |
| Skipped | 1 |
| AI Classification Accuracy | 100% (1/1 failures correctly classified) |

## Coverage
✅ AC-001-1: Covered by TS-001-1 (PASSED)  
⚠️ AC-001-2: Covered by TS-001-2 (FAILED - application_defect)  

## Failures Requiring Attention

### TS-001-2: Login fails with wrong password
**Classification:** Application Defect (85% confidence)  
**Issue:** Error message element not becoming visible  
**Recommendation:** Investigate CSS toggle for `.error-message`  
**Screenshot:** [View](./screenshots/TS-001-2-failure.png)

## AI Performance
- Scenario generation found 4/5 expected edge cases
- One security scenario (CSRF) was missed
- Failure analysis correctly identified root cause
```

---

## 4. Data Flow

```
                    ┌──────────────────┐
                    │   User Story     │
                    │   (Markdown)     │
                    └────────┬─────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│                    HERMES / CLAUDE                        │
│  ┌─────────────────────────────────────────────────────┐ │
│  │                   SYSTEM PROMPT                      │ │
│  │  You are an AI QA Engineer. Given a user story,     │ │
│  │  generate comprehensive test scenarios...            │ │
│  └─────────────────────────────────────────────────────┘ │
│                          │                               │
│                          ▼                               │
│  ┌─────────────────────────────────────────────────────┐ │
│  │            STRUCTURED OUTPUT (JSON)                  │ │
│  │  - Scenarios with steps                              │ │
│  │  - Coverage mapping                                  │ │
│  │  - Risk assessment                                   │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   HUMAN REVIEW   │
                    │   (Approve/Edit) │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  PLAYWRIGHT +    │
                    │  PYTEST          │
                    │  (Deterministic) │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  RESULTS +       │
                    │  ARTIFACTS       │
                    └────────┬─────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│                    HERMES / CLAUDE                        │
│  ┌─────────────────────────────────────────────────────┐ │
│  │          FAILURE ANALYSIS PROMPT                     │ │
│  │  Given this test failure, screenshot, and trace,    │ │
│  │  classify the root cause...                          │ │
│  └─────────────────────────────────────────────────────┘ │
│                          │                               │
│                          ▼                               │
│  ┌─────────────────────────────────────────────────────┐ │
│  │          ANALYSIS OUTPUT (JSON)                      │ │
│  │  - Classification                                    │ │
│  │  - Evidence                                          │ │
│  │  - Recommendations                                   │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   EVALUATION     │
                    │   ENGINE         │
                    │   (Python)       │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   QA REPORT      │
                    └──────────────────┘
```

---

## 5. Technology Stack

### Hermes-Native Mode (Phase 1)

| Layer | Technology | Rationale |
|-------|------------|-----------|
| AI Engine | Hermes (Claude) | Already integrated, no API setup |
| Test Framework | pytest + Playwright (Python) | No .NET SDK on system |
| Execution | Hermes terminal tool | Native integration |
| Vision Analysis | Hermes vision_analyze | Screenshot analysis built-in |
| File Management | Hermes read/write_file | Workspace persistence |
| Evaluation | Python scripts | Simple, runs in Hermes |

### Standalone CLI Mode (Phase 2)

| Layer | Technology | Rationale |
|-------|------------|-----------|
| AI Engine | Claude API (anthropic SDK) | Portable, works in CI |
| CLI Framework | Click or Typer | Python CLI standard |
| Test Framework | pytest + Playwright | Same as Phase 1 |
| Configuration | YAML + env vars | Flexible, secrets-safe |

### Dashboard Mode (Phase 1.5)

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Backend | FastAPI | Async, automatic OpenAPI docs |
| Frontend | Static HTML/JS | No build step, Tailwind via CDN |
| AI Engine | Hermes (Claude) | User comes to Hermes for AI tasks |
| Test Runner | pytest subprocess | PYTHONPATH="" isolates from Hermes |

---

## 5.1 REST API Specification

The dashboard backend exposes a REST API for test management and execution.

### Base URL
```
http://127.0.0.1:8000/api
```

### Endpoints

#### Stories

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| `GET` | `/stories` | List all user stories | `[{id, title, description, priority, ac_count, scenario_count, test_count}]` |
| `GET` | `/stories/{id}` | Get story details | `{id, title, user_story, target_url, acceptance_criteria[], ...}` |

#### Scenarios

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| `GET` | `/scenarios` | List all scenarios | `[{id, name, type, story_id, coverage, priority, status}]` |
| `GET` | `/scenarios?story={id}` | Filter by story | Filtered scenario list |
| `GET` | `/scenarios/counts` | Counts by type/story | `{total, by_story, by_type}` |
| `GET` | `/scenarios/{id}` | Get scenario details | Full scenario object |

#### Test Execution

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| `POST` | `/run` | Start test execution | `{execution_id, status: "running"}` |
| `POST` | `/run` + body | Run specific tests | `{stories?: [], scenarios?: []}` |
| `GET` | `/run/{id}` | Get execution status | `{status, progress, passed, failed, output}` |
| `GET` | `/run/latest` | Get most recent run | Same as above |
| `DELETE` | `/run/{id}` | Cancel execution | `{status: "cancelled"}` |

#### Evaluation

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| `GET` | `/evaluation` | Get cached results | `{total_stories, passed_stories, average_score, results[]}` |
| `POST` | `/evaluation/run` | Re-run evaluation | Same as above with fresh data |

#### System

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| `GET` | `/health` | Health check | `{status, version, timestamp, paths}` |

### Execution State Machine

```
                 POST /run
                     │
                     ▼
              ┌──────────┐
              │ PENDING  │
              └────┬─────┘
                   │ subprocess starts
                   ▼
              ┌──────────┐    DELETE /run/{id}    ┌───────────┐
              │ RUNNING  │───────────────────────▶│ CANCELLED │
              └────┬─────┘                        └───────────┘
                   │
         ┌─────────┴─────────┐
         │                   │
         ▼                   ▼
    ┌──────────┐       ┌──────────┐
    │ COMPLETE │       │  FAILED  │
    └──────────┘       └──────────┘
```

### Error Responses

| Status | Meaning | Example |
|--------|---------|---------|
| `404` | Resource not found | `{"detail": "Story US-999 not found"}` |
| `409` | Conflict | `{"detail": "Execution already in progress"}` |
| `500` | Server error | `{"detail": "pytest subprocess failed"}` |
| `501` | Not implemented | `{"detail": "Phase 3 endpoint"}` |

---

## 6. File Structure

```
ai-qa-harness/
├── README.md                    # Portfolio documentation
├── CLAUDE.md                    # Context for Claude/Hermes
├── pyproject.toml               # Python project config
├── .env.example                 # Required environment variables
│
├── src/
│   ├── __init__.py
│   ├── cli.py                   # CLI entry point (Phase 2)
│   │
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── parser.py            # User story parser
│   │   └── schemas.py           # Pydantic models
│   │
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── scenario_generator.py
│   │   ├── code_generator.py
│   │   └── prompts/
│   │       ├── scenario_system.md
│   │       └── code_system.md
│   │
│   ├── execution/
│   │   ├── __init__.py
│   │   ├── runner.py
│   │   └── config.py
│   │
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── failure_analyzer.py
│   │   └── prompts/
│   │       └── analysis_system.md
│   │
│   ├── evaluation/
│   │   ├── __init__.py
│   │   ├── evaluator.py
│   │   └── metrics.py
│   │
│   └── reporting/
│       ├── __init__.py
│       ├── reporter.py
│       └── templates/
│           ├── report.md.jinja
│           └── report.html.jinja
│
├── tests/                       # Tests for the harness itself
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── test-data/
│   ├── user-stories/            # Input stories
│   │   └── sample-login.md
│   ├── golden-dataset/          # Evaluation reference
│   │   ├── scenarios/
│   │   └── failures/
│   └── generated/               # AI-generated output (gitignored)
│
├── docs/
│   ├── ARCHITECTURE.md          # This document
│   ├── SETUP.md                 # Installation guide
│   ├── USAGE.md                 # User guide
│   └── CERTIFICATION-MAP.md     # CCDV-F domain mapping
│
└── .github/
    └── workflows/
        └── ci.yml               # GitHub Actions for portfolio
```

---

## 7. Certification Domain Mapping

| CCDV-F Domain | Weight | Project Components | Skills Demonstrated |
|---------------|--------|-------------------|---------------------|
| Applications & Integration | 33.1% | Claude API client, structured output handling | API auth, response parsing, error handling |
| Model Selection & Optimization | 16.8% | Token budgeting, caching strategy | When to use AI vs deterministic logic |
| Agents & Workflows | 14.7% | Multi-step pipeline orchestration | State management, tool coordination |
| Prompt & Context Engineering | 11% | All system prompts in `/prompts/` | Few-shot, schema enforcement, instructions |
| Tools & MCP | 10.6% | Test execution tools, file access | Tool definitions, MCP architecture |
| Security & Safety | 8.1% | Sandboxed execution, no hardcoded secrets | Prompt injection prevention |
| Claude Code | 3.1% | Development with Hermes | Workflow efficiency |
| Evaluation & Testing | 2.6% | Evaluation engine, golden datasets | LLM output quality measurement |

---

## 7.1 ISTQB Standards Compliance

This project aligns with two key ISTQB certifications and the full CTFL v4.0.1 syllabus (downloaded to `docs/ISTQB-CTFL-v4.0.1.pdf`).

### ISTQB CT-GenAI (Testing with Generative AI) v1.1

| CT-GenAI Chapter | Implementation | Status |
|------------------|----------------|--------|
| **Ch 1: GenAI Foundations** | Claude LLM via Hermes, understanding capabilities/limitations | ✅ Implemented |
| **Ch 2: Prompt Engineering** | System prompts in `src/generation/prompts/` and `src/analysis/prompts/` | ✅ Implemented |
| **Ch 2: Test Design with GenAI** | Scenario generation from user stories (Given/When/Then) | ✅ Implemented |
| **Ch 2: Test Implementation** | Playwright code generation from scenarios | ✅ Implemented |
| **Ch 3: Hallucination Mitigation** | Human review step, golden dataset evaluation | ✅ Implemented |
| **Ch 3: Reasoning Error Detection** | Evaluation engine compares generated vs expected | ✅ Implemented |
| **Ch 3: Data Privacy** | No PII in prompts, local execution, no data to external APIs | ✅ Implemented |
| **Ch 4: LLM-Powered Agents** | Hermes skill orchestrates multi-step workflow | ✅ Implemented |
| **Ch 5: GenAI Strategy** | Hermes-native → CLI → Hybrid adoption roadmap | ✅ Documented |

### ISTQB CTFL v4.0.1 Test Design Techniques (Chapter 4)

#### Black-Box Techniques (Specification-Based)

| Technique | Code | Implementation | Scenario Type | Location |
|-----------|------|----------------|---------------|----------|
| **Equivalence Partitioning** | EP | Divide inputs into valid/invalid classes | `positive`, `negative` | Scenario generator |
| **Boundary Value Analysis** | BVA | Test at min, max, min±1 | `boundary` | US-*-golden.json |
| **Decision Table Testing** | DT | Cover condition combinations | `decision_table` | User stories with multiple conditions |
| **State Transition Testing** | STT | Test valid/invalid UI state changes | `state_transition` | Navigation flow tests (US-003) |

#### Experience-Based Techniques

| Technique | Code | Implementation | Scenario Type | Location |
|-----------|------|----------------|---------------|----------|
| **Error Guessing** | EG | Anticipate defects (security, edge cases) | `security`, `edge` | XSS, injection tests |
| **Exploratory Testing** | ET | AI-driven scenario discovery | (implicit) | Scenario generation |
| **Checklist-Based Testing** | CBT | WCAG, usability standards | `accessibility`, `usability`, `checklist` | Checklist scenarios |

#### Test Types (Chapter 2.2.2)

| Test Type | Implementation | Scenario Type |
|-----------|----------------|---------------|
| **Functional Testing** | Verify requirements are met | `positive`, `negative` |
| **Non-Functional Testing** | Performance, accessibility, usability | `performance`, `accessibility`, `usability` |
| **Confirmation Testing** | Verify bug fixes | `confirmation` |
| **Regression Testing** | Verify no new defects | `regression` |

#### ISTQB Technique Codes in Scenarios

Each generated scenario includes a `technique` field with one of:
- `EP` — Equivalence Partitioning
- `BVA` — Boundary Value Analysis
- `DT` — Decision Table Testing
- `STT` — State Transition Testing
- `EG` — Error Guessing
- `ET` — Exploratory Testing
- `CBT` — Checklist-Based Testing

### Risk Mitigation (CT-GenAI Chapter 3)

| Risk | Mitigation | Implementation |
|------|------------|----------------|
| **Hallucinations** | Golden dataset comparison, never trust AI-only results | `src/evaluation/evaluator.py` |
| **Reasoning Errors** | Actual test execution validates AI claims | pytest subprocess |
| **Non-Determinism** | Temperature=0, structured output schemas | Pydantic models |
| **Data Privacy** | No external API calls in Hermes-native mode | Local execution |
| **Shadow AI Risk** | Documented strategy, explicit adoption phases | ARCHITECTURE.md |

### ISTQB Glossary Alignment

The following ISTQB-defined terms are used consistently:

| Term | ISTQB Definition | Our Usage |
|------|------------------|-----------|
| **Test Case** | Set of preconditions, inputs, actions, expected results | Playwright test functions |
| **Test Scenario** | Sequence of test cases or high-level test description | JSON scenario objects |
| **Acceptance Criteria** | Criteria a component must satisfy to be accepted | AC-XXX-X in user stories |
| **Test Basis** | Body of knowledge used as basis for test analysis | User stories |
| **Coverage** | Degree to which test basis is exercised | AC coverage in evaluation |
| **Defect** | Imperfection that causes the system to fail | Failure analysis reports |
| **Test Oracle** | Source to determine expected results | Golden datasets |
| **Testware** | Work products produced during testing | Scenarios, test code, reports |

---

## 8. Implementation Phases

### ✅ Completed Phases

#### Phase 1: Hermes-Native MVP
**Status:** ✅ Complete

- [x] Project structure (`~/Projects/ai-qa-harness/`)
- [x] 5 user stories for foundationnorciliafanfan.org
- [x] ISTQB-aligned scenario generator prompt
- [x] 50 AI-generated test scenarios
- [x] 52 Playwright tests (all passing)
- [x] Failure analysis prompt
- [x] Evaluation engine with golden datasets
- [x] 91.2% average evaluation score

**Deliverable:** Working end-to-end AI-powered test generation and execution

#### Phase 2: Dashboard Backend (Phases 1-3)
**Status:** ✅ Complete

- [x] FastAPI server skeleton (`src/server/`)
- [x] Story service — markdown parsing, AC extraction
- [x] Scenario service — JSON loading, filtering
- [x] Evaluation service — load/run evaluations
- [x] Test runner — subprocess pytest execution
- [x] All REST API endpoints verified working

**Deliverable:** Full backend API for dashboard

#### Phase 3: ISTQB Alignment
**Status:** ✅ Complete

- [x] Downloaded CTFL v4.0.1 syllabus (78 pages)
- [x] Mapped all black-box techniques (EP, BVA, DT, STT)
- [x] Mapped experience-based techniques (EG, ET, CBT)
- [x] Added CT-GenAI v1.1 compliance documentation
- [x] Updated scenario generator with ISTQB technique codes
- [x] Expanded scenario types to 13 ISTQB-aligned types

**Deliverable:** Industry-standard test methodology

---

### ⏳ Remaining Phases

#### Phase 4: Wire Dashboard
**Status:** ✅ Complete

- [x] Replace hardcoded data in `dashboard/index.html`
- [x] Fetch stories from `/api/stories`
- [x] Fetch scenarios from `/api/scenarios`
- [x] Fetch evaluation from `/api/evaluation`
- [x] Wire "Run Tests" button to `POST /api/run`
- [x] Poll `/api/run/{id}` for live progress
- [x] Display test results in UI

**Deliverable:** Fully functional dashboard with real data

#### Phase 5: Hermes Skill (~10 min)
**Goal:** Create skill for AI-powered workflows

- [ ] Create skill at `~/.hermes/skills/testing/ai-qa-harness/SKILL.md`
- [ ] Document scenario generation workflow
- [ ] Document failure analysis workflow
- [ ] Document evaluation workflow
- [ ] Add references for prompts and schemas

**Deliverable:** Reusable Hermes skill for AI-QA tasks

#### Phase 6: Portfolio Polish (~15 min)
**Goal:** GitHub-ready presentation

- [ ] Clean README with architecture diagram
- [ ] Screenshot of dashboard
- [ ] Demo commands in README
- [ ] License file (MIT)
- [ ] .gitignore for Python/venv
- [ ] GitHub repository setup

**Deliverable:** Public portfolio project for CCDV-F certification

---

## 9. Target Application

**Site:** https://foundationnorciliafanfan.org  
**Type:** Nonprofit foundation website (Norcilia Fanfan Foundation — Haiti)  
**Tech Stack:** React/Vite (SPA)

### Testable Features
| Feature | Page | Complexity |
|---------|------|------------|
| Contact Form | /contact | Medium — form validation, submission |
| Volunteer Form | /get-involved | High — 17 inputs, checkboxes |
| Navigation | All pages | Medium — responsive, mobile menu |
| Donation Selector | /donate | Low — UI only, payment not live |
| Newsletter Signup | Footer | Low — email validation |

### No Authentication Required
The site is public — no login needed, which simplifies test setup.

---

## 10. Open Design Questions

> Remaining decisions before implementation.

2. **Test Data Strategy**
   - How do we handle test accounts/data?
   - Synthetic data only? Database seeding?

3. **Selector Strategy**
   - Prefer data-testid attributes?
   - Handle apps without semantic selectors?

4. **Approval Workflow**
   - How granular should human review be?
   - Approve scenarios? Approve code? Both?

5. **Cost Management**
   - Budget for Claude API calls (Phase 2)?
   - Caching strategy for repeated analyses?

---

## 10. Success Criteria

### Technical
- [x] Generate valid test scenarios for 90%+ of user stories ✅ (100% — 5/5 stories)
- [x] Generated tests compile and run without modification 80%+ of time ✅ (100% — 52/52 pass)
- [x] Failure classification accuracy >75% against golden dataset ✅ (91.2% average)
- [x] Full pipeline runs in <5 minutes for a single story ✅ (~90s for all 52 tests)
- [x] REST API endpoints functional ✅ (all 9 endpoints working)
- [x] ISTQB standards compliance ✅ (CTFL v4.0.1 + CT-GenAI v1.1)

### Portfolio
- [ ] Clean, documented GitHub repository
- [ ] Architecture diagram in README
- [ ] Screenshot of dashboard
- [ ] Demo commands documented
- [x] Evaluation metrics published ✅ (91.2% in reports/)

### Certification
- [x] All 8 CCDV-F domains represented in project ✅ (see Section 7)
- [ ] Can explain each component's certification relevance
- [ ] Pass CCDV-F exam

---

*Document Version: 1.0*  
*Created: 2026-12-08*  
*Last Updated: 2026-12-08*  
*Status: Implementation Complete — Dashboard Wiring Pending*
