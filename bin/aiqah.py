#!/usr/bin/env python3
"""
AI-QA Harness CLI

Usage:
    aiqah serve [--host HOST] [--port PORT]
    aiqah run [--story STORY]
    aiqah report [health|coverage|trends]
    aiqah generate <story_id>
    aiqah status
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
    import requests
    
    print("🧪 Running tests...")
    
    # Check if server is running
    try:
        health = requests.get("http://127.0.0.1:8000/api/health", timeout=2)
        if health.status_code != 200:
            raise Exception()
    except:
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)
    
    # Start execution via API
    resp = requests.post("http://127.0.0.1:8000/api/run")
    data = resp.json()
    exec_id = data.get("execution_id")
    
    if not exec_id:
        print(f"❌ Failed to start: {data}")
        sys.exit(1)
    
    print(f"📋 Execution ID: {exec_id}")
    
    # Poll for completion
    import time
    while True:
        status = requests.get(f"http://127.0.0.1:8000/api/run/{exec_id}").json()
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
    import requests
    
    report_type = args.type or "health"
    
    print(f"📊 Generating {report_type} report...")
    
    try:
        if report_type == "health":
            resp = requests.get("http://127.0.0.1:8000/api/insights/suggestions")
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
            resp = requests.get("http://127.0.0.1:8000/api/coverage")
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
            resp = requests.get("http://127.0.0.1:8000/api/analytics/trends/pass-rate")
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
    
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Start with: aiqah serve")
        sys.exit(1)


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
    import requests
    
    print("📊 AI-QA Harness Status")
    print("=" * 40)
    
    # Check server
    try:
        health = requests.get("http://127.0.0.1:8000/api/health", timeout=2)
        if health.status_code == 200:
            print("🟢 Server: Running")
        else:
            print("🔴 Server: Error")
    except:
        print("🔴 Server: Not running")
        return
    
    # Get summary
    try:
        summary = requests.get("http://127.0.0.1:8000/api/analytics/summary").json()
        print(f"📋 Total Tests:    {summary.get('total_tests', '--')}")
        print(f"🎯 Total Runs:     {summary.get('total_executions', '--')}")
        print(f"✅ Latest Passed:  {summary.get('latest_passed', '--')}")
        print(f"❌ Latest Failed:  {summary.get('latest_failed', '--')}")
        
        # Health score
        health_data = requests.get("http://127.0.0.1:8000/api/insights/health-score").json()
        score = health_data.get("health_score", "--")
        print(f"💚 Health Score:   {score}/100")
    except Exception as e:
        print(f"⚠️  Could not fetch stats: {e}")


def main():
    parser = argparse.ArgumentParser(
        prog="aiqah",
        description="AI-QA Harness - AI-powered test automation"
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
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    commands = {
        "serve": cmd_serve,
        "run": cmd_run,
        "report": cmd_report,
        "generate": cmd_generate,
        "status": cmd_status,
    }
    
    commands[args.command](args)


if __name__ == "__main__":
    main()
