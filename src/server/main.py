"""
AI-QA Harness - FastAPI Server

Main application entry point. Serves the dashboard and provides REST API
for test execution, scenario management, and evaluation.
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from .config import get_config, Config
from .routes import stories, scenarios, evaluation, execution, history, insights, failures, reviews, projects
from .middleware import ProjectContextMiddleware


# Initialize config
config = get_config()

# Create FastAPI app
app = FastAPI(
    title="AI-QA Harness",
    description="AI-powered test automation platform",
    version="0.1.0"
)

# CORS middleware (for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Project context middleware (extracts X-Project-ID header)
app.add_middleware(ProjectContextMiddleware)


# =============================================================================
# Include Routers
# =============================================================================

app.include_router(stories.router, prefix="/api")
app.include_router(scenarios.router, prefix="/api")
app.include_router(evaluation.router, prefix="/api")
app.include_router(execution.router, prefix="/api")
app.include_router(history.router)  # Already has /api prefix in routes
app.include_router(insights.router)  # Already has /api/insights prefix
app.include_router(failures.router)  # Already has /api/failures prefix
app.include_router(reviews.router)   # Already has /api/reviews prefix
app.include_router(projects.router)  # Already has /api/projects prefix


# =============================================================================
# Health Check
# =============================================================================

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "version": "0.1.0",
        "timestamp": datetime.now().isoformat(),
        "project_root": str(config.project_root),
        "paths": {
            "user_stories": config.user_stories_dir.exists(),
            "scenarios": config.generated_scenarios_dir.exists(),
            "tests": config.tests_dir.exists(),
            "evaluation": config.evaluation_results_dir.exists(),
        }
    }


# =============================================================================
# Dashboard Static Files (served at root)
# =============================================================================

# Serve dashboard static files
app.mount("/static", StaticFiles(directory=str(config.dashboard_dir)), name="static")


@app.get("/")
async def serve_dashboard():
    """Serve the dashboard HTML."""
    index_path = config.dashboard_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse(
        content={"error": "Dashboard not found", "path": str(index_path)},
        status_code=404
    )


# =============================================================================
# CLI Entry Point
# =============================================================================

def run_server():
    """Run the server (called from start.sh or directly)."""
    import uvicorn
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                     AI-QA Harness Server                     ║
╠══════════════════════════════════════════════════════════════╣
║  Dashboard:  http://{config.host}:{config.port}/                          ║
║  API:        http://{config.host}:{config.port}/api/                      ║
║  Health:     http://{config.host}:{config.port}/api/health                ║
╠══════════════════════════════════════════════════════════════╣
║  Press Ctrl+C to stop                                        ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    uvicorn.run(
        "src.server.main:app",
        host=config.host,
        port=config.port,
        reload=True,  # Auto-reload on file changes (dev mode)
        log_level="info"
    )


if __name__ == "__main__":
    run_server()
