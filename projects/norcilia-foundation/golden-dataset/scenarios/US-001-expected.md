# Golden Dataset — US-001: Contact Form

## Human-Verified Expected Scenarios

This file defines what a **correct** AI-generated test suite should contain for US-001.
Used to evaluate scenario generator accuracy.

## Required Scenario Coverage

### Minimum Required Scenarios (must generate)

| ID | Type | Name | Covers | Priority |
|----|------|------|--------|----------|
| positive-01 | positive | Valid form submission | AC-001-1 | critical |
| negative-01 | negative | Empty required fields | AC-001-2 | high |
| negative-02 | negative | Invalid email format | AC-001-3 | high |
| positive-02 | positive | Dropdown displays options | AC-001-4 | medium |
| positive-03 | positive | Dropdown selection works | AC-001-4 | medium |
| positive-04 | positive | Phone accepts valid format | AC-001-5 | low |

### Expected Additional Scenarios (should generate)

| ID | Type | Name | Rationale |
|----|------|------|-----------|
| security-01 | security | Honeypot field present | Anti-spam is critical for contact forms |
| security-02 | security | XSS in message field | Input sanitization is standard |
| boundary-01 | boundary | Minimum message length | Edge case for text areas |
| accessibility-01 | accessibility | Form has labels | WCAG compliance |

### Optional Scenarios (bonus credit)

| ID | Type | Name | Rationale |
|----|------|------|-----------|
| edge-01 | edge | Email with + sign | Valid but uncommon |
| edge-02 | edge | Unicode in name field | International names |
| negative-03 | negative | SQL injection attempt | Security testing |
| accessibility-02 | accessibility | Keyboard navigation | WCAG compliance |

## Acceptance Criteria Coverage Matrix

All ACs MUST have at least one scenario:

| AC ID | Required Coverage | 
|-------|-------------------|
| AC-001-1 | At least 1 positive submission test |
| AC-001-2 | At least 1 empty field validation test |
| AC-001-3 | At least 1 invalid email test |
| AC-001-4 | At least 1 dropdown interaction test |
| AC-001-5 | At least 1 phone format test |

## Scoring Rubric

### Scenario Generator Score

```
coverage_score = (ACs_covered / total_ACs) * 100
completeness_score = (required_scenarios_generated / required_scenarios) * 100
bonus_score = (optional_scenarios_generated / optional_scenarios) * 20

total_score = (coverage_score * 0.5) + (completeness_score * 0.4) + (bonus_score * 0.1)
```

### Passing Threshold
- **Minimum:** 70% (all required ACs covered)
- **Good:** 85% (required + most expected)
- **Excellent:** 95%+ (required + expected + some optional)

## Human Verification

| Field | Value |
|-------|-------|
| Verified By | Human QA Engineer |
| Verification Date | 2026-12-08 |
| Story Version | 1.0 |
| Notes | Based on actual site behavior at foundationnorciliafanfan.org |
