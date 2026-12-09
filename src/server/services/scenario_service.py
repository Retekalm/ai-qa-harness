"""
Scenario Service.

Handles reading and parsing test scenario JSON files.
"""

import json
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, asdict, field


@dataclass
class Scenario:
    """Test scenario data."""
    id: str
    name: str
    description: str
    type: str                    # positive, negative, boundary, security, accessibility
    story_id: str
    coverage: List[str]          # AC IDs covered
    priority: str
    status: str = "pending"      # pending, passed, failed
    
    def to_dict(self):
        return asdict(self)


class ScenarioService:
    """Service for managing test scenarios."""
    
    def __init__(self, scenarios_dir: Path, tests_dir: Path = None):
        self.scenarios_dir = scenarios_dir
        self.tests_dir = tests_dir
    
    def list_scenarios(self, story_id: Optional[str] = None) -> List[Scenario]:
        """List all scenarios, optionally filtered by story."""
        all_scenarios = []
        
        for json_file in sorted(self.scenarios_dir.glob("US-*-scenarios.json")):
            scenarios = self._load_scenario_file(json_file)
            all_scenarios.extend(scenarios)
        
        # Filter by story if requested
        if story_id:
            all_scenarios = [s for s in all_scenarios if s.story_id == story_id]
        
        return all_scenarios
    
    def get_scenario(self, scenario_id: str) -> Optional[Scenario]:
        """Get a single scenario by ID."""
        # Extract story ID from scenario ID (e.g., TS-001-01 -> US-001)
        parts = scenario_id.split("-")
        if len(parts) >= 2:
            story_id = f"US-{parts[1]}"
            scenarios = self.list_scenarios(story_id)
            for s in scenarios:
                if s.id == scenario_id:
                    return s
        
        # Fallback: search all
        for s in self.list_scenarios():
            if s.id == scenario_id:
                return s
        
        return None
    
    def get_scenario_counts(self) -> dict:
        """Get counts of scenarios by type and story."""
        scenarios = self.list_scenarios()
        
        by_story = {}
        by_type = {}
        
        for s in scenarios:
            # Count by story
            by_story[s.story_id] = by_story.get(s.story_id, 0) + 1
            # Count by type
            by_type[s.type] = by_type.get(s.type, 0) + 1
        
        return {
            "total": len(scenarios),
            "by_story": by_story,
            "by_type": by_type
        }
    
    def _load_scenario_file(self, path: Path) -> List[Scenario]:
        """Load scenarios from a JSON file."""
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            return []
        
        story_id = data.get("story_id", "")
        scenarios = []
        
        for s in data.get("scenarios", []):
            scenarios.append(Scenario(
                id=s.get("id", ""),
                name=s.get("name", ""),
                description=s.get("description", ""),
                type=s.get("type", "positive"),
                story_id=story_id,
                coverage=s.get("coverage", []),
                priority=s.get("priority", "medium"),
                status="pending"
            ))
        
        return scenarios
