# AI-QA Harness

> **AI-powered test automation platform** that generates, executes, and evaluates software tests from user stories using Claude.

[![Status](https://img.shields.io/badge/status-complete-brightgreen)]()
[![Tests](https://img.shields.io/badge/tests-55%20passing-success)]()
[![Coverage](https://img.shields.io/badge/coverage-83.9%25-blue)]()
[![Health](https://img.shields.io/badge/health-82%2F100-green)]()
[![CCDV-F](https://img.shields.io/badge/CCDV--F-portfolio%20ready-purple)]()

Built for the **Claude Certified Developer – Foundations (CCDV-F)** credential.

![Dashboard](docs/assets/dashboard.png)

## ✨ Features

- 🤖 **AI-Powered Scenario Generation** — Convert user stories to test scenarios with Claude
- 🎭 **Playwright Test Execution** — Run generated tests against live applications
- 📊 **Coverage Analysis** — Track acceptance criteria coverage (binary + execution-based)
- 🧠 **AI Insights** — Health scoring, flaky test prediction, optimization suggestions
- 📈 **Dashboard** — Real-time metrics, charts, execution history
- 🔌 **REST API** — 20+ endpoints for full programmatic control
- 💾 **SQLite Storage** — Persistent execution history with trend analysis
- 🖥️ **CLI** — Full command-line interface for automation

## 🚀 Quick Start

```bash
# Clone and setup
git clone https://github.com/yourusername/ai-qa-harness.git
cd ai-qa-harness
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Start the server
./bin/aiqah serve

# Open dashboard
open http://127.0.0.1:8000
```

## 🖥️ CLI Commands

```bash
./bin/aiqah serve              # Start API server (port 8000)
./bin/aiqah run                # Run all tests with live progress
./bin/aiqah report health      # Test health report
./bin/aiqah report coverage    # Coverage breakdown
./bin/aiqah report trends      # Pass rate trends
./bin/aiqah status             # Quick status check
./bin/aiqah generate US-001    # Generate scenarios (via Hermes)
```

## 📐 Architecture

```
ai-qa-harness/
├── bin/aiqah                    # CLI entrypoint
├── src/
│   ├── schemas.py               # Pydantic models
│   └── server/
│       ├── main.py              # FastAPI application
│       ├── routes/
│       │   ├── history.py       # Execution history endpoints
│       │   └── insights.py      # AI insights endpoints
│       └── services/
│           ├── db_service.py    # SQLite operations
│           ├── coverage_service.py
│           ├── insights_service.py
│           └── test_runner.py   # Playwright execution
├── dashboard/
│   └── index.html               # Single-page dashboard (TraceAI-style)
├── tests/generated/             # 55 Playwright test files
├── test-data/
│   ├── user-stories/            # 5 markdown user stories
│   ├── generated/               # 53 scenario JSON files
│   └── golden-dataset/          # Evaluation benchmarks
├── data/
│   └── history.db               # SQLite database
└── docs/
    └── ARCHITECTURE.md          # ISTQB-aligned documentation (1000+ lines)
```

## 🔌 API Endpoints

### Core
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/stories` | GET | List user stories |
| `/api/scenarios` | GET | List test scenarios |
| `/api/run` | POST | Start test execution |
| `/api/run/{id}` | GET | Execution status |

### Coverage
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/coverage` | GET | Full coverage report |
| `/api/coverage/scenarios` | GET | Scenario-based coverage |
| `/api/coverage/execution` | GET | Execution-based coverage |

### Analytics
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/history` | GET | Execution history (paginated) |
| `/api/analytics/summary` | GET | Dashboard stats |
| `/api/analytics/flaky` | GET | Flaky test detection |
| `/api/analytics/slow` | GET | Slow test detection |
| `/api/analytics/trends/pass-rate` | GET | Pass rate over time |
| `/api/analytics/weekly` | GET | Weekly stats for charts |

### AI Insights
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/insights` | GET | All insights combined |
| `/api/insights/health-score` | GET | Suite health (0-100) |
| `/api/insights/suggestions` | GET | Optimization tips |
| `/api/insights/prompt/{type}` | GET | Hermes prompts for deeper analysis |

## 📊 Dashboard Tabs

| Tab | Function |
|-----|----------|
| **Dashboard** | Overview stats, sparkline charts, recent scenarios |
| **Test Cases** | Browse and run individual tests |
| **Requirements** | Acceptance criteria coverage matrix |
| **Test Scenarios** | Generated scenarios by type (positive, negative, boundary, security, accessibility) |
| **Execution Runs** | Live execution progress, history table |
| **Reports** | Health, coverage, trend reports with export |
| **AI Insights** | Health score ring, flaky tests, quick wins, Ask Hermes |

## 🎯 Target Application

Configured to test [Foundation Norcilia Fanfan](https://foundationnorciliafanfan.org), a Haiti nonprofit website:

| Story | Description | Tests |
|-------|-------------|-------|
| **US-001** | Contact form submission | 12 |
| **US-002** | Volunteer registration | 10 |
| **US-003** | Site navigation | 11 |
| **US-004** | Donation flow | 13 |
| **US-005** | Newsletter signup | 9 |

## 📋 ISTQB Compliance

Fully aligned with:
- **CTFL v4.0.1** — Foundation Level syllabus
- **CT-GenAI v1.1** — Generative AI Testing extension

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed compliance mapping covering:
- Test design techniques
- Risk-based testing
- AI-assisted test generation
- Evaluation and oracles

## 🏆 Certification Alignment (CCDV-F)

| Domain | Weight | Project Coverage |
|--------|--------|------------------|
| Applications & Integration | 33.1% | FastAPI server, structured JSON output |
| Model Selection & Optimization | 16.8% | Prompt templates, caching |
| Agents & Workflows | 14.7% | Multi-step test pipeline |
| Prompt & Context Engineering | 11% | System prompts for scenario/code/analysis |
| Tools & MCP | 10.6% | Playwright execution, file operations |
| Security & Safety | 8.1% | Sandboxed test execution |
| Claude Code | 3.1% | Built entirely with Hermes |
| Evaluation & Testing | 2.6% | Golden datasets, metrics engine |

## 📈 Current Metrics

| Metric | Value |
|--------|-------|
| Test Cases | 55 |
| Acceptance Criteria | 31 |
| Coverage | 83.9% |
| Health Score | 82/100 |
| Scenarios | 53 |
| Executions | 5+ |

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Runtime | Python 3.9+ |
| API | FastAPI + Uvicorn |
| Testing | Playwright + pytest |
| Database | SQLite |
| Charts | Chart.js |
| Styling | TailwindCSS |
| AI | Claude (via Hermes) |

## 📄 License

MIT

## 👤 Author

Built with [Hermes](https://hermes-agent.nousresearch.com) + Claude for CCDV-F certification.

---

<p align="center">
  <b>AI-QA Harness</b> — Where AI meets Quality Assurance
</p>
