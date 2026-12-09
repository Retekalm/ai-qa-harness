# US-004: Donation Flow

## User Story
**As a** potential donor  
**I want to** select a donation amount and type  
**So that** I can contribute to the foundation's work in Jérémie

## Target Application
- **URL:** https://foundationnorciliafanfan.org/donate
- **Type:** Nonprofit foundation website

## Acceptance Criteria

### AC-004-1: Donation type toggle works
**Given** I am on the Donate page  
**When** I view the donation options  
**Then** I should see "One-Time" and "Monthly" toggles  
**And** clicking each should update the selection visually

### AC-004-2: Preset amount selection
**Given** I am on the Donate page  
**When** I click a preset amount button ($25, $50, $100, $250, $500, $1000)  
**Then** that amount should be visually selected  
**And** any previously selected amount should be deselected

### AC-004-3: Custom amount input
**Given** I am on the Donate page  
**When** I enter a custom amount in the input field  
**Then** the custom amount should be accepted  
**And** preset buttons should be deselected

### AC-004-4: Honor/memory gift option
**Given** I am on the Donate page  
**When** I check "Make this gift in honor or memory of someone"  
**Then** additional fields should appear for honoree information

### AC-004-5: Donation instructions displayed (temporary state)
**Given** I am on the Donate page  
**And** online giving is not yet launched  
**When** I scroll to the submit area  
**Then** I should see "Online giving is launching soon" message  
**And** I should see "Donation instructions coming soon" button

## UI Elements

### Donation Form
| Element | Selector | Description |
|---------|----------|-------------|
| One-Time Toggle | Button containing "One-Time" | Select one-time donation |
| Monthly Toggle | Button containing "Monthly" | Select recurring donation |
| $25 Button | Amount button | Preset amount |
| $50 Button | Amount button | Preset amount |
| $100 Button | Amount button | Preset amount |
| $250 Button | Amount button | Preset amount |
| $500 Button | Amount button | Preset amount |
| $1000 Button | Amount button | Preset amount |
| Custom Amount | `input[type="number"]` | Custom amount input |
| Honor Gift | Checkbox | Toggle honor/memory gift |
| Coming Soon | Info box | Indicates payment not live |

### Visual States
- Selected amount: highlighted/bordered
- Selected type (One-Time/Monthly): active button state
- Custom amount: clears preset selection when focused

## Test Data

### Amount Selection Tests
| Test | Action | Expected |
|------|--------|----------|
| Select $50 | Click $50 button | $50 highlighted |
| Change to $100 | Click $100 button | $100 highlighted, $50 not |
| Enter custom | Type "75" | Custom selected, presets cleared |
| Toggle monthly | Click Monthly | Monthly active, amounts remain |

## Priority
**Medium** — Donation flow is important but payment not yet functional

## Component
Donation / Fundraising

## Notes
- Payment integration is "coming soon" — form submission cannot be fully tested
- Focus on UI interactions: toggles, amount selection, visual feedback
- Custom amount field should validate for numeric input
- Consider testing with $0, negative numbers, very large numbers
- "Back to Site" link should work (← Back to Site in header)
