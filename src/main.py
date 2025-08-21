"""
Bullion Agents MVP - Main FastAPI Application
Implements the complete news intelligence system as specified in project plans
"""
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, BackgroundTasks, APIRouter
from pydantic import BaseModel
import aiofiles
from dotenv import load_dotenv

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

# Load environment variables from .env file
load_dotenv()

from services.base import LocalSourceStorage
from services.intelligence import LocalIntelligenceService
from services.data_acquisition.master import DataAcquisitionMaster
from services.data_acquisition.sources import DataAcquisitionSources
from services.graph_rag import EnhancedGraphRAGService
from services.elasticsearch_storage import ElasticsearchContentStorage
from agents.comprehensive_news_agent import ComprehensiveNewsAgent

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global services
source_storage = None
content_storage = None
intelligence_service = None
data_acquisition = None
graph_service = None
comprehensive_news_agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global source_storage, content_storage, intelligence_service, data_acquisition, graph_service, comprehensive_news_agent
    
    logger.info("=== Bullion Agents MVP Starting ===")
    
    # Initialize services
    source_storage = LocalSourceStorage()
    
    # Initialize Elasticsearch content storage (ONLY search backend)
    try:
        content_storage = ElasticsearchContentStorage()
        logger.info("Elasticsearch content storage initialized successfully")
    except Exception as e:
        logger.error(f"CRITICAL: Failed to initialize Elasticsearch content storage: {e}")
        raise RuntimeError(f"Cannot start without Elasticsearch: {e}")
    
    intelligence_service = LocalIntelligenceService(os.getenv("ANTHROPIC_API_KEY"))
    
    # Initialize Enhanced Neo4j Graph RAG service with Elasticsearch integration
    try:
        graph_service = EnhancedGraphRAGService(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            elasticsearch_storage=content_storage  # Two-tier integration
        )
        await graph_service.connect()
        logger.info("Enhanced Graph RAG service connected with Elasticsearch integration")
    except Exception as e:
        logger.warning(f"Enhanced Graph RAG service not available: {e}")
        graph_service = None
    
    # Initialize acquisition engine
    data_acquisition = DataAcquisitionMaster(intelligence_service, content_storage)
    
    # Initialize website monitoring service
    # Website monitoring now handled by data acquisition master
    
    # Initialize Metal Daily specialized service
    # Metal Daily service now handled by data acquisition master
    
    # Old News Research Agent removed - replaced by Comprehensive News Agent
    
    # Initialize Comprehensive News Agent
    global comprehensive_news_agent
    comprehensive_news_agent = ComprehensiveNewsAgent(
        content_storage=content_storage,
        intelligence_service=intelligence_service,
        graph_service=graph_service
    )
    logger.info("Comprehensive news agent initialized")
    
    # Load MVP sources
    await load_mvp_sources()
    
    logger.info("=== Bullion Agents MVP Ready ===")
    
    yield
    
    # Cleanup
    if graph_service:
        await graph_service.close()
    
    if content_storage and hasattr(content_storage, 'close'):
        await content_storage.close()
    
    logger.info("=== Bullion Agents MVP Shutdown ===")

app = FastAPI(
    title="Bullion Agents - News Intelligence MVP",
    description="LLM-first news intelligence system with Graph RAG",
    version="0.1.0",
    lifespan=lifespan
)

# Pydantic models
class ArticleInput(BaseModel):
    title: str
    content: str
    url: str
    source: str
    author: Optional[str] = None
    published_date: Optional[str] = None

class SourceInput(BaseModel):
    domain: str
    name: Optional[str] = None
    rss_feeds: List[str] = []
    category: Optional[str] = None

class SearchQuery(BaseModel):
    q: str
    limit: Optional[int] = 20
    source_filter: Optional[str] = None
    time_range: Optional[str] = None

# API Router for frontend compatibility
api_router = APIRouter(prefix="/api")

# Add frontend-compatible endpoints
@api_router.get("/elasticsearch-articles")
async def api_elasticsearch_articles():
    """Get recent Elasticsearch articles for tab display"""
    try:
        # Get articles from actual Elasticsearch service
        articles = await content_storage.list_articles({"limit": 20})
        return articles
    except Exception as e:
        logger.error(f"Failed to get Elasticsearch articles: {e}")
        # Fallback to empty list if Elasticsearch is unavailable
        return []

@api_router.get("/neo4j-graph-test")
async def api_neo4j_graph_test():
    """Get Neo4j graph data showing REAL article relationships (not test data)"""
    # Use the same logic as the working /neo4j-graph endpoint
    if not graph_service:
        return {"error": "Neo4j service not available", "nodes": [], "relationships": []}
    
    try:
        # Use the debug endpoint data to get all nodes and relationships in the expected format
        async with graph_service.driver.session() as session:
            # Get all nodes with proper format for GraphTab
            nodes_result = await session.run("""
                MATCH (n) 
                RETURN labels(n) as labels, properties(n) as props, id(n) as node_id 
                LIMIT 50
            """)
            nodes_data = await nodes_result.data()
            
            # Get relationships
            rels_result = await session.run("""
                MATCH (a)-[r]->(b) 
                RETURN id(a) as source, id(b) as target, type(r) as type, 
                       properties(a).title as source_label, properties(b).title as target_label
                LIMIT 100
            """)
            rels_data = await rels_result.data()
            
            # Format nodes for GraphTab component
            nodes = []
            for node_data in nodes_data:
                node = {
                    "labels": node_data["labels"],
                    "props": node_data["props"],
                    "node_id": node_data["node_id"]
                }
                nodes.append(node)
            
            # Format relationships for GraphTab component  
            relationships = []
            for rel_data in rels_data:
                rel = {
                    "source": rel_data["source"],
                    "target": rel_data["target"], 
                    "type": rel_data["type"],
                    "source_label": rel_data["source_label"],
                    "target_label": rel_data["target_label"]
                }
                relationships.append(rel)
            
            return {
                "nodes": nodes,
                "relationships": relationships,
                "total_nodes": len(nodes),
                "total_relationships": len(relationships)
            }
    except Exception as e:
        return {"error": str(e), "nodes": [], "relationships": []}

# Removed legacy search-test endpoint - using real /search endpoint

@api_router.get("/search")
async def api_search(q: str, limit: int = 20):
    """OPTIMIZED Dual-tier search for frontend: Elasticsearch primary + Neo4j Graph RAG augmentation"""
    try:
        # Step 1: Claude interprets the query
        query_analysis = await intelligence_service.interpret_query(q)
        
        # Step 2: Generate query embedding for vector search (if possible)
        query_embedding = None
        if graph_service and hasattr(graph_service, '_get_embedding_for_storage'):
            try:
                query_embedding = await graph_service._get_embedding_for_storage(q)
                logger.info(f"Generated query embedding for vector search: {len(query_embedding) if query_embedding else 0}D")
            except Exception as e:
                logger.warning(f"Query embedding generation failed: {e}")
        
        # Step 3: Search local Elasticsearch content  
        local_articles = await content_storage.search_articles({"q": q, "limit": limit})
        
        # Step 4: OPTIMIZED Two-Tier Architecture: Neo4j → Elasticsearch
        graph_results = []
        if graph_service:
            try:
                # Use the clean two-tier approach: Neo4j discovers relationships → Elasticsearch retrieves articles
                tier_result = await graph_service.graph_to_elasticsearch_search(q)
                graph_results = tier_result.get('graph_results', [])
                logger.info(f"🕸️ OPTIMIZED Graph RAG: Found {len(graph_results)} articles via two-tier architecture")
                    
            except Exception as e:
                logger.warning(f"Two-tier Graph RAG search failed: {e}")
        
        # Step 5: Deduplicate results (remove Graph RAG articles that are already in Elasticsearch results)
        local_ids = {article.get('id') for article in local_articles if article.get('id')}
        deduplicated_graph_results = []
        
        for article in graph_results:
            article_id = article.get('id')
            if article_id and article_id not in local_ids:
                deduplicated_graph_results.append(article)
                logger.info(f"✅ Keeping unique Graph RAG discovery: {article.get('title', 'Unknown')[:50]}...")
            else:
                logger.info(f"🔄 Removing duplicate: {article.get('title', 'Unknown')[:50]}...")
        
        logger.info(f"🔍 DEDUPLICATION: {len(graph_results)} → {len(deduplicated_graph_results)} unique Graph RAG results")
        
        # Step 6: Format response for frontend SearchResults component
        response = {
            "query": q,
            "query_analysis": {
                "search_intent": query_analysis.get("search_intent", ""),
                "key_terms": query_analysis.get("key_terms", []),
                "entity_filters": query_analysis.get("entity_filters", []),
                "time_range": query_analysis.get("time_range"),
                "source_preferences": query_analysis.get("source_preferences", []),
                "content_type": query_analysis.get("content_type", "news"),
                "graph_query_strategy": query_analysis.get("graph_query_strategy", "")
            },
            "local_results": local_articles,  # 🎯 Direct Elasticsearch matches
            "graph_results": deduplicated_graph_results,   # 🕸️ OPTIMIZED Neo4j Graph RAG discoveries (deduplicated)
            "vector_search_enabled": query_embedding is not None,
            "total_results": len(local_articles) + len(deduplicated_graph_results)
        }
        
        logger.info(f"🔍 FRONTEND SEARCH COMPLETE: {len(local_articles)} local + {len(deduplicated_graph_results)} graph = {response['total_results']} total results")
        return response
        
    except Exception as e:
        logger.error(f"Frontend search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Removed duplicate elasticsearch-articles endpoint - using the one above

@api_router.get("/neo4j-graph")
async def api_neo4j_graph(q: str = None):
    """Get Neo4j graph data for React frontend"""
    if not graph_service:
        return {"error": "Neo4j service not available", "nodes": [], "relationships": []}
    
    try:
        # Use the debug endpoint data to get all nodes and relationships in the expected format
        async with graph_service.driver.session() as session:
            # Get ALL nodes with proper format for GraphTab (no limit)
            nodes_result = await session.run("""
                MATCH (n) 
                RETURN labels(n) as labels, properties(n) as props, id(n) as node_id
            """)
            nodes_data = await nodes_result.data()
            
            # Get relationships
            rels_result = await session.run("""
                MATCH (a)-[r]->(b) 
                RETURN id(a) as source, id(b) as target, type(r) as type, 
                       properties(a).title as source_label, properties(b).title as target_label
                LIMIT 100
            """)
            rels_data = await rels_result.data()
            
            # Format nodes for GraphTab component
            nodes = []
            for node_data in nodes_data:
                node = {
                    "labels": node_data["labels"],
                    "props": node_data["props"],
                    "node_id": node_data["node_id"]
                }
                nodes.append(node)
            
            # Format relationships for GraphTab component  
            relationships = []
            for rel_data in rels_data:
                rel = {
                    "source": rel_data["source"],
                    "target": rel_data["target"], 
                    "type": rel_data["type"],
                    "source_label": rel_data["source_label"],
                    "target_label": rel_data["target_label"]
                }
                relationships.append(rel)
            
            return {
                "nodes": nodes,
                "relationships": relationships,
                "total_nodes": len(nodes),
                "total_relationships": len(relationships)
            }
    except Exception as e:
        return {"error": str(e), "nodes": [], "relationships": []}

# Debug endpoint to check Neo4j contents
@api_router.get("/neo4j-debug")
async def api_neo4j_debug():
    """Debug endpoint to see what's in Neo4j"""
    if not graph_service:
        return {"error": "Neo4j service not available"}
    
    try:
        async with graph_service.driver.session() as session:
            # Get all nodes
            nodes_result = await session.run("MATCH (n) RETURN labels(n) as labels, properties(n) as props, id(n) as node_id LIMIT 20")
            nodes_data = await nodes_result.data()
            
            # Get all relationships  
            rels_result = await session.run("MATCH (a)-[r]->(b) RETURN type(r) as type, count(r) as count")
            rels_data = await rels_result.data()
            
            # Get counts by label
            labels_result = await session.run("MATCH (n) RETURN labels(n) as labels, count(n) as count")
            labels_data = await labels_result.data()
            
            return {
                "total_nodes": len(nodes_data),
                "sample_nodes": nodes_data,
                "relationships": rels_data,
                "labels": labels_data
            }
    except Exception as e:
        return {"error": str(e)}

@api_router.post("/news-report")
async def api_news_report(query: str):
    """Generate comprehensive news report using Comprehensive News Agent"""
    if not comprehensive_news_agent:
        raise HTTPException(status_code=503, detail="Comprehensive News Agent not available")
    
    result = await comprehensive_news_agent.generate_news_report(query)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
    
    return result

# Mount the API router
app.include_router(api_router)

# Core API Endpoints

@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "ok",
        "service": "Bullion Agents MVP",
        "version": "0.1.0",
        "components": {
            "sources": "LocalSourceStorage",
            "content": "ElasticsearchContentStorage", 
            "intelligence": "Claude Sonnet 4",
            "graph": "Enhanced Neo4j Graph RAG" if graph_service else "Disabled"
        }
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    health = {
        "status": "healthy",
        "services": {
            "source_storage": "ok",
            "content_storage": "ok",
            "intelligence": "ok" if intelligence_service else "error",
            "graph_rag": "ok" if graph_service else "disabled"
        },
        "stats": {}
    }
    
    try:
        # Get basic stats
        sources = await source_storage.query_sources({})
        articles = await content_storage.list_articles({"limit": 1})
        
        health["stats"] = {
            "sources_count": len(sources),
            "articles_count": len(articles)
        }
        
    except Exception as e:
        health["status"] = "degraded"
        health["error"] = str(e)
    
    return health

# Source Management Endpoints

@app.post("/sources")
async def add_source(source: SourceInput):
    """Add new news source"""
    
    try:
        # Convert to dict
        source_dict = source.dict()
        
        # Analyze source with Claude if we have sample content
        if source.rss_feeds:
            # Try to get sample content from first RSS feed
            async with data_acquisition:
                try:
                    async with data_acquisition.session.get(source.rss_feeds[0]) as response:
                        if response.status == 200:
                            sample_rss = await response.text()
                            source_analysis = await intelligence_service.analyze_source(
                                source.domain, sample_rss[:5000]
                            )
                            source_dict['metadata'] = source_analysis
                except Exception as e:
                    logger.warning(f"Could not analyze source {source.domain}: {e}")
        
        # Store source
        source_id = await source_storage.store_source(source_dict)
        
        return {"source_id": source_id, "domain": source.domain, "status": "added"}
        
    except Exception as e:
        logger.error(f"Failed to add source: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sources")
async def list_sources(category: Optional[str] = None, limit: int = 50):
    """List news sources"""
    
    try:
        filters = {"limit": limit}
        if category:
            filters["category"] = category
        
        sources = await source_storage.query_sources(filters)
        return {"sources": sources, "count": len(sources)}
        
    except Exception as e:
        logger.error(f"Failed to list sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sources/{source_id}")
async def get_source(source_id: str):
    """Get source details"""
    
    try:
        source = await source_storage.get_source(source_id)
        if not source:
            raise HTTPException(status_code=404, detail="Source not found")
        
        return source
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Content Processing Endpoints

@app.post("/articles/process")
async def process_article(article: ArticleInput):
    """Process single article with LLM analysis"""
    
    try:
        # Convert to dict
        article_dict = article.dict()
        
        # Analyze content with Claude
        analysis = await intelligence_service.analyze_content(
            article.content, article.url, article.source
        )
        
        # Add analysis to article
        article_dict['llm_analysis'] = analysis
        
        # Generate UUID for consistent ID across all systems
        import uuid
        article_dict['id'] = str(uuid.uuid4())
        
        # Store article with the unified ID
        article_id = await content_storage.store_article(article_dict)
        
        # Store in enhanced graph with vector embeddings if available
        if graph_service:
            try:
                # Use the same UUID for Neo4j
                article_dict['elasticsearch_id'] = article_dict['id']
                await graph_service.store_article_with_enhanced_relationships(article_dict, analysis)
                logger.info(f"Article stored in enhanced Graph RAG with vector embeddings")
            except Exception as e:
                logger.warning(f"Enhanced graph storage failed: {e}")
        
        return {
            "article_id": article_id,
            "title": analysis.get('title', article.title),
            "summary": analysis.get('summary', ''),
            "sentiment": analysis.get('sentiment', 0),
            "quality_score": analysis.get('content_quality', 50),
            "entities": analysis.get('people', []) + analysis.get('organizations', []),
            "topics": analysis.get('topics', [])
        }
        
    except Exception as e:
        logger.error(f"Failed to process article: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/sources/{source_id}/ingest")
async def ingest_from_source(source_id: str, background_tasks: BackgroundTasks):
    """Ingest articles from source RSS feeds"""
    
    try:
        # Get source details
        source = await source_storage.get_source(source_id)
        if not source:
            raise HTTPException(status_code=404, detail="Source not found")
        
        # Start background ingestion
        background_tasks.add_task(run_source_ingestion, source)
        
        return {
            "source_id": source_id, 
            "domain": source['domain'],
            "status": "ingestion_started",
            "feeds": source.get('rss_feeds', [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start ingestion for source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest/all")
async def ingest_all_sources(background_tasks: BackgroundTasks):
    """Ingest from all active sources"""
    
    try:
        sources = await source_storage.query_sources({})
        
        for source in sources:
            background_tasks.add_task(run_source_ingestion, source)
        
        return {
            "status": "ingestion_started",
            "sources_count": len(sources),
            "message": "Ingesting from all sources in background"
        }
        
    except Exception as e:
        logger.error(f"Failed to start full ingestion: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/sources/{source_id}/monitor")
async def monitor_website(source_id: str, background_tasks: BackgroundTasks, hours_back: int = 24):
    """Monitor website for new articles beyond RSS feeds"""
    
    try:
        # Get source details
        source = await source_storage.get_source(source_id)
        if not source:
            raise HTTPException(status_code=404, detail="Source not found")
        
        # Start background website monitoring
        background_tasks.add_task(run_website_crawling, source, hours_back)
        
        return {
            "source_id": source_id,
            "domain": source['domain'],
            "status": "monitoring_started",
            "hours_back": hours_back,
            "method": "website_crawling"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start website monitoring for source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest/full")
async def trigger_full_ingestion(background_tasks: BackgroundTasks, hours_back: int = 24):
    """Trigger complete ingestion: RSS feeds + website monitoring + Metal Daily"""
    
    logger.info("🚀 Starting full ingestion process...")
    
    try:
        # Start all ingestion processes in parallel
        background_tasks.add_task(run_full_ingestion_pipeline, hours_back)
        
        return {
            "status": "ingestion_started",
            "process": "full_pipeline",
            "includes": ["rss_feeds", "website_crawling", "metal_daily"],
            "hours_back": hours_back,
            "message": "Full ingestion pipeline started in background",
            "endpoint_to_check_progress": "/stats/ingestion"
        }
        
    except Exception as e:
        logger.error(f"Failed to start full ingestion: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats/ingestion")
async def ingestion_statistics():
    """Get ingestion statistics and system status"""
    
    try:
        # Get article counts by source
        articles = await content_storage.query_articles({})
        
        # Count by source
        source_stats = {}
        for article in articles:
            source = article.get('source', 'unknown')
            source_stats[source] = source_stats.get(source, 0) + 1
        
        # Get recent articles (last 24 hours)
        from datetime import datetime, timedelta
        recent_cutoff = datetime.now() - timedelta(hours=24)
        recent_articles = [a for a in articles if a.get('extraction_timestamp', '1970-01-01') > recent_cutoff.isoformat()]
        
        return {
            "total_articles": len(articles),
            "articles_last_24h": len(recent_articles),
            "articles_by_source": source_stats,
            "last_updated": datetime.now().isoformat(),
            "ingestion_methods": ["rss_feeds", "website_crawling", "metal_daily"],
            "storage_path": "./data/articles/",
            "deduplication": "automatic_by_url"
        }
        
    except Exception as e:
        logger.error(f"Failed to get ingestion stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/metal-daily/ingest")
async def ingest_metal_daily(background_tasks: BackgroundTasks, max_articles: int = 10):
    """Process Metal Daily redirects and ingest from original sources"""
    
    try:
        # Start background Metal Daily processing
        background_tasks.add_task(run_metal_daily_ingestion, max_articles)
        
        return {
            "status": "metal_daily_ingestion_started",
            "max_articles": max_articles,
            "method": "javascript_redirect_resolution",
            "message": "Processing Metal Daily redirects to original sources"
        }
        
    except Exception as e:
        logger.error(f"Metal Daily ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metal-daily/sources")
async def get_metal_daily_sources():
    """Get distribution of original sources that Metal Daily aggregates from"""
    
    try:
        async with data_acquisition:
            source_distribution = await data_acquisition.metal_daily_processor.get_source_distribution()
            
            return {
                "metal_daily_original_sources": source_distribution,
                "total_unique_sources": len(source_distribution),
                "top_sources": dict(list(source_distribution.items())[:10])
            }
            
    except Exception as e:
        logger.error(f"Failed to get Metal Daily sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Search Endpoints - Now unified under /api/search

@app.get("/articles/{article_id}")
async def get_article(article_id: str):
    """Get article details"""
    
    try:
        article = await content_storage.get_article(article_id)
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")
        
        return article
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get article {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/articles/{article_id}/related")
async def get_related_articles(article_id: str):
    """Get related articles using Graph RAG"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Graph RAG service not available")
    
    try:
        relationships = await graph_service.find_related_articles(article_id)
        return {
            "article_id": article_id,
            "relationships": relationships
        }
        
    except Exception as e:
        logger.error(f"Failed to get related articles for {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Analytics Endpoints

@app.get("/analytics/trending")
async def get_trending_topics(hours: int = 24):
    """Get trending topics from graph analysis"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Graph RAG service not available")
    
    try:
        trending = await graph_service.get_trending_topics(hours)
        return {"trending_topics": trending, "timeframe_hours": hours}
        
    except Exception as e:
        logger.error(f"Failed to get trending topics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analytics/sources/{source_domain}")
async def analyze_source_performance(source_domain: str):
    """Analyze source authority and performance"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Graph RAG service not available")
    
    try:
        analysis = await graph_service.analyze_source_authority(source_domain)
        return analysis
        
    except Exception as e:
        logger.error(f"Failed to analyze source {source_domain}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# News Research Endpoints (LangGraph Agent)

@app.post("/research/news")
async def research_news(query: str, time_range: str = "24h"):
    """Research news using LangGraph agent with Graph RAG + Elasticsearch"""
    
    if not news_agent:
        raise HTTPException(status_code=503, detail="News research agent not available (requires Neo4j)")
    
    try:
        logger.info(f"Starting news research for: {query}")
        
        results = await news_agent.research(query, time_range)
        
        return {
            "query": query,
            "time_range": time_range,
            "research_results": results,
            "articles_discovered": results.get("articles_found", 0),
            "discovery_methods": results.get("discovery_methods", []),
            "report_available": bool(results.get("final_report"))
        }
        
    except Exception as e:
        logger.error(f"News research failed for query '{query}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Removed legacy sync/elasticsearch endpoint - Elasticsearch is now the primary storage

@app.get("/research/trending")
async def get_trending_analysis(hours: int = 24):
    """Get trending topics analysis using Graph RAG"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Graph RAG service not available")
    
    try:
        trending = await graph_service.get_trending_topics(hours)
        return {
            "timeframe_hours": hours,
            "trending_topics": trending,
            "analysis_method": "graph_rag"
        }
        
    except Exception as e:
        logger.error(f"Failed to get trending analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Background tasks

async def run_full_ingestion_pipeline(hours_back: int = 24):
    """Complete ingestion pipeline: RSS + Website Monitoring + Metal Daily"""
    
    logger.info("🔄 Starting full ingestion pipeline...")
    
    try:
        async with data_acquisition:
            # 1. RSS Feed Ingestion
            logger.info("📡 Starting RSS feed ingestion...")
            sources = await source_storage.query_sources({})
            rss_count = 0
            
            for source in sources:
                if source.get('rss_feeds'):
                    try:
                        articles = await data_acquisition.process_source(source)
                        rss_count += len(articles)
                        logger.info(f"RSS: {source['domain']} -> {len(articles)} articles")
                        
                        # Store RSS articles in Graph RAG (they're already in Elasticsearch)
                        if graph_service and articles:
                            logger.info(f"📊 Storing {len(articles)} RSS articles from {source['domain']} in Graph RAG...")
                            for article_id in articles:
                                try:
                                    # Get the full article from Elasticsearch
                                    article = await content_storage.get_article(article_id)
                                    if article and article.get('llm_analysis'):
                                        # Generate UUID for consistent ID across systems
                                        import uuid
                                        article['id'] = str(uuid.uuid4()) 
                                        article['elasticsearch_id'] = article_id  # Keep reference to ES ID
                                        
                                        await graph_service.store_article_with_enhanced_relationships(
                                            article, article.get('llm_analysis', {})
                                        )
                                        logger.debug(f"✅ Stored in Graph RAG: {article.get('title', 'Unknown')[:50]}...")
                                    
                                except Exception as e:
                                    logger.warning(f"Failed to store RSS article {article_id} in Graph RAG: {e}")
                        
                    except Exception as e:
                        logger.error(f"RSS ingestion failed for {source['domain']}: {e}")
            
            # 2. Website Monitoring
            logger.info("🌐 Starting website monitoring...")
            web_count = 0
            
            for source in sources:
                try:
                    articles = await website_monitor.monitor_website_changes(source['domain'], hours_back)
                    web_count += len(articles)
                    logger.info(f"Web: {source['domain']} -> {len(articles)} articles")
                except Exception as e:
                    logger.error(f"Website monitoring failed for {source['domain']}: {e}")
            
            # 3. Metal Daily Specialized Ingestion
            logger.info("🥇 Starting Metal Daily ingestion...")
            metal_count = 0
            
            try:
                async with data_acquisition:
                    articles = await data_acquisition.metal_daily_processor.get_latest_precious_metals_news(48)
                    metal_count = len(articles)
                    logger.info(f"Metal Daily -> {metal_count} articles")
            except Exception as e:
                logger.error(f"Metal Daily ingestion failed: {e}")
            
            total_articles = rss_count + web_count + metal_count
            logger.info(f"✅ Full ingestion complete: {total_articles} articles processed")
            logger.info(f"   RSS: {rss_count} | Web: {web_count} | Metal Daily: {metal_count}")
            
    except Exception as e:
        logger.error(f"Full ingestion pipeline failed: {e}")
        raise

async def run_source_ingestion(source: dict):
    """Background task to ingest from a source"""
    
    try:
        logger.info(f"Starting ingestion from {source['domain']}")
        
        async with data_acquisition:
            article_ids = []
            
            # Process each RSS feed
            for feed_url in source.get('rss_feeds', []):
                try:
                    feed_article_ids = await data_acquisition.process_rss_feed(
                        feed_url, source['domain']
                    )
                    article_ids.extend(feed_article_ids)
                    
                except Exception as e:
                    logger.error(f"Failed to process feed {feed_url}: {e}")
            
            logger.info(f"Ingestion complete for {source['domain']}: {len(article_ids)} articles")
            
            # Store RSS articles in Graph RAG (they're already in Elasticsearch)
            if graph_service and article_ids:
                logger.info(f"📊 Storing {len(article_ids)} RSS articles in Graph RAG...")
                for article_id in article_ids:
                    try:
                        # Get the full article from Elasticsearch
                        article = await content_storage.get_article(article_id)
                        if article and article.get('llm_analysis'):
                            # Generate UUID for consistent ID across systems
                            import uuid
                            article['id'] = str(uuid.uuid4()) 
                            article['elasticsearch_id'] = article_id  # Keep reference to ES ID
                            
                            await graph_service.store_article_with_enhanced_relationships(
                                article, article.get('llm_analysis', {})
                            )
                            logger.debug(f"✅ Stored in Graph RAG: {article.get('title', 'Unknown')[:50]}...")
                        
                    except Exception as e:
                        logger.warning(f"Failed to store RSS article {article_id} in Graph RAG: {e}")
            
            # Update source statistics
            await source_storage.update_source(str(source['id']), {
                'metadata': {
                    **source.get('metadata', {}),
                    'last_ingestion': asyncio.get_event_loop().time(),
                    'articles_ingested': len(article_ids)
                }
            })
        
    except Exception as e:
        logger.error(f"Source ingestion failed for {source['domain']}: {e}")

async def run_website_crawling(source: dict, hours_back: int = 24):
    """Background task to crawl website for new articles beyond RSS"""
    
    try:
        logger.info(f"Starting website crawling for {source['domain']} (last {hours_back}h)")
        
        async with data_acquisition:
            # Crawl website for new articles using dynamic website crawler
            articles = await data_acquisition.website_crawler.monitor_website_changes(
                source['domain'], 
                hours_back=hours_back
            )
            
            # Store discovered articles
            article_ids = []
            for article in articles:
                try:
                    article_id = await content_storage.store_article(article)
                    article_ids.append(article_id)
                    
                    # Store in graph if available
                    if graph_service:
                        try:
                                    # Generate UUID for consistent ID across systems
                            import uuid
                            article['id'] = str(uuid.uuid4())
                            article['elasticsearch_id'] = article['id']
                            await graph_service.store_article_with_enhanced_relationships(
                                article, article.get('llm_analysis', {})
                            )
                        except Exception as e:
                            logger.warning(f"Graph storage failed: {e}")
                            
                except Exception as e:
                    logger.error(f"Failed to store monitored article: {e}")
            
            logger.info(f"Website crawling complete for {source['domain']}: {len(article_ids)} new articles")
            
            # Update source crawling statistics
            await source_storage.update_source(str(source['id']), {
                'metadata': {
                    **source.get('metadata', {}),
                    'last_website_crawling': asyncio.get_event_loop().time(),
                    'website_articles_found': len(article_ids)
                }
            })
        
    except Exception as e:
        logger.error(f"Website monitoring failed for {source['domain']}: {e}")

async def run_metal_daily_ingestion(max_articles: int = 10):
    """Background task to process Metal Daily redirects and ingest original sources"""
    
    try:
        logger.info(f"Starting Metal Daily ingestion (max {max_articles} articles)")
        
        async with data_acquisition:
            # Get latest precious metals news from original sources
            articles = await data_acquisition.metal_daily_processor.get_latest_precious_metals_news(max_articles)
            
            # Store discovered articles
            article_ids = []
            for article in articles:
                try:
                    article_id = await content_storage.store_article(article)
                    article_ids.append(article_id)
                    
                    # Store in graph if available
                    if graph_service:
                        try:
                                    # Generate UUID for consistent ID across systems
                            import uuid
                            article['id'] = str(uuid.uuid4())
                            article['elasticsearch_id'] = article['id']
                            await graph_service.store_article_with_enhanced_relationships(
                                article, article.get('llm_analysis', {})
                            )
                        except Exception as e:
                            logger.warning(f"Graph storage failed: {e}")
                            
                except Exception as e:
                    logger.error(f"Failed to store Metal Daily article: {e}")
            
            logger.info(f"Metal Daily ingestion complete: {len(article_ids)} articles from original sources")
        
    except Exception as e:
        logger.error(f"Metal Daily ingestion failed: {e}")

async def load_mvp_sources():
    """Load curated MVP sources into the system"""
    
    logger.info("Loading MVP sources...")
    
    mvp_sources = DataAcquisitionSources.get_sources()
    
    for source_data in mvp_sources:
        try:
            source_id = await source_storage.store_source(source_data)
            logger.info(f"Loaded MVP source: {source_data['domain']} (ID: {source_id})")
            
        except Exception as e:
            logger.error(f"Failed to load MVP source {source_data['domain']}: {e}")
    
    logger.info(f"MVP sources loaded: {len(mvp_sources)} sources")

# Development utility endpoints

@app.post("/dev/ingest-sample")
async def ingest_sample_articles():
    """Development endpoint to ingest sample articles for testing"""
    
    try:
        # Get first few sources
        sources = await source_storage.query_sources({"limit": 3})
        
        ingested_articles = []
        
        async with data_acquisition:
            for source in sources:
                # Process first RSS feed only for quick testing
                if source.get('rss_feeds'):
                    feed_url = source['rss_feeds'][0]
                    article_ids = await data_acquisition.process_rss_feed(
                        feed_url, source['domain']
                    )
                    ingested_articles.extend(article_ids)
                    
                    # Limit to prevent overload during development
                    if len(ingested_articles) >= 20:
                        break
        
        return {
            "status": "sample_ingestion_complete",
            "articles_ingested": len(ingested_articles),
            "article_ids": ingested_articles
        }
        
    except Exception as e:
        logger.error(f"Sample ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/dev/stats")
async def get_system_stats():
    """Development endpoint for system statistics"""
    
    try:
        sources = await source_storage.query_sources({})
        articles = await content_storage.list_articles({"limit": 1000})
        
        stats = {
            "sources": {
                "total": len(sources),
                "by_category": {}
            },
            "articles": {
                "total": len(articles),
                "by_source": {}
            }
        }
        
        # Count by category
        for source in sources:
            category = source.get('metadata', {}).get('category', 'unknown')
            stats["sources"]["by_category"][category] = stats["sources"]["by_category"].get(category, 0) + 1
        
        # Count by source
        for article in articles:
            source = article.get('source', 'unknown')
            stats["articles"]["by_source"][source] = stats["articles"]["by_source"].get(source, 0) + 1
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/dev/clear-neo4j")
async def clear_neo4j_database():
    """Development endpoint to clear Neo4j database and rebuild schema"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Neo4j service not available")
    
    try:
        await graph_service.clear_all_data()
        
        return {
            "status": "success",
            "message": "Neo4j database cleared successfully",
            "actions": [
                "Deleted all relationships",
                "Deleted all nodes", 
                "Rebuilt schema and indexes"
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to clear Neo4j: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/dev/reprocess-articles")
async def reprocess_articles_to_graph():
    """Development endpoint to reprocess existing articles into Graph RAG"""
    
    if not graph_service:
        raise HTTPException(status_code=503, detail="Neo4j service not available")
    
    try:
        # Get all articles from Elasticsearch
        articles = await content_storage.list_articles({"limit": 1000})
        
        processed_count = 0
        for article_meta in articles:
            try:
                # Get full article data
                full_article = await content_storage.get_article(article_meta['id'])
                if full_article:
                    # Extract analysis from stored data
                    analysis = full_article.get('analysis', full_article)
                    
                    # Store in Graph RAG with enhanced relationships
                    await graph_service.store_article_with_enhanced_relationships(
                        article=full_article,
                        analysis=analysis
                    )
                    processed_count += 1
                    
            except Exception as e:
                logger.warning(f"Failed to reprocess article {article_meta['id']}: {e}")
                continue
        
        return {
            "status": "success",
            "message": f"Reprocessed {processed_count} articles into Graph RAG",
            "total_articles": len(articles),
            "processed_articles": processed_count
        }
        
    except Exception as e:
        logger.error(f"Failed to reprocess articles: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")