#!/bin/bash

# Bullion Agents - Complete Service Management Script
# Restarts Docker containers AND Python backend + frontend (preserves all data)

echo "🚀 BULLION AGENTS - COMPLETE SYSTEM RESTART"
echo "============================================"
echo "⚠️  This script preserves ALL existing data"

# Check if user wants to stop services
if [ "$1" = "stop" ]; then
    echo "🛑 STOPPING COMPLETE SYSTEM..."
    echo "=============================="
    
    # Navigate to project root
    cd "$(dirname "$0")/.."
    PROJECT_ROOT=$(pwd)
    echo "📂 Project root: $PROJECT_ROOT"
    
    echo ""
    echo "🔪 Stopping application services..."
    echo "=================================="
    
    # Stop services using saved PIDs if available
    if [ -f "logs/backend.pid" ]; then
        BACKEND_PID=$(cat logs/backend.pid)
        echo "🛑 Stopping backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null || echo "   Backend process not found"
        rm -f logs/backend.pid
    fi
    
    if [ -f "logs/frontend.pid" ]; then
        FRONTEND_PID=$(cat logs/frontend.pid)
        echo "🛑 Stopping frontend (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null || echo "   Frontend process not found"
        rm -f logs/frontend.pid
    fi
    
    # Kill any remaining processes
    echo "🔪 Killing any remaining Python/FastAPI processes..."
    pkill -f "python.*src/main.py" || echo "   No main.py processes found"
    pkill -f "uvicorn.*main:app" || echo "   No uvicorn processes found"
    
    echo "🔪 Killing any remaining Node/Vite processes..."
    pkill -f "vite" || echo "   No Vite processes found"
    pkill -f "node.*src-ui" || echo "   No Node src-ui processes found"
    
    echo ""
    echo "🐳 Stopping Docker containers..."
    echo "==============================="
    
    # Stop Docker containers (preserving volumes/data)
    if [ -f "docker-compose.dev.yml" ]; then
        docker-compose -f docker-compose.dev.yml down
        echo "✅ Docker containers stopped (data preserved)"
    else
        echo "⚠️  No docker-compose.dev.yml found"
    fi
    
    echo ""
    echo "✅ All services stopped successfully!"
    echo "=================================="
    echo ""
    echo "🚀 To restart complete system:"
    echo "   ./scripts/restart_all_services_and_docker.sh"
    echo "🖥️  To restart app services only:"
    echo "   ./scripts/restart_all_services.sh"
    
    exit 0
fi

echo "🚀 RESTARTING COMPLETE SYSTEM (Docker + App Services)..."
echo "========================================================"
echo "⚠️  Data preservation: All existing data will be preserved"

# Exit on any error  
set -e

# Navigate to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

echo ""
echo "🛑 STEP 1: Stopping existing services..."
echo "======================================="

# Stop services using saved PIDs if available
if [ -f "logs/backend.pid" ]; then
    BACKEND_PID=$(cat logs/backend.pid)
    echo "🛑 Stopping backend (PID: $BACKEND_PID)..."
    kill $BACKEND_PID 2>/dev/null || echo "   Backend process not found"
    rm -f logs/backend.pid
fi

if [ -f "logs/frontend.pid" ]; then
    FRONTEND_PID=$(cat logs/frontend.pid)
    echo "🛑 Stopping frontend (PID: $FRONTEND_PID)..."
    kill $FRONTEND_PID 2>/dev/null || echo "   Frontend process not found"
    rm -f logs/frontend.pid
fi

# Kill any remaining processes
echo "🔪 Killing any remaining Python/FastAPI processes..."
pkill -f "python.*src/main.py" || echo "   No main.py processes found"
pkill -f "uvicorn.*main:app" || echo "   No uvicorn processes found"

echo "🔪 Killing any remaining Node/Vite processes..."
pkill -f "vite" || echo "   No Vite processes found"
pkill -f "node.*src-ui" || echo "   No Node src-ui processes found"

echo ""
echo "🐳 STEP 2: Restarting Docker containers..."
echo "========================================="

# Stop Docker containers (preserving volumes/data)
docker-compose -f docker-compose.dev.yml down || echo "   Docker compose not running"

# Start Docker containers (data volumes will be reattached)
echo "🚀 Starting Docker containers with preserved data..."
docker-compose -f docker-compose.dev.yml up -d

# Wait for containers to be ready
echo "⏳ Waiting 10 seconds for Docker containers to initialize..."
sleep 10

# Check container status
echo "🔍 Checking Docker container status..."
docker-compose -f docker-compose.dev.yml ps

echo ""
echo "🚀 STEP 3: Starting fresh app services..."
echo "========================================"

# Create logs directory if it doesn't exist
mkdir -p logs

# Activate Python virtual environment
echo "🐍 Activating Python virtual environment..."
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found! Run: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

source .venv/bin/activate
echo "✅ Virtual environment activated"

# Install/update dependencies
echo "📦 Checking Python dependencies..."
if command -v pip &> /dev/null; then
    pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues (continuing anyway)"
elif [ -f ".venv/bin/pip" ]; then
    .venv/bin/pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues (continuing anyway)"
else
    echo "⚠️  pip not found - dependencies may not be up to date (continuing anyway)"
fi

# Verify Docker containers are running
echo "🐳 Verifying Docker container status..."
if docker ps --format "table {{.Names}}" | grep -q "saas-agents"; then
    echo "✅ Docker containers are running and ready"
else
    echo "❌ Docker containers are not ready - waiting 5 more seconds..."
    sleep 5
    if docker ps --format "table {{.Names}}" | grep -q "saas-agents"; then
        echo "✅ Docker containers are now ready"
    else
        echo "⚠️  Docker containers may have issues - check docker-compose logs"
        echo "   Run: docker-compose -f docker-compose.dev.yml logs"
    fi
fi

# Start FastAPI backend in background
echo "🚀 Starting FastAPI backend server..."
nohup .venv/bin/python src/main.py > logs/backend.log 2>&1 &
BACKEND_PID=$!
echo "✅ Backend started with PID: $BACKEND_PID"

# Wait for backend to initialize
echo "⏳ Waiting 5 seconds for backend to initialize..."
sleep 5

# Start Vite frontend in background
echo "🎨 Starting Vite frontend server..."
cd src-ui
nohup npm run frontend > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..
echo "✅ Frontend started with PID: $FRONTEND_PID"

# Save PIDs for easy killing later
echo "$BACKEND_PID" > logs/backend.pid
echo "$FRONTEND_PID" > logs/frontend.pid

echo ""
echo "🎉 COMPLETE SYSTEM RESTARTED!"
echo "============================="
echo "🖥️  Frontend: http://localhost:3000/"
echo "🔧 Backend API: http://localhost:8000/"
echo "📊 API Docs: http://localhost:8000/docs"
echo "🗄️  Neo4j Browser: http://localhost:7474/"
echo "🔍 Elasticsearch: http://localhost:9200/"
echo ""
echo "📋 Process IDs:"
echo "   Backend PID: $BACKEND_PID"
echo "   Frontend PID: $FRONTEND_PID"
echo ""
echo "📜 Logs:"
echo "   Backend: logs/backend.log"
echo "   Frontend: logs/frontend.log"
echo "   Docker: docker-compose -f docker-compose.dev.yml logs"
echo ""
echo "🛑 To stop complete system:"
echo "   ./scripts/restart_all_services_and_docker.sh stop"
echo "   OR: kill $BACKEND_PID $FRONTEND_PID && docker-compose -f docker-compose.dev.yml down"
echo ""
echo "✅ Complete system running with all data preserved!"
echo "🔍 Check logs if anything seems wrong:"
echo "   tail -f logs/backend.log"
echo "   tail -f logs/frontend.log"
echo "   docker-compose -f docker-compose.dev.yml logs -f"
echo ""
echo "📖 USAGE:"
echo "   ./scripts/restart_all_services_and_docker.sh        # Full restart (Docker + Apps)"
echo "   ./scripts/restart_all_services_and_docker.sh stop   # Stop everything"  
echo "   ./scripts/restart_all_services.sh                   # Restart apps only (keep Docker)"