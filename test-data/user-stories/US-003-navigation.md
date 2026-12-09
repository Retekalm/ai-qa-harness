# US-003: Site Navigation

## User Story
**As a** website visitor  
**I want to** navigate between pages using the main menu  
**So that** I can explore all sections of the foundation's website

## Target Application
- **URL:** https://foundationnorciliafanfan.org
- **Type:** Nonprofit foundation website

## Acceptance Criteria

### AC-003-1: Desktop navigation menu displays all links
**Given** I am on the homepage on a desktop viewport  
**When** I look at the header navigation  
**Then** I should see links to: Home, About Us, Our Programs, Events, Impact, Get Involved, News, Contact  
**And** I should see a prominent "Donate Now" button

### AC-003-2: Navigation links work correctly
**Given** I am on any page  
**When** I click a navigation link  
**Then** I should be taken to the correct page  
**And** the URL should update accordingly

### AC-003-3: Mobile hamburger menu
**Given** I am viewing the site on a mobile viewport (< 768px)  
**When** I look at the header  
**Then** I should see a hamburger menu icon  
**And** clicking it should reveal the navigation links

### AC-003-4: Logo links to homepage
**Given** I am on any page  
**When** I click the foundation logo  
**Then** I should be taken to the homepage

### AC-003-5: Donate button is accessible from all pages
**Given** I am on any page  
**When** I look at the header  
**Then** I should see a heart icon or "Donate" button that links to /donate

### AC-003-6: Active page indication
**Given** I am on a specific page (e.g., About Us)  
**When** I look at the navigation menu  
**Then** the current page link should be visually distinguished (underline, color, etc.)

## UI Elements

### Header Navigation
| Element | Selector | Destination |
|---------|----------|-------------|
| Logo | Header logo/image | / |
| Home | `a[href="/"]` | / |
| About Us | `a[href="/about"]` | /about |
| Our Programs | `a[href="/programs"]` | /programs |
| Events | `a[href="/events"]` | /events |
| Impact | `a[href="/impact"]` | /impact |
| Get Involved | `a[href="/get-involved"]` | /get-involved |
| News | `a[href="/news"]` | /news |
| Contact | `a[href="/contact"]` | /contact |
| Donate | Heart icon / button | /donate |
| Mobile Menu | Hamburger icon (☰) | Opens overlay |

### Footer Navigation
- Quick links section
- Social media links
- Newsletter signup

## Test Scenarios

### Desktop Navigation Flow
1. Start at homepage
2. Click each nav link
3. Verify correct page loads
4. Verify URL matches

### Mobile Navigation Flow
1. Set viewport to mobile (375x667)
2. Verify hamburger menu appears
3. Click hamburger
4. Verify menu expands
5. Click link
6. Verify navigation works
7. Verify menu closes after selection

## Priority
**High** — Navigation is fundamental to user experience

## Component
Navigation / Layout

## Notes
- Site uses responsive design — test both desktop and mobile
- Skip-to-content link exists for accessibility (`#main-content`)
- Navigation should be tested with keyboard (Tab, Enter) for accessibility
