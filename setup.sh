#!/bin/bash

# Bullion Agents MVP Setup Script
# Sets up the complete development environment

echo "=== Bullion Agents MVP Setup ==="

# Check Python version
python_version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "Python version: $python_version"

if [[ "$python_version" < "3.11" ]]; then
    echo "Error: Python 3.11+ required"
    exit 1
fi

# Create and activate virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create data directories
echo "Creating data directories..."
mkdir -p data/articles data/sources data/neo4j data/redis

# Setup environment file
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Update .env with your Anthropic API key!"
    echo "   Edit .env and add your Claude API key"
    echo ""
fi

# Start Neo4j and Redis containers
echo "Starting Neo4j and Redis containers..."
docker-compose -f docker-compose.dev.yml up -d

# Wait for Neo4j to be ready
echo "Waiting for Neo4j to start..."
sleep 10

# Check if Neo4j is responding
neo4j_ready=false
for i in {1..30}; do
    if curl -s http://localhost:7474 > /dev/null; then
        neo4j_ready=true
        break
    fi
    echo "Waiting for Neo4j... ($i/30)"
    sleep 2
done

if [ "$neo4j_ready" = true ]; then
    echo "✅ Neo4j is ready at http://localhost:7474"
    echo "   Username: neo4j"
    echo "   Password: devpassword"
else
    echo "⚠️  Neo4j might not be ready yet. Check docker-compose logs."
fi

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "To start the system:"
echo "1. Activate virtual environment: source .venv/bin/activate"
echo "2. Update .env with your Anthropic API key"
echo "3. Start the API: python -m uvicorn src.main:app --reload"
echo "4. Open http://localhost:8000/docs for API documentation"
echo ""
echo "To test the system:"
echo "curl http://localhost:8000/dev/ingest-sample"
echo "curl 'http://localhost:8000/search?q=technology'"
echo ""
echo "📅 Daily Job System:"
echo "Run once:     ./scripts/run_daily_job.sh"
echo "Schedule:     python scripts/job_scheduler.py run"
echo "Add URLs:     ./scripts/run_daily_job.sh --urls https://example.com/news"
echo ""