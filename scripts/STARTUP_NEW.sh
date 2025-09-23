#!/bin/bash
# STARTUP_NEW - Complete setup and startup script for Bullion Agents KYC System
# This script installs everything, creates databases, and starts all services

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to wait for service to be ready
wait_for_service() {
    local service_name=$1
    local check_command=$2
    local max_attempts=30
    local attempt=1

    print_status "Waiting for $service_name to be ready..."

    while [ $attempt -le $max_attempts ]; do
        if eval $check_command >/dev/null 2>&1; then
            print_success "$service_name is ready!"
            return 0
        fi
        echo -n "."
        sleep 2
        attempt=$((attempt + 1))
    done

    print_error "$service_name failed to start within expected time"
    return 1
}

print_status "🚀 Starting Bullion Agents KYC System Setup..."

# Step 1: Check prerequisites
print_status "📋 Checking prerequisites..."

if ! command_exists docker; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command_exists docker-compose; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

if ! command_exists python3; then
    print_error "Python 3 is not installed. Please install Python 3.11+ first."
    exit 1
fi

if ! command_exists psql; then
    print_warning "PostgreSQL client (psql) not found. Installing via Homebrew..."
    if command_exists brew; then
        brew install postgresql
    else
        print_error "Homebrew not found. Please install PostgreSQL client manually."
        exit 1
    fi
fi

print_success "All prerequisites are available!"

# Step 2: Navigate to project root
cd "$(dirname "$0")/.."
print_status "📁 Working directory: $(pwd)"

# Step 3: Set up Python virtual environment
print_status "🐍 Setting up Python virtual environment..."

if [ ! -d ".venv" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate
print_success "Virtual environment activated"

# Step 4: Install Python dependencies
print_status "📦 Installing Python dependencies..."
if command_exists uv; then
    uv sync
    print_success "Dependencies installed with uv"
else
    print_warning "uv not found, falling back to pip..."
    pip install --upgrade pip
    pip install -e .
fi
print_success "Python dependencies installed"

# Step 4b: Install Node.js dependencies for frontend
print_status "🌐 Installing Node.js dependencies for React frontend..."
if command_exists npm; then
    npm install
    print_success "Node.js dependencies installed"
else
    print_warning "npm not found. Frontend will not be available without Node.js"
fi

# Step 5: Set up environment configuration
print_status "⚙️  Setting up environment configuration..."

if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        print_warning "Created .env from .env.example. Please update with your API keys!"
    else
        print_error ".env.example not found. Please create .env manually."
        exit 1
    fi
else
    print_success "Environment configuration already exists"
fi

# Step 6: Kill any processes using ports 3000 and 8000
print_status "🧹 Cleaning up ports 3000 and 8000..."

# Kill processes on port 3000 (frontend)
if lsof -ti:3000 > /dev/null 2>&1; then
    print_status "Killing process on port 3000..."
    lsof -ti:3000 | xargs kill -9 || true
    print_success "Port 3000 cleaned"
else
    print_status "Port 3000 is free"
fi

# Kill processes on port 8000 (backend)
if lsof -ti:8000 > /dev/null 2>&1; then
    print_status "Killing process on port 8000..."
    lsof -ti:8000 | xargs kill -9 || true
    print_success "Port 8000 cleaned"
else
    print_status "Port 8000 is free"
fi

# Step 7: Stop any existing containers
print_status "🛑 Stopping any existing containers..."
docker-compose -f docker-compose.dev.yml down -v || true
print_success "Existing containers stopped"

# Step 8: Start all database services
print_status "🐳 Starting Docker services (PostgreSQL, Neo4j, Elasticsearch, Redis)..."
docker-compose -f docker-compose.dev.yml up -d

print_success "Docker services started!"
print_status "Services starting up:"
print_status "  - PostgreSQL:    localhost:5432"
print_status "  - Neo4j:         localhost:7474 (web), localhost:7687 (bolt)"
print_status "  - Elasticsearch: localhost:9200"
print_status "  - Kibana:        localhost:5601"
print_status "  - Redis:         localhost:6379"
print_status "  - PgAdmin:       localhost:5050"

# Step 9: Wait for services to be ready
print_status "⏳ Waiting for services to be ready..."

# Wait for PostgreSQL
wait_for_service "PostgreSQL" "pg_isready -h localhost -p 5432"

# Wait for Elasticsearch
wait_for_service "Elasticsearch" "curl -s http://localhost:9200/_cluster/health"

# Wait for Neo4j
wait_for_service "Neo4j" "curl -s http://localhost:7474/"

# Wait for Redis (skip if fails - not critical)
wait_for_service "Redis" "docker exec \$(docker ps -q -f name=redis) redis-cli ping 2>/dev/null" || {
    print_warning "Redis CLI check failed, testing with netcat..."
    wait_for_service "Redis" "nc -z localhost 6379" || print_warning "Redis health check failed, but continuing..."
}

print_success "All services are ready!"

# Step 10: Initialize PostgreSQL database schema
print_status "🗃️  Initializing PostgreSQL database schema..."

if [ -f "migrations/99-run-all-tables.sql" ]; then
    print_status "Running database migrations..."
    PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/99-run-all-tables.sql || {
        print_warning "Main migration script failed, trying individual migrations..."
        PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/01-customers-table.sql
        PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/02-products-table.sql
        PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/03-sales-table.sql
        PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/04-purchases-table.sql
        PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/05-case-management-table.sql
    }
    print_success "Database schema initialized!"
else
    print_error "Migration files not found in migrations/ directory"
    exit 1
fi

# Step 11: Verify database setup
print_status "✅ Verifying database setup..."
PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -c "\dt" > /dev/null 2>&1
if [ $? -eq 0 ]; then
    print_success "Database tables created successfully!"
else
    print_error "Database verification failed!"
    exit 1
fi

# Step 12: Install Playwright browsers (if needed)
print_status "🌐 Installing Playwright browsers..."
playwright install || print_warning "Playwright browser installation failed (may not be critical)"

# Step 13: Final setup verification
print_status "🔍 Running final setup verification..."

# Check Python imports
python3 -c "import src; print('✓ Python modules can be imported')" || {
    print_error "Python module import failed!"
    exit 1
}

print_success "Setup verification completed!"

# Step 14: Display startup information
echo ""
print_success "🎉 Bullion Agents KYC System is ready!"
echo ""
print_status "📊 Service URLs:"
echo "  🐘 PostgreSQL:    localhost:5432 (user: saas_user, password: devpassword)"
echo "  🌐 PgAdmin:       http://localhost:5050 (admin@saas-agents.com / admin)"
echo "  🔗 Neo4j:         http://localhost:7474 (neo4j / devpassword)"
echo "  🔍 Elasticsearch: http://localhost:9200"
echo "  📈 Kibana:        http://localhost:5601"
echo "  🔴 Redis:         localhost:6379"
echo ""
print_status "🚀 To start the application:"
echo "  # Backend only:"
echo "  source .venv/bin/activate"
echo "  python src/main.py"
echo ""
echo "  # Frontend + Backend (recommended):"
echo "  npm run dev"
echo ""
print_status "📋 Application will be available at:"
echo "  🎯 Frontend App:  http://localhost:3000 (React UI)"
echo "  🌐 API Server:    http://localhost:8000"
echo "  📖 API Docs:     http://localhost:8000/docs"
echo ""
print_status "🛠️  Useful commands:"
echo "  📊 Check services: docker-compose -f docker-compose.dev.yml ps"
echo "  📜 View logs:      docker-compose -f docker-compose.dev.yml logs [service]"
echo "  🛑 Stop services:  docker-compose -f docker-compose.dev.yml down"
echo ""

# Step 14: Ask if user wants to start the application immediately
echo -n "Do you want to start the full application (frontend + backend) now? (y/N): "
read -r response
if [[ "$response" =~ ^[Yy]$ ]]; then
    print_status "🚀 Starting full application (React frontend + FastAPI backend)..."
    echo ""
    print_success "Frontend will be available at http://localhost:3000"
    print_success "Backend API will be available at http://localhost:8000"
    print_status "Press Ctrl+C to stop the application"
    echo ""

    # Start both frontend and backend
    npm run dev
else
    print_status "Setup complete! Run 'npm run dev' when ready to start the full application."
fi