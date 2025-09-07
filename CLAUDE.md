# Claude Guidelines for Bullion Agents MVP

Claude, when working with this codebase, please follow these specific guidelines:

## Project Overview

This is a **comprehensive LLM-first news intelligence system** built with FastAPI, implementing advanced search capabilities with triple ingestion channels, Graph RAG, and professional broadcast-style report generation. The system uses **Claude Sonnet 4 for ALL text processing** and features complete multimedia analysis with cost-optimized symbolic relationships (vectors disabled by default).

## Current System Architecture (As Implemented)

### LLM-First Intelligence System
- **Primary LLM**: Claude Sonnet 4 (Anthropic) for ALL text understanding
- **No Traditional NLP**: Completely replaced spaCy, NLTK, regex with LLM calls
- **Structured Output**: LangGraph with_structured_output for reliable JSON responses
- **Multi-Modal Analysis**: Image analysis with Claude Vision, video analysis capabilities
- **Comprehensive Analysis**: Sentiment, entities, topics, quality scoring, bias detection, relationship identification

### Triple Ingestion Architecture (3 Channels)
- **Channel 1**: RSS Feed Processing with intelligent content extraction and multimedia analysis
- **Channel 2**: Website Monitoring with direct URL extraction and stealth mode capabilities
- **Channel 3**: Metal Daily Processor with JavaScript redirect resolution for precious metals aggregation

### Unified Search Architecture
- **Dedicated Search Utilities**: `/src/utils/elasticsearch_search.py` and `/src/utils/neo4j_search.py`
- **Unified Search Orchestrator**: `/src/utils/elastic_and_neo_search.py` combines both systems
- **Pass-Through API Design**: FastAPI routes only orchestrate calls to utilities
- **Agent Integration**: All agents use centralized SearchUtil pattern
- **Dual-Tier Search**: Elasticsearch primary + Neo4j Graph RAG augmentation

### Multi-Layer Storage Systems
- **Local Development**: SQLite + JSON File System for rapid development and full content storage
- **Enhanced Graph RAG**: Neo4j with symbolic relationships (vectors disabled for cost optimization)
- **Environment-Based Configuration**: Neo4j credentials centralized in .env file
- **Service Abstractions**: Production-ready interfaces for scaling (SQLite → PostgreSQL, File System → S3)
- **Database Synchronization**: Automated sync between Elasticsearch and Neo4j with UUID tracking
- **Multi-Modal Storage**: Images, videos, and charts stored with AI analysis

### LangGraph News Agent System
- **Professional Broadcast Reports**: News director-style story classification and comprehensive reporting
- **Multi-Source Analysis**: Combines all search methods for comprehensive coverage
- **Clickable References**: All sources linked with proper URLs for verification

## Technology Stack (Current Implementation)
- **Framework**: FastAPI with async support and background tasks
- **Language**: Python 3.11+ with UV package management
- **LLM**: Claude Sonnet 4 via LangGraph structured output
- **Databases**: SQLite (metadata), Neo4j (symbolic relationships), JSON files (content)
- **Web Processing**: aiohttp, BeautifulSoup, feedparser, Playwright (stealth mode)
- **Multimedia**: Video transcription (Whisper), image analysis (Claude Vision)
- **Testing**: Custom async test suite with comprehensive logging  
- **Package Management**: UV with pyproject.toml (modern Python packaging)
- **Environment**: Always activate with `source .venv/bin/activate`

## Current System Architecture Flow (Implemented)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        BULLION AGENTS MVP - COMPLETE SYSTEM                │
│                    LLM-First News Intelligence with Agent                  │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                          FastAPI Application                                │
│                           (src/main.py)                                    │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │   Source Mgmt    │   Content Processing   │  Search API  │  Agents   │   │
│  │   /sources/*     │    /articles/*         │  /search     │  /agent   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                        TRIPLE INGESTION CHANNELS                           │
├──────────────────┬──────────────────────┬─────────────────────────────────┤
│  CHANNEL 1: RSS  │   CHANNEL 2: DIRECT  │   CHANNEL 3: METAL DAILY       │
│  (rss_feeds.py)  │   (website_crawler)  │   (metal_daily.py)             │
│                  │                      │                                 │
│ ┌─ BBC News      │ ┌─ Direct URLs       │ ┌─ JavaScript Redirects         │
│ │  └─ Business    │ │  ├─ Yahoo Finance  │ │  ├─ /link/ pattern discovery  │
│ │  └─ World       │ │  ├─ CME Group     │ │  ├─ Redirect resolution       │
│ │                 │ │  ├─ Gold.org      │ │  ├─ Original source ID        │
│ └─ Feed parsing   │ │  ├─ Bloomberg     │ │  └─ 15+ publishers via Metal │
│    ├─ XML to JSON │ │  ├─ LiveWire     │ │     Daily aggregation         │
│    ├─ Metadata    │ │  └─ BullionWorld │ │                               │
│    └─ URL extract │ │                  │ │ ┌─ Stealth Mode Processing      │
│                   │ ├─ Stealth Mode   │ │  ├─ Anti-bot protection       │
│                   │ │  ├─ Playwright   │ │  ├─ Cookie consent handling   │
│                   │ │  ├─ Anti-bot     │ │  └─ Overlay dismissal         │
│                   │ │  └─ Paywall skip │ │                               │
└───────────────────┼──────────────────────┼─────────────────────────────────┘
                    │                      │
           ┌─ Article URLs    ┌─ Direct Content    ┌─ Resolved Publishers
           │                 │                    │
           ▼                 ▼                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CLAUDE SONNET 4 + MULTI-MODAL PROCESSING                │
│                           (intelligence.py)                                │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                 LangGraph Structured Output Systems                 │   │
│  │                                                                     │   │
│  │  ContentAnalysis Schema (Complete):                                 │   │
│  │  ├─ Title & Content Extraction                                      │   │
│  │  ├─ Author & Publication Date                                       │   │
│  │  ├─ Summary Generation (2 sentences)                                │   │
│  │  ├─ Entity Extraction (people, orgs, locations)                     │   │
│  │  ├─ Topic Classification & Related Topics                           │   │
│  │  ├─ Sentiment Analysis (-1 to 1)                                    │   │
│  │  ├─ Quality & Credibility Scoring (1-100)                           │   │
│  │  ├─ Bias Detection & Indicators                                     │   │
│  │  ├─ Article Type (news, opinion, analysis, breaking)                │   │
│  │  ├─ Breaking News Classification                                    │   │
│  │  ├─ Entity Connections & Relationships                              │   │
│  │  └─ Source Fit Analysis                                             │   │
│  │                                                                     │   │
│  │  Multi-Modal Analysis:                                              │   │
│  │  ├─ Image Analysis (Claude Vision)                                  │   │
│  │  ├─ Video Analysis (Platform Detection)                             │   │
│  │  ├─ Chart Description Extraction                                    │   │
│  │  └─ Media Relevance Scoring                                         │   │
│  │                                                                     │   │
│  │  QueryInterpretation Schema:                                        │   │
│  │  ├─ Search Intent Analysis                                          │   │
│  │  ├─ Key Terms & Entity Extraction                                   │   │
│  │  ├─ Time Range & Source Preferences                                 │   │
│  │  ├─ Content Type Preferences                                        │   │
│  │  └─ Graph Query Strategy                                            │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                          STORAGE SYSTEMS                                    │
├─────────────────────────────┬───────────────────────────────────────────────┤
│      LOCAL STORAGE          │             GRAPH RAG STORAGE                 │
│      (base.py)              │             (graph_rag.py)                    │
│                             │                                               │
│  ┌─ SQLite Databases        │  ┌─ Neo4j Graph Database                       │
│  │  ├─ sources.db           │  │  ├─ Article Nodes                          │
│  │  │  ├─ Domain metadata   │  │  │  ├─ Title, content, metadata            │
│  │  │  ├─ RSS feed URLs     │  │  │  └─ Extraction timestamps               │
│  │  │  └─ Authority scores  │  │  │                                         │
│  │  │                      │  │  ├─ Source Nodes                           │
│  │  └─ articles.db          │  │  │  ├─ Domain, authority                   │
│  │     ├─ Article metadata  │  │  │  └─ Category classification             │
│  │     ├─ LLM analysis      │  │  │                                         │
│  │     └─ File paths        │  │  ├─ Topic Nodes                            │
│  │                          │  │  │  ├─ Topic names                        │
│  │                          │  │  │  └─ Occurrence counts                  │
│  ├─ File System Storage     │  │  │                                         │
│  │  └─ data/articles/       │  │  ├─ Entity Nodes                           │
│  │     ├─ Full JSON files   │  │  │  ├─ People, organizations               │
│  │     ├─ LLM analysis      │  │  │  └─ Location entities                   │
│  │     └─ Original content  │  │  │                                         │
│  │                          │  │  └─ Relationships                          │
│  └─ Paywall Detection       │  │     ├─ COVERS (article-topic)              │
│     ├─ Content quality      │  │     ├─ MENTIONS (article-entity)           │
│     └─ Access filtering     │  │     ├─ PUBLISHED_BY (article-source)       │
│                             │  │     └─ RELATED_TO (article-article)        │
└─────────────────────────────┼───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                       INTELLIGENT SEARCH                                    │
│                                                                             │
│  User Query → Claude Query Interpretation → Hybrid Search:                 │
│                                                                             │
│  ┌─ Elasticsearch Search         ┌─ Neo4j Graph Traversal                   │
│  │  ├─ Title/content matching    │  ├─ Entity-based discovery               │
│  │  ├─ Source filtering          │  ├─ Topic relationship mapping           │
│  │  └─ Time range queries        │  ├─ Article similarity chains            │
│  │                               │  └─ Trending topic analysis              │
│  └─ Results merging ─────────────┴─ Enhanced with graph insights            │
│                                                                             │
│  🔗 UNIFIED SEARCH UTILITIES:                                               │
│  • elasticsearch_search.py - Dedicated Elasticsearch operations            │
│  • neo4j_search.py - Graph RAG relationship discovery                      │
│  • elastic_and_neo_search.py - Orchestrates both for comprehensive results │
│                                                                             │
│  Final Results:                                                             │
│  ├─ Ranked article matches with relevance scores                           │
│  ├─ Related articles from graph relationships                              │
│  ├─ Topic insights and trending analysis                                   │
│  └─ Source authority and bias indicators                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Metal Daily Integration Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         METAL DAILY SPECIALIZATION                         │
│                      JavaScript Redirect Resolution                        │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│  1. Homepage Scanning        https://www.metalsdaily.com                   │
│     ├─ Find /link/ URLs     ┌─────────────────────────────────────────────┐ │
│     └─ Extract headlines    │         Example Redirect Links:            │ │
│                             │  /link/371948/gold-heads-for-weekly...     │ │
│  2. Redirect Resolution      │  /link/371838/rothschild-co-return...     │ │
│     ├─ Fetch redirect page  │  /link/371920/central-bank-buying...       │ │
│     ├─ Parse HTML for       │  /link/371907/gold-price-could-double...   │ │
│     │   .bounceLink element │                                             │ │
│     └─ Extract href target  └─────────────────────────────────────────────┘ │
│                                                                             │
│  3. JavaScript Pattern:                                                     │
│     $(document).ready(function() {                                         │
│       if ($(".bounceLink").length == 1) {                                  │
│         var el = $(".bounceLink");                                          │
│         setTimeout(function() {                                             │
│           window.location = el.attr("href");                               │
│         }, 1);                                                              │
│       }                                                                     │
│     });                                                                     │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                    RESOLVED ORIGINAL SOURCES                               │
│                                                                             │
│  sg.finance.yahoo.com/news/gold-set-weekly-drop-us-032247773.html         │
│  www.cmegroup.com/newsletters/micro-gold-silver-copper-report.html         │
│  www.gold.org/goldhub/gold-focus/2025/08/china-gold-market-update         │
│  www.rothschildandco.com/insights/2025/the-return-of-the-gold-bugs/        │
│  financialpost.com/financial-times/gold-market-private-clubs               │
│  www.fxempire.com/forecasts/article/gold-range-bound-trading...            │
│  etfdb.com/gold-silver-investing-channel/central-bank-buying...            │
│  news.metal.com/newscontent/103482528/Gold-Bull-Run-Opportunity            │
│  www.science.org/content/article/museum-artifacts-gold-refining            │
│  ... and 10+ more financial industry sources                               │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│               ORIGINAL PUBLISHER CONTENT PROCESSING                        │
│              (Same Claude Sonnet 4 pipeline as RSS feeds)                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## General Approach

### Virtual Environment Management
- **ALWAYS activate first**: Run `source .venv/bin/activate` before any Python commands (note: using .venv not venv)
- **All Python operations require venv**: Testing, development, package installation
- **Dependency management**: Use UV with pyproject.toml for modern Python packaging
- **Playwright Setup**: Install browsers with `playwright install` for stealth mode web scraping

### LLM-First Development Philosophy
- **Claude Sonnet 4 for everything**: Content extraction, analysis, query interpretation
- **No traditional NLP**: Avoid spaCy, NLTK, regex-based text processing
- **Structured output**: Use LangGraph with_structured_output for reliable JSON responses
- **Comprehensive analysis**: Every article gets full LLM processing pipeline

### Service Abstraction Pattern
- **Local → Production transitions**: All services implement abstract interfaces
- **SQLite → Neo4j → PostgreSQL**: Seamless scaling path
- **File System → S3**: Storage abstraction for cloud deployment
- **Development-friendly**: Full functionality without cloud dependencies

## Code Analysis Process

### 1. Environment Setup (Required First Step)
```bash
source .venv/bin/activate  # ALWAYS run this first (note: .venv not venv)
```

### 2. Understand Service Layer Architecture
- **base.py**: Service abstractions and local implementations
- **intelligence.py**: Claude Sonnet 4 integration with structured output
- **acquisition.py**: RSS feed processing with LLM extraction  
- **website_monitor.py**: Website monitoring with redirect resolution
- **graph_rag.py**: Neo4j Graph RAG for article relationships

### 3. Analyze Data Flow
- **Sources** → SQLite storage with metadata
- **RSS/Website** → Article discovery and URL collection
- **Claude Processing** → Content extraction and analysis
- **Storage** → JSON files + SQLite metadata + Neo4j relationships
- **Search** → LLM query interpretation + hybrid retrieval

### 4. Check Integration Points
- **FastAPI endpoints**: main.py for API surface
- **Background tasks**: Async processing for ingestion
- **Error handling**: Graceful degradation when services unavailable
- **Rate limiting**: Built-in delays to prevent overwhelming sources

## Python Code Guidelines

### LLM Integration Patterns
```python
# Use structured output with LangGraph
analysis = await self.intelligence_service.analyze_content(
    content, url, source_domain
)

# All schemas defined in intelligence.py:
# - ContentAnalysis: Full article processing
# - QueryInterpretation: Search query understanding  
# - RelationshipAnalysis: Graph RAG connections
```

### Service Implementation Pattern
```python
class LocalExampleService(AbstractService):
    """Local implementation for development"""
    
    async def method_name(self, params) -> return_type:
        logger.info(f"Processing {params}")
        try:
            # Implementation logic
            result = await process_data(params)
            return result
        except Exception as e:
            logger.error(f"Processing failed: {e}")
            raise
```

### Error Handling Standards
- **NO FALLBACKS**: Do not implement fallback mechanisms - capture and expose errors during development
- **Comprehensive logging**: INFO for success, ERROR for failures (capture all errors for debugging)
- **Rate limiting**: Built-in delays between external API calls
- **Paywall detection**: Skip inaccessible content automatically
- **Error propagation**: Let errors bubble up rather than masking them with fallback responses

## Working with the System

### Development Workflow
1. **Activate environment**: `source .venv/bin/activate`
2. **Start services**: `python src/main.py` (FastAPI server on port 8000)
3. **Optional containers**: `docker-compose -f docker-compose.dev.yml up -d` (Neo4j)
4. **Frontend (if needed)**: `npm run dev` (Vite dev server on port 3000)
5. **Test endpoints**: Use curl or API client for validation
6. **Check logs**: Monitor console output for processing status

### Testing Approach
```bash
# Basic health check
curl http://localhost:8000/health

# Process sample articles  
curl -X POST http://localhost:8000/dev/ingest-sample

# Test Metal Daily integration
curl http://localhost:8000/monitor/metal-daily

# Search for content
curl "http://localhost:8000/search?q=gold%20prices"
```

## File Organization

### Core Service Files
- **src/main.py**: FastAPI application with all endpoints
- **src/services/base.py**: Abstract service interfaces and local implementations
- **src/services/intelligence.py**: Claude Sonnet 4 integration with Pydantic schemas
- **src/services/data_acquisition/master.py**: Complete acquisition orchestrator with triple channels
- **src/services/data_acquisition/rss_feeds.py**: RSS feed processing engine
- **src/services/data_acquisition/website_crawler.py**: Website monitoring with stealth mode
- **src/services/data_acquisition/metal_daily.py**: Metal Daily redirect resolution specialist
- **src/services/data_acquisition/sources.py**: Source configuration and metadata management
- **src/services/graph_rag.py**: Enhanced Neo4j Graph RAG for article relationships
- **src/agents/comprehensive_news_agent.py**: LangGraph news broadcast agent

### Data Storage Locations
- **data/sources.db**: SQLite database for source management
- **data/articles.db**: SQLite database for article metadata
- **data/articles/**: JSON files containing full article content and LLM analysis
- **data/neo4j/**: Neo4j graph database files (when container running)

### Configuration Files
- **pyproject.toml**: Modern Python packaging with dependencies and build configuration
- **docker-compose.dev.yml**: Neo4j and Redis development containers
- **.env**: Environment variables (API keys, database URLs, feature flags)
- **uv.lock**: UV package manager lockfile for reproducible builds

## Key Features and Capabilities

### Metal Daily Integration
- **JavaScript redirect resolution**: Handles Metal Daily's /link/ redirect pattern
- **Original source discovery**: Finds articles from 19+ financial industry publishers
- **Precious metals focus**: Specialized processing for gold, silver, platinum news
- **Paywall detection**: Filters accessible content from premium sources

### LLM-Powered Intelligence
- **Content extraction**: Clean article text from raw HTML
- **Comprehensive analysis**: Entities, topics, sentiment, quality, bias
- **Query interpretation**: Natural language search understanding
- **Relationship detection**: Graph RAG connections between articles

### Production-Ready Abstractions
- **Service interfaces**: Easy transition from local to cloud storage
- **Async processing**: Non-blocking ingestion and processing
- **Error resilience**: Graceful handling of API failures and network issues
- **Monitoring endpoints**: Health checks and system statistics

## Working with Specific Components

### Adding New Sources
```python
# In src/services/data_acquisition/sources.py DataAcquisitionSources.COMPREHENSIVE_NEWS_SOURCES
{
    "domain": "example.com",
    "name": "Example News",
    "rss_feeds": ["https://example.com/rss"],
    "category": "category_name",
    "authority_score": 85,
    "metadata": {
        "specialization": "topic_focus",
        "ingestion_method": "rss_feed",
        "notes": "Description of source"
    }
}
```

### Processing New Content Types
```python
# Add new Pydantic schema in intelligence.py
class NewAnalysisType(BaseModel):
    field1: str = Field(description="Field description")
    field2: List[str] = Field(description="List field description")

# Use in intelligence service method
async def analyze_new_content_type(self, content: str) -> NewAnalysisType:
    # LangGraph structured output implementation
```

### Extending Data Acquisition
```python
# In src/services/data_acquisition/website_crawler.py
async def handle_new_redirect_pattern(self, url: str) -> Optional[str]:
    # Custom redirect resolution logic for new sites
    # Return original source URL

# In src/services/data_acquisition/master.py DataAcquisitionMaster
async def process_new_channel(self, source_config: dict) -> List[str]:
    # Add new acquisition channel to the triple-channel architecture
    # Return list of processed article IDs
    
# Adding new processor to master.py
class NewChannelProcessor:
    async def process_source(self, source_config: dict) -> List[str]:
        # Custom acquisition logic for new channel type
        return processed_article_ids
```

## Output Format Guidelines

### API Response Structure
- **Consistent JSON**: All endpoints return structured JSON responses
- **Error handling**: HTTP status codes with detailed error messages
- **Metadata inclusion**: Source attribution, processing timestamps, confidence scores
- **Pagination support**: Limit parameters for large result sets

### Logging Standards
```python
logger.info("=== PROCESSING START ===")
logger.info(f"Processing {item_count} items from {source}")
logger.warning(f"Service degraded: {service_name} unavailable")
logger.error(f"Critical failure: {error_details}")
```

## When Extending the System

### Adding New Intelligence Features
- **Always use Claude Sonnet 4**: No traditional NLP libraries
- **Define Pydantic schemas**: Structured output for reliability
- **Add to intelligence.py**: Centralized LLM service
- **Update main.py endpoints**: Expose new functionality via API

### Scaling Considerations
- **Service abstractions ready**: Local → cloud transition paths implemented
- **Graph RAG optional**: System works with or without Neo4j
- **Rate limiting built-in**: Prevents overwhelming external APIs
- **Background processing**: Non-blocking ingestion for production workloads

### Testing New Features
- **Use /dev endpoints**: Built-in testing utilities
- **Check logs extensively**: Rich logging throughout the system
- **Validate with curl**: Simple endpoint testing
- **Monitor processing**: Background task status and completion

Remember: This is a **comprehensive LLM-first news intelligence system** that:

1. **Completely replaces traditional NLP** with Claude Sonnet 4 for ALL text processing
2. **Implements triple ingestion channels** (RSS feeds, website crawling, Metal Daily redirects)  
3. **Features unified search architecture** with dedicated utilities for Elasticsearch and Neo4j Graph RAG
4. **Uses pass-through API design** where FastAPI routes only orchestrate calls to utilities
5. **Features LangGraph news broadcast agent** with professional story classification and comprehensive reporting
6. **Includes multimedia processing** with Claude Vision for images and Whisper for video transcription
7. **Uses cost-optimized Graph RAG** with symbolic relationships (vectors disabled by default)
8. **Provides environment-based configuration** with Neo4j credentials centralized in .env file
9. **Includes database synchronization** with automated sync between Elasticsearch and Neo4j using UUID tracking
10. **Provides complete test suite** with separate acquisition and search/agent testing (test_acquisition_only.py, test_search_and_agent.py)
11. **Ready for production scaling** with service abstractions, modern UV package management, and FastAPI architecture
12. **Features comprehensive content cleaning** with site-specific rules and quality assessment
13. **Supports stealth mode processing** with Playwright anti-bot protection for restricted content access

The system is designed as a **professional news intelligence platform** that can understand, analyze, and synthesize financial news from multiple sources into actionable insights with clickable references, comprehensive multimedia analysis, and a unified search architecture that combines the best of both traditional search and Graph RAG capabilities.

## CRITICAL DEVELOPMENT REQUIREMENTS

### No Mock Data, No Fallbacks, Errors Must Surface

**IMPORTANT**: This is a development system where **failures must be visible** for debugging and improvement.

**STRICTLY PROHIBITED**:
- **NO mock data or placeholder content** - All content must come from real sources
- **NO fallback responses** - If a service fails, let it fail completely
- **NO generic error handling** - Specific errors must bubble up for investigation
- **NO fake or generated data** when real data is unavailable
- **NO graceful degradation** - System must error out to reveal issues

**REQUIRED BEHAVIOR**:
- **Let exceptions propagate** - Don't catch and hide errors with fallback content
- **Fail fast and loud** - Immediate failure is better than masked problems
- **Surface all issues** - Every error should be visible in logs and responses
- **No artificial success** - Never return success when underlying processes failed
- **Real data or failure** - If real data isn't available, the system should fail

**RATIONALE**:
During development, we need to see every failure, missing dependency, configuration issue, and data problem. Fallback responses mask these issues and prevent proper debugging. The system must be completely transparent about what's working and what isn't.

**EXAMPLES OF WHAT NOT TO DO**:
```python
# DON'T DO THIS - Fallback content masks real issues
except Exception as e:
    logger.warning(f"LLM failed: {e}")
    return "Generic market analysis content"

# DON'T DO THIS - Mock data hides missing services  
if not self.database_connected:
    return {"sources": [{"title": "Mock Article", "content": "Sample content"}]}
```

**CORRECT APPROACH**:
```python
# DO THIS - Let failures surface
except Exception as e:
    logger.error(f"LLM analysis failed: {e}")
    raise  # Let the error propagate

# DO THIS - Real connections or failure
if not self.database_connected:
    raise ConnectionError("Elasticsearch database unavailable - cannot proceed")
```

This ensures that during development, every component dependency, configuration issue, and integration problem is immediately visible and can be addressed properly.