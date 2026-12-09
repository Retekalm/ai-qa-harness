"""
Server configuration and paths.
"""

from pathlib import Path
from dataclasses import dataclass


@dataclass
class Config:
    """Server configuration."""
    
    # Project root (ai-qa-harness/)
    project_root: Path
    
    # Server settings
    host: str = "127.0.0.1"
    port: int = 8000
    
    # Derived paths
    @property
    def dashboard_dir(self) -> Path:
        return self.project_root / "dashboard"
    
    @property
    def user_stories_dir(self) -> Path:
        return self.project_root / "test-data" / "user-stories"
    
    @property
    def generated_scenarios_dir(self) -> Path:
        return self.project_root / "test-data" / "generated"
    
    @property
    def golden_dataset_dir(self) -> Path:
        return self.project_root / "test-data" / "golden-dataset"
    
    @property
    def evaluation_results_dir(self) -> Path:
        return self.golden_dataset_dir / "evaluation-results"
    
    @property
    def tests_dir(self) -> Path:
        return self.project_root / "tests" / "generated"
    
    @property
    def venv_python(self) -> Path:
        return self.project_root / ".venv" / "bin" / "python"
    
    @property
    def reports_dir(self) -> Path:
        return self.project_root / "reports"


def get_config() -> Config:
    """Get configuration, auto-detecting project root."""
    # Walk up from this file to find project root
    current = Path(__file__).resolve()
    
    # src/server/config.py -> src/server -> src -> project_root
    project_root = current.parent.parent.parent
    
    # Verify we found the right directory
    if not (project_root / "pyproject.toml").exists():
        raise RuntimeError(f"Could not find project root. Expected pyproject.toml in {project_root}")
    
    return Config(project_root=project_root)
