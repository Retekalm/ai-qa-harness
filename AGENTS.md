# AI-QA Harness - user stories in, reviewed Playwright tests out

A Python platform (FastAPI + SQLite + dashboard) where Claude turns a project's user stories into test scenarios and pytest + Playwright code, runs them, and scores coverage. A person approves scenarios before any code is generated. Built for the CCDV-F credential.

## Where things live

| Folder | What it holds |
|---|---|
| [projects/](projects/CONTEXT.md) | one folder per site under test: stories, scenarios, tests, golden set. The per-project pipeline is in its `CONTEXT.md`. |
| `src/generation/prompts/` | factory: the system prompts for scenarios (`scenario_system.md`) and code (`code_system.md`) |
| `src/analysis/prompts/` | factory: the failure-analysis prompt |
| `src/server/` | the API, services and routes; `src/evaluation/` scores against golden sets |
| `bin/aiqah` | the CLI |
| `dashboard/` | the web UI, served by `aiqah serve` |
| `data/global.db` | project registry (read by `src/server/services/project_service.py`) |
| `docs/` | [architecture](docs/ARCHITECTURE.md), demo script, screenshots |
| `test-data/golden-dataset/` | legacy copy of the Norcillia golden set; `src/evaluation/run_all.py` still reads it, so leave it until that path is changed |

## Route by task

| If | Go to |
|---|---|
| testing a new site, or adding stories | [projects/CONTEXT.md](projects/CONTEXT.md) |
| generating scenarios or tests for a story | [projects/CONTEXT.md](projects/CONTEXT.md), steps 2 to 3 |
| changing the platform itself | `src/` and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md); run `pytest` before and after |
| asked for status | `./bin/aiqah status` with the server running, or list what exists in `projects/<slug>/` |

## Do not

- Do not generate test code from a scenario a person has not approved.
- Do not run submit-type tests (forms, donations) against a live production site without the owner's OK.
- Do not import from `healthcare-appointment-qa`; reach it only through its running app's URL.
