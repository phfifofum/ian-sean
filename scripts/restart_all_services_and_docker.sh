#!/bin/bash

# Bullion Agents - Complete Service Management Script
# Wipes all existing services, clears Docker, and restarts everything fresh

echo "🔥 BULLION AGENTS - SERVICE MANAGER"
echo "==================================="

# Check if user wants to stop services
if [ "$1" = "stop" ]; then
    echo "🛑 STOPPING ALL SERVICES..."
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
    echo "🐳 Stopping Docker containers..."
    echo "==============================="
    
    # Stop Docker containers
    if [ -f "docker-compose.dev.yml" ]; then
        docker-compose -f docker-compose.dev.yml down
        echo "✅ Docker containers stopped"
    else
        echo "⚠️  No docker-compose.dev.yml found"
    fi
    
    echo ""
    echo "✅ All services stopped successfully!"
    echo "=================================="
    echo ""
    echo "🚀 To restart everything:"
    echo "   ./scripts/restart_all_services.sh"
    
    exit 0
fi

echo "🚀 FULL SERVICE RESTART..."
echo "========================="

# Exit on any error
set -e

# Navigate to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

echo ""
echo "🛑 STEP 1: Stopping all existing services..."
echo "============================================"

# Kill any existing Python processes for this project
echo "🔪 Killing existing Python/FastAPI processes..."
pkill -f "python.*src/main.py" || echo "   No main.py processes found"
pkill -f "python.*src.*" || echo "   No src Python processes found"
pkill -f "uvicorn.*main:app" || echo "   No uvicorn processes found"

# Kill any existing Node/Vite processes
echo "🔪 Killing existing Node/Vite processes..."
pkill -f "vite" || echo "   No Vite processes found"
pkill -f "node.*src-ui" || echo "   No Node src-ui processes found"

# Stop any running Docker containers
echo "🐳 Stopping all Docker containers..."
docker stop $(docker ps -q) 2>/dev/null || echo "   No containers to stop"

echo ""
echo "🧹 STEP 2: Cleaning up Docker completely..."
echo "=========================================="

# Remove all containers
echo "🗑️  Removing all Docker containers..."
docker rm $(docker ps -a -q) 2>/dev/null || echo "   No containers to remove"

# Remove all images (optional - comment out if you want to keep images)
echo "🗑️  Removing all Docker images..."
docker rmi $(docker images -q) 2>/dev/null || echo "   No images to remove"

# Remove all volumes
echo "🗑️  Removing all Docker volumes..."
docker volume rm $(docker volume ls -q) 2>/dev/null || echo "   No volumes to remove"

# Remove all networks (except default ones)
echo "🗑️  Removing custom Docker networks..."
docker network rm $(docker network ls -q --filter type=custom) 2>/dev/null || echo "   No custom networks to remove"

# Prune everything
echo "🧽 Docker system prune..."
docker system prune -af --volumes || echo "   Docker prune completed"

echo ""
echo "🚀 STEP 3: Starting fresh services..."
echo "===================================="

# Start Docker services from docker-compose
echo "🐳 Starting Docker containers (Neo4j, Redis, etc.)..."
if [ -f "docker-compose.dev.yml" ]; then
    docker-compose -f docker-compose.dev.yml up -d
    echo "✅ Docker containers started successfully"
else
    echo "⚠️  No docker-compose.dev.yml found, skipping Docker startup"
fi

# Wait for services to initialize
echo "⏳ Waiting 10 seconds for Docker services to initialize..."
sleep 10

# Activate Python virtual environment
echo "🐍 Activating Python virtual environment..."
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found! Run: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

source .venv/bin/activate
echo "✅ Virtual environment activated"

# Install/update dependencies
echo "📦 Installing Python dependencies..."
if command -v pip &> /dev/null; then
    pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues"
elif [ -f ".venv/bin/pip" ]; then
    .venv/bin/pip install -q -r requirements.txt || echo "⚠️  Requirements install had issues"
else
    echo "⚠️  pip not found - dependencies may not be up to date"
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

echo ""
echo "🎉 STARTUP COMPLETE!"
echo "==================="
echo "🖥️  Frontend: http://localhost:3001/"
echo "🔧 Backend API: http://localhost:8000/"
echo "📊 API Docs: http://localhost:8000/docs"
echo "🗄️  Neo4j Browser: http://localhost:7474/ (if running)"
echo ""
echo "📋 Process IDs:"
echo "   Backend PID: $BACKEND_PID"
echo "   Frontend PID: $FRONTEND_PID"
echo ""
echo "📜 Logs:"
echo "   Backend: logs/backend.log"
echo "   Frontend: logs/frontend.log"
echo ""
echo "🛑 To stop all services:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo "   docker-compose -f docker-compose.dev.yml down"
echo ""

# Save PIDs for easy killing later
echo "$BACKEND_PID" > logs/backend.pid
echo "$FRONTEND_PID" > logs/frontend.pid

echo "✅ All services started successfully!"
echo "🔍 Check logs if anything seems wrong:"
echo "   tail -f logs/backend.log"
echo "   tail -f logs/frontend.log"
echo ""
echo "📖 USAGE:"
echo "   ./scripts/restart_all_services.sh        # Restart all services"
echo "   ./scripts/restart_all_services.sh stop   # Stop all services"