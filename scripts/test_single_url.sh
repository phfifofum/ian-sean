#!/bin/bash

# Single URL Test Script
# Tests extraction, LLM analysis, Elasticsearch and Neo4j storage for a single URL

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

# Check if URL provided
if [ $# -eq 0 ]; then
    print_status "error" "No URL provided"
    echo "Usage: $0 <url>"
    echo "Example: $0 'https://finance.yahoo.com/news/el-erian-powell-is-walking-a-tightrope-at-jackson-hole-160027165.html'"
    exit 1
fi

URL="$1"

# Check if we're in the right directory
if [ ! -f "$PROJECT_DIR/pyproject.toml" ]; then
    print_status "error" "Not in project root directory. Expected to find pyproject.toml"
    exit 1
fi

# Change to project directory
cd "$PROJECT_DIR"

print_status "info" "Testing single URL extraction and storage..."
print_status "info" "URL: $URL"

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

print_status "info" "Running single URL test..."

# Create test Python script in project directory
cat > test_single_url.py << 'EOF'
#!/usr/bin/env python3
import asyncio
import sys
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# Setup paths and load environment
sys.path.insert(0, "src")

# Load environment variables
load_dotenv()

from services.base import LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService
from services.data_acquisition.master import DataAcquisitionMaster

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def test_single_url(url: str):
    """Test extraction, analysis, and storage of a single URL"""
    
    print(f"🔍 Testing URL: {url}")
    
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
        
        master = DataAcquisitionMaster(intelligence, storage)
        
        # Extract content
        print(f"🌐 Extracting content from: {url}")
        extracted_content = await master.extract_full_article(url)
        
        if not extracted_content:
            print("❌ Failed to extract content")
            return False
            
        print(f"✅ Content extracted: {extracted_content.get('title', 'No title')[:100]}...")
        
        # Analyze with LLM
        print("🧠 Analyzing content with Claude Sonnet 4...")
        analysis = await intelligence.analyze_content(
            extracted_content.get('content', ''),
            url,
            extracted_content.get('source_domain', '')
        )
        
        print(f"✅ LLM Analysis complete: {analysis.get('title', 'No title')[:100]}...")
        
        # Combine article data
        article = {
            **extracted_content,
            'llm_analysis': analysis,
            'url': url,
            'content': extracted_content.get('content', ''),
            'title': analysis.get('title', extracted_content.get('title', '')),
            'summary': analysis.get('summary', ''),
            'entities': analysis.get('entities', []),
            'topics': analysis.get('topics', [])
        }
        
        # Store in Elasticsearch
        print("💾 Storing in Elasticsearch...")
        article_id = await storage.store_article(article)
        print(f"✅ Stored in Elasticsearch with ID: {article_id}")
        
        # Store in Neo4j (if available)
        if graph_service:
            print("🕸️  Storing in Neo4j Graph RAG...")
            try:
                neo4j_id = await graph_service.store_article_with_enhanced_relationships(article, analysis)
                print(f"✅ Stored in Neo4j with ID: {neo4j_id}")
            except Exception as e:
                print(f"❌ Failed to store in Neo4j: {e}")
        
        print(f"🎉 Successfully processed URL: {url}")
        return True
        
    except Exception as e:
        print(f"❌ Error processing URL: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python test_single_url.py <url>")
        sys.exit(1)
    
    url = sys.argv[1]
    success = asyncio.run(test_single_url(url))
    sys.exit(0 if success else 1)
EOF

# Run the test using UV to ensure correct environment
uv run python test_single_url.py "$URL"

# Clean up
rm test_single_url.py

print_status "success" "Single URL test completed"