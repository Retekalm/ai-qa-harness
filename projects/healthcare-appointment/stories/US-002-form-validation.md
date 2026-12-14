# US-002: Booking Form Validation

## User Story
**As a** patient  
**I want to** be told clearly when my booking is incomplete  
**So that** I can fix it instead of thinking I am booked

## Target Application
- **URL:** http://localhost:3000/
- **Type:** Demo clinic scheduling app (Riverside Clinic)

## Acceptance Criteria

### AC-002-1: Submitting an empty form
**Given** I am on the booking page  
**When** I click "Book appointment" without filling anything  
**Then** the status message reads "Please complete all required fields before booking."  
**And** no confirmation number is shown

### AC-002-2: Missing one required field
**Given** I am on the booking page  
**When** I fill every required field except the time and click "Book appointment"  
**Then** I see the same "Please complete all required fields" message

### AC-002-3: Whitespace-only name
**Given** I am on the booking page  
**When** I enter only spaces as my name, fill the other required fields, and click "Book appointment"  
**Then** I do not get a confirmation

## Invalid Test Data
| Scenario | Field | Value | Expected |
|----------|-------|-------|----------|
| Empty form | all | (empty) | Please complete all required fields before booking. |
| No time | Time | (empty) | Please complete all required fields before booking. |
| Blank name | Full name | "   " | no confirmation shown |

## Priority
**High** — a silent failure here means a patient who thinks they are booked and isn't

## Component
Booking form / validation

## Notes
- Required fields: name, provider, date, time. Reason is optional.
- The hand-written baseline covers AC-002-1 only (`book-appointment.spec.ts`); AC-002-2 and AC-002-3 are where generated tests can add coverage.
