# Data Storage Foundation - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: SQLite MVP → rapid prototyping → scale with confidence
**CTO Focus**: Local files → SQLite → Neo4j → cloud transition with service abstractions
**Data Engineer Focus**: Graph RAG with Neo4j as primary storage - PostgreSQL secondary
**AI/ML Engineer Focus**: Vector embeddings in Neo4j + Claude Sonnet 4 for data analysis

## Overview
Development-ready storage foundation starting with local files and SQLite, designed for rapid iteration and intelligent data relationships through Graph RAG architecture.

## Local-First Storage Architecture

### Service Abstraction Evolution
```
Phase 1: Local Development
┌─────────────────────────────────────┐
│     Local File System + SQLite      │
│  ./data/articles/                   │
│  ./data/sources.db                  │
│  ./data/embeddings/                 │
└─────────────────────────────────────┘

Phase 2: Graph Development  
┌─────────────────────────────────────┐
│        Neo4j Graph Database         │
│     (Local Docker Container)        │
│   + Vector Embeddings Storage       │
└─────────────────────────────────────┘

Phase 3: Production
┌─────────────────────────────────────┐
│    Neo4j Cloud + PostgreSQL         │
│       + S3 + Vector DB              │
└─────────────────────────────────────┘
```

### Storage Service Abstraction
```python
from abc import ABC, abstractmethod

class DataStorageService(ABC):
    """Abstraction: Local files → SQLite → Neo4j → Cloud"""
    
    @abstractmethod
    async def store_article(self, article: dict) -> str: pass
    
    @abstractmethod  
    async def query_articles(self, filters: dict) -> List[dict]: pass
    
    @abstractmethod
    async def build_relationships(self, article_id: str) -> dict: pass

class LocalFileStorage(DataStorageService):
    """Phase 1: Local file system for rapid prototyping"""
    def __init__(self, base_path: str = "./data/articles"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
    
    async def store_article(self, article: dict) -> str:
        article_id = article['id']
        file_path = self.base_path / f"{article_id}.json"
        
        async with aiofiles.open(file_path, 'w') as f:
            await f.write(json.dumps(article, indent=2))
        return str(file_path)

class GraphRAGStorage(DataStorageService):
    """Phase 2: Neo4j graph with vector embeddings"""
    def __init__(self, neo4j_uri: str, credentials: tuple):
        self.driver = neo4j.AsyncGraphDatabase.driver(neo4j_uri, auth=credentials)
        self.claude_client = Anthropic()
    
    async def store_article(self, article: dict) -> str:
        # Store article node with relationships
        # Use Claude to build graph connections
        # Store vector embeddings
        pass
```

## Graph RAG Storage Architecture (Neo4j Primary)

### Development Graph Schema
```cypher
// Core news graph entities
CREATE CONSTRAINT article_id FOR (a:Article) REQUIRE a.id IS UNIQUE;
CREATE CONSTRAINT source_domain FOR (s:Source) REQUIRE s.domain IS UNIQUE;
CREATE CONSTRAINT topic_name FOR (t:Topic) REQUIRE t.name IS UNIQUE;
CREATE CONSTRAINT entity_id FOR (e:Entity) REQUIRE e.id IS UNIQUE;

// Article nodes with vector embeddings
CREATE (a:Article {
    id: $id,
    url: $url,
    title: $title,
    content: $content,
    summary: $summary,
    published_date: $published_date,
    author: $author,
    language: $language,
    word_count: $word_count,
    embedding: $vector_embedding,  // 1024-dim vector from Claude
    sentiment_score: $sentiment,
    quality_score: $quality,
    created_at: datetime()
})

// Source nodes
CREATE (s:Source {
    domain: $domain,
    name: $name,
    country: $country,
    language: $language,
    authority_score: $authority,
    category: $category
})

// Topic and entity nodes
CREATE (t:Topic {name: $topic, category: $category})
CREATE (e:Entity {name: $entity, type: $type, mentions: $mentions})
CREATE (author:Person {name: $author_name, articles_count: $count})

// Rich relationships for RAG queries
CREATE (a)-[:PUBLISHED_BY]->(s)
CREATE (a)-[:COVERS {relevance: $relevance}]->(t)
CREATE (a)-[:MENTIONS {context: $context}]->(e)
CREATE (a)-[:AUTHORED_BY]->(author)
CREATE (a)-[:SIMILAR_TO {similarity: $sim_score}]->(a2:Article)
CREATE (a)-[:RESPONDS_TO]->(a2:Article)  // Follow-up articles
CREATE (s)-[:COMPETES_WITH]->(s2:Source)
CREATE (t)-[:RELATED_TO {strength: $strength}]->(t2:Topic)
```

### Local Development Storage (SQLite Bridge)
```sql
-- Minimal SQLite schema for local development
CREATE TABLE articles_local (
    id TEXT PRIMARY KEY,
    url TEXT UNIQUE,
    title TEXT,
    content TEXT,
    llm_analysis TEXT,  -- JSON from Claude analysis
    graph_data TEXT,    -- Prepared Neo4j relationships
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sources_local (
    domain TEXT PRIMARY KEY,
    name TEXT,
    llm_analysis TEXT,  -- JSON from Claude analysis
    graph_relationships TEXT
);
```

## LLM-Powered Data Intelligence (Claude Sonnet 4)

### Intelligent Data Analysis Engine
```python
class LLMDataIntelligence:
    """Claude Sonnet 4 for ALL data analysis - no traditional queries"""
    
    def __init__(self):
        self.claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    async def analyze_article_relationships(self, article: dict, context_articles: List[dict]) -> dict:
        """Build intelligent relationships using LLM"""
        prompt = f"""
        Analyze relationships for this article in our news graph:
        
        Target Article:
        Title: {article['title']}
        Content: {article['content'][:3000]}
        Source: {article['source']}
        
        Context Articles: {json.dumps(context_articles, indent=2)}
        
        Build Graph RAG relationships:
        - similar_articles: which articles cover similar topics (with similarity scores)
        - entity_connections: shared people, organizations, places
        - topic_relationships: related topics and themes
        - source_patterns: how this fits source's content patterns
        - temporal_connections: articles this responds to or updates
        - breaking_news_clusters: if this is part of developing story
        
        Return JSON with Neo4j relationship data.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000
        )
        return json.loads(response.content[0].text)
    
    async def generate_vector_embedding(self, content: str) -> List[float]:
        """Generate semantic embeddings using Claude's understanding"""
        prompt = f"""
        Create a semantic representation of this news content:
        {content[:4000]}
        
        Generate a 1024-dimensional vector embedding where each dimension 
        represents semantic concepts like:
        - Topic relevance (politics, tech, sports, etc.)
        - Geographic focus (countries, regions)
        - Entity importance (people, organizations)
        - Sentiment and tone
        - News type (breaking, analysis, opinion)
        - Content quality indicators
        
        Return JSON array of 1024 float values between -1 and 1.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

### Graph RAG Query Intelligence
```python
class GraphRAGQueryEngine:
    """LLM-powered queries against Neo4j graph"""
    
    async def intelligent_article_search(self, user_query: str) -> dict:
        """Convert natural language to graph queries"""
        prompt = f"""
        Convert this user query to Neo4j graph queries for news search:
        User Query: "{user_query}"
        
        Generate Cypher queries that leverage our graph relationships:
        - Direct content search
        - Related article discovery through graph relationships
        - Source authority filtering
        - Topic and entity connections
        - Temporal relationship queries (follow-up stories, developing news)
        
        Return JSON with:
        - primary_query: main Cypher query
        - relationship_queries: additional queries for related content
        - ranking_strategy: how to rank and score results
        - explanation: why these queries answer the user's intent
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

## MVP Development Workflow

### Phase 1: Local File System (Day 1)
```python
# 30-minute storage MVP
import json
import sqlite3
from pathlib import Path

class MVPStorage:
    """Ultra-simple local storage for immediate iteration"""
    
    def __init__(self):
        # Create local data directories
        Path("./data/articles").mkdir(parents=True, exist_ok=True)
        Path("./data/sources").mkdir(parents=True, exist_ok=True)
        Path("./data/embeddings").mkdir(parents=True, exist_ok=True)
        
        # Simple SQLite for queries
        self.db = sqlite3.connect("./data/mvp.db")
        self.init_tables()
    
    def init_tables(self):
        """Create minimal tables for MVP"""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id TEXT PRIMARY KEY,
                title TEXT,
                url TEXT,
                source TEXT,
                content TEXT,
                llm_analysis TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    
    async def store_article(self, article: dict) -> str:
        """Store article with LLM analysis"""
        article_id = f"{article['source']}_{hash(article['url'])}"
        
        # Store full content as JSON file
        file_path = Path(f"./data/articles/{article_id}.json")
        with open(file_path, 'w') as f:
            json.dump(article, f, indent=2)
        
        # Store metadata in SQLite for queries
        self.db.execute("""
            INSERT OR REPLACE INTO articles 
            (id, title, url, source, content, llm_analysis) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (article_id, article['title'], article['url'], 
              article['source'], article['content'][:1000], 
              json.dumps(article.get('llm_analysis', {}))))
        
        return article_id
```

### Phase 2: Graph RAG Development (Week 1-2)
```python
class GraphRAGDevelopment:
    """Neo4j graph development with vector embeddings"""
    
    def __init__(self):
        self.driver = neo4j.AsyncGraphDatabase.driver(
            "bolt://localhost:7687", 
            auth=("neo4j", "devpassword")
        )
        self.claude_client = Anthropic()
    
    async def migrate_from_local_storage(self):
        """Migrate local files to Neo4j graph"""
        
        # Read all local articles
        article_files = Path("./data/articles").glob("*.json")
        
        for file_path in article_files:
            with open(file_path) as f:
                article = json.load(f)
            
            # LLM builds relationships
            relationships = await self.analyze_graph_relationships(article)
            
            # Store in Neo4j with relationships
            await self.store_article_with_graph(article, relationships)
    
    async def store_article_with_graph(self, article: dict, relationships: dict):
        """Store article in graph with intelligent relationships"""
        
        async with self.driver.session() as session:
            # Create article node
            await session.run("""
                MERGE (a:Article {id: $id})
                SET a.title = $title,
                    a.content = $content,
                    a.url = $url,
                    a.published_date = datetime($published_date),
                    a.embedding = $embedding,
                    a.sentiment_score = $sentiment,
                    a.quality_score = $quality
            """, **article, **relationships)
            
            # Create source relationship
            await session.run("""
                MATCH (a:Article {id: $article_id})
                MERGE (s:Source {domain: $source_domain})
                MERGE (a)-[:PUBLISHED_BY]->(s)
            """, article_id=article['id'], source_domain=article['source'])
            
            # Create topic relationships
            for topic in relationships.get('topics', []):
                await session.run("""
                    MATCH (a:Article {id: $article_id})
                    MERGE (t:Topic {name: $topic_name})
                    MERGE (a)-[:COVERS {relevance: $relevance}]->(t)
                """, article_id=article['id'], 
                     topic_name=topic['name'], 
                     relevance=topic['relevance'])
```

### Local Development Environment
```python
# Quick development setup
async def setup_local_storage():
    """5-minute local storage setup"""
    
    # 1. Create directories
    Path("./data").mkdir(exist_ok=True)
    Path("./data/articles").mkdir(exist_ok=True)
    Path("./data/graph_exports").mkdir(exist_ok=True)
    
    # 2. Initialize SQLite
    conn = sqlite3.connect("./data/news.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id TEXT PRIMARY KEY,
            data TEXT,  -- JSON blob
            embedding TEXT,  -- Vector as JSON
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 3. Start Neo4j container
    subprocess.run([
        "docker", "run", "-d",
        "--name", "neo4j-dev",
        "-p", "7474:7474", "-p", "7687:7687",
        "--env", "NEO4J_AUTH=neo4j/devpassword",
        "-v", "./data/neo4j:/data",
        "neo4j:5.13"
    ])
    
    print("Local storage ready!")
```

## Graph RAG Vector Operations

### Vector Similarity Search
```python
class VectorGraphSearch:
    """Vector similarity within graph context"""
    
    async def find_similar_articles_with_context(self, target_embedding: List[float]) -> List[dict]:
        """Find similar articles using graph relationships + vectors"""
        
        # Neo4j vector similarity with graph context
        query = """
        CALL db.index.vector.queryNodes('article_embeddings', 10, $embedding)
        YIELD node as similar_article, score
        
        // Enhance with graph context
        MATCH (similar_article)-[:PUBLISHED_BY]->(s:Source)
        OPTIONAL MATCH (similar_article)-[:COVERS]->(t:Topic)
        OPTIONAL MATCH (similar_article)-[:MENTIONS]->(e:Entity)
        
        RETURN similar_article, score, s.domain as source,
               collect(DISTINCT t.name) as topics,
               collect(DISTINCT e.name) as entities
        ORDER BY score DESC
        """
        
        async with self.driver.session() as session:
            result = await session.run(query, embedding=target_embedding)
            return [record.data() for record in result]
```

## Development Environment Setup

### Local Development Stack
```bash
# Minimal setup for rapid iteration
pip install anthropic neo4j aiofiles sqlite3
mkdir -p data/articles data/embeddings data/neo4j

# Start Neo4j development container
docker run -d \
    --name neo4j-dev \
    -p 7474:7474 -p 7687:7687 \
    --env NEO4J_AUTH=neo4j/devpassword \
    -v ./data/neo4j:/data \
    neo4j:5.13
```

### Docker Development Environment
```docker-compose
# docker-compose.dev.yml for complete local stack
version: '3.8'
services:
  neo4j:
    image: neo4j:5.13
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/devpassword
      - NEO4J_PLUGINS=["apoc", "graph-data-science"]
    volumes:
      - ./data/neo4j:/data
      
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - ./data/redis:/data
```

### LLM-Powered Caching Strategy
```python
class IntelligentCache:
    """Claude-powered caching decisions"""
    
    async def should_cache_article(self, article: dict) -> dict:
        """LLM decides caching strategy"""
        prompt = f"""
        Analyze this article for caching strategy:
        Title: {article['title']}
        Source: {article['source']}
        Content Length: {len(article.get('content', ''))}
        Published: {article.get('published_date')}
        
        Determine caching strategy:
        - cache_priority: high/medium/low based on content value
        - ttl_hours: how long to cache (1-168 hours)
        - access_pattern: likely query patterns for this content
        - relationship_caching: should we cache related articles too
        
        Return JSON with caching recommendations.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

## Quick Start Development

```python
# 10-minute storage MVP
import json
import sqlite3
from pathlib import Path
from anthropic import Anthropic

async def storage_quick_start():
    """Immediate storage functionality"""
    
    # 1. Setup local directories
    Path("./data/articles").mkdir(parents=True, exist_ok=True)
    
    # 2. Initialize SQLite
    conn = sqlite3.connect("./data/news.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id TEXT PRIMARY KEY,
            title TEXT,
            content TEXT,
            llm_metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 3. Store first article with LLM analysis
    claude = Anthropic()
    
    sample_article = {
        "id": "test_001",
        "title": "Sample News Article",
        "content": "This is sample content...",
        "url": "https://example.com/article"
    }
    
    # LLM analyzes the article
    analysis = await claude.analyze_article(sample_article)
    
    # Store locally
    conn.execute("""
        INSERT INTO articles (id, title, content, llm_metadata)
        VALUES (?, ?, ?, ?)
    """, (sample_article['id'], sample_article['title'], 
          sample_article['content'], json.dumps(analysis)))
    
    print("Storage MVP ready!")
```

## Research and Learning Tasks

### Graph RAG Architecture Research
- **Neo4j Vector Search**: Combining graph traversal with vector similarity
- **Claude Embedding Strategies**: Optimal prompting for semantic embeddings
- **Graph Schema Design**: Modeling news relationships for RAG queries

### Local-First Development Research
- **SQLite → Neo4j Migration**: Seamless data transition patterns
- **Local Vector Storage**: Efficient local vector similarity search
- **Development Container Patterns**: Docker setups for graph databases

### LLM Integration Research  
- **Claude Sonnet 4 Data Analysis**: Using LLM for data relationship discovery
- **Prompt Engineering**: Optimizing LLM calls for data processing
- **Token Management**: Efficient content chunking for large articles

## Cloud Transition Architecture

### Service Evolution Strategy
```python
# Phase 1: Local development
LocalFileStorage + SQLite →

# Phase 2: Graph development
Neo4j (local container) + Redis →

# Phase 3: Production
Neo4j Cloud + PostgreSQL + S3
```

### Production Graph RAG Queries
```cypher
// Advanced RAG queries for production

// Find breaking news clusters
MATCH (a:Article)-[:SIMILAR_TO*1..3]-(related:Article)
WHERE a.published_date > datetime() - duration('PT2H')
  AND related.published_date > datetime() - duration('PT2H')
RETURN a.title, collect(related.title) as related_stories

// Source authority analysis
MATCH (s:Source)-[:PUBLISHES]->(a:Article)-[:COVERS]->(t:Topic)
WHERE t.name = $topic
RETURN s.domain, s.authority_score, count(a) as articles_count
ORDER BY s.authority_score DESC

// Entity mention tracking across sources
MATCH (e:Entity)<-[:MENTIONS]-(a:Article)-[:PUBLISHED_BY]->(s:Source)
WHERE e.name = $entity_name
RETURN s.domain, count(a) as mentions, 
       collect(a.title)[0..5] as sample_articles
ORDER BY mentions DESC
```

### Development Libraries
```python
# LLM-first development stack
anthropic==0.7.8           # Claude Sonnet 4 API
neo4j==5.13.0              # Graph database
aiofiles==23.2.1           # Async file operations
sqlite3                    # Built-in local storage
redis==5.0.1               # Caching layer

# No traditional text processing libraries needed
# Claude handles all content analysis
```