# US-001: Contact Form Submission

## User Story
**As a** website visitor  
**I want to** submit a message through the contact form  
**So that** I can reach the Norcilia Fanfan Foundation with questions or inquiries

## Target Application
- **URL:** https://foundationnorciliafanfan.org/contact
- **Type:** Nonprofit foundation website
- **Framework:** React/Vite (based on DOM structure)

## Acceptance Criteria

### AC-001-1: Successful form submission with valid data
**Given** I am on the Contact page  
**When** I fill in all required fields with valid data and click "Send Message"  
**Then** I should see a success confirmation  
**And** the form should reset or show thank you message

### AC-001-2: Form validation - empty required fields
**Given** I am on the Contact page  
**When** I click "Send Message" without filling required fields  
**Then** I should see validation error messages  
**And** the form should not submit

### AC-001-3: Form validation - invalid email format
**Given** I am on the Contact page  
**When** I enter an invalid email format (e.g., "notanemail")  
**Then** I should see an email validation error  
**And** the form should not submit

### AC-001-4: Subject dropdown selection
**Given** I am on the Contact page  
**When** I click the Subject dropdown  
**Then** I should see options: General Inquiry, Volunteer, Donation, Partnership, Other
**And** I should be able to select any option

### AC-001-5: Phone field accepts valid formats
**Given** I am on the Contact page  
**When** I enter a phone number in various formats  
**Then** the form should accept standard formats like (555) 123-4567 or 555-123-4567

## UI Elements

### Form Fields
| Field | Selector | Type | Required | Placeholder |
|-------|----------|------|----------|-------------|
| Full Name | `input[name="name"]` | text | Yes | Jane Doe |
| Email | `input[name="email"]` | email | Yes | jane@example.com |
| Phone | `input[name="phone"]` | text | No | (555) 123-4567 |
| Subject | `button` (combobox) | dropdown | Yes | General Inquiry |
| Message | `textarea[name="message"]` | textarea | Yes | How can we help you? |
| Website | `input#contact-website` | text | No | (honeypot - should be empty) |
| Submit | `button[type="submit"]` | button | - | Send Message |

### Page Structure
- Header with logo and navigation
- Hero section with "Contact Us" heading
- "Send Us a Message" form card
- Footer with newsletter signup

## Test Data

### Valid Test Data
| Field | Value |
|-------|-------|
| Name | Test User |
| Email | testuser@example.com |
| Phone | (555) 123-4567 |
| Subject | General Inquiry |
| Message | This is a test message for QA purposes. |

### Invalid Test Data
| Scenario | Field | Value | Expected Error |
|----------|-------|-------|----------------|
| Empty name | Name | (empty) | Name is required |
| Invalid email | Email | notanemail | Valid email required |
| Empty message | Message | (empty) | Message is required |

## Priority
**High** — Contact form is primary communication channel

## Component
Contact / Communication

## Notes
- The "Website" field appears to be a honeypot for spam prevention — tests should leave it empty
- Newsletter signup form also exists in footer — separate user story
- Form likely submits to a serverless function or email service
