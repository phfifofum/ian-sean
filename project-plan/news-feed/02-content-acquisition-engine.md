# Content Acquisition Engine - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: Start with 10 sources → rapid content validation → iterate
**CTO Focus**: Local files → RSS storage → cloud transition with service abstractions
**Data Engineer Focus**: Content graph with article-source-topic relationships in Neo4j
**AI/ML Engineer Focus**: Claude Sonnet 4 replaces ALL content parsing - no newspaper3k/trafilatura

## Overview
Development-ready content acquisition starting with local file storage, designed for rapid iteration and intelligent content understanding through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for content storage transitions
class ContentStorageService:
    """Abstraction: Local files → S3 → Cloud storage"""
    async def store_article(self, article: dict) -> str
    async def get_article(self, article_id: str) -> dict
    async def list_articles(self, filters: dict) -> List[dict]

# Local development implementation
class LocalContentStorage(ContentStorageService):
    """File system for local development"""
    def __init__(self, base_path: str = "./data/articles")

# Production implementation
class CloudContentStorage(ContentStorageService):
    """S3/cloud storage for production"""
    def __init__(self, bucket_name: str, credentials: dict)
```

### LLM-First Content Engine (Claude Sonnet 4)
```python
from anthropic import Anthropic

class LLMContentEngine:
    """Claude Sonnet 4 for ALL content processing - NO traditional parsers"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    async def process_rss_content(self, raw_rss: str) -> dict:
        """Replace feedparser with LLM understanding"""
        prompt = f"""
        Parse this RSS/Atom feed content and extract articles:
        {raw_rss}
        
        Return JSON with:
        - articles: array of {{"title", "url", "summary", "published_date", "author", "guid"}}
        - feed_metadata: {{"title", "description", "last_updated", "language"}}
        - quality_assessment: rate feed quality 1-10
        - content_patterns: what type of content does this source publish
        """
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000
        )
        return json.loads(response.content[0].text)
    
    async def extract_article_content(self, raw_html: str, url: str) -> dict:
        """Replace newspaper3k/trafilatura with LLM extraction"""
        prompt = f"""
        Extract article content from this webpage:
        URL: {url}
        HTML: {raw_html[:15000]}  # Manage token limits
        
        Return JSON with:
        - title: Main article title
        - content: Full article text (clean, readable)
        - author: Author name(s)
        - published_date: Publication date
        - summary: 2-sentence summary
        - key_entities: Important people, places, organizations mentioned
        - main_topics: 3 primary topics covered
        - sentiment: overall article sentiment
        - images: relevant image URLs with descriptions
        - credibility_indicators: factors that suggest article quality
        """
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=3000
        )
        return json.loads(response.content[0].text)

```

### Graph-Enhanced Content Storage
```python
class GraphContentManager:
    """Neo4j graph for content relationships"""
    
    async def store_article_with_relationships(self, article: dict) -> str:
        """Store article and build graph relationships"""
        
        # Create article node
        query = """
        CREATE (a:Article {
            id: $id,
            url: $url, 
            title: $title,
            content: $content,
            published_date: $published_date
        })
        """
        
        # Build relationships using LLM analysis
        relationship_analysis = await self.analyze_relationships(article)
        
        # Connect to source, topics, entities
        await self.create_relationships(article['id'], relationship_analysis)
        
        return article['id']
    
    async def analyze_relationships(self, article: dict) -> dict:
        """LLM identifies graph relationships"""
        prompt = f"""
        Analyze relationships for this article in our news graph:
        Title: {article['title']}
        Content: {article['content'][:5000]}
        
        Return JSON with relationships:
        - topics: main topics this article covers
        - entities: people, organizations, places mentioned
        - related_articles: potential connections to other articles
        - source_alignment: how well this aligns with source's typical content
        - breaking_news_indicator: is this breaking/developing news
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

## MVP Development Workflow

### Phase 1: Local Development (Day 1-3)
```python
# Start with 10 high-quality RSS feeds
MVP_SOURCES = [
    "https://feeds.reuters.com/reuters/topNews",
    "http://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.cnn.com/rss/edition.rss",
    # ... 7 more diverse sources
]

async def bootstrap_content_mvp():
    """30-minute content acquisition MVP"""
    storage = LocalContentStorage()
    llm_engine = LLMContentEngine()
    
    for feed_url in MVP_SOURCES:
        # Fetch RSS
        async with aiohttp.ClientSession() as session:
            async with session.get(feed_url) as response:
                raw_rss = await response.text()
        
        # LLM processes RSS
        feed_analysis = await llm_engine.process_rss_content(raw_rss)
        
        # Store locally for iteration
        await storage.store_feed_data(feed_url, feed_analysis)
        
        print(f"Processed {len(feed_analysis['articles'])} articles from {feed_url}")
```

### Phase 2: Graph Integration (Week 1-2)
```python
async def migrate_to_graph_content():
    """Move from local files to Neo4j graph"""
    local_storage = LocalContentStorage()
    graph_manager = GraphContentManager()
    
    # Get all locally stored articles
    articles = await local_storage.get_all_articles()
    
    for article in articles:
        # LLM analyzes relationships
        await graph_manager.store_article_with_relationships(article)
```

## LLM-Powered Content Discovery

### Intelligent Content Acquisition
```python
async def smart_content_discovery(source_domain: str) -> dict:
    """LLM discovers content patterns and acquisition strategies"""
    
    # Sample the source first
    sample_articles = await fetch_sample_articles(source_domain, count=5)
    
    prompt = f"""
    Analyze this news source's content patterns:
    Domain: {source_domain}
    Sample Articles: {json.dumps(sample_articles, indent=2)}
    
    Develop acquisition strategy:
    - optimal_crawl_frequency: how often to check for new content
    - content_value_score: rate content quality 1-100
    - priority_feeds: which RSS feeds are most valuable
    - content_types: what types of articles does this source publish
    - audience_indicators: who reads this source
    - discovery_recommendations: how to find more content from this source
    
    Return JSON acquisition strategy.
    """
    
    response = await claude_client.messages.create(
        model="claude-3-5-sonnet-20241022",
        messages=[{"role": "user", "content": prompt}]
    )
    return json.loads(response.content[0].text)
```

## Development Environment Setup

### Local Development Stack
```bash
# Minimal setup for rapid iteration
pip install anthropic aiohttp aiofiles sqlite3
mkdir -p data/articles data/rss_cache data/content_analysis
touch data/content_acquisition.db
```

### Docker Development Environment
```docker-compose
# docker-compose.dev.yml for local development
version: '3.8'
services:
  neo4j:
    image: neo4j:5.13
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/devpassword
    volumes:
      - ./data/neo4j:/data
      
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - ./data/redis:/data
```

## Research and Learning Tasks

### LLM Architecture Research
- **Claude Sonnet 4 Content Processing**: Optimal prompting for HTML/RSS parsing
- **Token Management**: Chunking strategies for large articles
- **Graph RAG Content**: Building content relationship graphs with Neo4j

### Content Intelligence Research
- **Content Quality Assessment**: LLM-based article quality scoring
- **Source Pattern Recognition**: Understanding publication patterns through LLM analysis
- **Content Relationship Discovery**: Using LLM to identify article connections

## Quick Start Development

```python
# 15-minute content acquisition test
import asyncio
from anthropic import Anthropic

async def quick_content_test():
    """Test content acquisition with one RSS feed"""
    
    # 1. Fetch a sample RSS feed
    async with aiohttp.ClientSession() as session:
        async with session.get("https://feeds.reuters.com/reuters/topNews") as response:
            rss_content = await response.text()
    
    # 2. Process with Claude Sonnet 4
    claude = Anthropic()
    content_analysis = await claude.process_rss_content(rss_content)
    
    # 3. Save locally
    with open("./data/test_content.json", "w") as f:
        json.dump(content_analysis, f, indent=2)
    
    print(f"Processed {len(content_analysis['articles'])} articles!")

# Run test
asyncio.run(quick_content_test())
```

## Cloud Transition Architecture

### Service Evolution Strategy
```python
# Phase 1: Local files + Claude
LocalContentEngine → 

# Phase 2: Neo4j graph + Claude  
GraphContentEngine → 

# Phase 3: Cloud storage + Neo4j + Claude
ProductionContentEngine
```

### Graph RAG Content Queries
```cypher
// Find related articles by topic
MATCH (a1:Article)-[:COVERS]->(t:Topic)<-[:COVERS]-(a2:Article)
WHERE a1.id = $article_id AND a1 <> a2
RETURN a2.title, a2.url ORDER BY a2.published_date DESC

// Content discovery by source patterns
MATCH (s:Source)-[:PUBLISHES]->(a:Article)-[:COVERS]->(t:Topic)
WHERE s.domain = $source_domain
RETURN t.name, COUNT(a) as article_count ORDER BY article_count DESC

// Breaking news detection
MATCH (a:Article)
WHERE a.breaking_news_indicator = true 
  AND a.published_date > datetime() - duration('PT1H')
RETURN a.title, a.source, a.published_date
```

### LLM-Powered Error Recovery
```python
class LLMErrorHandler:
    """Claude Sonnet 4 for intelligent error recovery"""
    
    async def analyze_content_extraction_failure(self, url: str, error: str, raw_html: str) -> dict:
        """LLM diagnoses content extraction issues"""
        prompt = f"""
        Content extraction failed for this article:
        URL: {url}
        Error: {error}
        HTML Sample: {raw_html[:5000]}
        
        Analyze the failure and suggest recovery:
        - failure_reason: why extraction failed
        - content_available: is readable content present in HTML
        - extraction_strategy: alternative approach to get content
        - site_structure: unusual HTML patterns that caused failure
        - fallback_options: what we can salvage from this page
        
        Return JSON with recovery strategy.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
    
    async def smart_retry_strategy(self, failed_urls: List[str]) -> dict:
        """LLM suggests retry strategies for failed acquisitions"""
        prompt = f"""
        These URLs failed content acquisition:
        {json.dumps(failed_urls)}
        
        Analyze patterns and suggest retry strategies:
        - common_failure_patterns: what's causing failures
        - retry_recommendations: when and how to retry
        - alternative_approaches: different acquisition methods
        - source_quality_assessment: are these sources worth retrying
        
        Return JSON with intelligent retry plan.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022", 
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

## Development Environment Variables
```bash
# Local development configuration
ANTHROPIC_API_KEY=your_claude_api_key
CONTENT_STORAGE_PATH=./data/articles
RSS_CACHE_PATH=./data/rss_cache

# Development database (SQLite)
LOCAL_DB_PATH=./data/content_acquisition.db

# Neo4j for graph development
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=devpassword

# Development settings
MAX_DAILY_ARTICLES=1000  # Limit for development
LLM_RATE_LIMIT=10        # Claude API calls per minute
```

## Testing Strategy

### LLM-Powered Testing
```python
async def test_content_extraction_quality():
    """LLM evaluates extraction quality"""
    
    test_urls = [
        "https://www.reuters.com/sample-article",
        "https://www.bbc.com/sample-article",
        # ... more test cases
    ]
    
    for url in test_urls:
        # Extract content
        extracted = await llm_engine.extract_article_content(raw_html, url)
        
        # LLM evaluates quality
        quality_prompt = f"""
        Rate this content extraction quality:
        Original URL: {url}
        Extracted Title: {extracted['title']}
        Extracted Content Length: {len(extracted['content'])}
        
        Score 1-10 for:
        - title_accuracy: is title correct
        - content_completeness: is full article captured  
        - metadata_quality: author, date, etc accuracy
        - overall_extraction: overall extraction quality
        
        Return JSON quality scores.
        """
        
        quality = await claude_client.analyze_quality(quality_prompt)
        assert quality['overall_extraction'] >= 7, f"Poor extraction quality for {url}"
```

## Required Development Libraries
```python
# LLM and networking only - no traditional parsers
anthropic==0.7.8           # Claude Sonnet 4 API
aiohttp==3.8.5             # Async HTTP
aiofiles==23.2.1           # Async file operations
neo4j==5.13.0              # Graph database
redis==5.0.1               # Caching

# Local development
sqlite3                    # Built-in local storage
json                       # Built-in JSON handling
```

## Graph RAG Content Architecture

### Content Relationship Graph
```cypher
// Article content graph for RAG
CREATE (a:Article {id: $id, title: $title, content: $content})
CREATE (s:Source {domain: $domain})
CREATE (t:Topic {name: $topic})
CREATE (e:Entity {name: $entity, type: $entity_type})
CREATE (author:Person {name: $author_name})

// Rich content relationships
CREATE (a)-[:PUBLISHED_BY]->(s)
CREATE (a)-[:COVERS]->(t)
CREATE (a)-[:MENTIONS]->(e)
CREATE (a)-[:AUTHORED_BY]->(author)
CREATE (a)-[:SIMILAR_TO {similarity: $score}]->(a2:Article)
```