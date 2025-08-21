# Daily Job System - Scripts Directory

This directory contains the daily news crawling job system for automated data acquisition.

## 📋 Scripts Overview

### 🚀 `daily_crawl.py`
Main daily crawl job that processes BBC News and Metal Daily sources with optional direct URL support.

**Usage:**
```bash
# Basic daily crawl (BBC + Metal Daily)
python daily_crawl.py

# Add direct URLs
python daily_crawl.py --urls https://example.com/news https://another-site.com

# Dry run (no actual processing)
python daily_crawl.py --dry-run

# Set log level
python daily_crawl.py --log-level DEBUG
```

**Features:**
- ✅ BBC News RSS feeds crawling
- ✅ Metal Daily JavaScript redirect resolution  
- ✅ Optional direct URL crawling
- ✅ Graph RAG integration
- ✅ Comprehensive logging
- ✅ Error handling and graceful degradation

### 📅 `job_scheduler.py`
Cron-like scheduler for automated daily jobs with configuration management.

**Usage:**
```bash
# Run the scheduler (keeps running)
python job_scheduler.py run

# Add a new scheduled job
python job_scheduler.py add "evening_crawl" "18:30"

# Add job with direct URLs
python job_scheduler.py add "custom_crawl" "12:00" --urls https://site1.com https://site2.com

# List all jobs
python job_scheduler.py list

# Enable/disable jobs
python job_scheduler.py enable "daily_db_update"
python job_scheduler.py disable "evening_crawl"

# Remove a job
python job_scheduler.py remove "evening_crawl"

# Run immediate crawl
python job_scheduler.py now
python job_scheduler.py now --urls https://example.com
```

**Default Schedule:**
- `daily_db_update`: Runs at 9:00 AM daily
- Processes BBC News feeds and Metal Daily redirects
- Can be customized via `job_config.json`

### 🔧 `run_daily_job.sh`
Shell wrapper for easy execution with proper environment setup.

**Usage:**
```bash
# Basic run
./scripts/run_daily_job.sh

# With direct URLs
./scripts/run_daily_job.sh --urls https://example.com/news

# All arguments are passed through to daily_crawl.py
./scripts/run_daily_job.sh --dry-run --log-level DEBUG
```

**Features:**
- ✅ Automatic virtual environment activation
- ✅ Environment variable validation
- ✅ Project directory detection
- ✅ Error handling and status reporting

## 📁 Directory Structure

```
scripts/
├── README.md              # This file
├── daily_crawl.py         # Main crawl job script
├── job_scheduler.py       # Job scheduling system
├── run_daily_job.sh       # Shell wrapper script
├── job_config.json        # Scheduler configuration (auto-generated)
└── logs/                  # Log files directory
    ├── daily_crawl_YYYYMMDD.log
    └── scheduler_YYYYMMDD.log
```

## 🔧 Configuration

### Environment Variables (.env)
```bash
# Required
ANTHROPIC_API_KEY=your_claude_sonnet_4_key

# Optional - Job limits
TEST_MODE=false                    # Set to true for testing with limits
RSS_FEED_ARTICLE_LIMIT=10         # Limit RSS articles (TEST_MODE only)
METALS_DAILY_ARTICLE_LIMIT=15     # Limit Metal Daily articles (TEST_MODE only)
WEBSITE_MONITOR_ARTICLE_LIMIT=8   # Limit website crawl articles (TEST_MODE only)

# Neo4j (optional)
NEO4J_URI=bolt://localhost:7687
NEO4J_AUTH=neo4j:devpassword
VECTORS_ENABLED=false              # Disable expensive vector embeddings
```

### Job Configuration (job_config.json)
Auto-generated configuration file for scheduled jobs:

```json
{
  "schedules": [
    {
      "name": "daily_db_update",
      "time": "09:00",
      "enabled": true,
      "direct_urls": [],
      "last_run": "2025-01-15T09:00:00"
    }
  ]
}
```

## 🚀 Quick Start

### 1. Run Once
```bash
# Make sure you're in the project root
cd /path/to/saas-agents

# Run daily job once
./scripts/run_daily_job.sh
```

### 2. Set Up Automated Schedule
```bash
# Start the scheduler (keeps running)
python scripts/job_scheduler.py run

# Or run in background
nohup python scripts/job_scheduler.py run > scheduler.log 2>&1 &
```

### 3. Add Custom Jobs
```bash
# Add evening crawl with custom URLs
python scripts/job_scheduler.py add "evening_news" "18:00" \
  --urls https://techcrunch.com https://www.reuters.com/markets
```

## 📊 Expected Results

### Daily Job Output
```
🚀 Daily crawl job started at 2025-01-15T09:00:00
📺 Starting BBC News crawl
✅ BBC crawl completed - 8 articles processed
🥇 Starting Metal Daily crawl
✅ Metal Daily crawl completed - 5 articles processed
🕸️ Updating Graph RAG with 13 articles
✅ Daily crawl completed successfully!
📊 Results: BBC: 8, Metal Daily: 5, Direct URLs: 0
📊 Total: 13 articles processed in 0:02:45
```

### Scheduler Status
```
📅 Scheduler Status (2025-01-15 14:30:15)
============================================================
✅ daily_db_update            | Next: 2025-01-16 09:00  | Last: 2025-01-15 09:00
✅ evening_news               | Next: 2025-01-15 18:00  | Last: Never
   📎 Direct URLs: 2
============================================================
```

## 🐛 Troubleshooting

### Common Issues

**Virtual Environment Not Found:**
```bash
# Create virtual environment first
python3 -m venv .venv
source .venv/bin/activate
uv sync
```

**API Key Missing:**
```bash
# Check .env file
grep ANTHROPIC_API_KEY .env

# If missing, add it:
echo "ANTHROPIC_API_KEY=your_key_here" >> .env
```

**Neo4j Connection Issues:**
```bash
# Start Neo4j container
docker-compose -f docker-compose.dev.yml up -d

# Check if running
curl http://localhost:7474
```

**Permission Errors:**
```bash
# Make scripts executable
chmod +x scripts/*.sh scripts/*.py

# Check directory permissions
ls -la scripts/
```

### Log Files
- **Daily crawl logs**: `scripts/logs/daily_crawl_YYYYMMDD.log`
- **Scheduler logs**: `scripts/logs/scheduler_YYYYMMDD.log`
- **Error details**: Check log files for detailed error messages

## 🔄 Integration with Main System

The daily job system integrates seamlessly with the main news intelligence system:

1. **Uses same services**: Intelligence service, content storage, Graph RAG
2. **Same data storage**: Articles go to `data/articles.db` and `data/articles/`
3. **Graph RAG updates**: Automatically builds relationships for new articles
4. **Search integration**: New articles immediately available via search APIs
5. **Agent integration**: LangGraph news agent can analyze newly crawled content

## 📈 Production Deployment

### Cron Job Setup (Alternative to scheduler)
```bash
# Edit crontab
crontab -e

# Add daily job at 9 AM
0 9 * * * /path/to/saas-agents/scripts/run_daily_job.sh >> /var/log/daily_crawl.log 2>&1
```

### Systemd Service (Linux)
```ini
[Unit]
Description=News Crawl Job Scheduler
After=network.target

[Service]
Type=simple
User=newsbot
WorkingDirectory=/path/to/saas-agents
ExecStart=/usr/bin/python3 /path/to/saas-agents/scripts/job_scheduler.py run
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Docker Integration
The scripts work with the existing Docker setup:
- Neo4j container for Graph RAG
- Redis container for caching
- All dependencies managed via UV

## 🎯 Best Practices

1. **Monitor logs**: Check daily for processing status and errors
2. **Test first**: Use `--dry-run` to test configuration changes  
3. **Backup data**: Regular backups of `data/` directory
4. **Resource monitoring**: Monitor CPU/memory usage during crawls
5. **API limits**: Respect source website rate limits and terms of service
6. **Error handling**: Jobs continue even if individual sources fail

The daily job system provides reliable, automated news crawling that keeps your intelligence database fresh and up-to-date.