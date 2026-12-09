"""
User Story Service.

Handles reading and parsing user story markdown files.
"""

import re
import json
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, asdict


@dataclass
class AcceptanceCriteria:
    """Single acceptance criterion."""
    id: str
    title: str
    given: str = ""
    when: str = ""
    then: str = ""


@dataclass
class StorySummary:
    """Summary info for story listing."""
    id: str
    title: str
    description: str
    priority: str
    ac_count: int
    scenario_count: int
    test_count: int
    
    def to_dict(self):
        return asdict(self)


@dataclass
class StoryDetail:
    """Full story details."""
    id: str
    title: str
    description: str
    user_story: str
    target_url: str
    priority: str
    acceptance_criteria: List[AcceptanceCriteria]
    scenario_count: int
    test_count: int
    
    def to_dict(self):
        d = asdict(self)
        return d


class StoryService:
    """Service for managing user stories."""
    
    def __init__(self, stories_dir: Path, scenarios_dir: Path, tests_dir: Path):
        self.stories_dir = stories_dir
        self.scenarios_dir = scenarios_dir
        self.tests_dir = tests_dir
    
    def list_stories(self) -> List[StorySummary]:
        """List all user stories with summary info."""
        stories = []
        
        for md_file in sorted(self.stories_dir.glob("US-*.md")):
            # Extract story ID: US-001-contact-form.md -> US-001
            parts = md_file.stem.split("-")
            if len(parts) >= 2:
                story_id = f"{parts[0]}-{parts[1]}"
            else:
                continue
                
            content = md_file.read_text()
            parsed = self._parse_markdown(content)
            
            stories.append(StorySummary(
                id=story_id,
                title=parsed.get("title", "Unknown"),
                description=parsed.get("user_story", ""),
                priority=parsed.get("priority", "Medium"),
                ac_count=len(parsed.get("acceptance_criteria", [])),
                scenario_count=self._count_scenarios(story_id),
                test_count=self._count_tests(story_id)
            ))
        
        return stories
    
    def get_story(self, story_id: str) -> Optional[StoryDetail]:
        """Get full details for a single story."""
        # Find the markdown file
        matching_files = list(self.stories_dir.glob(f"{story_id}-*.md"))
        if not matching_files:
            return None
        
        content = matching_files[0].read_text()
        parsed = self._parse_markdown(content)
        
        return StoryDetail(
            id=story_id,
            title=parsed.get("title", "Unknown"),
            description=parsed.get("description", ""),
            user_story=parsed.get("user_story", ""),
            target_url=parsed.get("target_url", ""),
            priority=parsed.get("priority", "Medium"),
            acceptance_criteria=parsed.get("acceptance_criteria", []),
            scenario_count=self._count_scenarios(story_id),
            test_count=self._count_tests(story_id)
        )
    
    def _parse_markdown(self, content: str) -> dict:
        """Parse user story markdown into structured data."""
        result = {
            "title": "",
            "description": "",
            "user_story": "",
            "target_url": "",
            "priority": "Medium",
            "acceptance_criteria": []
        }
        
        lines = content.split("\n")
        
        # Extract title from first H1
        for line in lines:
            if line.startswith("# "):
                # Format: "# US-001: Contact Form Submission"
                match = re.match(r"# US-\d+:\s*(.+)", line)
                if match:
                    result["title"] = match.group(1).strip()
                break
        
        # Extract user story
        user_story_parts = []
        for line in lines:
            if "**As a**" in line:
                user_story_parts.append(line.replace("**As a**", "As a").replace("**", "").strip())
            elif "**I want to**" in line:
                user_story_parts.append(line.replace("**I want to**", "I want to").replace("**", "").strip())
            elif "**So that**" in line:
                user_story_parts.append(line.replace("**So that**", "So that").replace("**", "").strip())
        result["user_story"] = " ".join(user_story_parts)
        
        # Extract target URL
        for line in lines:
            if "**URL:**" in line:
                match = re.search(r"\*\*URL:\*\*\s*(.+)", line)
                if match:
                    result["target_url"] = match.group(1).strip()
                break
        
        # Extract acceptance criteria
        current_ac = None
        ac_content = []
        
        for i, line in enumerate(lines):
            # New AC header: ### AC-001-1: Title
            ac_match = re.match(r"###\s*(AC-\d+-\d+):\s*(.+)", line)
            if ac_match:
                # Save previous AC if exists
                if current_ac:
                    result["acceptance_criteria"].append(
                        self._parse_ac(current_ac, ac_content)
                    )
                current_ac = {"id": ac_match.group(1), "title": ac_match.group(2).strip()}
                ac_content = []
            elif current_ac:
                # Check if we hit a new section
                if line.startswith("## ") or (line.startswith("### ") and not line.startswith("### AC-")):
                    result["acceptance_criteria"].append(
                        self._parse_ac(current_ac, ac_content)
                    )
                    current_ac = None
                    ac_content = []
                elif line.strip():
                    ac_content.append(line)
        
        # Don't forget last AC
        if current_ac:
            result["acceptance_criteria"].append(
                self._parse_ac(current_ac, ac_content)
            )
        
        return result
    
    def _parse_ac(self, ac_header: dict, content_lines: List[str]) -> AcceptanceCriteria:
        """Parse acceptance criteria content."""
        given = ""
        when = ""
        then = ""
        
        full_content = " ".join(content_lines)
        
        # Extract Given/When/Then
        given_match = re.search(r"\*\*Given\*\*\s*(.+?)(?=\s*\*\*When\*\*|\s*\*\*Then\*\*|$)", full_content)
        when_match = re.search(r"\*\*When\*\*\s*(.+?)(?=\s*\*\*Then\*\*|$)", full_content)
        then_match = re.search(r"\*\*Then\*\*\s*(.+?)(?=\s*\*\*And\*\*|$)", full_content)
        
        if given_match:
            given = given_match.group(1).strip()
        if when_match:
            when = when_match.group(1).strip()
        if then_match:
            then = then_match.group(1).strip()
        
        return AcceptanceCriteria(
            id=ac_header["id"],
            title=ac_header["title"],
            given=given,
            when=when,
            then=then
        )
    
    def _count_scenarios(self, story_id: str) -> int:
        """Count scenarios for a story."""
        scenario_file = self.scenarios_dir / f"{story_id}-scenarios.json"
        if not scenario_file.exists():
            return 0
        
        try:
            data = json.loads(scenario_file.read_text())
            return len(data.get("scenarios", []))
        except (json.JSONDecodeError, FileNotFoundError):
            return 0
    
    def _count_tests(self, story_id: str) -> int:
        """Count tests for a story by reading the test file."""
        # Test files are named like test_US001_contact_form.py
        story_num = story_id.replace("-", "")  # US-001 -> US001
        
        for test_file in self.tests_dir.glob(f"test_{story_num}*.py"):
            content = test_file.read_text()
            # Count test functions
            return len(re.findall(r"def test_", content))
        
        return 0
