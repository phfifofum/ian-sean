# Startup README

## 🚀 One-Command Setup (Recommended)

### Automated Complete Setup
```bash
# Run the automated setup script (does everything for you!)
./scripts/STARTUP_NEW.sh
```

This single script will:
- ✅ Check all prerequisites (Docker, Python, PostgreSQL client, Node.js)
- ✅ Create and activate virtual environment
- ✅ Install all Python dependencies
- ✅ Install Node.js dependencies for React frontend
- ✅ Start all Docker services (PostgreSQL, Neo4j, Elasticsearch, Redis)
- ✅ Wait for services to be ready
- ✅ Initialize database schema with migrations
- ✅ Install Playwright browsers
- ✅ Verify complete setup
- ✅ Optionally start the full application (React frontend + FastAPI backend)

**Total setup time: ~2-3 minutes**

### Start Frontend & Backend Services
After the setup completes, start the application:
```bash
# Start both frontend and backend simultaneously
npm run dev
```

This will start:
- **Frontend** on http://localhost:3000 (React/Vite)
- **Backend** on http://localhost:8000 (FastAPI)

### Manual Service Control

If you need to restart just the application services (without full setup):

**Start both services:**
```bash
npm run dev
# or
npx concurrently "npm run frontend" "npm run backend"
```

**Start services separately:**
```bash
# Terminal 1 - Backend only
npm run backend

# Terminal 2 - Frontend only
npm run frontend
```

**Stop services:**
- Press `Ctrl+C` in the terminal running the services
- Or kill processes using ports: `lsof -ti:3000 | xargs kill` and `lsof -ti:8000 | xargs kill`

---

## Manual Setup (Alternative)

If you prefer manual control, follow these steps:

### 1. Environment Setup
```bash
# Activate virtual environment
source .venv/bin/activate

# Verify installation
python -c "import src; print('Dependencies loaded successfully')"
```

### 2. Branch Information
- Current branch: `ui-updates`
- Last commit: `45fa00c - Enhance compliance chat UI knowledge base results display with bullet points`

### 3. Database Services Setup

The system requires Neo4j, Elasticsearch, PostgreSQL, and Redis. All services are configured in `docker-compose.dev.yml`.

#### Start All Services
```bash
# Start all database services in the background
docker-compose -f docker-compose.dev.yml up -d

# Check status
docker-compose -f docker-compose.dev.yml ps
```

#### Individual Service Details
- **Neo4j**: Graph database for relationship analysis
  - Web interface: http://localhost:7474
  - Bolt protocol: bolt://localhost:7687
  - Credentials: neo4j/devpassword

- **Elasticsearch**: Full-text search engine
  - REST API: http://localhost:9200
  - Node communication: localhost:9300
  - No authentication required

- **Kibana**: Elasticsearch web interface
  - Web interface: http://localhost:5601

- **PostgreSQL**: Relational database
  - Host: localhost:5432
  - Database: saas_agents
  - User: saas_user
  - Password: devpassword

- **PgAdmin**: PostgreSQL web interface
  - Web interface: http://localhost:5050
  - Email: admin@saas-agents.com
  - Password: admin

- **Redis**: In-memory data structure store
  - Host: localhost:6379
  - No authentication required

#### Service Management
```bash
# Stop all services
docker-compose -f docker-compose.dev.yml down

# Stop and remove volumes (clean slate)
docker-compose -f docker-compose.dev.yml down -v

# View service logs
docker-compose -f docker-compose.dev.yml logs [service_name]

# Restart specific service
docker-compose -f docker-compose.dev.yml restart [service_name]
```

### 4. Configuration

#### Environment Variables
Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

**Required Environment Variables:**
- `ANTHROPIC_API_KEY`: For Claude Sonnet 4 (primary LLM)
- `OPENAI_API_KEY`: For fallback/additional models
- `NEO4J_URI=bolt://localhost:7687`
- `NEO4J_USER=neo4j`
- `NEO4J_PASSWORD=devpassword`

#### Database Schema Setup
The PostgreSQL database requires schema initialization:
```bash
# Wait for PostgreSQL to be ready
sleep 30

# Run database migrations (creates all tables)
PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/99-run-all-tables.sql

# Or run migrations individually if needed
PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/01-customers-table.sql
```

**Migration Files in `/migrations/`:**
- Core schema: customers, products, sales, purchases, cases
- Triggers: audit trails and business logic
- Test data: sample customers and transactions

### 5. Application Startup

#### Complete Development Setup
```bash
# 1. Activate virtual environment
source .venv/bin/activate

# 2. Start database services
docker-compose -f docker-compose.dev.yml up -d

# 3. Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to start..."
sleep 30

# 4. Initialize PostgreSQL schema (first time only)
echo "Setting up database schema..."
PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -f migrations/99-run-all-tables.sql

# 5. Start FastAPI application
echo "Starting application..."
python src/main.py
# Server will start on http://localhost:8000
```

#### Quick Start (after initial setup)
```bash
# For subsequent runs (after schema is already created)
docker-compose -f docker-compose.dev.yml up -d
sleep 15  # Shorter wait since schema exists

# Option 1: Full application (React frontend + FastAPI backend)
npm run dev

# Option 2: Backend only
source .venv/bin/activate
python src/main.py
```

#### Verify Services
```bash
# Health check endpoint
curl http://localhost:8000/health

# Check database connections
curl http://localhost:8000/dev/status

# Basic search test
curl "http://localhost:8000/search?q=test"
```

### 6. Dependencies
All dependencies installed from `pyproject.toml`:
- **Web Framework**: FastAPI, Uvicorn
- **LLM Integration**: Anthropic, LangChain, LangGraph
- **Databases**: Neo4j, Redis, Elasticsearch, AsyncPG
- **Web Scraping**: Playwright, BeautifulSoup
- **Multimedia**: PyMuPDF, Pillow, yt-dlp
- **Testing**: pytest with async support

### 7. Data Storage Architecture

#### Local Development Stack
- **SQLite**: Fast local storage for metadata (`data/articles.db`, `data/sources.db`)
- **JSON Files**: Full article content storage (`data/articles/`)
- **Neo4j**: Graph relationships and enhanced search
- **Elasticsearch**: Full-text search and indexing
- **Redis**: Caching and session management

#### Data Flow
1. **Triple Ingestion**: RSS feeds, direct websites, Metal Daily redirects
2. **Claude Processing**: All text analysis via Claude Sonnet 4
3. **Multi-Storage**: SQLite + JSON files + Neo4j + Elasticsearch
4. **Unified Search**: Combined Elasticsearch + Graph RAG queries

### 8. Testing

#### Frontend Application
```bash
# Start full application (recommended)
npm run dev

# Access points:
# Frontend UI: http://localhost:3000
# Backend API: http://localhost:8000
```

#### Basic Tests
```bash
# Health checks
curl http://localhost:8000/health

# Process sample articles
curl -X POST http://localhost:8000/dev/ingest-sample

# Test Metal Daily integration
curl http://localhost:8000/monitor/metal-daily

# Search functionality
curl "http://localhost:8000/search?q=gold%20prices"
```

#### Application Endpoints
- **Frontend**: http://localhost:3000 - React UI for KYC management
- **Backend API**: http://localhost:8000 - FastAPI backend
- **API Docs**: http://localhost:8000/docs - Interactive API documentation
- `/dev/status` - Service status and configuration
- `/dev/ingest-sample` - Process sample articles
- `/dev/clear-data` - Clear all stored data
- `/health` - Basic health check

## Project Architecture
This is a **comprehensive LLM-first news intelligence system** featuring:

1. **Triple Ingestion Channels**: RSS feeds, website monitoring, Metal Daily redirects
2. **Claude Sonnet 4 Processing**: Complete replacement of traditional NLP
3. **Unified Search Architecture**: Elasticsearch + Neo4j Graph RAG
4. **Multi-Modal Analysis**: Text, images, videos, charts
5. **Professional News Agent**: Broadcast-style reporting with clickable references
6. **Cost-Optimized Graph RAG**: Symbolic relationships (vectors disabled by default)
7. **Production-Ready Services**: Abstract interfaces for scaling

## Troubleshooting

### Script Issues
If the automated `./scripts/STARTUP_NEW` script fails:

1. **Permission denied**: Make script executable
   ```bash
   chmod +x scripts/STARTUP_NEW
   ./scripts/STARTUP_NEW
   ```

2. **Prerequisites missing**: Install missing dependencies
   ```bash
   # macOS
   brew install docker docker-compose postgresql

   # Or follow manual setup steps below
   ```

3. **Script fails partway**: Clean up and restart
   ```bash
   docker-compose -f docker-compose.dev.yml down -v
   ./scripts/STARTUP_NEW
   ```

### Common Issues

#### Database Setup Issues
1. **PostgreSQL not ready**: Increase sleep time before running migrations
   ```bash
   # Check if PostgreSQL is responding
   pg_isready -h localhost -p 5432
   ```

2. **Schema already exists**: If you see "table already exists" errors, it's safe to ignore
   ```bash
   # To start fresh (WARNING: deletes all data)
   docker-compose -f docker-compose.dev.yml down -v
   docker-compose -f docker-compose.dev.yml up -d
   # Wait and re-run migrations
   ```

3. **Permission denied**: Ensure user has database creation rights
   ```bash
   # Connect as postgres user first if needed
   PGPASSWORD=devpassword psql -h localhost -p 5432 -U saas_user -d saas_agents -c "\dt"
   ```

#### Service Issues
1. **Services not starting**: Check Docker daemon is running
2. **Port conflicts**: Ensure ports 5432, 7474, 7687, 9200, 6379, 5601, 5050 are available
3. **Neo4j authentication**: Default is neo4j/devpassword
4. **API key missing**: Check `.env` file has `ANTHROPIC_API_KEY`

#### Database Connection Issues
1. **Connection refused**: PostgreSQL may still be starting
   ```bash
   # Watch PostgreSQL logs
   docker-compose -f docker-compose.dev.yml logs postgres
   ```

2. **Authentication failed**: Double-check credentials in docker-compose.dev.yml
   - User: saas_user
   - Password: devpassword
   - Database: saas_agents

### Service Health Checks
```bash
# Neo4j
curl http://localhost:7474

# Elasticsearch
curl http://localhost:9200

# PostgreSQL
pg_isready -h localhost -p 5432

# Redis
redis-cli ping
```