# US-005: Newsletter Subscription

## User Story
**As a** website visitor  
**I want to** subscribe to the foundation's newsletter  
**So that** I can receive updates about their work and events

## Target Application
- **URL:** https://foundationnorciliafanfan.org (footer on all pages)
- **Type:** Nonprofit foundation website

## Acceptance Criteria

### AC-005-1: Newsletter form visible in footer
**Given** I am on any page of the website  
**When** I scroll to the footer  
**Then** I should see a newsletter signup section  
**And** I should see an email input field and Subscribe button

### AC-005-2: Valid email submission
**Given** I am viewing the newsletter signup form  
**When** I enter a valid email address and click Subscribe  
**Then** I should see a success message  
**And** the form should indicate successful subscription

### AC-005-3: Invalid email validation
**Given** I am viewing the newsletter signup form  
**When** I enter an invalid email (e.g., "notanemail") and click Subscribe  
**Then** I should see a validation error  
**And** the form should not submit

### AC-005-4: Empty email validation
**Given** I am viewing the newsletter signup form  
**When** I click Subscribe without entering an email  
**Then** I should see a validation error indicating email is required

### AC-005-5: Newsletter form appears on multiple pages
**Given** I navigate to different pages (Home, About, Contact, etc.)  
**When** I scroll to the footer  
**Then** the newsletter signup form should be present on each page

## UI Elements

### Newsletter Form
| Element | Selector | Description |
|---------|----------|-------------|
| Email Input | `input#newsletter-email` | Email address field |
| Subscribe Button | `button[type="submit"]` | Submit subscription |
| Container | Footer section | "Stay Connected" area |

### Form States
- Default: Empty input, enabled button
- Valid input: Email format accepted
- Error: Validation message displayed
- Success: Confirmation message

## Test Data

### Valid Emails
| Email | Expected Result |
|-------|-----------------|
| test@example.com | Success |
| user.name@domain.org | Success |
| newsletter+test@gmail.com | Success |

### Invalid Emails
| Email | Expected Error |
|-------|----------------|
| (empty) | Email required |
| notanemail | Invalid email format |
| @nodomain | Invalid email format |
| spaces in@email.com | Invalid email format |

## Priority
**Medium** — Newsletter builds community engagement

## Component
Newsletter / Footer

## Notes
- Newsletter form appears in footer across all pages — test consistency
- May integrate with email service (Mailchimp, ConvertKit, etc.)
- Consider testing duplicate subscription (same email twice)
- Check for GDPR/consent messaging if applicable
