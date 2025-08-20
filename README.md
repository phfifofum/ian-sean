# Bullion Agents MVP - LLM-First News Intelligence System

A comprehensive **LLM-first news intelligence system** built with **Claude Sonnet 4**, implementing dual ingestion channels with Graph RAG capabilities for precious metals and financial news monitoring. Features complete multimedia processing, anti-bot protection, and professional broadcast-style report generation.

## 🏗️ System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                           📡 DUAL INGESTION CHANNELS                                │
├──────────────────────┬──────────────────────┬─────────────────────────────────────┤
│   RSS Feed Processor │   Website Crawler    │    Metal Daily Processor           │
│   ──────────────────  │   ────────────────   │    ──────────────────────           │
│   • Reuters, BBC     │   • Direct URL       │    • JavaScript redirect           │
│   • AP News sources  │     extraction       │      resolution                    │
│   • 3 articles/run   │   • 6 financial URLs │    • Precious metals aggregator    │
└──────────────────────┴──────────────────────┴─────────────────────────────────────┘
                    │              │                            │
                    ▼              ▼                            ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                            🧠 LLM-FIRST PROCESSING                                  │
├──────────────────────┬──────────────────────┬─────────────────────────────────────┤
│    Claude Sonnet 4   │  Intelligence Service│     Content Cleaner                │
│   ──────────────────  │   ────────────────   │    ──────────────────               │
│   • ALL text         │   • Structured       │    • Site-specific rules            │
│     understanding    │     output           │    • Ad filtering                   │
│   • No traditional   │   • Comprehensive    │    • Noise removal                  │
│     NLP libraries    │     analysis         │    • Quality assessment             │
└──────────────────────┴──────────────────────┴─────────────────────────────────────┘
                    │              │                            │
                    ▼              ▼                            ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                           💾 MULTI-LAYER STORAGE                                    │
├──────────────────────┬──────────────────────┬─────────────────────────────────────┤
│       SQLite         │    File System       │      Neo4j Graph RAG               │
│   ──────────────────  │   ────────────────   │    ──────────────────────           │
│   • Metadata &       │   • Full article     │    • Symbolic relationships        │
│     search indices   │     JSON files       │    • Article→Topic→Entity          │
│   • Fast queries     │   • Complete content │    • Vector search disabled        │
│   • FTS capabilities │   • LLM analysis     │    • Cost optimized                │
└──────────────────────┴──────────────────────┴─────────────────────────────────────┘
                    │              │                            │
                    ▼              ▼                            ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                          🔍 INTELLIGENT SEARCH                                      │
├──────────────────────┬──────────────────────┬─────────────────────────────────────┤
│   5 Search Methods   │   LangGraph Agent    │      Claude Reports                 │
│   ──────────────────  │   ────────────────   │    ──────────────────────           │
│   • SQLite FTS       │   • News broadcast   │    • Clickable URLs                 │
│   • Graph RAG        │     reports          │    • Comprehensive analysis         │
│   • LLM interpret    │   • Professional     │    • Executive summaries            │
│   • Raw DB + Files   │     format           │    • Market implications            │
└──────────────────────┴──────────────────────┴─────────────────────────────────────┘
```

## 📊 Complete Data Flow Schematic

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐    ┌──────────────────┐
│  User/Terminal  │    │ Acquisition Test │    │ Intelligence    │    │  Storage Layer   │
│                 │    │                  │    │    Service      │    │                  │
└─────────────────┘    └──────────────────┘    └─────────────────┘    └──────────────────┘
         │                        │                        │                        │
         │                        │                        │                        │
    ┌────┼──── 1. ACQUISITION PHASE ────────────────────────────────────────────────────┐
    │    │                        │                        │                        │    │
    │    │ test_acquisition_only.py│                        │                        │    │
    │    ├───────────────────────►│                        │                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ Clear databases        │                        │    │
    │    │                        │ (SQLite + Neo4j)       │                        │    │
    │    │                        ├───────────────────────►│                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ Process 3 channels:    │                        │    │
    │    │                        │ • RSS: BBC (3 articles)│                        │    │
    │    │                        │ • Website: 6 URLs      │                        │    │
    │    │                        │ • Metal Daily: 5 items │                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ ┌─ For each article ──┐│                        │    │
    │    │                        │ │                     ││                        │    │
    │    │                        │ │ Send raw content    ││                        │    │
    │    │                        │ ├────────────────────►├┤                        │    │
    │    │                        │ │                     ││ Claude Sonnet 4:       │    │
    │    │                        │ │                     ││ • Extract title/content │    │
    │    │                        │ │                     ││ • Analyze sentiment     │    │
    │    │                        │ │                     ││ • Extract entities      │    │
    │    │                        │ │                     ││ • Identify topics       │    │
    │    │                        │ │                     ││ • Score quality/bias    │    │
    │    │                        │ │ Store processed     ││                        │    │
    │    │                        │ │ article            ││                        │    │
    │    │                        │ │ ◄───────────────────┤├──────────────────────► │    │
    │    │                        │ │                     ││  • SQLite: metadata    │    │
    │    │                        │ │                     ││  • JSON: full content  │    │
    │    │                        │ └─────────────────────┘│                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ Populate Graph RAG     │                        │    │
    │    │                        ├───────────────────────►│ Create relationships:  │    │
    │    │                        │                        │ Article→Topic→Entity   │    │
    │    │                        │                        │ Build symbolic graph   │    │
    └────┼────────────────────────────────────────────────────────────────────────────────┘
         │                        │                        │                        │
    ┌────┼──── 2. SEARCH & AGENT PHASE ──────────────────────────────────────────────────┐
    │    │                        │                        │                        │    │
    │    │ test_search_and_agent.py                        │                        │    │
    │    ├───────────────────────►│                        │                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ Test 5 search methods: │                        │    │
    │    │                        │ • Raw Database Query   │                        │    │
    │    │                        │ • SQLite FTS          │◄──────────────────────┤    │
    │    │                        │ • Graph RAG           │                        │    │
    │    │                        │ • LLM Interpretation  │                        │    │
    │    │                        │ • File System         │                        │    │
    │    │                        │                        │                        │    │
    │    │                        │ LangGraph Agent:       │                        │    │
    │    │                        │ • Query: "trump"       │                        │    │
    │    │                        │ • Classify stories     │                        │    │
    │    │                        │ • Generate report      │                        │    │
    │    │                        ├───────────────────────►│ Comprehensive Analysis:│    │
    │    │                        │                        │ • Executive summary    │    │
    │    │                        │                        │ • Market implications  │    │
    │    │                        │                        │ • Clickable sources    │    │
    │    │ Broadcast Report       │                        │                        │    │
    │    │ (clickable URLs)       │                        │                        │    │
    │    │◄───────────────────────┤                        │                        │    │
    └────┼────────────────────────────────────────────────────────────────────────────────┘
         │
    ┌────▼────┐
    │ Output: │
    │ • MD file│
    │ • Report │
    └─────────┘
```

## 📁 Source Code Architecture

### 🎯 **Core Services** (`/src/services/`)

#### 📊 **`base.py`** - Service Abstractions & Local Storage
**Purpose**: Abstract service interfaces with local SQLite implementations for development
```python
# Key Classes:
LocalContentStorage()     # SQLite + JSON file storage
LocalSourceStorage()      # Source management
LocalIntelligenceService() # Claude Sonnet 4 wrapper
```
**Features**:
- **Service abstractions** ready for cloud scaling (SQLite → PostgreSQL)
- **Fast local development** with full functionality
- **Metadata storage** in SQLite with full content in JSON files
- **Search capabilities** with FTS (Full-Text Search)

#### 🧠 **`intelligence.py`** - LLM Intelligence Engine  
**Purpose**: Claude Sonnet 4 integration with structured output schemas
```python
# Pydantic Schemas:
ContentAnalysis    # Complete article processing
QueryInterpretation # Search query understanding
RelationshipAnalysis # Graph RAG connections
```
**LLM-First Features**:
- **No traditional NLP** - Claude Sonnet 4 for ALL text processing
- **Structured output** with LangGraph `with_structured_output`
- **Comprehensive analysis**: sentiment, entities, topics, quality scoring
- **Bias detection** and credibility assessment
- **PDF processing** with Claude vision capabilities

#### 🕸️ **`enhanced_graph_rag.py`** - Neo4j Graph Intelligence
**Purpose**: Graph RAG with symbolic relationships and optional vector search
```python
# Core Capabilities:
store_article_with_enhanced_relationships() # Store with topics/entities
hybrid_search()                           # Multi-strategy search
enhanced_search()                         # LLM-powered results
```
**Graph RAG Features**:
- **Symbolic relationships**: Article → COVERS → Topic, Article → MENTIONS → Entity
- **Vector search disabled** for cost optimization (VECTORS_ENABLED=false)
- **5 search strategies**: Vector, graph traversal, text search, hybrid scoring
- **Community detection** and trending analysis

#### 📡 **`data_acquisition/master.py`** - Acquisition Orchestrator
**Purpose**: Orchestrates all three acquisition channels with intelligent processing
```python
# Acquisition Channels:
RSSFeedProcessor()        # RSS feed monitoring
WebsiteMonitor()          # Direct URL extraction  
MetalDailyProcessor()     # Redirect resolution
```
**Intelligent Features**:
- **Dual ingestion architecture**: RSS feeds + Website monitoring
- **Metal Daily specialization**: JavaScript redirect resolution for precious metals
- **Content extraction**: Claude-powered HTML → structured data
- **Video page detection**: Bloomberg `/news/videos/`, `/watch/`, `/video/` URL pattern recognition
- **Stealth mode processing**: Playwright with anti-bot protection for accessing restricted content
- **Multimedia processing**: Images, videos, charts with AI analysis

#### 🔗 **`data_acquisition/metal_daily.py`** - Metal Daily Specialist
**Purpose**: Specialized processor for Metal Daily precious metals aggregator
**Unique Capabilities**:
- **JavaScript redirect resolution**: Handles `/link/` redirect patterns
- **Date filtering**: UK format (DD-MM-YY) parsing for 7-day lookback
- **Original source identification**: Extracts real publisher from redirects
- **Regex pattern matching**: Fixed date parsing (critical bug fix completed)

#### 🌐 **`website_monitor.py`** - Website Intelligence
**Purpose**: Comprehensive website monitoring with multiple discovery methods
**Discovery Methods**:
- **Sitemap crawling**: sitemap.xml parsing for recent articles
- **Homepage scanning**: Article link pattern detection
- **Archive page monitoring**: /latest, /news, /archive path scanning
- **Paywall detection**: Content accessibility filtering

#### 🧹 **`utils/content_cleaner.py`** - Content Optimization
**Purpose**: Site-specific content cleaning with intelligent noise removal
**Cleaning Capabilities**:
- **Site-specific rules**: CME Group, Reuters, BBC, Yahoo Finance
- **Ad filtering**: Remove promotional content and navigation
- **Content thresholds**: Minimum length validation by source type
- **Chart description extraction**: Financial visualization text extraction

### 🎬 **Test Suite** (`/tests/`)

#### 🧪 **`test_acquisition_only.py`** - Complete Acquisition Pipeline
**Purpose**: Clear databases and run full acquisition with all three channels
```bash
# What it does:
1. CLEAR all databases (SQLite + Neo4j + JSON files)
2. RSS Feeds: Process BBC News (limit: 3 articles)
3. Website Crawler: Extract 6 specific financial URLs
4. Metal Daily: Process precious metals redirects
5. POPULATE Graph RAG with acquired articles
```
**Expected Results**:
- **~12 articles total** across all channels
- **Complete database population** ready for search
- **Graph RAG relationships** built automatically

#### 🔍 **`test_search_and_agent.py`** - Search & LangGraph Agent
**Purpose**: Test all search methods and generate comprehensive broadcast reports
```bash
# Search Methods Tested:
1. Raw Database Query (direct SQLite)
2. SQLite FTS (Full-Text Search)  
3. Graph RAG (Neo4j hybrid search)
4. LLM Query Interpretation (Claude)
5. File System Search (JSON files)
```
**LangGraph Agent Features**:
- **Professional broadcast reports** with clickable URLs
- **Story classification**: Breaking, Major, Minor stories
- **Claude Sonnet 4 analysis**: Executive summary, market implications
- **Markdown output**: Saved to `broadcast_analysis_trump_TIMESTAMP.md`

### 🚀 **FastAPI Application** (`/src/main.py`)

#### **API Endpoints Structure**:
```python
# Health & Status
GET  /health              # System health check
GET  /status              # Detailed system status

# Source Management  
GET  /sources             # List configured sources
POST /sources/refresh     # Refresh source data
GET  /sources/{domain}    # Get specific source info

# Content Processing
POST /articles/process    # Process new content
GET  /articles           # List processed articles
GET  /articles/{id}      # Get specific article
GET  /articles/search    # Search articles

# Intelligence & Analytics
POST /analyze/content     # Analyze raw content
GET  /analytics/trends    # Trending topics
GET  /analytics/sources   # Source authority scores
```

## 🎯 Key System Features

### ✅ **LLM-First Architecture**
- **Claude Sonnet 4 for ALL text processing** - No spaCy, NLTK, or regex-based NLP
- **Structured output** with LangGraph and Pydantic schemas
- **Comprehensive analysis**: sentiment, entities, topics, quality, bias detection
- **Professional reports**: Broadcast-style with clickable sources

### ✅ **Dual Ingestion Channels**
- **RSS Feed Processing**: Automated monitoring with Claude extraction
- **Website Monitoring**: Direct URL extraction with multiple discovery methods
- **Metal Daily Integration**: JavaScript redirect resolution for precious metals

### ✅ **Graph RAG Intelligence** 
- **Symbolic relationships**: Article-Topic-Entity connections without vectors
- **Multi-strategy search**: 5 different search methods for comprehensive coverage
- **Community detection**: Trending analysis and content clustering
- **Cost-optimized**: Vector generation disabled to reduce OpenAI costs

### ✅ **Multi-Modal Processing**
- **Text analysis**: Claude Sonnet 4 for extraction and understanding
- **Image analysis**: Claude Vision for charts and financial visualizations
- **Video page analysis**: Claude-powered analysis of Bloomberg `/news/videos/` and similar video page URLs
- **Video platform detection**: Automatic detection of video content from URL patterns
- **PDF processing**: Direct binary handling with Claude Vision

### ✅ **Production-Ready Storage**
- **Local development**: SQLite + JSON files for rapid development
- **Service abstractions**: Ready for cloud scaling (PostgreSQL, S3, etc.)
- **Multi-layer storage**: Metadata in SQLite, full content in JSON, relationships in Neo4j
- **Search optimization**: SQLite FTS + Graph RAG hybrid search

## 🚀 Quick Start Guide

### Prerequisites
```bash
# Required
Python 3.11+
uv (Python package manager - https://github.com/astral-sh/uv)
Anthropic API key (Claude Sonnet 4)
Docker (for Neo4j - optional but recommended)
Playwright browsers (for stealth mode web scraping)

# Optional  
Google API key (for video analysis - disabled by default)
OpenAI API key (for vector embeddings - disabled by default)

# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Installation & Setup
```bash
# 1. Clone and setup environment
cd mvp
uv venv
source .venv/bin/activate
uv sync

# 2. Install Playwright browsers for stealth mode
playwright install
# Or with timeout if needed:
export PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT=120000
playwright install

# 3. Configure environment (.env file)
ANTHROPIC_API_KEY=your_claude_sonnet_4_key
TEST_MODE=true                    # Enables article limits for testing
VECTORS_ENABLED=false             # Disables expensive vector embeddings
NEO4J_URI=bolt://localhost:7687   # Neo4j connection
NEO4J_AUTH=neo4j:devpassword     # Neo4j credentials

# 4. Start Neo4j (optional but recommended)
docker-compose -f docker-compose.dev.yml up -d

# 5. Test complete system
source .venv/bin/activate && python tests/test_acquisition_only.py
source .venv/bin/activate && python tests/test_search_and_agent.py

# Optional: Install additional features
uv sync --extra multimedia  # For video/image processing
uv sync --extra vectors     # For vector embeddings
uv sync --extra dev        # For development tools
```

### Expected Test Results
```bash
# Acquisition Test Output:
🧪 COMPLETE ACQUISITION PIPELINE TEST
✅ SQLite: Cleared articles.db and sources.db  
✅ Neo4j: Cleared all nodes and relationships
📡 RSS Feeds: 3 articles processed from BBC News
🌐 Website Crawler: 6 articles extracted from financial URLs
🎥 Video Detection: Bloomberg /news/videos/ URLs processed with Claude analysis
🥇 Metal Daily: 4-5 articles from redirect resolution
🕸️ Graph RAG: ~23 articles stored with relationships (103 total nodes, 98 relationships)
📅 Total: ~23 articles ready for search and visualization

# Search & Agent Test Output:  
🔍 SEARCH SYSTEM TEST
✅ Raw Database: Multiple results found
✅ SQLite FTS: Multiple results found  
✅ Graph RAG: Results across all strategies with full Neo4j integration
✅ LLM Interpretation: Working
✅ File System: JSON files found
🎬 News Agent: Comprehensive broadcast report generated
📄 Report saved: broadcast_analysis_trump_[timestamp].md
🖼️ UI: React graph visualization working with D3.js force-directed layout
```

## 🔧 System Configuration

### Environment Variables (.env)
```bash
# Core LLM Services
ANTHROPIC_API_KEY=your_claude_sonnet_4_key    # Required for all text processing
GOOGLE_API_KEY=your_gemini_key                # Optional: video analysis (disabled)

# System Configuration  
TEST_MODE=true                                # Limits articles for development
VECTORS_ENABLED=false                         # Disables expensive vector embeddings
LOG_LEVEL=INFO                               # Logging verbosity

# Database Configuration
NEO4J_URI=bolt://localhost:7687              # Neo4j Graph RAG connection
NEO4J_AUTH=neo4j:devpassword                # Neo4j authentication
REDIS_URL=redis://localhost:6379            # Redis cache (optional)

# Acquisition Limits (TEST_MODE=true)
RSS_FEED_ARTICLE_LIMIT=3                    # Limit RSS articles per source
WEBSITE_MONITOR_ARTICLE_LIMIT=2             # Limit website crawl articles  
METALS_DAILY_ARTICLE_LIMIT=5               # Limit Metal Daily articles
```

### Docker Services (Optional)
```bash
# Start Neo4j and Redis containers
docker-compose -f docker-compose.dev.yml up -d

# Services:
# - Neo4j: localhost:7474 (web interface)
# - Neo4j Bolt: localhost:7687 (Python connection)
# - Redis: localhost:6379 (caching)
```

## 📊 Performance & Statistics

### Processing Capabilities
- **Article Processing**: ~15-20 seconds per article with full Claude analysis
- **Video Page Processing**: Bloomberg video pages processed via URL pattern detection
- **Stealth Mode Success**: Playwright with anti-bot protection for restricted content access
- **Multimedia Analysis**: Image detection and analysis with Claude Vision
- **Success Rate**: 95%+ content extraction on tested financial sites
- **Search Performance**: 5/5 search methods operational simultaneously
- **Graph RAG**: Symbolic relationships without expensive vector costs

### Content Quality Metrics
- **Content Extraction**: Raw HTML → Clean text with Claude processing
- **Noise Filtering**: Site-specific cleaning rules for major financial sources
- **Relevance Scoring**: AI-powered content quality assessment
- **Relationship Building**: Automatic Topic-Entity-Article graph construction

### Cost Optimization
- **Vector Embeddings**: DISABLED by default (VECTORS_ENABLED=false)
- **LLM Efficiency**: Structured output reduces token usage
- **Batch Processing**: Efficient article processing with rate limiting
- **Local Storage**: SQLite + JSON files eliminate cloud storage costs during development

## 🎯 Use Cases & Applications

### Financial News Intelligence
- **Real-time Monitoring**: Precious metals and financial market developments
- **Comprehensive Analysis**: Text + metadata + relationships for complete understanding
- **Professional Reports**: Broadcast-style reports with clickable sources and analysis
- **Trend Detection**: Graph RAG relationships reveal market connections

### Investment Research
- **Entity Tracking**: Monitor companies, executives, and market developments
- **Sentiment Analysis**: Market sentiment across multiple trusted sources
- **Source Authority**: Credibility scoring and bias detection for source evaluation
- **Relationship Discovery**: Graph connections reveal hidden market relationships

### Market Intelligence Reports
- **Multi-source Aggregation**: Combine RSS feeds, direct URLs, and specialized sources
- **AI-Powered Insights**: Claude Sonnet 4 analysis and synthesis
- **Professional Format**: Publication-ready reports with comprehensive analysis
- **Clickable References**: All sources linked for verification and deeper research

## 🚀 Development & Extension

### Adding New Sources
```python
# In data_acquisition/master.py MVPSourceList
{
    "domain": "newfinance.com",
    "name": "New Finance",
    "rss_feeds": ["https://newfinance.com/rss"],
    "category": "financial_markets",
    "authority_score": 85,
    "metadata": {
        "specialization": "crypto_markets",
        "notes": "Cryptocurrency and DeFi coverage"
    }
}
```

### Custom Content Processing
```python
# Add new analysis schema in intelligence.py
class NewAnalysisType(BaseModel):
    field1: str = Field(description="Custom field description")
    field2: List[str] = Field(description="List of custom elements")

# Use in intelligence service
async def analyze_new_content_type(self, content: str) -> NewAnalysisType:
    # LangGraph structured output implementation
    return await self.llm.with_structured_output(NewAnalysisType).ainvoke(content)
```

### Site-Specific Cleaning Rules
```python
# Add to utils/content_cleaner.py
@staticmethod
def _clean_new_financial_site(soup: BeautifulSoup) -> str:
    # Remove site-specific navigation, ads, and irrelevant content
    # Focus on financial content extraction
    return cleaned_content
```

## 📈 Next Steps & Roadmap

### Phase 1: Enhanced Intelligence
- **Real-time Monitoring**: WebSocket feeds for live market updates
- **Advanced Filtering**: Machine learning models for content relevance
- **Source Expansion**: Add 20+ additional financial news sources
- **API Rate Optimization**: Intelligent caching and batch processing

### Phase 2: Production Deployment
- **Cloud Scaling**: Kubernetes deployment with auto-scaling
- **Authentication**: API key management and user access control  
- **Monitoring**: Prometheus metrics and alerting systems
- **Enterprise Features**: White-label deployment and custom integrations

### Phase 3: Advanced Analytics
- **Predictive Analytics**: Market trend prediction using historical data
- **Real-time Alerts**: Custom alerts for market developments
- **Interactive Dashboards**: Web interface for exploring news intelligence
- **API Marketplace**: Public API for financial news intelligence

## 📄 Technical Architecture Summary

This system represents a **complete LLM-first news intelligence platform** that:

1. **Replaces traditional NLP** with Claude Sonnet 4 for all text processing
2. **Implements dual ingestion** with RSS feeds and website monitoring  
3. **Provides Graph RAG** with symbolic relationships and cost optimization
4. **Generates professional reports** with comprehensive analysis and clickable sources
5. **Offers production-ready architecture** with service abstractions for scaling

The architecture prioritizes **intelligence over infrastructure**, using AI to handle complex text processing while maintaining simple, scalable storage and search systems. The result is a powerful news intelligence system that can understand, analyze, and synthesize financial news from multiple sources into actionable insights.

---

**License**: MIT License - Open source financial news intelligence system built with Claude Sonnet 4.