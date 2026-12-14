# US-003: Choose a Provider

## User Story
**As a** patient  
**I want to** pick from the clinic's providers by name and specialty  
**So that** I book with the right doctor

## Target Application
- **URL:** http://localhost:3000/
- **Type:** Demo clinic scheduling app (Riverside Clinic)

## Acceptance Criteria

### AC-003-1: Provider list is loaded
**Given** I open the booking page  
**Then** the Provider dropdown lists exactly these four options:  
Dr. Amara Okafor — Family Medicine; Dr. Luis Moreno — Cardiology; Dr. Priya Nair — Pediatrics; Dr. Grace Kim — Dermatology

### AC-003-2: The chosen provider carries into the confirmation
**Given** I am on the booking page  
**When** I choose "Dr. Priya Nair — Pediatrics", fill the other required fields, and book  
**Then** the confirmation message names Dr. Priya Nair — Pediatrics

### AC-003-3: Provider field is labelled
**Given** I am on the booking page  
**Then** the dropdown has the visible label "Provider" and can be reached with the keyboard

## Priority
**Medium**

## Component
Booking form / provider select

## Notes
- The list comes from `GET /api/providers`; the UI fills the dropdown after page load, so wait for the options rather than the page.
- No hand-written UI test covers this story yet: generated tests here are new coverage, not a comparison.
