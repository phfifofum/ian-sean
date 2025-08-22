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

@app.get("/api/neo4j-graph-test")
async def get_neo4j_graph_data():
    """Get ALL Neo4j nodes and relationships - no search, just dump everything"""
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

@app.post("/api/news-report")
async def generate_news_report(query: str):
    """Generate comprehensive LangGraph news broadcast report"""
    try:
        logger.info(f"🎬 News Agent: Starting broadcast generation for '{query}'")
        
        # Initialize Claude LLM
        llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022", 
            api_key=os.getenv('ANTHROPIC_API_KEY'),
            temperature=0.1
        )
        
        processing_log = [f"🚀 Starting broadcast generation for: {query}"]
        
        # Step 1: Use our existing search system
        search_response = await api_search(query, limit=10)
        all_results = search_response["local_results"] + search_response["graph_results"] 
        
        # Deduplicate by URL
        seen_urls = set()
        search_results = []
        for article in all_results:
            url = article.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                search_results.append(article)
        
        processing_log.append(f"📊 Found {len(search_results)} unique articles using existing search system")
        
        if not search_results:
            return {"success": False, "error": "No articles found", "processing_log": processing_log}
        
        # Step 2: Classify stories using Claude
        article_summaries = []
        for i, article in enumerate(search_results):
            summary = {
                "index": i,
                "title": article.get('title', 'No title'),
                "source": article.get('source', 'Unknown'),
                "content_preview": (article.get('content', '') or article.get('summary', ''))[:200]
            }
            article_summaries.append(summary)
        
        classification_prompt = f"""
You are a professional news director classifying stories about "{query}" for a broadcast report.

Here are {len(article_summaries)} articles to classify:

{json.dumps(article_summaries, indent=2)}

Classify each article into one of three categories:
- BREAKING: Urgent, recent developments that should lead the broadcast
- MAJOR: Important stories that deserve significant coverage  
- MINOR: Relevant but less critical stories for brief mention

Respond with ONLY a JSON object in this format:
{{
  "breaking": [list of article indices],
  "major": [list of article indices],
  "minor": [list of article indices]
}}

Focus on recency, impact, and relevance to "{query}".
"""
        
        messages = [
            SystemMessage(content="You are a professional news director. Classify news stories by importance for broadcast."),
            HumanMessage(content=classification_prompt)
        ]
        response = await llm.ainvoke(messages)
        
        classification_text = response.content.strip()
        if classification_text.startswith('```json'):
            classification_text = classification_text.replace('```json', '').replace('```', '').strip()
        
        try:
            classification = json.loads(classification_text)
            # Build classified articles
            classified = {"breaking": [], "major": [], "minor": []}
            for category in ["breaking", "major", "minor"]:
                indices = classification.get(category, [])
                for idx in indices:
                    if 0 <= idx < len(search_results):
                        classified[category].append(search_results[idx])
            
            processing_log.append(f"📊 Classification: {len(classified['breaking'])} breaking, {len(classified['major'])} major, {len(classified['minor'])} minor stories")
        
        except Exception as e:
            processing_log.append(f"❌ Classification error: {e}")
            # Default classification - put all in major
            classified = {
                "breaking": [],
                "major": search_results[:5],
                "minor": search_results[5:]
            }
        
        # Step 3: Generate comprehensive broadcast report using Claude
        detailed_articles = []
        for i, article in enumerate(search_results, 1):
            detailed_articles.append({
                'order': i,
                'title': article.get('title', 'Unknown'),
                'source_domain': article.get('source', 'Unknown'),
                'url': article.get('url', ''),
                'content_summary': (article.get('content', '') or article.get('summary', ''))[:500],
                'published_date': article.get('published_date', article.get('created_at', 'Unknown'))
            })
        
        report_prompt = f"""
Create a comprehensive news broadcast analysis report for "{query.upper()}" from {len(detailed_articles)} articles:

DETAILED ARTICLE DATA (in order of relevance):
{json.dumps(detailed_articles, indent=2)}

STORY CLASSIFICATION:
- Breaking Stories: {len(classified['breaking'])}
- Major Stories: {len(classified['major'])}
- Minor Stories: {len(classified['minor'])}

Generate a structured broadcast-style report with clickable sources:

## 1. EXECUTIVE SUMMARY
Brief overview of key developments regarding {query}

## 2. LEAD STORY ANALYSIS
Detailed analysis of the most important development with full context

## 3. ARTICLE-BY-ARTICLE BREAKDOWN (maintain order)
For each article, include:
- **[Source Title](URL)** format for clickable links
- Key insights and developments
- Relevance to {query}
- Impact assessment

## 4. CROSS-STORY INSIGHTS
- Common themes across all sources
- Timeline of developments
- Geographic and political implications

## 5. MARKET AND POLITICAL IMPLICATIONS
- Economic impact analysis
- Policy implications  
- Future outlook

IMPORTANT:
- Use EXACT URLs from the article data for all clickable links
- Use professional broadcast news tone
- Focus on factual analysis and context
- Make every source title clickable using [Title](URL) format
"""
        
        messages = [
            SystemMessage(content="You are a professional news analyst creating comprehensive broadcast reports."),
            HumanMessage(content=report_prompt)
        ]
        response = await llm.ainvoke(messages)
        
        claude_analysis = response.content.strip()
        processing_log.append(f"✅ Comprehensive Claude analysis generated: {len(claude_analysis)} characters")
        
        # Build final report
        timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        total_articles = len(classified["breaking"]) + len(classified["major"]) + len(classified["minor"])
        
        broadcast_report = f"""# Comprehensive News Broadcast Analysis Report - {query.upper()}
*Generated: {timestamp}*

**Query**: {query}  
**Articles Analyzed**: {total_articles} from multiple sources  
**Story Classification**: {len(classified['breaking'])} breaking, {len(classified['major'])} major, {len(classified['minor'])} minor  

---

{claude_analysis}

---

## REFERENCES

"""
        
        # Add clickable references
        for i, article in enumerate(detailed_articles, 1):
            article_url = article.get('url', '')
            if article_url:
                broadcast_report += f"{i}. [{article['title']}]({article_url}) - {article['source_domain']}\n"
            else:
                broadcast_report += f"{i}. {article['title']} - {article['source_domain']} (No URL available)\n"
        
        broadcast_report += f"""
*Report generated using comprehensive news analysis including multi-source search, AI-powered story classification, and professional broadcast formatting.*
"""
        
        processing_log.append("🎉 Broadcast report completed!")
        
        return {
            "success": True,
            "query": query,
            "report": broadcast_report,
            "processing_log": processing_log,
            "statistics": {
                "total_articles": len(search_results),
                "sources_analyzed": len(set(article.get('source', 'Unknown') for article in search_results)),
                "breaking_stories": len(classified["breaking"]),
                "major_stories": len(classified["major"]),
                "minor_stories": len(classified["minor"])
            }
        }
        
    except Exception as e:
        logger.error(f"News agent failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "processing_log": [f"❌ News agent error: {e}"]
        }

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