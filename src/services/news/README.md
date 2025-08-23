# News Services Layer

Core service components for the News Intelligence System, providing comprehensive content acquisition, analysis, storage, and retrieval capabilities with LLM-first processing architecture.

## 🏗️ Service Architecture

### LLM-First Service Layer
The news services implement a completely LLM-powered architecture replacing traditional NLP:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        NEWS SERVICES LAYER                                 │
│                   (LLM-First Intelligence Processing)                       │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
│ DATA ACQUISITION│ │ INTELLIGENCE│ │ ELASTICSEARCH  │
│    SERVICES     │ │   SERVICE   │ │    STORAGE     │
│                 │ │             │ │                │
│ • Triple Channel│ │ • Claude    │ │ • Advanced     │
│   Ingestion     │ │   Sonnet 4  │ │   Search       │
│ • RSS Feeds     │ │ • Structured│ │ • Content      │
│ • Website       │ │   Output    │ │   Indexing     │
│   Monitoring    │ │ • Multi-Modal│ │ • Query        │
│ • Metal Daily   │ │   Analysis  │ │   Processing   │
│   Specialist    │ │ • No NLP    │ │ • Relevance    │
│                 │ │   Libraries │ │   Scoring      │
└─────────────────┘ └─────────────┘ └─────────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                         GRAPH RAG SERVICE                                   │
│              (Enhanced Relationship Discovery & Analysis)                   │
│                                                                             │
│  Symbolic Graph Operations:                                                 │
│  • Article → COVERS → Topic (frequency-weighted relationships)              │
│  • Article → MENTIONS → Entity (confidence-scored connections)              │
│  • Article → PUBLISHED_BY → Source (authority-weighted links)               │
│  • Cost-Optimized Design (vectors disabled by default)                     │
│                                                                             │
│  Advanced Discovery:                                                        │
│  • Entity-based 2-hop traversal for related content discovery              │
│  • Authority-weighted source network analysis                              │
│  • Topic hierarchy mapping for comprehensive coverage                      │
│  • Cross-entity relationship analysis for story connections                │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 📋 Service Components

### 1. Intelligence Service (`intelligence.py`)

**Purpose**: Complete LLM-powered content analysis replacing ALL traditional NLP

**Key Innovation**: 
- **Zero Traditional NLP**: No spaCy, NLTK, regex-based processing
- **Claude Sonnet 4 Only**: All text understanding through structured LLM calls
- **Unified Analysis Schema**: Single comprehensive analysis model

**Core Capabilities**:

#### Comprehensive Content Analysis
```python
class ComprehensiveArticleAnalysis(BaseModel):
    # Core Content Extraction
    title: str
    content: str  # Clean, readable text
    summary: str  # 2-sentence summary
    author: Optional[str]
    published_date: Optional[str]
    
    # Intelligence Metrics  
    sentiment: float  # -1 to 1
    bias_indicators: List[str]
    credibility_score: int  # 1-100
    quality_score: int  # 1-100
    
    # Entity Recognition
    people: List[str]
    organizations: List[str]
    locations: List[str]
    key_entities: List[str]
    
    # Topic Classification
    topics: List[str]
    related_topics: List[str]
    
    # Advanced Analysis
    breaking_news: bool
    article_type: str  # news, opinion, analysis
    entity_connections: List[str]
    source_fit_score: float
```

#### Multi-Modal Analysis
```python
class MultimediaAnalysis(BaseModel):
    # Image Analysis (Claude Vision)
    images_found: int
    image_descriptions: List[str]
    charts_detected: List[str]
    image_relevance_score: float
    
    # Video Analysis
    videos_found: int
    video_platforms: List[str]
    video_descriptions: List[str]
    
    # Overall Media Assessment
    multimedia_quality: int
    media_content_alignment: float
```

**Processing Methods**:
```python
class IntelligenceService:
    async def analyze_content(
        self,
        content: str,
        url: str,
        source_domain: str
    ) -> ComprehensiveArticleAnalysis
    
    async def interpret_query(
        self,
        query: str
    ) -> QueryInterpretation
    
    async def analyze_multimedia(
        self,
        content: str,
        media_elements: List[Dict]
    ) -> MultimediaAnalysis
```

### 2. Data Acquisition Services (`data_acquisition/`)

**Purpose**: Triple-channel content ingestion with specialized processing

#### Master Acquisition Engine (`master.py`)
- **Orchestration**: Coordinates all acquisition channels
- **Parallel Processing**: Concurrent channel execution with rate limiting
- **Quality Control**: Content filtering and deduplication
- **Error Handling**: Graceful failure handling and recovery

#### Channel-Specific Processors

##### RSS Feed Processor (`rss_feeds.py`)
```python
class RSSFeedProcessor:
    async def process_rss_sources(
        self,
        sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]
    
    # Features:
    # • Multi-feed parallel processing
    # • Content extraction and cleaning
    # • Duplicate detection and filtering
    # • Metadata preservation
    # • Error handling and retry logic
```

##### Website Crawler (`website_crawler.py`)
```python
class WebsiteCrawlerProcessor:
    async def crawl_website_sources(
        self,
        sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]
    
    # Features:
    # • Stealth mode with Playwright
    # • Anti-bot protection bypass
    # • Content extraction optimization
    # • Paywall detection and handling
    # • Rate limiting and respectful crawling
```

##### Metal Daily Specialist (`metal_daily.py`)
```python
class MetalDailyProcessor:
    async def process_metal_daily_redirects(
        self,
        base_url: str = "https://www.metalsdaily.com"
    ) -> List[Dict[str, Any]]
    
    # Specialized Features:
    # • JavaScript redirect resolution
    # • /link/ pattern detection and following
    # • Original source identification
    # • Precious metals content focus
    # • Publisher discovery (19+ sources)
```

#### Source Configuration (`sources.py`)
```python
class DataAcquisitionSources:
    COMPREHENSIVE_NEWS_SOURCES = {
        "financial": {
            "reuters": {
                "rss_feeds": ["https://feeds.reuters.com/reuters/businessNews"],
                "authority_score": 95,
                "specialization": "global_business_news"
            },
            "bloomberg": {
                "direct_urls": ["https://bloomberg.com/markets"],
                "authority_score": 98,
                "specialization": "financial_markets"
            }
        },
        "precious_metals": {
            "metal_daily_aggregator": {
                "ingestion_method": "redirect_resolution",
                "authority_score": 85,
                "specialization": "precious_metals_aggregation"
            }
        }
    }
```

### 3. Elasticsearch Storage Service (`elasticsearch_storage.py`)

**Purpose**: Advanced search and storage with intelligent indexing

**Key Capabilities**:
- **Intelligent Indexing**: Content-aware index management
- **Advanced Search**: Multi-field, weighted search with relevance scoring
- **Deduplication**: Content-based and URL-based duplicate detection
- **Query Processing**: Natural language query interpretation
- **Performance Optimization**: Index optimization and caching

**Core Methods**:
```python
class ElasticsearchStorageService:
    async def store_article(
        self,
        article_data: Dict[str, Any]
    ) -> str
    
    async def search_articles(
        self,
        query: str,
        filters: Optional[Dict] = None,
        limit: int = 50
    ) -> Dict[str, Any]
    
    async def get_article_by_id(
        self,
        article_id: str
    ) -> Optional[Dict[str, Any]]
    
    async def deduplicate_articles(
        self,
        similarity_threshold: float = 0.8
    ) -> Dict[str, Any]
```

**Index Structure**:
```json
{
  "articles": {
    "mappings": {
      "properties": {
        "title": {"type": "text", "analyzer": "standard"},
        "content": {"type": "text", "analyzer": "standard"},
        "entities": {"type": "keyword"},
        "topics": {"type": "keyword"},
        "sentiment": {"type": "float"},
        "credibility_score": {"type": "integer"},
        "published_date": {"type": "date"},
        "source_domain": {"type": "keyword"},
        "analysis": {"type": "object"}
      }
    }
  }
}
```

### 4. Graph RAG Service (`graph_rag.py`)

**Purpose**: Enhanced relationship discovery with cost-optimized design

**Architecture Innovation**:
- **Vectors Optional**: Cost-optimized with vectors disabled by default
- **Symbolic Relationships**: Rich semantic relationships without embeddings
- **Authority Weighting**: Source authority influences relationship strength
- **Multi-Hop Discovery**: 2-hop traversal for comprehensive content discovery

**Relationship Types**:
```python
# Core Relationships (Symbolic)
ARTICLE --[COVERS {weight: float}]--> TOPIC
ARTICLE --[MENTIONS {confidence: float}]--> ENTITY  
ARTICLE --[PUBLISHED_BY {authority: float}]--> SOURCE
ARTICLE --[RELATED_TO {strength: float}]--> ARTICLE

# Discovery Patterns
ENTITY --[2-hop]--> ENTITY  # Cross-entity discovery
TOPIC --[hierarchy]--> TOPIC  # Topic relationship discovery
SOURCE --[authority_network]--> SOURCE  # Source network analysis
```

**Core Methods**:
```python
class EnhancedGraphRAGService:
    async def enhanced_search(
        self,
        query: str,
        search_type: str = "hybrid"
    ) -> Dict[str, Any]
    
    async def find_related_articles(
        self,
        article_id: str,
        relationship_types: List[str] = ["entity", "topic"]
    ) -> List[Dict[str, Any]]
    
    async def analyze_entity_networks(
        self,
        entities: List[str]
    ) -> Dict[str, Any]
    
    async def discover_trending_topics(
        self,
        time_window: str = "24h"
    ) -> List[Dict[str, Any]]
```

**Vector Search (Optional)**:
```python
# When VECTORS_ENABLED=true
async def vector_similarity_search(
    self,
    query: str,
    limit: int = 10,
    threshold: float = 0.7
) -> List[Dict[str, Any]]

# Always available (searches existing embeddings)
async def hybrid_search(
    self,
    query: str,
    use_vectors: bool = False
) -> Dict[str, Any]
```

## 🔄 Data Flow Architecture

### 1. Content Processing Pipeline

```mermaid
graph TD
    A[Content Sources] --> B[Data Acquisition Master]
    
    B --> C[RSS Feed Processor]
    B --> D[Website Crawler]
    B --> E[Metal Daily Processor]
    
    C --> F[Content Extraction]
    D --> F
    E --> F
    
    F --> G[Intelligence Service]
    G --> H[Claude Sonnet 4 Analysis]
    
    H --> I[Comprehensive Analysis]
    I --> J[Elasticsearch Storage]
    I --> K[Graph RAG Storage]
    
    J --> L[Search Index]
    K --> M[Relationship Graph]
    
    L --> N[Content Retrieval]
    M --> N
    
    N --> O[Enhanced Results]
```

### 2. Multi-Channel Acquisition Flow

```mermaid
sequenceDiagram
    participant Master as Acquisition Master
    participant RSS as RSS Processor
    participant Web as Website Crawler  
    participant Metal as Metal Daily
    participant Intel as Intelligence Service
    participant Storage as Storage Services
    
    Master->>RSS: Process RSS feeds
    Master->>Web: Crawl websites
    Master->>Metal: Resolve redirects
    
    RSS-->>Master: Raw articles
    Web-->>Master: Extracted content
    Metal-->>Master: Resolved articles
    
    Master->>Intel: Analyze content
    Intel->>Intel: Claude Sonnet 4 processing
    Intel-->>Master: Analysis results
    
    Master->>Storage: Store processed articles
    Storage->>Storage: Index & graph storage
    Storage-->>Master: Storage confirmation
```

### 3. Search and Discovery Flow

```mermaid
graph TD
    A[Search Query] --> B[Query Analysis]
    B --> C[Intelligence Service]
    C --> D[Query Interpretation]
    
    D --> E[Elasticsearch Search]
    D --> F[Graph RAG Search]
    
    E --> G[Content Matches]
    F --> H[Relationship Matches]
    
    G --> I[Result Merging]
    H --> I
    
    I --> J[Relevance Scoring]
    J --> K[Result Ranking]
    K --> L[Enhanced Results]
```

## 🔧 Configuration

### Service Configuration
```python
# Intelligence Service
INTELLIGENCE_CONFIG = {
    "model": "claude-3-5-sonnet-20241022",
    "temperature": 0.1,
    "max_tokens": 4000,
    "structured_output": True
}

# Data Acquisition
ACQUISITION_CONFIG = {
    "rss_feed_limit": 10,
    "website_monitor_limit": 8,
    "metal_daily_limit": 15,
    "max_concurrent_channels": 3,
    "max_concurrent_articles": 5
}

# Elasticsearch
ELASTICSEARCH_CONFIG = {
    "hosts": ["http://localhost:9200"],
    "article_index": "news_articles",
    "max_results": 100,
    "similarity_threshold": 0.8
}

# Graph RAG
GRAPH_RAG_CONFIG = {
    "neo4j_uri": "bolt://localhost:7687",
    "vectors_enabled": False,  # Cost optimization
    "relationship_threshold": 0.7,
    "max_hop_depth": 2
}
```

### Environment Variables
```bash
# Core Services
ANTHROPIC_API_KEY=your_anthropic_key
ELASTICSEARCH_URL=http://localhost:9200
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Processing Limits
RSS_FEED_ARTICLE_LIMIT=10
WEBSITE_MONITOR_ARTICLE_LIMIT=8
METALS_DAILY_ARTICLE_LIMIT=15

# Vector Configuration
VECTORS_ENABLED=false
OPENAI_API_KEY=your_openai_key  # Only if vectors enabled

# Performance Tuning
MAX_CONCURRENT_CHANNELS=3
MAX_CONCURRENT_ARTICLES=5
DB_WRITE_SEMAPHORE_SIZE=3
```

## 🚀 Usage Examples

### 1. Content Acquisition
```python
from src.services.news.data_acquisition import DataAcquisitionMaster

# Initialize acquisition master
master = DataAcquisitionMaster(
    intelligence_service=claude_service,
    content_storage=elasticsearch_service,
    graph_service=neo4j_service
)

# Process all channels
results = await master.process_all_channels()
print(f"Acquired {results['total_articles']} articles")
```

### 2. Intelligent Content Analysis
```python
from src.services.news import IntelligenceService

intelligence = IntelligenceService()

# Analyze article content
analysis = await intelligence.analyze_content(
    content=article_text,
    url=article_url,
    source_domain="reuters.com"
)

print(f"Sentiment: {analysis.sentiment}")
print(f"Topics: {analysis.topics}")
print(f"Entities: {analysis.key_entities}")
```

### 3. Advanced Search with Graph RAG
```python
from src.services.news import EnhancedGraphRAGService

graph_service = EnhancedGraphRAGService()

# Enhanced search with relationship discovery
results = await graph_service.enhanced_search(
    query="Federal Reserve interest rates gold prices",
    search_type="hybrid"
)

print(f"Direct matches: {len(results['direct_matches'])}")
print(f"Related articles: {len(results['graph_related'])}")
```

### 4. Content Storage and Retrieval
```python
from src.services.news import ElasticsearchStorageService

storage = ElasticsearchStorageService()

# Store processed article
article_id = await storage.store_article({
    "title": "Market Analysis Report",
    "content": "Article content...",
    "analysis": analysis_results
})

# Search stored content
search_results = await storage.search_articles(
    query="precious metals market trends",
    limit=20
)
```

## 🧪 Testing

### Service Testing Strategy
```python
# Test data acquisition
async def test_acquisition():
    master = DataAcquisitionMaster()
    results = await master.process_test_sources()
    assert results["success"] == True
    assert len(results["articles"]) > 0

# Test intelligence analysis
async def test_intelligence():
    service = IntelligenceService()
    analysis = await service.analyze_content("test content", "test.com", "test")
    assert analysis.sentiment is not None
    assert len(analysis.topics) > 0

# Test graph relationships
async def test_graph_rag():
    service = EnhancedGraphRAGService()
    await service.connect()
    results = await service.enhanced_search("test query")
    assert "results" in results
```

## 📊 Performance Monitoring

### Key Metrics
- **Acquisition Rate**: Articles processed per hour
- **Analysis Speed**: Claude processing time per article
- **Storage Performance**: Elasticsearch indexing speed
- **Search Latency**: Query response times
- **Graph Operations**: Neo4j query performance
- **Error Rates**: Service failure percentages

### Health Checks
```python
async def health_check():
    return {
        "intelligence_service": await check_claude_api(),
        "elasticsearch": await check_elasticsearch_connection(),
        "neo4j": await check_neo4j_connection(),
        "acquisition_channels": await check_acquisition_sources()
    }
```

## 🔒 Security and Compliance

### Content Security
- **Source Verification**: Validate content authenticity
- **Rate Limiting**: Prevent API abuse and cost overruns  
- **Content Filtering**: Remove inappropriate content
- **Access Control**: Secure service endpoints

### Data Privacy
- **Content Anonymization**: Remove personal information
- **Retention Policies**: Automatic content lifecycle management
- **Audit Logging**: Track all content processing activities
- **Compliance Reporting**: GDPR and data protection compliance

---

## 📞 Support

For technical support or questions about News services:

- **Service Documentation**: Individual service method documentation
- **API Reference**: Complete service API documentation
- **Integration Guide**: Service integration best practices
- **Performance Tuning**: Optimization guidelines and best practices

---

*The News Services Layer provides a comprehensive, LLM-first approach to content intelligence, completely replacing traditional NLP with Claude Sonnet 4 for superior accuracy and understanding while maintaining cost-effective operations.*