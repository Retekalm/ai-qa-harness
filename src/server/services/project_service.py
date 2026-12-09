"""
Project Management Service

Handles multi-project support: create, list, switch, delete projects.
Each project has its own stories, scenarios, tests, and executions.
"""
import json
import os
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict
from dataclasses import dataclass, asdict

from . import db_service


# ============ Project Configuration ============

@dataclass
class ProjectConfig:
    """Project configuration from project.yaml."""
    name: str
    slug: str
    target_url: str
    target_type: str = "web"  # web, api, mobile_web
    description: str = ""
    created_at: str = ""
    environments: Dict[str, str] = None  # e.g., {"dev": "https://dev.example.com", ...}
    auth_method: str = "none"  # none, basic, oauth, session
    default_timeout: int = 30000  # ms
    viewport: Dict[str, int] = None  # e.g., {"width": 1280, "height": 720}
    is_active: bool = True
    
    def __post_init__(self):
        if self.environments is None:
            self.environments = {}
        if self.viewport is None:
            self.viewport = {"width": 1280, "height": 720}
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()


# ============ Paths ============

def get_projects_dir() -> Path:
    """Get the projects directory."""
    project_root = Path(os.environ.get("PROJECT_ROOT", Path(__file__).parent.parent.parent.parent))
    projects_dir = project_root / "projects"
    projects_dir.mkdir(exist_ok=True)
    return projects_dir


def get_project_dir(slug: str) -> Path:
    """Get a specific project's directory."""
    return get_projects_dir() / slug


def get_global_db_path() -> Path:
    """Get the global database path (for settings)."""
    project_root = Path(os.environ.get("PROJECT_ROOT", Path(__file__).parent.parent.parent.parent))
    return project_root / "data" / "global.db"


# ============ Global Settings DB ============

def _init_global_db():
    """Initialize global database for settings."""
    import sqlite3
    
    db_path = get_global_db_path()
    db_path.parent.mkdir(exist_ok=True)
    
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            slug TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            target_url TEXT,
            target_type TEXT DEFAULT 'web',
            description TEXT,
            config TEXT,
            created_at TEXT,
            updated_at TEXT,
            is_deleted INTEGER DEFAULT 0
        )
    """)
    
    conn.commit()
    conn.close()


def get_setting(key: str) -> Optional[str]:
    """Get a global setting."""
    import sqlite3
    _init_global_db()
    
    conn = sqlite3.connect(str(get_global_db_path()))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    
    return row["value"] if row else None


def set_setting(key: str, value: str):
    """Set a global setting."""
    import sqlite3
    _init_global_db()
    
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value = ?, updated_at = ?
    """, (key, value, datetime.utcnow().isoformat(), value, datetime.utcnow().isoformat()))
    
    conn.commit()
    conn.close()


# ============ Active Project ============

_active_project: Optional[str] = None


def get_active_project() -> Optional[str]:
    """Get the currently active project slug."""
    global _active_project
    if _active_project:
        return _active_project
    return get_setting("active_project")


def set_active_project(slug: str) -> bool:
    """Set the active project."""
    global _active_project
    
    # Verify project exists
    project = get_project(slug)
    if not project:
        return False
    
    _active_project = slug
    set_setting("active_project", slug)
    return True


# ============ Project CRUD ============

def create_project(
    name: str,
    target_url: str,
    slug: str = None,
    target_type: str = "web",
    description: str = "",
    environments: Dict[str, str] = None
) -> Dict:
    """Create a new project."""
    import sqlite3
    _init_global_db()
    
    # Generate slug if not provided
    if not slug:
        slug = name.lower().replace(" ", "-").replace("_", "-")
        slug = "".join(c for c in slug if c.isalnum() or c == "-")
    
    project_id = str(uuid.uuid4())[:8]
    
    config = ProjectConfig(
        name=name,
        slug=slug,
        target_url=target_url,
        target_type=target_type,
        description=description,
        environments=environments or {"default": target_url}
    )
    
    # Create project directory structure
    project_dir = get_project_dir(slug)
    try:
        project_dir.mkdir(parents=True, exist_ok=False)
        (project_dir / "stories").mkdir()
        (project_dir / "scenarios").mkdir()
        (project_dir / "tests").mkdir()
        (project_dir / "data").mkdir()
        
        # Write project.yaml
        import yaml
        with open(project_dir / "project.yaml", "w") as f:
            yaml.dump(asdict(config), f, default_flow_style=False)
        
    except FileExistsError:
        return {"error": f"Project directory already exists: {slug}"}
    
    # Insert into database
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO projects (id, slug, name, target_url, target_type, description, config, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            project_id, slug, name, target_url, target_type, description,
            json.dumps(asdict(config)), datetime.utcnow().isoformat()
        ))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        shutil.rmtree(project_dir)
        return {"error": f"Project with slug '{slug}' already exists"}
    
    conn.close()
    
    return {
        "id": project_id,
        "slug": slug,
        "name": name,
        "target_url": target_url,
        "directory": str(project_dir),
        "message": "Project created successfully"
    }


def get_project(slug: str) -> Optional[Dict]:
    """Get a project by slug."""
    import sqlite3
    _init_global_db()
    
    conn = sqlite3.connect(str(get_global_db_path()))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM projects WHERE slug = ? AND is_deleted = 0
    """, (slug,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    result = dict(row)
    if result.get("config"):
        try:
            result["config"] = json.loads(result["config"])
        except:
            pass
    
    # Add computed fields
    project_dir = get_project_dir(slug)
    result["directory"] = str(project_dir)
    result["exists_on_disk"] = project_dir.exists()
    
    return result


def list_projects(include_deleted: bool = False) -> List[Dict]:
    """List all projects."""
    import sqlite3
    _init_global_db()
    
    conn = sqlite3.connect(str(get_global_db_path()))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    if include_deleted:
        cursor.execute("SELECT * FROM projects ORDER BY created_at DESC")
    else:
        cursor.execute("SELECT * FROM projects WHERE is_deleted = 0 ORDER BY created_at DESC")
    
    rows = cursor.fetchall()
    conn.close()
    
    projects = []
    active_slug = get_active_project()
    
    for row in rows:
        p = dict(row)
        p["is_active"] = (p["slug"] == active_slug)
        
        # Count items in project
        project_dir = get_project_dir(p["slug"])
        if project_dir.exists():
            p["story_count"] = len(list((project_dir / "stories").glob("*.md"))) if (project_dir / "stories").exists() else 0
            p["scenario_count"] = len(list((project_dir / "scenarios").glob("*.json"))) if (project_dir / "scenarios").exists() else 0
            p["test_count"] = len(list((project_dir / "tests").glob("*.py"))) if (project_dir / "tests").exists() else 0
        
        projects.append(p)
    
    return projects


def update_project(slug: str, updates: Dict) -> Dict:
    """Update a project."""
    import sqlite3
    _init_global_db()
    
    # Get current project
    project = get_project(slug)
    if not project:
        return {"error": "Project not found"}
    
    allowed_fields = ["name", "target_url", "target_type", "description"]
    update_parts = []
    params = []
    
    for field in allowed_fields:
        if field in updates:
            update_parts.append(f"{field} = ?")
            params.append(updates[field])
    
    if not update_parts:
        return {"error": "No valid fields to update"}
    
    update_parts.append("updated_at = ?")
    params.append(datetime.utcnow().isoformat())
    params.append(slug)
    
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    cursor.execute(f"""
        UPDATE projects SET {', '.join(update_parts)} WHERE slug = ?
    """, params)
    conn.commit()
    conn.close()
    
    return get_project(slug)


def delete_project(slug: str, hard_delete: bool = False) -> Dict:
    """Delete a project (soft delete by default)."""
    import sqlite3
    _init_global_db()
    
    project = get_project(slug)
    if not project:
        return {"error": "Project not found"}
    
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    
    if hard_delete:
        # Remove from database
        cursor.execute("DELETE FROM projects WHERE slug = ?", (slug,))
        
        # Remove directory
        project_dir = get_project_dir(slug)
        if project_dir.exists():
            shutil.rmtree(project_dir)
        
        message = "Project permanently deleted"
    else:
        # Soft delete
        cursor.execute("""
            UPDATE projects SET is_deleted = 1, updated_at = ? WHERE slug = ?
        """, (datetime.utcnow().isoformat(), slug))
        message = "Project archived (soft deleted)"
    
    conn.commit()
    conn.close()
    
    # Clear active project if this was it
    if get_active_project() == slug:
        set_setting("active_project", "")
    
    return {"slug": slug, "message": message}


def restore_project(slug: str) -> Dict:
    """Restore a soft-deleted project."""
    import sqlite3
    _init_global_db()
    
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE projects SET is_deleted = 0, updated_at = ? WHERE slug = ?
    """, (datetime.utcnow().isoformat(), slug))
    
    if cursor.rowcount == 0:
        conn.close()
        return {"error": "Project not found"}
    
    conn.commit()
    conn.close()
    
    return {"slug": slug, "message": "Project restored"}


# ============ Project Context ============

def get_project_paths(slug: str = None) -> Dict[str, Path]:
    """Get paths for a project (or active project if slug not provided)."""
    if not slug:
        slug = get_active_project()
    
    if not slug:
        # Legacy mode: use root directories
        project_root = Path(os.environ.get("PROJECT_ROOT", Path(__file__).parent.parent.parent.parent))
        return {
            "stories": project_root / "test-data" / "user-stories",
            "scenarios": project_root / "test-data" / "generated",
            "tests": project_root / "tests" / "generated",
            "data": project_root / "data"
        }
    
    project_dir = get_project_dir(slug)
    return {
        "stories": project_dir / "stories",
        "scenarios": project_dir / "scenarios",
        "tests": project_dir / "tests",
        "data": project_dir / "data"
    }


def get_project_target_url(slug: str = None, environment: str = "default") -> Optional[str]:
    """Get the target URL for a project/environment."""
    if not slug:
        slug = get_active_project()
    
    project = get_project(slug) if slug else None
    
    if project and project.get("config"):
        config = project["config"]
        envs = config.get("environments", {})
        return envs.get(environment, config.get("target_url"))
    
    # Legacy: return None to use hardcoded URLs
    return None


# ============ Migration Helpers ============

def migrate_legacy_to_project(project_slug: str = "norcilia-foundation") -> Dict:
    """
    Migrate existing legacy data to a new project structure.
    
    This copies:
    - test-data/user-stories/*.md -> projects/{slug}/stories/
    - test-data/generated/*.json -> projects/{slug}/scenarios/
    - tests/generated/*.py -> projects/{slug}/tests/
    """
    project_root = Path(os.environ.get("PROJECT_ROOT", Path(__file__).parent.parent.parent.parent))
    
    # First create the project
    result = create_project(
        name="Norcilia Foundation",
        target_url="https://foundationnorciliafanfan.org",
        slug=project_slug,
        description="Charity foundation website - migrated from legacy structure"
    )
    
    if "error" in result:
        return result
    
    project_dir = get_project_dir(project_slug)
    copied = {"stories": 0, "scenarios": 0, "tests": 0}
    
    # Copy stories
    legacy_stories = project_root / "test-data" / "user-stories"
    if legacy_stories.exists():
        for f in legacy_stories.glob("*.md"):
            shutil.copy(f, project_dir / "stories" / f.name)
            copied["stories"] += 1
    
    # Copy scenarios
    legacy_scenarios = project_root / "test-data" / "generated"
    if legacy_scenarios.exists():
        for f in legacy_scenarios.glob("*.json"):
            shutil.copy(f, project_dir / "scenarios" / f.name)
            copied["scenarios"] += 1
    
    # Copy tests
    legacy_tests = project_root / "tests" / "generated"
    if legacy_tests.exists():
        for f in legacy_tests.glob("*.py"):
            shutil.copy(f, project_dir / "tests" / f.name)
            copied["tests"] += 1
    
    # Set as active
    set_active_project(project_slug)
    
    return {
        "project": result,
        "migrated": copied,
        "message": f"Migrated {sum(copied.values())} files to {project_slug}"
    }
