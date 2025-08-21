#!/bin/bash

# Daily News Crawl Job Wrapper Script
# Simple wrapper for running the daily crawl job with proper environment setup

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    local status=$1
    local message=$2
    case $status in
        "success") echo -e "${GREEN}✅ $message${NC}" ;;
        "error") echo -e "${RED}❌ $message${NC}" ;;
        "warning") echo -e "${YELLOW}⚠️  $message${NC}" ;;
        "info") echo -e "ℹ️  $message" ;;
    esac
}

# Check if we're in the right directory
if [ ! -f "$PROJECT_DIR/pyproject.toml" ]; then
    print_status "error" "Not in project root directory. Expected to find pyproject.toml"
    exit 1
fi

# Change to project directory
cd "$PROJECT_DIR"

print_status "info" "Starting daily news crawl job..."

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    print_status "error" "Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
print_status "info" "Activating virtual environment..."
source .venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_status "error" ".env file not found. Please configure environment variables."
    exit 1
fi

# Load environment variables  
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Check for required API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    print_status "error" "ANTHROPIC_API_KEY not set in .env file"
    exit 1
fi

print_status "info" "Environment configured, starting crawl job..."

# Create logs directory
mkdir -p "$SCRIPT_DIR/logs"

# Run the daily crawl job using UV
if uv run python "$SCRIPT_DIR/daily_crawl.py" "$@"; then
    print_status "success" "Daily crawl job completed successfully"
else
    print_status "error" "Daily crawl job failed"
    exit 1
fi

print_status "info" "Job finished. Check logs in $SCRIPT_DIR/logs/"