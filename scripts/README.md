# Bullion Agents - Scripts Directory

This directory contains scripts for managing the Bullion Agents system, organized by functionality.

## 📋 Directory Structure

```
scripts/
├── README.md                          # This file
├── restart_all_services.sh           # Restart app services only (preserve data)
├── restart_all_services_and_docker.sh # Restart complete system (preserve data)
├── delete_database_content.sh        # Delete database content with safety checks
├── news/                              # News-related scripts
│   ├── run_daily_job.sh              # News crawling job wrapper
│   ├── run_frontend.sh               # Frontend development server
│   └── logs/                         # News crawling logs
└── kyc/                              # KYC-related scripts (for future KYC tools)
```

## 🚀 System Management Scripts

### 🔄 `restart_all_services.sh`
Restarts Python backend and Vite frontend while keeping Docker containers running.

**Usage:**
```bash
# Restart app services (keep Docker running)
./scripts/restart_all_services.sh

# Stop app services only
./scripts/restart_all_services.sh stop
```

**Features:**
- ✅ Preserves all data (SQLite, Neo4j, Elasticsearch)
- ✅ Smart PID management for clean shutdowns
- ✅ Virtual environment activation
- ✅ Dependency checking
- ✅ Service health verification

### 🐳 `restart_all_services_and_docker.sh`
Complete system restart including Docker containers (Neo4j, Elasticsearch, Redis).

**Usage:**
```bash
# Full system restart (preserve all data)
./scripts/restart_all_services_and_docker.sh

# Stop complete system
./scripts/restart_all_services_and_docker.sh stop
```

**Features:**
- ✅ **Data preservation**: All database volumes and content preserved
- ✅ Docker container restart with volume reattachment
- ✅ Container health checking
- ✅ Full system orchestration
- ✅ Comprehensive logging

**Important:** This script **preserves all data** - database volumes are reattached, not deleted.

### 🗑️ `delete_database_content.sh`
Safely deletes database content with verification and safety checks.

**Usage:**
```bash
# Delete specific database
./scripts/delete_database_content.sh elasticsearch
./scripts/delete_database_content.sh neo4j

# Delete all databases
./scripts/delete_database_content.sh all
```

**Safety Features:**
- ✅ Pre-deletion verification (checks if databases are running)
- ✅ Content counting before deletion
- ✅ Post-deletion verification with curl checks
- ✅ Only completes if databases are confirmed empty
- ✅ Interactive confirmation prompts
- ✅ Detailed logging and status reporting

**API Integration:**
Available via FastAPI endpoint: `DELETE /dev/clear-databases?database={target}`

```bash
# Via API (automatic confirmation)
curl -X DELETE "http://localhost:8000/dev/clear-databases?database=elasticsearch"
curl -X DELETE "http://localhost:8000/dev/clear-databases?database=neo4j"
curl -X DELETE "http://localhost:8000/dev/clear-databases?database=all"
```

## 📰 News System Scripts (`news/`)

### 🚀 `news/run_daily_job.sh`
Shell wrapper for automated news crawling with environment setup.

**Usage:**
```bash
# Basic news crawl
./scripts/news/run_daily_job.sh

# With custom URLs
./scripts/news/run_daily_job.sh --urls https://example.com/news

# Pass through other arguments
./scripts/news/run_daily_job.sh --dry-run --log-level DEBUG
```

**Features:**
- ✅ BBC News RSS feeds crawling
- ✅ Metal Daily JavaScript redirect resolution
- ✅ Custom URL processing
- ✅ Virtual environment activation
- ✅ Error handling and logging

### 🎨 `news/run_frontend.sh`
Development frontend server for news UI.

**Usage:**
```bash
# Start frontend development server
./scripts/news/run_frontend.sh
```

### 📋 `news/logs/`
Contains daily crawl logs with detailed processing information:
- `daily_crawl_YYYYMMDD.log` - Daily crawling results
- Timestamped logs for debugging and monitoring

## 🏛️ KYC System Scripts (`kyc/`)

Currently empty - reserved for future KYC compliance tools and workflows.

## 🔧 Quick Start

### Complete System Startup
```bash
# 1. Start complete system (Docker + Apps)
./scripts/restart_all_services_and_docker.sh

# 2. Verify services are running
curl http://localhost:8000/health
curl http://localhost:3000
curl http://localhost:7474  # Neo4j
curl http://localhost:9200  # Elasticsearch
```

### Development Workflow
```bash
# 1. Start Docker only (if not running)
docker-compose -f docker-compose.dev.yml up -d

# 2. Restart apps only (keep Docker)
./scripts/restart_all_services.sh

# 3. Run news crawl
./scripts/news/run_daily_job.sh
```

### Database Management
```bash
# Clean specific database
./scripts/delete_database_content.sh elasticsearch

# Clean all databases
./scripts/delete_database_content.sh all

# Via API
curl -X DELETE "http://localhost:8000/dev/clear-databases?database=all"
```

## 🌐 Service URLs

After starting the complete system:

- **🖥️ Frontend**: http://localhost:3000/
- **🔧 Backend API**: http://localhost:8000/
- **📊 API Docs**: http://localhost:8000/docs
- **🗄️ Neo4j Browser**: http://localhost:7474/
- **🔍 Elasticsearch**: http://localhost:9200/

## 📊 System Status Monitoring

### Health Checks
```bash
# Backend health
curl http://localhost:8000/health

# Database status via API
curl http://localhost:8000/api/elasticsearch-articles
curl http://localhost:8000/api/neo4j-graph
```

### Log Monitoring
```bash
# App services
tail -f logs/backend.log
tail -f logs/frontend.log

# Docker containers
docker-compose -f docker-compose.dev.yml logs -f

# News crawling
tail -f scripts/news/logs/daily_crawl_*.log
```

## 🐛 Troubleshooting

### Common Issues

**Services Won't Start:**
```bash
# Check for port conflicts
lsof -i :8000  # Backend
lsof -i :3000  # Frontend
lsof -i :7474  # Neo4j
lsof -i :9200  # Elasticsearch

# Kill conflicting processes
./scripts/restart_all_services_and_docker.sh stop
```

**Docker Issues:**
```bash
# Check container status
docker-compose -f docker-compose.dev.yml ps

# View container logs
docker-compose -f docker-compose.dev.yml logs neo4j
docker-compose -f docker-compose.dev.yml logs elasticsearch

# Restart containers only
docker-compose -f docker-compose.dev.yml restart
```

**Virtual Environment Issues:**
```bash
# Recreate environment
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
uv sync
```

**Database Connection Issues:**
```bash
# Test database connections
curl http://localhost:9200/_cluster/health  # Elasticsearch
curl http://localhost:7474/db/data/         # Neo4j

# Check Docker network
docker network ls
docker-compose -f docker-compose.dev.yml logs
```

### Data Recovery
If you accidentally delete data and need to recover:

1. **Stop all services**: `./scripts/restart_all_services_and_docker.sh stop`
2. **Check Docker volumes**: `docker volume ls`
3. **Restart system**: `./scripts/restart_all_services_and_docker.sh`
4. **Re-run news crawl**: `./scripts/news/run_daily_job.sh`

## 🔄 Integration

### FastAPI Integration
All scripts integrate with the main FastAPI application:
- **Health monitoring**: `/health` endpoint
- **Database management**: `/dev/clear-databases` endpoint
- **News crawling**: Background task integration
- **KYC workflows**: `/api/agents/kyc` endpoint

### LangGraph Agent Integration
- News agent uses crawled content for analysis
- KYC agent integrates with Graph RAG for compliance workflows
- Agents access unified search across all data sources

### Data Flow
```
Scripts → Services → Databases → APIs → Agents → UI
   ↓         ↓          ↓         ↓       ↓      ↓
News     Intelligence SQLite   FastAPI News   React
Crawl    Service     Neo4j    Endpoints Agent  Frontend
         Graph RAG   Files              KYC
```

## 🎯 Best Practices

1. **Always preserve data**: Use restart scripts instead of manual deletion
2. **Monitor logs**: Check logs after any script execution
3. **Test safely**: Use `/dev/` endpoints for testing database operations
4. **Graceful shutdowns**: Use script `stop` commands instead of killing processes
5. **Environment consistency**: Always run scripts from project root directory
6. **Health checks**: Verify services after restarts using health endpoints

The scripts provide a robust foundation for managing the complete Bullion Agents system with safety, reliability, and data preservation as primary concerns.