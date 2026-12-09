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
        
        # Write project.json config
        with open(project_dir / "project.json", "w") as f:
            json.dump(asdict(config), f, indent=2)
        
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

def _add_project_id_columns():
    """Add project_id columns to existing tables if not present."""
    import sqlite3
    
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        # Tables to update
        tables = ["executions", "test_results", "failure_analyses", "scenario_reviews"]
        
        for table in tables:
            try:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN project_id TEXT DEFAULT 'legacy'")
            except sqlite3.OperationalError:
                pass  # Column already exists
        
        conn.commit()
    
    return True


def _update_legacy_rows(project_slug: str):
    """Update existing database rows with project_id."""
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        
        counts = {}
        
        # Update executions
        cursor.execute("UPDATE executions SET project_id = ? WHERE project_id = 'legacy' OR project_id IS NULL", (project_slug,))
        counts["executions"] = cursor.rowcount
        
        # Update test_results
        cursor.execute("UPDATE test_results SET project_id = ? WHERE project_id = 'legacy' OR project_id IS NULL", (project_slug,))
        counts["test_results"] = cursor.rowcount
        
        # Update failure_analyses
        cursor.execute("UPDATE failure_analyses SET project_id = ? WHERE project_id = 'legacy' OR project_id IS NULL", (project_slug,))
        counts["failure_analyses"] = cursor.rowcount
        
        # Update scenario_reviews
        cursor.execute("UPDATE scenario_reviews SET project_id = ? WHERE project_id = 'legacy' OR project_id IS NULL", (project_slug,))
        counts["scenario_reviews"] = cursor.rowcount
        
        conn.commit()
    
    return counts


def migrate_legacy_to_project(project_slug: str = "norcilia-foundation", use_git_mv: bool = True) -> Dict:
    """
    Migrate existing legacy data to a new project structure.
    
    Phase A: Database schema migration
    - Add project_id columns to all tables
    - Update existing rows with project_slug
    
    Phase B: File migration (git mv or copy)
    - test-data/user-stories/*.md -> projects/{slug}/stories/
    - test-data/generated/*.json -> projects/{slug}/scenarios/
    - tests/generated/*.py -> projects/{slug}/tests/
    - test-data/golden-dataset/ -> projects/{slug}/golden-dataset/
    
    Phase C: Activation
    - Create project record
    - Set as active project
    """
    import subprocess
    
    project_root = Path(os.environ.get("PROJECT_ROOT", Path(__file__).parent.parent.parent.parent))
    
    result = {
        "phase_a": {"status": "pending"},
        "phase_b": {"status": "pending"},
        "phase_c": {"status": "pending"}
    }
    
    # ========== Phase A: Database Schema Migration ==========
    print("[1/3] Database schema migration...")
    
    try:
        _add_project_id_columns()
        db_counts = _update_legacy_rows(project_slug)
        result["phase_a"] = {
            "status": "complete",
            "rows_updated": db_counts
        }
        print(f"  ✓ Added project_id columns")
        for table, count in db_counts.items():
            print(f"  ✓ {table}: {count} rows updated")
    except Exception as e:
        result["phase_a"] = {"status": "error", "error": str(e)}
        return result
    
    # ========== Phase B: File Migration ==========
    print("\n[2/3] File migration...")
    
    # Create project directory structure first
    project_dir = get_project_dir(project_slug)
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "stories").mkdir(exist_ok=True)
    (project_dir / "scenarios").mkdir(exist_ok=True)
    (project_dir / "tests").mkdir(exist_ok=True)
    (project_dir / "data").mkdir(exist_ok=True)
    (project_dir / "golden-dataset").mkdir(exist_ok=True)
    
    moved = {"stories": 0, "scenarios": 0, "tests": 0, "golden": 0}
    
    # Define source -> dest mappings
    migrations = [
        ("test-data/user-stories", "stories", "*.md"),
        ("test-data/generated", "scenarios", "*.json"),
        ("tests/generated", "tests", "*.py"),
    ]
    
    for src_rel, dest_name, pattern in migrations:
        src_dir = project_root / src_rel
        dest_dir = project_dir / dest_name
        
        if not src_dir.exists():
            continue
        
        for f in src_dir.glob(pattern):
            dest_file = dest_dir / f.name
            
            if use_git_mv:
                # Use git mv to preserve history
                try:
                    subprocess.run(
                        ["git", "mv", str(f), str(dest_file)],
                        cwd=project_root,
                        capture_output=True,
                        check=True
                    )
                    moved[dest_name] += 1
                except subprocess.CalledProcessError:
                    # If git mv fails (maybe not tracked), fall back to copy
                    shutil.copy(f, dest_file)
                    moved[dest_name] += 1
            else:
                shutil.copy(f, dest_file)
                moved[dest_name] += 1
        
        print(f"  ✓ {dest_name}: {moved[dest_name]} files")
    
    # Copy golden dataset (directory copy, not git mv for now)
    golden_src = project_root / "test-data" / "golden-dataset"
    if golden_src.exists():
        golden_dest = project_dir / "golden-dataset"
        if golden_dest.exists():
            shutil.rmtree(golden_dest)
        shutil.copytree(golden_src, golden_dest)
        moved["golden"] = sum(1 for _ in golden_dest.rglob("*") if _.is_file())
        print(f"  ✓ golden-dataset: {moved['golden']} files")
    
    result["phase_b"] = {
        "status": "complete",
        "files_moved": moved
    }
    
    # ========== Phase C: Activation ==========
    print("\n[3/3] Activation...")
    
    # Create project config
    config = ProjectConfig(
        name="Norcilia Foundation",
        slug=project_slug,
        target_url="https://foundationnorciliafanfan.org",
        description="Charity foundation website - migrated from legacy structure"
    )
    
    # Write project.json
    with open(project_dir / "project.json", "w") as f:
        json.dump(asdict(config), f, indent=2)
    
    # Insert into database
    _init_global_db()
    import sqlite3
    conn = sqlite3.connect(str(get_global_db_path()))
    cursor = conn.cursor()
    
    project_id = str(uuid.uuid4())[:8]
    
    try:
        cursor.execute("""
            INSERT INTO projects (id, slug, name, target_url, target_type, description, config, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            project_id, project_slug, config.name, config.target_url,
            config.target_type, config.description,
            json.dumps(asdict(config)), datetime.utcnow().isoformat()
        ))
        conn.commit()
    except sqlite3.IntegrityError:
        # Project already exists in DB - that's fine
        pass
    
    conn.close()
    
    # Set as active
    set_active_project(project_slug)
    
    result["phase_c"] = {
        "status": "complete",
        "project_id": project_id,
        "active": True
    }
    print(f"  ✓ Project created: {project_slug}")
    print(f"  ✓ Set as active project")
    
    result["success"] = True
    result["message"] = f"Migration complete! {sum(moved.values())} files migrated to {project_slug}"
    
    return result
