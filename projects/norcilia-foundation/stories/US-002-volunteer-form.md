# US-002: Volunteer Application Form

## User Story
**As a** potential volunteer  
**I want to** submit my information through the volunteer application form  
**So that** the foundation can contact me about volunteer opportunities

## Target Application
- **URL:** https://foundationnorciliafanfan.org/get-involved
- **Type:** Nonprofit foundation website

## Acceptance Criteria

### AC-002-1: Successful volunteer application submission
**Given** I am on the Get Involved page  
**When** I fill in my details and select at least one interest area  
**And** I click the submit button  
**Then** I should see a success confirmation  
**And** the form should indicate my application was received

### AC-002-2: Interest area checkbox selection
**Given** I am on the Get Involved page  
**When** I view the interest areas section  
**Then** I should see multiple checkbox options for different volunteer areas  
**And** I should be able to select multiple interests

### AC-002-3: Form validation - required fields
**Given** I am on the Get Involved page  
**When** I attempt to submit without filling required fields  
**Then** I should see appropriate validation messages

### AC-002-4: Location field accepts various formats
**Given** I am on the Get Involved page  
**When** I enter my location  
**Then** it should accept formats like "City, State" or "City, Country"

### AC-002-5: Availability textarea accepts free text
**Given** I am on the Get Involved page  
**When** I describe my availability  
**Then** I should be able to enter multiple lines of text describing my schedule

## UI Elements

### Form Fields
| Field | Selector | Type | Placeholder |
|-------|----------|------|-------------|
| Full Name | `input[name="name"]` | text | Jane Doe |
| Email | `input[name="email"]` | email | jane@example.com |
| Phone | `input[name="phone"]` | text | (555) 123-4567 |
| Location | `input[name="location"]` | text | Miami, FL |
| Interest Areas | `input[type="checkbox"]` (8) | checkbox | - |
| Availability | `textarea[name="availability"]` | textarea | E.g., 5 hours per week... |
| Skills/Background | `textarea[name="skills"]` | textarea | Tell us about your background. |
| Motivation | `textarea[name="message"]` | textarea | Share your motivation... |
| Website | `input[name="website"]` | text | (honeypot) |

### Interest Area Checkboxes (expected)
- Community Fairs & Markets
- Health & Wellness Services
- Education & Youth Programs
- Fundraising & Outreach
- Administrative Support
- Translation (English/Creole/French)
- Photography/Videography
- Other

## Test Data

### Valid Volunteer Application
| Field | Value |
|-------|-------|
| Name | Marie Test |
| Email | marie.test@example.com |
| Phone | (305) 555-0123 |
| Location | Miami, FL |
| Interests | Health & Wellness, Education & Youth |
| Availability | Available weekends, 10 hours per month |
| Skills | Healthcare background, fluent in Creole |
| Motivation | I want to give back to the Haitian community |

## Priority
**High** — Volunteer recruitment is key to foundation operations

## Component
Volunteer / Get Involved

## Notes
- Form has 8 interest checkboxes — verify all are interactive
- Multiple textareas for detailed volunteer information
- Honeypot field should remain empty in tests
