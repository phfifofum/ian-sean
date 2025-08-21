#!/bin/bash

# Bullion Agents MVP - Startup Script with Service Health Checks
# Ensures all required services are working before starting the system

set -e  # Exit on any error

echo "🚀 Starting Bullion Agents MVP with comprehensive health checks..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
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

# Function to check if a command exists
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_status "error" "$1 is not installed or not in PATH"
        return 1
    fi
    return 0
}

# Function to check if a port is available
check_port() {
    local port=$1
    local service=$2
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null ; then
        print_status "error" "Port $port is already in use (required for $service)"
        return 1
    fi
    return 0
}

# Function to wait for service to be ready
wait_for_service() {
    local url=$1
    local service=$2
    local max_attempts=${3:-30}
    local attempt=1
    
    print_status "info" "Waiting for $service to be ready..."
    while [ $attempt -le $max_attempts ]; do
        if curl -s -f "$url" > /dev/null 2>&1; then
            print_status "success" "$service is ready"
            return 0
        fi
        echo -n "."
        sleep 1
        attempt=$((attempt + 1))
    done
    echo ""
    print_status "error" "$service failed to start within $max_attempts seconds"
    return 1
}

echo "🔍 Pre-flight checks..."

# Check required commands
print_status "info" "Checking required commands..."
check_command "python3" || exit 1
check_command "npm" || exit 1
check_command "docker" || exit 1
check_command "docker-compose" || exit 1
check_command "curl" || exit 1
print_status "success" "All required commands are available"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    print_status "error" "Virtual environment not found. Please run: python3 -m venv .venv"
    exit 1
fi
print_status "success" "Virtual environment found"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    print_status "info" "Installing frontend dependencies..."
    npm install || exit 1
fi
print_status "success" "Frontend dependencies ready"

# Check if required ports are available
print_status "info" "Checking port availability..."
check_port 3000 "React Frontend" || exit 1
check_port 8000 "FastAPI Backend" || exit 1
check_port 7474 "Neo4j Web Interface" || exit 1
check_port 7687 "Neo4j Database" || exit 1
check_port 6379 "Redis" || exit 1
print_status "success" "All required ports are available"

# Check environment variables
print_status "info" "Checking environment variables..."
source .venv/bin/activate

if [ -z "$ANTHROPIC_API_KEY" ] && [ ! -f ".env" ]; then
    print_status "error" "ANTHROPIC_API_KEY not found. Please create .env file with API keys"
    exit 1
fi

if [ -f ".env" ]; then
    source .env
    if [ -z "$ANTHROPIC_API_KEY" ]; then
        print_status "error" "ANTHROPIC_API_KEY not set in .env file"
        exit 1
    fi
    print_status "success" "Environment variables loaded from .env"
else
    print_status "success" "Environment variables found"
fi

# Function to cleanup background processes on exit
cleanup() {
    print_status "info" "Shutting down services..."
    
    # Kill background processes
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
    fi
    
    # Stop Docker services
    print_status "info" "Stopping Docker containers..."
    docker-compose -f docker-compose.dev.yml down -q 2>/dev/null || true
    
    print_status "success" "All services stopped"
    exit 0
}

# Set up trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

echo ""
echo "🚀 Starting services..."

print_status "info" "Starting Docker services (Neo4j + Redis)..."
docker-compose -f docker-compose.dev.yml up -d

# Wait for Docker services to be ready
wait_for_service "http://localhost:7474" "Neo4j Web Interface" 60 || exit 1
wait_for_service "http://localhost:6379" "Redis" 30 || {
    # Redis doesn't have HTTP endpoint, check with redis-cli or netcat
    if ! nc -z localhost 6379 2>/dev/null; then
        print_status "error" "Redis is not responding on port 6379"
        exit 1
    fi
    print_status "success" "Redis is ready"
}

print_status "info" "Starting FastAPI backend on http://localhost:8000..."
python src/main.py &
BACKEND_PID=$!

# Wait for backend to be ready
wait_for_service "http://localhost:8000/health" "FastAPI Backend" 60 || exit 1

# Test critical backend endpoints
print_status "info" "Testing backend services..."
if ! curl -s -f "http://localhost:8000/sources" > /dev/null; then
    print_status "error" "Backend /sources endpoint not responding"
    exit 1
fi

if ! curl -s "http://localhost:8000/api/neo4j-graph" | grep -q "nodes" 2>/dev/null; then
    print_status "error" "Neo4j integration not working"
    exit 1
fi

print_status "success" "Backend services verified"

print_status "info" "Starting React frontend on http://localhost:3000..."
npm run frontend &
FRONTEND_PID=$!

# Wait for frontend to be ready
wait_for_service "http://localhost:3000" "React Frontend" 30 || exit 1

echo ""
echo "✅ Bullion Agents MVP is now running!"
echo ""
echo "🔗 Available services:"
echo "   📊 Frontend (React):     http://localhost:3000"
echo "   🔌 Backend API:          http://localhost:8000"
echo "   📖 API Documentation:    http://localhost:8000/docs"
echo "   🔍 Alternative API Docs: http://localhost:8000/redoc"
echo ""
echo "🎯 Key endpoints to try:"
echo "   GET /health              - Health check"
echo "   GET /sources             - List all news sources"
echo "   GET /articles            - List stored articles"
echo "   GET /search?q=gold       - Search articles"
echo "   POST /dev/ingest-sample  - Process sample articles"
echo "   GET /agent?q=your_query  - News agent with LangGraph"
echo ""
echo "💡 Features included:"
echo "   ✅ YouTube video transcription (Google/YouTube APIs)"
echo "   ✅ Claude Sonnet 4 for all text processing"
echo "   ✅ Metal Daily redirect resolution"
echo "   ✅ Multi-source RSS feed processing"
echo "   ✅ Graph RAG with Neo4j (optional)"
echo "   ✅ Professional news agent reports"
echo "   ✅ Daily job system for automated crawling"
echo ""
echo "📅 Daily Job Commands:"
echo "   Run now:      ./scripts/run_daily_job.sh"
echo "   Schedule:     python scripts/job_scheduler.py run &"
echo "   With URLs:    ./scripts/run_daily_job.sh --urls https://example.com"
echo ""
echo "Press Ctrl+C to stop all services..."

# Wait for background processes
wait $BACKEND_PID $FRONTEND_PID