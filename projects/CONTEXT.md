# projects - one folder per site under test

Each project is a record with the same shape, and each story moves through the same four checked steps. Status is what exists on disk plus the review state in the dashboard.

## Record shape

```
projects/<slug>/
├─ project.json        name, slug, target_url, type, timeout, viewport
├─ stories/            US-NNN-<name>.md, written by a person
├─ scenarios/          US-NNN-scenarios.json (and US-NNN-failure-analysis.json after a failed run)
├─ tests/              test_USNNN_<name>.py
└─ golden-dataset/     optional: hand-checked scenarios and expected results to score against
```

Create a new project with `./bin/aiqah project create "<Name>" --url <target_url>`, then `./bin/aiqah project use <slug>`. Copy an existing story's layout (`norcilia-foundation/stories/US-001-contact-form.md`): user story, target, acceptance criteria as Given/When/Then, test data, priority, notes.

## The pipeline, per story

**1. Story.** A person writes `stories/US-NNN-<name>.md`. Check: every acceptance criterion is observable in the browser.

**2. Scenarios.** Inputs: the story, plus `../src/generation/prompts/scenario_system.md` (reference). Write `scenarios/US-NNN-scenarios.json` following that prompt's schema, one or more scenarios per acceptance criterion. Do NOT load other projects' scenarios or the code prompt yet. Check: a person approves each scenario in the dashboard's Reviews tab; nothing goes to step 3 until it is approved.

**3. Tests.** Inputs: the approved scenarios, plus `../src/generation/prompts/code_system.md` (reference). Write `tests/test_USNNN_<name>.py`. Check: `pytest --collect-only projects/<slug>/tests` collects every scenario id with no errors.

**4. Run and score.** Start `./bin/aiqah serve`, then `./bin/aiqah run --story US-NNN`, then `./bin/aiqah report coverage`. On failures, write `scenarios/US-NNN-failure-analysis.json` using `../src/analysis/prompts/analysis_system.md`. Check: a person reads the coverage report and each failure is labelled app bug, test bug or flaky.

## Safety

`target_url` decides what the tests touch. Submit-type stories (contact, donation, newsletter) against a live site send real data: use a staging URL or get the owner's OK first.
