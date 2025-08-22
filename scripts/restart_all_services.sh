#!/bin/bash

# Bullion Agents - App Services Management Script
# Restarts just the Python backend and frontend (keeps Docker containers running)

echo "🚀 BULLION AGENTS - APP SERVICE MANAGER"
echo "======================================="

# Check if user wants to stop services
if [ "$1" = "stop" ]; then
    echo "🛑 STOPPING APP SERVICES..."
    echo "=========================="
    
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
    echo "✅ App services stopped successfully!"
    echo "===================================="
    echo ""
    echo "📍 Docker containers left running"
    echo "🚀 To restart app services:"
    echo "   ./scripts/restart_all_services.sh"
    echo "🐳 To restart everything including Docker:"
    echo "   ./scripts/restart_all_services_and_docker.sh"
    
    exit 0
fi

echo "🚀 RESTARTING APP SERVICES (Docker containers kept running)..."
echo "============================================================="

# Exit on any error  
set -e

# Navigate to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

echo ""
echo "🛑 STEP 1: Stopping existing app services..."
echo "==========================================="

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
echo "🚀 STEP 2: Starting fresh app services..."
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

# Install/update dependencies (optional - skip if Docker containers provide everything needed)
echo "📦 Checking Python dependencies..."
if command -v pip &> /dev/null; then
    pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues (continuing anyway)"
elif [ -f ".venv/bin/pip" ]; then
    .venv/bin/pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues (continuing anyway)"
else
    echo "⚠️  pip not found - dependencies may not be up to date (continuing anyway)"
fi

# Check if Docker containers are running (optional check)
echo "🐳 Checking Docker container status..."
if docker ps --format "table {{.Names}}" | grep -q "saas-agents"; then
    echo "✅ Docker containers are running"
else
    echo "⚠️  Docker containers may not be running - services might not work properly"
    echo "   Run: ./scripts/restart_all_services_and_docker.sh to start Docker containers"
fi

# Start FastAPI backend in background  
echo "🚀 Starting FastAPI backend server..."
nohup .venv/bin/python src/main.py > logs/backend.log 2>&1 &
BACKEND_PID=$!
echo "✅ Backend started with PID: $BACKEND_PID"

# Wait for backend to initialize
echo "⏳ Waiting 3 seconds for backend to initialize..."
sleep 3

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
echo "🎉 APP SERVICES RESTARTED!"
echo "========================="
echo "🖥️  Frontend: http://localhost:3000/"
echo "🔧 Backend API: http://localhost:8000/"
echo "📊 API Docs: http://localhost:8000/docs"
echo "🗄️  Neo4j Browser: http://localhost:7474/ (if Docker running)"
echo ""
echo "📋 Process IDs:"
echo "   Backend PID: $BACKEND_PID"
echo "   Frontend PID: $FRONTEND_PID"
echo ""
echo "📜 Logs:"
echo "   Backend: logs/backend.log"
echo "   Frontend: logs/frontend.log"
echo ""
echo "🛑 To stop app services:"
echo "   ./scripts/restart_all_services.sh stop"
echo "   OR: kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "✅ App services running with updated code!"
echo "🔍 Check logs if anything seems wrong:"
echo "   tail -f logs/backend.log"
echo "   tail -f logs/frontend.log"
echo ""
echo "📖 USAGE:"
echo "   ./scripts/restart_all_services.sh        # Restart app services only"
echo "   ./scripts/restart_all_services.sh stop   # Stop app services only"  
echo "   ./scripts/restart_all_services_and_docker.sh # Full restart with Docker"