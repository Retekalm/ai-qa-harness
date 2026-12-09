#!/bin/bash

# AI-QA Harness - Startup Script
# Launches the FastAPI server and opens the dashboard

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║               AI-QA Harness - Starting...                    ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"

# Check if venv exists
if [ ! -d ".venv" ]; then
    echo "Error: Virtual environment not found. Run: python3 -m venv .venv"
    exit 1
fi

# Activate venv
source .venv/bin/activate

# Check for required packages
if ! python -c "import fastapi" 2>/dev/null; then
    echo -e "${BLUE}Installing FastAPI and Uvicorn...${NC}"
    pip install fastapi uvicorn
fi

# Set PYTHONPATH to avoid Hermes conflicts
export PYTHONPATH=""

# Check if port 8000 is available
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "Error: Port 8000 is already in use"
    echo "Either stop the existing server or change the port in config.py"
    exit 1
fi

echo -e "${GREEN}Starting server at http://127.0.0.1:8000${NC}"
echo ""

# Open browser after a short delay (background)
(sleep 2 && open "http://127.0.0.1:8000") &

# Start the server
python -m src.server.main
