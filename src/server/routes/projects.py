"""
Project Management API Routes

Endpoints for multi-project support: create, list, switch, delete.
"""
from fastapi import APIRouter, HTTPException, Query, Header
from pydantic import BaseModel
from typing import Optional, List, Dict

from ..services import project_service


router = APIRouter(prefix="/api/projects", tags=["Projects"])


# ============ Request/Response Models ============

class CreateProjectRequest(BaseModel):
    name: str
    target_url: str
    slug: Optional[str] = None
    target_type: Optional[str] = "web"
    description: Optional[str] = ""
    environments: Optional[Dict[str, str]] = None


class UpdateProjectRequest(BaseModel):
    name: Optional[str] = None
    target_url: Optional[str] = None
    target_type: Optional[str] = None
    description: Optional[str] = None


# ============ List & Get Endpoints ============

@router.get("")
async def list_projects(
    include_deleted: bool = Query(False, description="Include soft-deleted projects")
):
    """
    List all projects.
    
    Returns projects with their story/scenario/test counts and active status.
    """
    projects = project_service.list_projects(include_deleted=include_deleted)
    active = project_service.get_active_project()
    
    return {
        "projects": projects,
        "total": len(projects),
        "active_project": active
    }


@router.get("/active")
async def get_active_project():
    """
    Get the currently active project.
    
    Returns the active project details or null if none is set.
    """
    slug = project_service.get_active_project()
    if not slug:
        return {"active_project": None, "message": "No active project set"}
    
    project = project_service.get_project(slug)
    return {
        "active_project": project,
        "slug": slug
    }


@router.get("/{slug}")
async def get_project(slug: str):
    """Get details for a specific project."""
    project = project_service.get_project(slug)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{slug}/paths")
async def get_project_paths(slug: str):
    """
    Get file paths for a project.
    
    Returns paths to stories, scenarios, tests, and data directories.
    """
    project = project_service.get_project(slug)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    paths = project_service.get_project_paths(slug)
    return {
        "slug": slug,
        "paths": {k: str(v) for k, v in paths.items()},
        "exists": {k: v.exists() for k, v in paths.items()}
    }


# ============ CRUD Endpoints ============

@router.post("")
async def create_project(request: CreateProjectRequest):
    """
    Create a new project.
    
    Creates:
    - Database entry
    - Directory structure (stories/, scenarios/, tests/, data/)
    - project.yaml configuration file
    """
    result = project_service.create_project(
        name=request.name,
        target_url=request.target_url,
        slug=request.slug,
        target_type=request.target_type,
        description=request.description,
        environments=request.environments
    )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.put("/{slug}")
async def update_project(slug: str, request: UpdateProjectRequest):
    """Update a project's details."""
    updates = {}
    if request.name is not None:
        updates["name"] = request.name
    if request.target_url is not None:
        updates["target_url"] = request.target_url
    if request.target_type is not None:
        updates["target_type"] = request.target_type
    if request.description is not None:
        updates["description"] = request.description
    
    result = project_service.update_project(slug, updates)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.delete("/{slug}")
async def delete_project(
    slug: str,
    hard_delete: bool = Query(False, description="Permanently delete (removes files)")
):
    """
    Delete a project.
    
    By default, performs a soft delete (project can be restored).
    Use hard_delete=true to permanently remove all files.
    """
    result = project_service.delete_project(slug, hard_delete=hard_delete)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/{slug}/restore")
async def restore_project(slug: str):
    """Restore a soft-deleted project."""
    result = project_service.restore_project(slug)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


# ============ Activation ============

@router.post("/{slug}/activate")
async def activate_project(slug: str):
    """
    Set a project as the active project.
    
    The active project is used by default for all operations.
    """
    success = project_service.set_active_project(slug)
    
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "slug": slug,
        "message": "Project activated",
        "active_project": slug
    }


# ============ Migration ============

@router.post("/migrate-legacy")
async def migrate_legacy_data(
    slug: str = Query("norcilia-foundation", description="Slug for the new project"),
    use_git_mv: bool = Query(True, description="Use git mv to preserve history")
):
    """
    Migrate existing legacy data to a new project structure.
    
    Copies:
    - test-data/user-stories/*.md → projects/{slug}/stories/
    - test-data/generated/*.json → projects/{slug}/scenarios/
    - tests/generated/*.py → projects/{slug}/tests/
    
    Use this once to convert from single-project to multi-project structure.
    """
    result = project_service.migrate_legacy_to_project(slug, use_git_mv=use_git_mv)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


# ============ Context Header ============

@router.get("/context/info")
async def get_context_info(
    x_project_id: Optional[str] = Header(None, alias="X-Project-ID")
):
    """
    Debug endpoint to show current project context.
    
    Shows how the X-Project-ID header affects project resolution.
    """
    header_project = x_project_id
    active_project = project_service.get_active_project()
    
    effective_project = header_project or active_project or "(legacy mode)"
    
    return {
        "header_project": header_project,
        "active_project": active_project,
        "effective_project": effective_project,
        "usage": "Set X-Project-ID header to override active project per-request"
    }
