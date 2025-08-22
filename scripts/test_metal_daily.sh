#!/bin/bash

# Metal Daily Test Script
# Tests Metal Daily redirect resolution and article processing

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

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

# Optional limit parameter - use env var default if not provided
LIMIT=${1:-${METALS_DAILY_ARTICLE_LIMIT:-15}}

# Check if we're in the right directory
if [ ! -f "$PROJECT_DIR/pyproject.toml" ]; then
    print_status "error" "Not in project root directory. Expected to find pyproject.toml"
    exit 1
fi

# Change to project directory
cd "$PROJECT_DIR"

print_status "info" "Testing Metal Daily processing (limit: $LIMIT articles)..."

# Completely clean the environment of any Python-related variables
unset VIRTUAL_ENV 2>/dev/null || true
unset PYTHONPATH 2>/dev/null || true
unset PYTHON_PATH 2>/dev/null || true

# Sync dependencies
print_status "info" "Syncing dependencies..."
uv sync
print_status "success" "Dependencies synced"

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

print_status "info" "Running Metal Daily test..."

# Create test Python script in project directory
cat > test_metal_daily.py << 'EOF'
#!/usr/bin/env python3
import asyncio
import sys
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# Setup paths and load environment
project_dir = Path("/Users/ian/s2s-agent/saas-agents")
sys.path.insert(0, str(project_dir / "src"))

# Load environment variables
load_dotenv()

from services.base import LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService
from services.data_acquisition.master import DataAcquisitionMaster
from services.data_acquisition.sources import DataAcquisitionSources

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def test_metal_daily(limit: int = 5):
    """Test Metal Daily redirect resolution and article processing"""
    
    print(f"🔍 Testing Metal Daily processing (limit: {limit} articles)")
    
    try:
        # Initialize services
        print("📦 Initializing services...")
        storage = LocalContentStorage()
        intelligence = LocalIntelligenceService()
        
        try:
            graph_service = EnhancedGraphRAGService()
            await graph_service.connect()
            print("✅ Neo4j Graph RAG service initialized and connected")
        except Exception as e:
            print(f"⚠️  Neo4j Graph RAG service unavailable: {e}")
            graph_service = None
        
        # Use DataAcquisitionMaster as async context manager to initialize session
        async with DataAcquisitionMaster(intelligence, storage) as master:
            
            # Get Metal Daily source configuration
            sources = DataAcquisitionSources.get_sources()
            metal_daily_source = None
            
            for source in sources:
                if source['domain'] == 'metalsdaily.com':
                    metal_daily_source = source
                    break
            
            if not metal_daily_source:
                print("❌ Metal Daily source configuration not found")
                return False
            
            print(f"📰 Found Metal Daily source: {metal_daily_source['name']}")
            
            # Process Metal Daily with limit
            print(f"🔗 Processing Metal Daily with {limit} article limit...")
            article_ids = await master.process_metal_daily_source(metal_daily_source, max_articles=limit)
        
        if not article_ids:
            print("❌ No articles processed from Metal Daily")
            return False
        
        print(f"✅ Successfully processed {len(article_ids)} articles from Metal Daily:")
        
        # Show results
        for i, article_id in enumerate(article_ids, 1):
            # Get article from storage to show details
            article = await storage.get_article(article_id)
            if article:
                title = article.get('title', 'No title')[:80] + ('...' if len(article.get('title', '')) > 80 else '')
                source_domain = article.get('source_domain', 'Unknown source')
                print(f"  {i}. {title} (from {source_domain})")
            else:
                print(f"  {i}. Article ID: {article_id}")
        
        # Store in Neo4j if available
        if graph_service:
            print("🕸️  Storing relationships in Neo4j...")
            stored_count = 0
            for article_id in article_ids:
                try:
                    article = await storage.get_article(article_id)
                    if article and article.get('llm_analysis'):
                        await graph_service.store_article_with_enhanced_relationships(
                            article, article['llm_analysis']
                        )
                        stored_count += 1
                except Exception as e:
                    print(f"⚠️  Failed to store article {article_id} in Neo4j: {e}")
            
            print(f"✅ Stored {stored_count} articles in Neo4j Graph RAG")
        
        print(f"🎉 Metal Daily test completed successfully!")
        print(f"📊 Summary: {len(article_ids)} articles processed and stored")
        return True
        
    except Exception as e:
        print(f"❌ Error testing Metal Daily: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Use environment variable or default to 15
    env_limit = os.getenv("METALS_DAILY_ARTICLE_LIMIT", "15")
    default_limit = int(env_limit) if env_limit else 15
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else default_limit
    success = asyncio.run(test_metal_daily(limit))
    sys.exit(0 if success else 1)
EOF

# Run the test using UV to ensure correct environment
uv run python test_metal_daily.py "$LIMIT"

# Clean up
rm test_metal_daily.py

print_status "success" "Metal Daily test completed"