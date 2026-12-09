"""
Project context middleware.

Extracts X-Project-ID from request headers and validates against the database.
Sets request.state.project_id for use by all routes.

Behavior (Option C):
- No header → Legacy mode (uses active project, or None if none active)
- Bad header → 404 error  
- Valid header → Uses that project
"""

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional
import sqlite3
from pathlib import Path


def get_global_db_path() -> Path:
    """Get path to global.db."""
    project_root = Path(__file__).parent.parent.parent.parent
    return project_root / "data" / "global.db"


def get_project_by_slug(slug: str) -> Optional[dict]:
    """Fetch a project by slug from global.db."""
    db_path = get_global_db_path()
    if not db_path.exists():
        return None
    
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM projects WHERE slug = ? AND is_deleted = 0", (slug,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None


def get_active_project_slug() -> Optional[str]:
    """Get the currently active project slug."""
    db_path = get_global_db_path()
    if not db_path.exists():
        return None
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    cursor.execute("SELECT slug FROM projects WHERE is_active = 1 AND is_deleted = 0")
    row = cursor.fetchone()
    conn.close()
    
    return row[0] if row else None


class ProjectContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware that extracts and validates X-Project-ID from request headers.
    
    Sets:
        request.state.project_id - The project slug (or None in legacy mode)
        request.state.project - The full project dict (if resolved)
        request.state.legacy_mode - True if no header was sent
    """
    
    # Paths that bypass project context checking
    EXEMPT_PATHS = {
        "/api/health",
        "/api/projects",  # Listing projects
        "/api/projects/active",  # Getting active project
        "/api/projects/migrate-legacy",  # Migration endpoint
        "/docs",
        "/openapi.json",
        "/",
    }
    
    # Prefixes that bypass checking (e.g., project CRUD)
    EXEMPT_PREFIXES = [
        "/api/projects/",  # Individual project endpoints
    ]
    
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        
        # Check if path is exempt
        is_exempt = (
            path in self.EXEMPT_PATHS or
            any(path.startswith(p) for p in self.EXEMPT_PREFIXES)
        )
        
        # Get X-Project-ID header
        project_id = request.headers.get("X-Project-ID")
        
        if project_id:
            # Header provided - validate it
            project = get_project_by_slug(project_id)
            
            if not project and not is_exempt:
                return JSONResponse(
                    status_code=404,
                    content={"detail": f"Project not found: {project_id}"}
                )
            
            request.state.project_id = project_id
            request.state.project = project
            request.state.legacy_mode = False
        else:
            # No header - legacy mode (use active project or None)
            active_slug = get_active_project_slug()
            
            request.state.project_id = active_slug
            request.state.project = get_project_by_slug(active_slug) if active_slug else None
            request.state.legacy_mode = True
        
        response = await call_next(request)
        return response


def get_project_context(request: Request) -> Optional[str]:
    """
    Helper to get project_id from request state.
    Use in routes: project_id = get_project_context(request)
    """
    return getattr(request.state, 'project_id', None)


def get_project_full(request: Request) -> Optional[dict]:
    """
    Helper to get full project dict from request state.
    """
    return getattr(request.state, 'project', None)


def is_legacy_mode(request: Request) -> bool:
    """
    Helper to check if request is in legacy mode (no X-Project-ID header).
    """
    return getattr(request.state, 'legacy_mode', True)
