#!/usr/bin/env python3
"""
AI-QA Harness CLI

Usage:
    aiqah serve [--host HOST] [--port PORT]
    aiqah run [--story STORY]
    aiqah report [health|coverage|trends]
    aiqah generate <story_id>
    aiqah status
    aiqah project list
    aiqah project create <name> --url <url>
    aiqah project use <slug>
    aiqah project info [slug]
    aiqah project delete <slug>
    
Global options:
    --project <slug>    Run command in context of specific project
"""

import argparse
import subprocess
import sys
import os
import json
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent.parent
VENV_PYTHON = PROJECT_ROOT / ".venv" / "bin" / "python"
API_BASE = "http://127.0.0.1:8000/api"

# Global project context (set by --project flag)
_project_context = None


def api_request(method, endpoint, json_data=None, params=None):
    """Make an API request with optional project context."""
    import requests
    
    url = API_BASE + endpoint
    headers = {}
    
    if _project_context:
        headers["X-Project-ID"] = _project_context
    
    try:
        if method == "GET":
            resp = requests.get(url, headers=headers, params=params, timeout=10)
        elif method == "POST":
            resp = requests.post(url, headers=headers, json=json_data, timeout=30)
        elif method == "PUT":
            resp = requests.put(url, headers=headers, json=json_data, timeout=10)
        elif method == "DELETE":
            resp = requests.delete(url, headers=headers, params=params, timeout=10)
        else:
            raise ValueError(f"Unknown method: {method}")
        
        return resp
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)


def check_server():
    """Check if server is running."""
    import requests
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=2)
        return resp.status_code == 200
    except:
        return False


def cmd_serve(args):
    """Start the API server."""
    print(f"🚀 Starting AI-QA Harness server on {args.host}:{args.port}...")
    env = os.environ.copy()
    env["PYTHONPATH"] = ""
    
    subprocess.run([
        str(VENV_PYTHON), "-m", "uvicorn",
        "src.server.main:app",
        "--host", args.host,
        "--port", str(args.port),
        "--reload"
    ], cwd=PROJECT_ROOT, env=env)


def cmd_run(args):
    """Run all tests or tests for a specific story."""
    print("🧪 Running tests...")
    
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    # Start execution via API
    resp = api_request("POST", "/run")
    data = resp.json()
    exec_id = data.get("execution_id")
    
    if not exec_id:
        print(f"❌ Failed to start: {data}")
        sys.exit(1)
    
    print(f"📋 Execution ID: {exec_id}")
    
    # Poll for completion
    import time
    while True:
        status = api_request("GET", f"/run/{exec_id}").json()
        passed = status.get("passed", 0)
        failed = status.get("failed", 0)
        total = status.get("total", 0)
        
        print(f"\r   Progress: {passed + failed}/{total} ", end="", flush=True)
        
        if status.get("status") in ["complete", "failed", "cancelled"]:
            break
        time.sleep(2)
    
    print()  # newline
    
    # Final results
    if status.get("status") == "complete":
        print(f"✅ Passed: {passed}/{total}")
    else:
        print(f"❌ Failed: {failed} tests")
        print(f"✅ Passed: {passed} tests")
    
    # Show duration
    duration = status.get("duration_seconds")
    if duration:
        print(f"⏱️  Duration: {duration:.1f}s")


def cmd_report(args):
    """Generate a report."""
    report_type = args.type or "health"
    
    print(f"📊 Generating {report_type} report...")
    
    if report_type == "health":
        resp = api_request("GET", "/insights/suggestions")
        data = resp.json()
        print(f"\n{'='*50}")
        print(f"TEST SUITE HEALTH REPORT")
        print(f"{'='*50}")
        print(f"Health Score: {data.get('health_score', '--')}/100")
        print(f"Flaky Tests:  {data.get('summary', {}).get('flaky_tests', 0)}")
        print(f"Slow Tests:   {data.get('summary', {}).get('slow_tests', 0)}")
        
        suggestions = data.get("suggestions", [])
        if suggestions:
            print(f"\nRecommendations:")
            for s in suggestions[:5]:
                print(f"  [{s['priority'].upper()}] {s['action']}")
    
    elif report_type == "coverage":
        resp = api_request("GET", "/coverage")
        data = resp.json()
        summary = data.get("scenario_coverage", {}).get("summary", {})
        print(f"\n{'='*50}")
        print(f"COVERAGE REPORT")
        print(f"{'='*50}")
        print(f"Total ACs:        {data.get('total_acs', '--')}")
        print(f"Fully Covered:    {summary.get('fully_covered', 0)}")
        print(f"Partially:        {summary.get('partially_covered', 0)}")
        print(f"Not Covered:      {summary.get('not_covered', 0)}")
        print(f"Coverage %:       {summary.get('coverage_percent', 0)}%")
    
    elif report_type == "trends":
        resp = api_request("GET", "/analytics/trends/pass-rate")
        data = resp.json()
        trends = data.get("trends", [])
        print(f"\n{'='*50}")
        print(f"PASS RATE TRENDS")
        print(f"{'='*50}")
        if trends:
            for t in trends[-7:]:  # Last 7 days
                bar = "█" * int(t.get("pass_rate", 0) / 10)
                print(f"{t['date']}: {bar} {t.get('pass_rate', 0)}%")
        else:
            print("No trend data yet. Run more tests!")
    
    print()


def cmd_generate(args):
    """Generate scenarios for a user story (placeholder - requires Hermes)."""
    story_id = args.story_id.upper()
    
    print(f"🤖 Scenario generation for {story_id}")
    print()
    print("To generate scenarios with AI, use Hermes:")
    print(f'  "Generate test scenarios for {story_id}"')
    print()
    print("Or manually add scenarios to:")
    print(f"  test-data/generated/{story_id}-scenarios.json")


def cmd_status(args):
    """Show current status."""
    print("📊 AI-QA Harness Status")
    print("=" * 40)
    
    # Check server
    if not check_server():
        print("🔴 Server: Not running")
        return
    
    print("🟢 Server: Running")
    
    # Get active project
    resp = api_request("GET", "/projects/active")
    active = resp.json()
    if active.get("active_project"):
        proj = active["active_project"]
        print(f"📁 Project: {proj.get('name', proj.get('slug', 'Unknown'))}")
    else:
        print("📁 Project: (Legacy Mode)")
    
    # Get summary
    try:
        summary = api_request("GET", "/analytics/summary").json()
        print(f"📋 Total Tests:    {summary.get('total_tests', '--')}")
        print(f"🎯 Total Runs:     {summary.get('total_executions', '--')}")
        print(f"✅ Latest Passed:  {summary.get('latest_passed', '--')}")
        print(f"❌ Latest Failed:  {summary.get('latest_failed', '--')}")
        
        # Health score
        health_data = api_request("GET", "/insights/health-score").json()
        score = health_data.get("health_score", "--")
        print(f"💚 Health Score:   {score}/100")
    except Exception as e:
        print(f"⚠️  Could not fetch stats: {e}")


# ============ Project Commands ============

def cmd_project(args):
    """Handle project subcommands."""
    if args.project_command == "list":
        cmd_project_list(args)
    elif args.project_command == "create":
        cmd_project_create(args)
    elif args.project_command == "use":
        cmd_project_use(args)
    elif args.project_command == "info":
        cmd_project_info(args)
    elif args.project_command == "delete":
        cmd_project_delete(args)
    else:
        print("Unknown project command. Use: list, create, use, info, delete")
        sys.exit(1)


def cmd_project_list(args):
    """List all projects."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    resp = api_request("GET", "/projects")
    data = resp.json()
    
    projects = data.get("projects", [])
    active_slug = data.get("active_project")
    
    if not projects:
        print("No projects found.")
        print("\nCreate one with: aiqah project create \"My Project\" --url https://example.com")
        return
    
    # Header
    print(f"{'SLUG':<25} {'NAME':<25} {'URL':<35} {'STORIES':<8} {'ACTIVE'}")
    print("-" * 100)
    
    for p in projects:
        slug = p.get("slug", "")[:24]
        name = p.get("name", "")[:24]
        url = p.get("target_url", "")[:34]
        stories = p.get("story_count", 0)
        active = "✓" if p.get("is_active") else ""
        
        print(f"{slug:<25} {name:<25} {url:<35} {stories:<8} {active}")
    
    print()
    print(f"Total: {len(projects)} project(s)")


def cmd_project_create(args):
    """Create a new project."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    print(f"Creating project: {args.name}")
    
    payload = {
        "name": args.name,
        "target_url": args.url,
        "target_type": args.type or "web",
        "description": args.description or ""
    }
    
    if args.slug:
        payload["slug"] = args.slug
    
    resp = api_request("POST", "/projects", json_data=payload)
    
    if resp.status_code == 200:
        data = resp.json()
        print(f"✅ Project created!")
        print(f"   Slug:      {data.get('slug')}")
        print(f"   Directory: {data.get('directory')}")
        print()
        print(f"Switch to it with: aiqah project use {data.get('slug')}")
    else:
        error = resp.json()
        print(f"❌ Failed: {error.get('detail', error)}")
        sys.exit(1)


def cmd_project_use(args):
    """Set the active project."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    resp = api_request("POST", f"/projects/{args.slug}/activate")
    
    if resp.status_code == 200:
        data = resp.json()
        print(f"✅ Switched to: {args.slug}")
    else:
        error = resp.json()
        print(f"❌ Failed: {error.get('detail', 'Project not found')}")
        sys.exit(1)


def cmd_project_info(args):
    """Show project details."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    slug = args.slug
    
    # If no slug provided, show active project
    if not slug:
        resp = api_request("GET", "/projects/active")
        data = resp.json()
        if not data.get("active_project"):
            print("No active project. Specify a slug or use: aiqah project use <slug>")
            return
        slug = data["active_project"].get("slug")
    
    resp = api_request("GET", f"/projects/{slug}")
    
    if resp.status_code != 200:
        print(f"❌ Project not found: {slug}")
        sys.exit(1)
    
    p = resp.json()
    
    print(f"{'='*50}")
    print(f"PROJECT: {p.get('name')}")
    print(f"{'='*50}")
    print(f"Slug:        {p.get('slug')}")
    print(f"URL:         {p.get('target_url')}")
    print(f"Type:        {p.get('target_type')}")
    print(f"Description: {p.get('description') or '(none)'}")
    print(f"Directory:   {p.get('directory')}")
    print(f"Created:     {p.get('created_at', '')[:10]}")
    print(f"Active:      {'Yes' if p.get('is_active') else 'No'}")
    
    # Get paths
    paths_resp = api_request("GET", f"/projects/{slug}/paths")
    if paths_resp.status_code == 200:
        paths = paths_resp.json()
        print()
        print("Paths:")
        for name, path in paths.get("paths", {}).items():
            exists = "✓" if paths.get("exists", {}).get(name) else "✗"
            print(f"  {name}: {path} [{exists}]")


def cmd_project_delete(args):
    """Delete a project."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    # Confirm
    if not args.force:
        confirm = input(f"Delete project '{args.slug}'? This cannot be undone. [y/N]: ")
        if confirm.lower() != "y":
            print("Cancelled.")
            return
    
    params = {"hard_delete": args.hard} if args.hard else {}
    resp = api_request("DELETE", f"/projects/{args.slug}", params=params)
    
    if resp.status_code == 200:
        data = resp.json()
        print(f"✅ {data.get('message', 'Project deleted')}")
    else:
        error = resp.json()
        print(f"❌ Failed: {error.get('detail', 'Unknown error')}")
        sys.exit(1)


def cmd_migrate_legacy(args):
    """Migrate legacy data to project structure."""
    if not check_server():
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    print(f"🔄 Migrating legacy data to project: {args.slug}")
    print()
    
    params = {"slug": args.slug}
    if args.copy:
        params["use_git_mv"] = False
    
    resp = api_request("POST", "/projects/migrate-legacy", params=params)
    
    if resp.status_code == 200:
        data = resp.json()
        print()
        print(f"✅ {data.get('message', 'Migration complete')}")
    else:
        try:
            error = resp.json()
            print(f"❌ Failed: {error.get('detail', error)}")
        except:
            print(f"❌ Failed: {resp.text}")
        sys.exit(1)


def main():
    global _project_context
    
    parser = argparse.ArgumentParser(
        prog="aiqah",
        description="AI-QA Harness - AI-powered test automation"
    )
    
    # Global --project flag
    parser.add_argument(
        "--project", "-p",
        metavar="SLUG",
        help="Run command in context of specific project"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # serve
    serve_parser = subparsers.add_parser("serve", help="Start API server")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host (default: 127.0.0.1)")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    
    # run
    run_parser = subparsers.add_parser("run", help="Run tests")
    run_parser.add_argument("--story", help="Run tests for specific story (e.g., US-001)")
    
    # report
    report_parser = subparsers.add_parser("report", help="Generate report")
    report_parser.add_argument("type", nargs="?", choices=["health", "coverage", "trends"], default="health")
    
    # generate
    gen_parser = subparsers.add_parser("generate", help="Generate scenarios")
    gen_parser.add_argument("story_id", help="Story ID (e.g., US-001)")
    
    # status
    subparsers.add_parser("status", help="Show status")
    
    # project
    project_parser = subparsers.add_parser("project", help="Project management")
    project_subparsers = project_parser.add_subparsers(dest="project_command")
    
    # project list
    project_subparsers.add_parser("list", help="List all projects")
    
    # project create
    project_create = project_subparsers.add_parser("create", help="Create a new project")
    project_create.add_argument("name", help="Project name")
    project_create.add_argument("--url", required=True, help="Target URL")
    project_create.add_argument("--slug", help="URL-friendly slug (auto-generated if not provided)")
    project_create.add_argument("--type", choices=["web", "api", "mobile_web"], default="web")
    project_create.add_argument("--description", help="Project description")
    
    # project use
    project_use = project_subparsers.add_parser("use", help="Set active project")
    project_use.add_argument("slug", help="Project slug")
    
    # project info
    project_info = project_subparsers.add_parser("info", help="Show project details")
    project_info.add_argument("slug", nargs="?", help="Project slug (default: active project)")
    
    # project delete
    project_delete = project_subparsers.add_parser("delete", help="Delete a project")
    project_delete.add_argument("slug", help="Project slug")
    project_delete.add_argument("--hard", action="store_true", help="Permanently delete files")
    project_delete.add_argument("--force", "-f", action="store_true", help="Skip confirmation")
    
    # migrate-legacy (top-level command)
    migrate_parser = subparsers.add_parser("migrate-legacy", help="Migrate legacy data to project structure")
    migrate_parser.add_argument("--slug", default="norcilia-foundation", help="Project slug (default: norcilia-foundation)")
    migrate_parser.add_argument("--copy", action="store_true", help="Copy files instead of git mv")
    
    args = parser.parse_args()
    
    # Set global project context
    if args.project:
        _project_context = args.project
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    commands = {
        "serve": cmd_serve,
        "run": cmd_run,
        "report": cmd_report,
        "generate": cmd_generate,
        "status": cmd_status,
        "project": cmd_project,
        "migrate-legacy": cmd_migrate_legacy,
    }
    
    commands[args.command](args)


if __name__ == "__main__":
    main()
