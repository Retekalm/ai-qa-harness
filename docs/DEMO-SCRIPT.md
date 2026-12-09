# AI-QA Harness Demo Video Script

**Duration:** ~3 minutes
**Format:** Screen recording with voiceover narration

---

## INTRO (0:00 - 0:15)

**[Screen: README on GitHub]**

> "AI-QA Harness is an AI-powered test automation platform that generates, executes, and evaluates software tests from user stories using Claude."

> "Built for the Claude Certified Developer certification, it demonstrates the full AI quality engineering workflow."

---

## SECTION 1: Dashboard Overview (0:15 - 0:45)

**[Screen: Open http://127.0.0.1:8000]**

> "Let's start with the dashboard."

**[Point to stat cards]**

> "At a glance we see: 55 automated tests, 31 acceptance criteria at 84% coverage, 5 test runs, and a health score of 82 out of 100."

**[Point to charts]**

> "The execution chart shows our pass rate over time, and the donut chart breaks down coverage — fully covered in blue, partial in yellow."

**[Scroll to recent scenarios table]**

> "Recent scenarios show the AI-generated test cases with their associated requirements."

---

## SECTION 2: Running Tests (0:45 - 1:30)

**[Click Execution Runs tab]**

> "Let's run the full test suite."

**[Click Run All Tests button]**

> "Tests execute in parallel using Playwright against the live website."

**[Show progress bar filling, log scrolling]**

> "Watch the real-time progress — each green checkmark is a passing test."

**[Wait for completion]**

> "55 tests complete in about 90 seconds. All passing."

**[Point to history table]**

> "Every execution is stored in SQLite for trend analysis."

---

## SECTION 3: AI Insights (1:30 - 2:00)

**[Click AI Insights tab]**

> "The AI Insights tab is where the intelligence happens."

**[Point to health score ring]**

> "Our health score is 82 — calculated from coverage gaps, flaky tests, and slow tests."

**[Point to suggestions]**

> "Claude analyzes our test suite and suggests optimizations."

**[Click Ask Hermes button]**

> "For deeper analysis, we can generate prompts to send to Hermes for AI-powered recommendations."

**[Close modal]**

---

## SECTION 4: Coverage Analysis (2:00 - 2:20)

**[Click Requirements tab]**

> "The Requirements tab shows our acceptance criteria coverage matrix."

**[Point to badges]**

> "Green means fully covered, yellow is partial, red needs attention."

> "We track 31 acceptance criteria across 5 user stories — contact form, volunteer signup, navigation, donations, and newsletter."

---

## SECTION 5: CLI Demo (2:20 - 2:45)

**[Open terminal, cd to project]**

```bash
./bin/aiqah status
```

> "The CLI gives us quick access to everything."

```bash
./bin/aiqah report coverage
```

> "Generate reports from the command line."

```bash
./bin/aiqah report health
```

> "Health reports show recommendations for improving the test suite."

---

## CLOSING (2:45 - 3:00)

**[Screen: Back to dashboard]**

> "AI-QA Harness demonstrates the complete AI quality engineering workflow:"

> "AI generates scenarios from user stories, Playwright executes them, and Claude analyzes the results."

> "All built with Hermes and Claude for the CCDV-F certification."

**[Screen: GitHub README]**

> "Check out the repo for the full source code and documentation."

> "Thanks for watching!"

---

## RECORDING CHECKLIST

- [ ] Server running (`./bin/aiqah serve`)
- [ ] Fresh test run completed (history populated)
- [ ] Dashboard loaded at http://127.0.0.1:8000
- [ ] Terminal ready for CLI demo
- [ ] Screen recording software ready (QuickTime / OBS)
- [ ] Microphone tested

## POST-PRODUCTION

1. Add title card: "AI-QA Harness Demo"
2. Add end card with GitHub URL
3. Export as MP4 1080p
4. Upload to YouTube (unlisted) for portfolio
