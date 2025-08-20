# Source Management System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: MVP with 100 sources → rapid iteration → scale
**CTO Focus**: Local SQLite → Neo4j graph → cloud transition paths  
**Data Engineer Focus**: Graph RAG relationships between sources, publishers, topics
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL text analysis - no regex/patterns

## Overview
Development-ready source management system starting with local storage, designed for rapid iteration and intelligent source understanding through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for storage transitions
class SourceStorageService:
    """Abstraction layer: SQLite → Neo4j → PostgreSQL"""
    async def store_source(self, source: dict) -> str
    async def query_sources(self, filters: dict) -> List[dict]
    async def update_source(self, source_id: str, updates: dict) -> bool

# Local development implementation
class LocalSourceStorage(SourceStorageService):
    """SQLite for local development"""
    def __init__(self, db_path: str = "./data/sources.db")

# Production implementation  
class GraphSourceStorage(SourceStorageService):
    """Neo4j for production Graph RAG"""
    def __init__(self, neo4j_uri: str, credentials: tuple)
```

### Local Development Schema (SQLite)
```sql
-- Start simple, iterate fast
CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    domain TEXT UNIQUE NOT NULL,
    name TEXT,
    rss_feeds TEXT, -- JSON string for simplicity
    metadata TEXT,  -- LLM-extracted metadata as JSON
    graph_relationships TEXT, -- Future Neo4j preparation
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Production Graph Schema (Neo4j)
```cypher
// Graph RAG relationships
CREATE (s:Source {domain: $domain, name: $name})
CREATE (p:Publisher {name: $publisher})
CREATE (t:Topic {name: $topic})
CREATE (l:Location {country: $country, region: $region})

// Rich relationships for RAG
CREATE (s)-[:PUBLISHED_BY]->(p)
CREATE (s)-[:COVERS]->(t)
CREATE (s)-[:LOCATED_IN]->(l)
CREATE (s)-[:SIMILAR_TO {similarity: $score}]->(s2:Source)
```

## LLM-First Implementation (Claude Sonnet 4)

### Source Intelligence Engine
```python
from anthropic import Anthropic

class SourceIntelligenceEngine:
    """Claude Sonnet 4 for ALL source analysis - NO regex/patterns"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    async def analyze_source(self, domain: str, sample_content: str) -> dict:
        """Replace ALL traditional analysis with LLM calls"""
        prompt = f"""
        Analyze this news source for our Graph RAG system:
        Domain: {domain}
        Sample Content: {sample_content}
        
        Return JSON with:
        - name: Extract the publication name
        - category: Determine news category (Politics, Tech, Sports, etc.)
        - language: Detect primary language 
        - country: Infer country/region
        - authority_score: Rate credibility 1-100
        - topics: Extract 5 main topics this source covers
        - publisher_type: mainstream_media, blog, government, etc.
        - bias_assessment: political leaning and factual reliability
        - relationships: similar sources this might relate to
        """
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000
        )
        return json.loads(response.content[0].text)
    
    async def discover_feeds(self, domain: str) -> List[str]:
        """LLM-powered feed discovery - no regex patterns"""
        # Fetch domain homepage
        async with aiohttp.ClientSession() as session:
            async with session.get(f"https://{domain}") as response:
                html_content = await response.text()
        
        prompt = f"""
        Find RSS/Atom feeds on this website:
        {html_content[:10000]}  # Truncate for token limit
        
        Return JSON array of feed URLs found in the HTML.
        Look for <link> tags, common feed paths, and feed discovery patterns.
        """
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022", 
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

### Graph Relationship Builder
```python
class SourceGraphBuilder:
    """Build Graph RAG relationships using LLM analysis"""
    
    async def build_source_graph(self, sources: List[dict]) -> dict:
        """Create graph relationships for RAG queries"""
        prompt = f"""
        Build a knowledge graph from these news sources:
        {json.dumps(sources, indent=2)}
        
        Create relationships for Graph RAG:
        - Which sources cover similar topics?
        - Which publishers own multiple sources?
        - Which sources have geographic relationships?
        - Which sources have competitive relationships?
        - Which sources have different bias perspectives on same topics?
        
        Return Neo4j CREATE statements for relationships.
        """
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
```

## MVP Development Workflow

### Phase 1: Local Development (Week 1)
```python
# Start with 100 manually curated sources
STARTER_SOURCES = [
    "reuters.com", "bbc.com", "apnews.com", "cnn.com", 
    # ... 96 more high-quality sources
]

async def bootstrap_mvp():
    """Rapid MVP setup"""
    storage = LocalSourceStorage()
    intelligence = SourceIntelligenceEngine()
    
    for domain in STARTER_SOURCES:
        # LLM analyzes each source
        analysis = await intelligence.analyze_source(domain, "")
        await storage.store_source(analysis)
```

### Phase 2: Graph RAG Integration (Week 2-3)
```python
# Transition to Neo4j for relationship intelligence
async def migrate_to_graph():
    """Migrate from SQLite to Neo4j"""
    local_storage = LocalSourceStorage()
    graph_storage = GraphSourceStorage()
    
    sources = await local_storage.get_all_sources()
    
    # LLM builds graph relationships
    graph_builder = SourceGraphBuilder()
    relationships = await graph_builder.build_source_graph(sources)
    
    # Migrate to Neo4j
    await graph_storage.create_graph(sources, relationships)
```

## Development Environment Setup

### Local Development Stack
```bash
# Quick local setup
pip install sqlite3 anthropic aiohttp feedparser
mkdir -p data/sources  # Local data directory
touch data/sources.db  # SQLite for rapid iteration
```

### Neo4j Development Container
```docker-compose
# docker-compose.dev.yml for local Graph RAG
version: '3.8'
services:
  neo4j:
    image: neo4j:5.13
    ports:
      - "7474:7474"  # Web interface
      - "7687:7687"  # Bolt protocol
    environment:
      - NEO4J_AUTH=neo4j/password
    volumes:
      - ./data/neo4j:/data
```

## LLM-Powered Source Discovery

### Intelligent Feed Discovery
```python
async def smart_source_discovery(seed_domains: List[str]) -> List[dict]:
    """LLM discovers related sources"""
    prompt = f"""
    Given these news sources: {seed_domains}
    
    Recommend 50 additional high-quality news sources that would 
    complement this collection. Focus on:
    - Geographic diversity
    - Topic coverage gaps
    - Different perspectives on same topics
    - Emerging/alternative media
    
    Return JSON with domain, reasoning, and expected value.
    """
    
    response = await claude_client.messages.create(
        model="claude-3-5-sonnet-20241022",
        messages=[{"role": "user", "content": prompt}]
    )
    return json.loads(response.content[0].text)
```

## Research and Learning Tasks

### LLM Architecture Research
- **Claude Sonnet 4 Best Practices**: Token optimization, prompt engineering for source analysis
- **Graph RAG Implementation**: Neo4j + vector embeddings for source relationship queries
- **Local-First Development**: SQLite → Neo4j → PostgreSQL migration patterns

### Domain-Specific Research  
- **RSS Standards**: Modern RSS/Atom parsing with LLM validation
- **Source Authority**: LLM-based credibility assessment vs traditional metrics
- **Publisher Intelligence**: Graph relationships between publications and parent companies

## Quick Start Development

```python
# 30-minute MVP setup
from anthropic import Anthropic
import sqlite3

# 1. Initialize local storage
conn = sqlite3.connect("./data/sources.db")
conn.execute("""CREATE TABLE IF NOT EXISTS sources 
                (domain TEXT, analysis TEXT, created_at TIMESTAMP)""")

# 2. Add LLM analysis for first source
claude = Anthropic()
analysis = await claude.analyze_source("reuters.com")
conn.execute("INSERT INTO sources VALUES (?, ?, ?)", 
             ("reuters.com", json.dumps(analysis), datetime.now()))

# 3. Ready for iteration!
```

## Cloud Transition Paths

### Service Evolution Strategy
```python
# Phase 1: Local (SQLite + Claude)
LocalSourceService → 

# Phase 2: Graph (Neo4j + Claude)  
GraphSourceService → 

# Phase 3: Production (PostgreSQL + Neo4j + Claude)
ProductionSourceService
```

All services implement the same interface, enabling seamless transitions as requirements evolve.

## Graph RAG Query Examples

```cypher
// Find sources similar to BBC
MATCH (s1:Source {domain: 'bbc.com'})-[:SIMILAR_TO]-(s2:Source)
RETURN s2.domain, s2.name

// Find all tech sources in Europe
MATCH (s:Source)-[:COVERS]->(t:Topic {name: 'Technology'})
WHERE (s)-[:LOCATED_IN]->(:Location {region: 'Europe'})
RETURN s.domain

// Source authority network
MATCH (s:Source)-[:PUBLISHED_BY]->(p:Publisher)
WHERE p.authority_score > 80
RETURN s, p ORDER BY p.authority_score DESC
```