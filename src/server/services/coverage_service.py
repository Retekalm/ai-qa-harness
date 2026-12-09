"""
Coverage calculation service.
Calculates requirement (AC) coverage from both perspectives:
- Binary: Does each AC have linked scenarios?
- Execution: Do linked tests pass?
"""
import re
import json
from pathlib import Path
from typing import Optional
from . import db_service


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent.parent.parent


def load_all_acs() -> list:
    """
    Load all acceptance criteria from user stories.
    Returns list of {story_id, ac_id, ac_text}
    """
    stories_dir = get_project_root() / "test-data" / "user-stories"
    all_acs = []
    
    for story_file in sorted(stories_dir.glob("US-*.md")):
        # Extract story ID (US-001) from filename like US-001-contact-form.md
        filename = story_file.stem
        story_match = re.match(r'(US-\d{3})', filename)
        story_id = story_match.group(1) if story_match else filename
        content = story_file.read_text()
        
        # Parse acceptance criteria section
        in_ac_section = False
        current_ac_id = None
        current_ac_text = ""
        
        for line in content.split('\n'):
            if '## Acceptance Criteria' in line:
                in_ac_section = True
                continue
            if in_ac_section:
                if line.startswith('## ') and 'Acceptance Criteria' not in line:
                    # Save last AC before exiting section
                    if current_ac_id:
                        all_acs.append({
                            'story_id': story_id,
                            'ac_id': current_ac_id,
                            'ac_text': current_ac_text.strip()
                        })
                    break
                
                # Match AC header like "### AC-001-1: Description"
                if line.strip().startswith('### AC-'):
                    # Save previous AC if any
                    if current_ac_id:
                        all_acs.append({
                            'story_id': story_id,
                            'ac_id': current_ac_id,
                            'ac_text': current_ac_text.strip()
                        })
                    
                    # Parse new AC
                    match = re.match(r'### (AC-\d{3}-\d+):?\s*(.*)', line.strip())
                    if match:
                        current_ac_id = match.group(1)
                        current_ac_text = match.group(2)
                elif current_ac_id and line.strip():
                    # Append to current AC description
                    current_ac_text += " " + line.strip()
        
        # Don't forget the last AC
        if current_ac_id:
            all_acs.append({
                'story_id': story_id,
                'ac_id': current_ac_id,
                'ac_text': current_ac_text.strip()
            })
    
    return all_acs


def load_all_scenarios() -> list:
    """Load all scenarios from generated JSON files."""
    scenarios_dir = get_project_root() / "test-data" / "generated"
    all_scenarios = []
    
    for scenario_file in sorted(scenarios_dir.glob("*.json")):
        try:
            data = json.loads(scenario_file.read_text())
            scenarios = data.get('scenarios', [])
            for s in scenarios:
                all_scenarios.append({
                    'id': s.get('id'),
                    'name': s.get('name'),
                    'story_id': s.get('story_id'),
                    'coverage': s.get('coverage', []),
                    'type': s.get('type'),
                    'priority': s.get('priority')
                })
        except (json.JSONDecodeError, KeyError):
            continue
    
    return all_scenarios


def get_scenario_coverage() -> dict:
    """
    Calculate binary coverage: which ACs have scenarios?
    Returns coverage breakdown and per-AC details.
    """
    all_acs = load_all_acs()
    all_scenarios = load_all_scenarios()
    
    # Build AC -> scenario mapping
    ac_scenarios = {}
    for ac in all_acs:
        ac_scenarios[ac['ac_id']] = {
            'ac_id': ac['ac_id'],
            'story_id': ac['story_id'],
            'ac_text': ac['ac_text'],
            'scenarios': [],
            'scenario_count': 0
        }
    
    # Map scenarios to ACs
    for scenario in all_scenarios:
        for ac_id in scenario.get('coverage', []):
            if ac_id in ac_scenarios:
                ac_scenarios[ac_id]['scenarios'].append({
                    'id': scenario['id'],
                    'name': scenario['name'],
                    'type': scenario['type']
                })
                ac_scenarios[ac_id]['scenario_count'] += 1
    
    # Calculate coverage categories
    fully_covered = []  # 2+ scenarios
    partially_covered = []  # 1 scenario
    not_covered = []  # 0 scenarios
    
    for ac_id, data in ac_scenarios.items():
        if data['scenario_count'] >= 2:
            data['coverage_status'] = 'fully_covered'
            fully_covered.append(data)
        elif data['scenario_count'] == 1:
            data['coverage_status'] = 'partially_covered'
            partially_covered.append(data)
        else:
            data['coverage_status'] = 'not_covered'
            not_covered.append(data)
    
    total = len(all_acs)
    
    return {
        'total_acs': total,
        'summary': {
            'fully_covered': len(fully_covered),
            'partially_covered': len(partially_covered),
            'not_covered': len(not_covered),
            'obsolete': 0,  # Would need manual marking
            'coverage_percent': round((len(fully_covered) + len(partially_covered)) / total * 100, 1) if total > 0 else 0
        },
        'percentages': {
            'fully_covered': round(len(fully_covered) / total * 100, 1) if total > 0 else 0,
            'partially_covered': round(len(partially_covered) / total * 100, 1) if total > 0 else 0,
            'not_covered': round(len(not_covered) / total * 100, 1) if total > 0 else 0,
            'obsolete': 0
        },
        'details': {
            'fully_covered': fully_covered,
            'partially_covered': partially_covered,
            'not_covered': not_covered
        }
    }


def get_execution_coverage(days: int = 30) -> dict:
    """
    Calculate execution-based coverage: which ACs have passing tests?
    Uses test results from the database.
    """
    all_acs = load_all_acs()
    all_scenarios = load_all_scenarios()
    
    # Build scenario -> ACs mapping
    scenario_to_acs = {}
    for scenario in all_scenarios:
        scenario_to_acs[scenario['id']] = scenario.get('coverage', [])
    
    # Get latest test results per test
    with db_service.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT test_name, scenario_id, story_id, status, ac_ids
            FROM test_results
            WHERE id IN (
                SELECT MAX(id) FROM test_results GROUP BY test_name
            )
        """)
        latest_results = [dict(row) for row in cursor.fetchall()]
    
    # Map results to ACs
    ac_results = {ac['ac_id']: {'passed': 0, 'failed': 0, 'total': 0} for ac in all_acs}
    
    for result in latest_results:
        # Get ACs from scenario mapping or ac_ids field
        ac_ids = []
        if result.get('ac_ids'):
            ac_ids = result['ac_ids'].split(',')
        elif result.get('scenario_id') and result['scenario_id'] in scenario_to_acs:
            ac_ids = scenario_to_acs[result['scenario_id']]
        
        for ac_id in ac_ids:
            if ac_id in ac_results:
                ac_results[ac_id]['total'] += 1
                if result['status'] == 'passed':
                    ac_results[ac_id]['passed'] += 1
                elif result['status'] == 'failed':
                    ac_results[ac_id]['failed'] += 1
    
    # Categorize ACs by execution status
    passing = []  # All linked tests pass
    failing = []  # Some tests fail
    untested = []  # No test results
    
    for ac in all_acs:
        ac_id = ac['ac_id']
        result = ac_results.get(ac_id, {'passed': 0, 'failed': 0, 'total': 0})
        
        ac_data = {
            'ac_id': ac_id,
            'story_id': ac['story_id'],
            'ac_text': ac['ac_text'],
            'tests_passed': result['passed'],
            'tests_failed': result['failed'],
            'tests_total': result['total']
        }
        
        if result['total'] == 0:
            ac_data['execution_status'] = 'untested'
            untested.append(ac_data)
        elif result['failed'] > 0:
            ac_data['execution_status'] = 'failing'
            failing.append(ac_data)
        else:
            ac_data['execution_status'] = 'passing'
            passing.append(ac_data)
    
    total = len(all_acs)
    
    return {
        'total_acs': total,
        'summary': {
            'passing': len(passing),
            'failing': len(failing),
            'untested': len(untested),
            'execution_rate': round((len(passing) + len(failing)) / total * 100, 1) if total > 0 else 0,
            'pass_rate': round(len(passing) / (len(passing) + len(failing)) * 100, 1) if (len(passing) + len(failing)) > 0 else 0
        },
        'percentages': {
            'passing': round(len(passing) / total * 100, 1) if total > 0 else 0,
            'failing': round(len(failing) / total * 100, 1) if total > 0 else 0,
            'untested': round(len(untested) / total * 100, 1) if total > 0 else 0
        },
        'details': {
            'passing': passing,
            'failing': failing,
            'untested': untested
        }
    }


def get_combined_coverage(days: int = 30) -> dict:
    """
    Get both scenario coverage and execution coverage combined.
    """
    scenario_cov = get_scenario_coverage()
    execution_cov = get_execution_coverage(days=days)
    
    return {
        'total_acs': scenario_cov['total_acs'],
        'scenario_coverage': {
            'summary': scenario_cov['summary'],
            'percentages': scenario_cov['percentages']
        },
        'execution_coverage': {
            'summary': execution_cov['summary'],
            'percentages': execution_cov['percentages']
        },
        'details': {
            'scenario': scenario_cov['details'],
            'execution': execution_cov['details']
        }
    }


def get_coverage_for_chart() -> dict:
    """
    Get coverage data formatted for the donut chart.
    Uses scenario coverage for the visual breakdown.
    """
    cov = get_scenario_coverage()
    
    return {
        'total': cov['total_acs'],
        'segments': [
            {
                'label': 'Fully Covered',
                'value': cov['summary']['fully_covered'],
                'percent': cov['percentages']['fully_covered'],
                'color': '#3b82f6'  # Blue
            },
            {
                'label': 'Partially Covered',
                'value': cov['summary']['partially_covered'],
                'percent': cov['percentages']['partially_covered'],
                'color': '#f59e0b'  # Amber
            },
            {
                'label': 'Not Covered',
                'value': cov['summary']['not_covered'],
                'percent': cov['percentages']['not_covered'],
                'color': '#ef4444'  # Red
            },
            {
                'label': 'Obsolete',
                'value': cov['summary']['obsolete'],
                'percent': cov['percentages']['obsolete'],
                'color': '#6b7280'  # Gray
            }
        ]
    }
