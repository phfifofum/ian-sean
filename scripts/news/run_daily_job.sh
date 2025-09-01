#!/bin/bash

# Daily News Crawl Job Wrapper Script
# Simple wrapper for running the daily crawl job with proper environment setup
# Usage: ./run_daily_job.sh [--clear]
# Default behavior: preserve existing data (incremental crawl)
# Use --clear flag to start fresh

set -e

# Parse command line arguments
CLEAR_DB="false"  # Default: preserve existing data
for arg in "$@"; do
    case $arg in
        --clear)
            CLEAR_DB="true"
            shift
            ;;
        *)
            # Unknown option
            ;;
    esac
done

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"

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

# Ensure we start with clean environment
unset VIRTUAL_ENV 2>/dev/null || true

# Sync dependencies to ensure everything is installed
print_status "info" "Syncing dependencies..."
uv sync
print_status "success" "Dependencies synced"

# Activate the correct virtual environment
print_status "info" "Activating virtual environment at /Users/ian/s2s-agent/saas-agents/.venv..."
source /Users/ian/s2s-agent/saas-agents/.venv/bin/activate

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

# Check if ports are available
print_status "info" "Checking if Elasticsearch and Neo4j are running..."

# Kill any existing processes on required ports
print_status "info" "Stopping existing services if running..."
pkill -f "java.*elasticsearch" 2>/dev/null || true
pkill -f "neo4j" 2>/dev/null || true
lsof -ti:8000 | xargs kill -9 2>/dev/null || true

# Wait for ports to be freed
sleep 3

# Start Elasticsearch and Neo4j using Docker
print_status "info" "Starting Elasticsearch and Neo4j..."
if docker-compose -f docker-compose.dev.yml up -d; then
    print_status "success" "Docker services started"
else
    print_status "error" "Failed to start Docker services"
    exit 1
fi

# Wait for services to be ready with health checks
print_status "info" "Waiting for services to be ready..."
sleep 10

# Check Elasticsearch health
print_status "info" "Checking Elasticsearch health..."
for i in {1..30}; do
    if curl -s http://localhost:9200/_cluster/health | grep -q '"status":"green\|yellow"'; then
        print_status "success" "Elasticsearch is ready"
        break
    fi
    sleep 2
done

# Check Neo4j health
print_status "info" "Checking Neo4j health..."
for i in {1..30}; do
    if curl -s -u neo4j:devpassword http://localhost:7474/db/neo4j/tx/commit -H "Content-Type: application/json" -d '{"statements":[{"statement":"RETURN 1 AS test"}]}' | grep -q "test"; then
        print_status "success" "Neo4j is ready"
        break
    fi
    sleep 2
done

# Start FastAPI server in background
print_status "info" "Starting FastAPI server..."
uv run python src/main.py &
SERVER_PID=$!

# Wait for server to start
sleep 5

# Check if server is running
if curl -s http://localhost:8000/health > /dev/null; then
    print_status "success" "FastAPI server is running"
else
    print_status "error" "FastAPI server failed to start"
    kill $SERVER_PID 2>/dev/null || true
    exit 1
fi

# Conditionally clear databases based on command line argument
if [ "$CLEAR_DB" = "true" ]; then
    print_status "info" "Clearing databases for fresh crawl..."
    if curl -X DELETE http://localhost:8000/dev/clear-databases > /dev/null 2>&1; then
        print_status "success" "Databases cleared"
    else
        print_status "warning" "Database clearing failed (may not exist yet)"
    fi
else
    print_status "info" "Preserving existing database content for incremental crawl..."
fi

print_status "info" "Environment configured, starting crawl job..."

# Create logs directory
mkdir -p "$SCRIPT_DIR/logs"

# Run the daily crawl job using the FastAPI endpoint (synchronous)
print_status "info" "Running daily crawl via API (with full logs)..."

# Create timestamped log file
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="$SCRIPT_DIR/logs/daily_crawl_$TIMESTAMP.log"

print_status "info" "Full logs will be saved to: $LOG_FILE"

# Run crawl with comprehensive logging
if curl -v -X POST http://localhost:8000/crawl/daily 2>&1 | tee "$LOG_FILE"; then
    print_status "success" "Daily crawl job completed successfully"
    
    # Show summary from logs
    print_status "info" "Crawl Summary:"
    echo "=== Articles Processed ==="
    grep -E "(Storing article|✅ Stored article)" "$LOG_FILE" | tail -10
    echo "=== Neo4j Storage ==="
    grep -E "(GRAPH RAG STORAGE|Relations:|entities|topics)" "$LOG_FILE" | tail -10
    echo "=== Any Errors ==="
    grep -i "error\|failed\|exception" "$LOG_FILE" | tail -5
    
else
    print_status "error" "Daily crawl job failed"
    print_status "error" "Check logs at: $LOG_FILE"
    
    # Show recent errors
    if [ -f "$LOG_FILE" ]; then
        echo "=== Recent Errors ==="
        grep -i "error\|failed\|exception" "$LOG_FILE" | tail -10
    fi
    
    kill $SERVER_PID 2>/dev/null || true
    exit 1
fi

# Keep server running or stop it (uncomment next line to stop)
# kill $SERVER_PID 2>/dev/null || true

print_status "info" "Job finished. Check logs in $SCRIPT_DIR/logs/"