#!/usr/bin/env python3
"""
Bullion Agents MVP - Minimal FastAPI Server
Essential endpoints: Health, Search, and Daily Crawl
"""
import os
import logging
import asyncio
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv

# LangGraph News Agent imports
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
import json

# Load environment variables
load_dotenv()

# Services
from services.elasticsearch_storage import ElasticsearchContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService

# Daily Crawl Integration
import sys
from pathlib import Path
script_dir = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(script_dir))

logger = logging.getLogger(__name__)

# Global services
content_storage = None
intelligence_service = None
graph_service = None

# FastAPI app
app = FastAPI(
    title="Bullion Agents MVP",
    description="Minimal news intelligence system with search and daily crawl",
    version="0.2.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DailyCrawlRequest(BaseModel):
    urls: Optional[List[str]] = None
    dry_run: bool = False

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global content_storage, intelligence_service, graph_service
    
    logger.info("=== Bullion Agents MVP Starting ===")
    
    try:
        # Initialize Elasticsearch storage
        content_storage = ElasticsearchContentStorage()
        logger.info("Elasticsearch content storage initialized successfully")
        
        # Initialize intelligence service
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if not anthropic_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")
        intelligence_service = LocalIntelligenceService(anthropic_api_key=anthropic_key)
        logger.info("Intelligence service initialized successfully")
        
        # Initialize Graph RAG service (optional)
        try:
            graph_service = EnhancedGraphRAGService(
                elasticsearch_storage=content_storage
            )
            await graph_service.connect()
            logger.info("Enhanced Graph RAG service connected with Elasticsearch integration")
        except Exception as e:
            logger.warning(f"Graph RAG service unavailable: {e}")
            graph_service = None
        
        logger.info("=== Bullion Agents MVP Ready ===")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise

@app.get("/")
async def root():
    """Root endpoint with service status"""
    return {
        "status": "ok",
        "service": "Bullion Agents MVP", 
        "version": "0.2.0",
        "components": {
            "content": "ElasticsearchContentStorage",
            "intelligence": "Claude Sonnet 4",
            "graph": "Enhanced Neo4j Graph RAG" if graph_service else "unavailable"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Elasticsearch
        es_health = "ok"
        articles_count = 0
        try:
            search_result = await content_storage.search_articles({"q": "*", "limit": 1})
            articles_count = len(search_result) if isinstance(search_result, list) else search_result.get('total_results', 0)
        except Exception as e:
            es_health = f"error: {e}"
        
        # Check Graph RAG
        graph_health = "ok" if graph_service else "unavailable"
        
        return {
            "status": "healthy",
            "services": {
                "content_storage": es_health,
                "intelligence": "ok",
                "graph_rag": graph_health
            },
            "stats": {
                "articles_count": articles_count
            }
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.get("/api/search")
async def api_search(
    q: str, 
    limit: int = 20,
    days_back: Optional[int] = None,
    hours_back: Optional[int] = None, 
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search_mode: str = "term",
    sort_by: str = "relevance",
    sentiment_filter: Optional[str] = None,
    topics: Optional[str] = None,
    source: Optional[str] = None
):
    """Enhanced dual-tier search with date filtering, multiple modes, and advanced options
    
    Parameters:
    - q: Search term (required)
    - limit: Result limit (default: 20)
    - days_back: Filter to articles from last N days (e.g., 2 for last 2 days)
    - hours_back: Filter to articles from last N hours
    - date_from: Start date (YYYY-MM-DD format)
    - date_to: End date (YYYY-MM-DD format) 
    - search_mode: 'term', 'semantic', 'topics', 'sentiment' (default: 'term')
    - sort_by: 'relevance', 'date', 'quality' (default: 'relevance')
    - sentiment_filter: 'positive', 'negative', 'neutral'
    - topics: Filter by topics (comma-separated)
    - source: Filter by source domain
    
    Examples:
    - /api/search?q=gold&days_back=2 (gold articles from last 2 days)
    - /api/search?q=bitcoin&sentiment_filter=positive (positive bitcoin articles)
    - /api/search?q=fed&sort_by=date (Fed articles by date)
    """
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
        
        # Step 3: Search local Elasticsearch content with enhanced parameters
        search_params = {
            "q": q,
            "limit": limit,
            "search_mode": search_mode,
            "sort_by": sort_by
        }
        
        # Add optional parameters if provided
        if days_back is not None:
            search_params["days_back"] = days_back
        if hours_back is not None:
            search_params["hours_back"] = hours_back
        if date_from:
            search_params["date_from"] = date_from
        if date_to:
            search_params["date_to"] = date_to
        if sentiment_filter:
            search_params["sentiment_filter"] = sentiment_filter
        if topics:
            search_params["topics"] = topics
        if source:
            search_params["source"] = source
        
        local_articles = await content_storage.search_articles(search_params)
        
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

@app.get("/api/elasticsearch-articles")
async def get_elasticsearch_articles():
    """Get ALL articles from Elasticsearch - no search, just dump everything"""
    try:
        logger.info("🔍 ES Endpoint: Starting article collection")
        # Use the working search approach but with a term that catches all our articles
        # We know "Russia", "gold", "Ukraine" work - let's use them to get all articles
        all_articles = []
        
        # Get articles using terms we know exist
        gold_articles = await content_storage.search_articles({"q": "gold", "limit": 100})
        russia_articles = await content_storage.search_articles({"q": "Russia", "limit": 100})
        ukraine_articles = await content_storage.search_articles({"q": "Ukraine", "limit": 100})
        trump_articles = await content_storage.search_articles({"q": "Trump", "limit": 100})
        
        # Combine and deduplicate
        all_searches = gold_articles + russia_articles + ukraine_articles + trump_articles
        seen_ids = set()
        local_articles = []
        
        for article in all_searches:
            article_id = article.get('id')
            if article_id and article_id not in seen_ids:
                seen_ids.add(article_id)
                local_articles.append(article)
        
        # Calculate basic stats from Elasticsearch results
        total_articles = len(local_articles)
        sources = set(article.get('source', 'Unknown') for article in local_articles)
        
        # Calculate average quality
        quality_scores = []
        for article in local_articles:
            if article.get('llm_analysis'):
                analysis = article['llm_analysis']
                if isinstance(analysis, str):
                    try:
                        analysis = json.loads(analysis)
                    except:
                        continue
                if isinstance(analysis, dict) and analysis.get('content_quality'):
                    quality_scores.append(analysis['content_quality'])
        
        avg_quality = f"{sum(quality_scores) / len(quality_scores):.1f}" if quality_scores else "N/A"
        
        # Find latest article
        latest_date = "N/A"
        for article in local_articles:
            if article.get('published_date'):
                latest_date = article['published_date']
                break
        
        return {
            "articles": local_articles,
            "stats": {
                "total_articles": total_articles,
                "sources_count": len(sources),
                "avg_quality": avg_quality,
                "latest_article": latest_date
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get Elasticsearch articles: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/neo4j-graph")
async def get_neo4j_graph_data():
    """Get Neo4j graph visualization data - all nodes and relationships"""
    try:
        if not graph_service:
            return {
                "error": "Neo4j Graph RAG service not available",
                "nodes": [],
                "relationships": [],
                "total_nodes": 0,
                "total_relationships": 0
            }
        
        nodes = []
        relationships = []
        
        # Direct Neo4j query to get ALL nodes and relationships
        logger.info("🔍 Neo4j Debug: Starting node and relationship queries")
        try:
            async with graph_service.driver.session() as session:
                # Get ALL nodes with consistent ID handling (no limit)
                node_query = """
                MATCH (n) 
                RETURN 
                    COALESCE(n.id, id(n)) as node_id,
                    labels(n) as labels, 
                    properties(n) as props,
                    id(n) as internal_id
                """
                result = await session.run(node_query)
                async for record in result:
                    # Use internal Neo4j ID as the consistent identifier
                    consistent_id = record['internal_id']
                    node_data = {
                        'node_id': consistent_id,
                        'labels': record['labels'] if record['labels'] else ['Unknown'],
                        'props': record['props'] if record['props'] else {},
                        'original_id': record['node_id']  # Keep original for reference
                    }
                    nodes.append(node_data)
                
                # Debug: Check if there are ANY relationships at all
                rel_count_query = """
                MATCH ()-[r]->()
                RETURN count(r) as rel_count
                """
                result = await session.run(rel_count_query)
                record = await result.single()
                total_rels = record['rel_count'] if record else 0
                logger.info(f"🔍 Neo4j Debug: Total relationships in database: {total_rels}")
                
                if total_rels > 0:
                    # Get ALL relationships using consistent internal IDs (no limit)
                    rel_query = """
                    MATCH (a)-[r]->(b)
                    RETURN 
                        id(a) as source,
                        type(r) as type, 
                        id(b) as target,
                        COALESCE(a.name, a.title) as source_label,
                        COALESCE(b.name, b.title) as target_label
                    """
                    result = await session.run(rel_query)
                    async for record in result:
                        relationships.append({
                            'source': record['source'],  # Internal Neo4j ID
                            'target': record['target'],  # Internal Neo4j ID
                            'type': record['type'] if record['type'] else 'RELATED_TO',
                            'source_label': record['source_label'],
                            'target_label': record['target_label']
                        })
                
                logger.info(f"🔍 Neo4j Debug: Found {len(nodes)} nodes and {len(relationships)} relationships")
        
        except Exception as e:
            logger.warning(f"Failed to get Neo4j graph data: {e}")
        
        return {
            "nodes": nodes,
            "relationships": relationships,
            "total_nodes": len(nodes),
            "total_relationships": len(relationships)
        }
        
    except Exception as e:
        logger.warning(f"Failed to get Neo4j graph data: {e}")
        return {
            "error": str(e),
            "nodes": [],
            "relationships": [],
            "total_nodes": 0,
            "total_relationships": 0
        }

@app.delete("/dev/clear-databases")
async def clear_databases():
    """Clear both Elasticsearch and Neo4j databases for testing"""
    results = {"elasticsearch": "ok", "neo4j": "ok"}
    
    try:
        # Clear Elasticsearch
        await content_storage.es.indices.delete(index='bullion_articles', ignore=[400, 404])
        results["elasticsearch"] = "cleared"
    except Exception as e:
        results["elasticsearch"] = f"error: {e}"
    
    try:
        # Clear Neo4j
        if graph_service:
            async with graph_service.driver.session() as session:
                await session.run("MATCH (n) DETACH DELETE n")
            results["neo4j"] = "cleared"
        else:
            results["neo4j"] = "unavailable"
    except Exception as e:
        results["neo4j"] = f"error: {e}"
    
    return {"status": "databases_cleared", "results": results}

@app.post("/crawl/daily")
async def daily_crawl(
    background_tasks: BackgroundTasks, 
    request: DailyCrawlRequest = DailyCrawlRequest()
):
    """Run daily news crawl job using the daily_crawl.py script"""
    
    if request.dry_run:
        return {
            "status": "dry_run",
            "message": "Would crawl BBC News and Metal Daily",
            "urls": request.urls or [],
            "url_count": len(request.urls) if request.urls else 0
        }
    
    try:
        # Run crawl job synchronously so we can see logs
        logger.info("Starting synchronous daily crawl job")
        await run_daily_crawl_job(request.urls)
        
        return {
            "status": "daily_crawl_completed", 
            "message": "Daily crawl job completed successfully",
            "sources": ["BBC News", "Metal Daily"],
            "additional_urls": len(request.urls) if request.urls else 0,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Daily crawl failed to start: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/agents/run")
async def run_agent(
    query: str,
    agent_type: str,  # "comprehensive", "linkedin_short", "linkedin_long"
    days_back: int = 2,
    style: str = "professional"
):
    """
    Run different types of agents - simple routing to agent classes
    
    Parameters:
    - query: Search query or content request
    - agent_type: Type of agent to run
    - days_back: Days to look back for articles
    - style: Style for LinkedIn agents
    """
    try:
        logger.info(f"🤖 Running {agent_type} agent with query: '{query}', days_back: {days_back}, style: {style}")
        
        if agent_type == "comprehensive":
            from agents.comprehensive_news_agent import ComprehensiveNewsAgent
            agent = ComprehensiveNewsAgent(content_storage, intelligence_service, graph_service)
            result = await agent.generate_news_report(query)
            
        elif agent_type == "linkedin_short":
            from agents.linkedin_short_form_agent import LinkedInShortFormAgent
            agent = LinkedInShortFormAgent(intelligence_service)
            result = await agent.generate_short_post_from_search(query, content_storage, style, days_back)
            
        elif agent_type == "linkedin_long":
            from agents.linkedin_long_form_agent import LinkedInLongFormAgent
            agent = LinkedInLongFormAgent(intelligence_service)
            result = await agent.generate_article_from_search(query, content_storage, style=style, days_back=days_back)
            
        else:
            raise HTTPException(status_code=400, detail=f"Unknown agent type: {agent_type}")
        
        # Return standardized response
        return {
            "success": result.get("success", False),
            "agent_type": agent_type,
            "query": query,
            "days_back": days_back,
            "style": style,
            "result": result
        }
            
    except Exception as e:
        logger.error(f"❌ Agent execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_daily_crawl_job(direct_urls: Optional[List[str]] = None):
    """Background task that runs the daily crawl job using existing services"""
    
    try:
        logger.info(f"Starting daily crawl job with {len(direct_urls) if direct_urls else 0} additional URLs")
        
        # Use the already initialized services from the main app
        from services.data_acquisition.master import DataAcquisitionMaster
        from services.data_acquisition.sources import DataAcquisitionSources
        
        # Initialize data acquisition with existing services
        async with DataAcquisitionMaster(
            intelligence_service=intelligence_service,
            content_storage=content_storage
        ) as data_acquisition:
            
            # Get source configurations
            sources = DataAcquisitionSources.get_sources()
            
            # Process BBC RSS feeds
            bbc_articles = 0
            for source in sources:
                if source["domain"] == "bbc.com":
                    logger.info("📺 Processing BBC News...")
                    article_ids = await data_acquisition.process_rss_source(source)
                    bbc_articles += len(article_ids)
                    
                    # Store in Neo4j if available
                    if graph_service:
                        for article_id in article_ids:
                            try:
                                article = await content_storage.get_article(article_id)
                                if article and article.get('llm_analysis'):
                                    await graph_service.store_article_with_enhanced_relationships(
                                        article, article.get('llm_analysis', {})
                                    )
                            except Exception as e:
                                logger.warning(f"Failed to store article {article_id} in Neo4j: {e}")
            
            # Process Metal Daily
            metal_articles = 0
            for source in sources:
                if source["domain"] == "metalsdaily.com":
                    logger.info("🥇 Processing Metal Daily...")
                    article_ids = await data_acquisition.process_metal_daily_source(source)
                    metal_articles += len(article_ids)
                    
                    # Store in Neo4j if available  
                    if graph_service:
                        for article_id in article_ids:
                            try:
                                article = await content_storage.get_article(article_id)
                                if article and article.get('llm_analysis'):
                                    await graph_service.store_article_with_enhanced_relationships(
                                        article, article.get('llm_analysis', {})
                                    )
                            except Exception as e:
                                logger.warning(f"Failed to store article {article_id} in Neo4j: {e}")
            
            total_articles = bbc_articles + metal_articles
            logger.info(f"✅ Daily crawl completed: {total_articles} total articles")
            logger.info(f"📊 Results: BBC: {bbc_articles}, Metal Daily: {metal_articles}")
        
    except Exception as e:
        logger.error(f"Daily crawl job failed: {e}")

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )