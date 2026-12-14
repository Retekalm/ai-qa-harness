# US-001: Book an Appointment

## User Story
**As a** patient  
**I want to** book an appointment with a provider online  
**So that** I get a confirmed visit without calling the clinic

## Target Application
- **URL:** http://localhost:3000/
- **Type:** Demo clinic scheduling app (Riverside Clinic), served by `healthcare-appointment-qa` with `npm start`
- **Framework:** Express + plain HTML/JS

## Acceptance Criteria

### AC-001-1: Successful booking with all required fields
**Given** I am on the booking page  
**When** I enter my full name, choose a provider, pick a date and a time, and click "Book appointment"  
**Then** the status message reads "Appointment confirmed for {name} with {provider} on {date} at {time}. Confirmation #{id}."

### AC-001-2: Booking with the optional reason
**Given** I am on the booking page  
**When** I fill every required field, enter a reason for the visit, and click "Book appointment"  
**Then** I see the same confirmation message with a confirmation number

### AC-001-3: Confirmation is announced to assistive technology
**Given** I have just booked an appointment  
**Then** the confirmation appears in the element with `role="status"` and `aria-live="polite"`

## Test Data
| Field | Value |
|-------|-------|
| Full name | Jordan Test |
| Provider | Dr. Amara Okafor — Family Medicine |
| Date | a future date, YYYY-MM-DD |
| Time | 10:30 |
| Reason | Annual check-up |

## Priority
**High** — booking is the app's core flow

## Component
Booking form

## Notes
- Stable selectors exist: `data-testid` values `patient-name`, `provider`, `date`, `time`, `reason`, `submit`, `status`
- The hand-written baseline for this story is `healthcare-appointment-qa/tests/ui/book-appointment.spec.ts`
