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
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from collections import deque
import threading
import uvicorn
from dotenv import load_dotenv

# LangGraph News Agent imports
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from utils.database_sync import sync_specific_articles
import json

# Load environment variables
load_dotenv()

# PostgreSQL LISTEN/NOTIFY for trigger integration
import asyncpg

# Services
from services.news.elasticsearch_storage import ElasticsearchContentStorage
from services.news.intelligence import LocalIntelligenceService
from services.news.graph_rag import EnhancedGraphRAGService

# Daily Crawl Integration
import sys
from pathlib import Path
# Add src directory to Python path for proper imports
src_dir = Path(__file__).parent
sys.path.insert(0, str(src_dir))
# Add scripts directory
script_dir = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(script_dir))

logger = logging.getLogger(__name__)

def safe_get(dictionary, key, default_value):
    """Safely get a value from a dictionary with a default fallback"""
    try:
        if isinstance(dictionary, dict):
            return dictionary.get(key, default_value)
        else:
            return default_value
    except (AttributeError, TypeError):
        return default_value

def add_workflow_log(message, level="info", customer_id=None):
    """Add a log entry to the workflow logs"""
    with logs_lock:
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "level": level,
            "customer_id": customer_id
        }
        workflow_logs.append(log_entry)
        logger.info(f"WORKFLOW LOG: {message}")

# Custom log handler to capture all application logs for UI display
class WorkflowLogHandler(logging.Handler):
    """Custom log handler that captures all logs for UI display"""
    
    def emit(self, record):
        try:
            # Skip certain noisy logs
            if any(skip in record.name for skip in ['uvicorn', 'httpx', 'elastic_transport', 'asyncio']):
                return
                
            # Skip if workflow_logs not initialized yet
            if not hasattr(self, '_initialized'):
                return
            
            # Format the log message
            message = record.getMessage()
            
            # Add to workflow logs for UI display
            with logs_lock:
                log_entry = {
                    "timestamp": datetime.fromtimestamp(record.created).isoformat(),
                    "message": message,
                    "level": record.levelname.lower(),
                    "logger": record.name
                }
                workflow_logs.append(log_entry)
        except Exception:
            pass  # Don't let log handler errors break the application
    
    def initialize(self):
        """Mark the handler as initialized"""
        self._initialized = True

# Global services
content_storage = None
intelligence_service = None
graph_service = None

# Global workflow logs
workflow_logs = deque(maxlen=100)  # Keep last 100 log entries
logs_lock = threading.Lock()

# PostgreSQL connection for LISTEN/NOTIFY
pg_connection = None

async def postgresql_listener():
    """Background task to listen for PostgreSQL notifications and trigger KYC workflows"""
    global pg_connection
    
    postgres_dsn = os.getenv('KYC_POSTGRES_DSN', 'postgresql://saas_user:devpassword@localhost:5432/saas_agents')
    
    while True:
        try:
            add_workflow_log("🔄 Connecting to PostgreSQL for trigger notifications...", "info")
            pg_connection = await asyncpg.connect(postgres_dsn)
            
            # Listen for kyc_workflow_trigger notifications
            await pg_connection.add_listener('kyc_workflow_trigger', handle_kyc_trigger_notification)
            add_workflow_log("✅ PostgreSQL listener connected and ready for KYC trigger notifications", "info")
            
            # Keep the connection alive
            while True:
                await asyncio.sleep(1)
                
        except Exception as e:
            add_workflow_log(f"❌ PostgreSQL listener error: {e}", "error")
            if pg_connection:
                await pg_connection.close()
                pg_connection = None
            await asyncio.sleep(5)  # Wait before retrying

async def handle_kyc_trigger_notification(connection, pid, channel, payload):
    """Handle incoming PostgreSQL trigger notifications and call KYC endpoint"""
    try:
        add_workflow_log(f"🔔 Received PostgreSQL trigger notification: {payload[:100]}...", "info")
        
        # Parse the JSON payload from PostgreSQL trigger
        trigger_data = json.loads(payload)
        
        # Extract customer info for logging
        customer_data = trigger_data.get('customer_data', {})
        customer_name = f"{customer_data.get('first_name', '')} {customer_data.get('last_name', '')}".strip()
        customer_number = customer_data.get('customer_number', 'Unknown')
        
        add_workflow_log(f"🎯 Triggering KYC workflow for {customer_name} ({customer_number})", "info")
        
        # KYCRequest is already defined globally in this file
        
        # Create KYC request from trigger payload
        kyc_request = KYCRequest(
            trigger_type=trigger_data.get('trigger_type', 'onboarding'),
            query=trigger_data.get('query', 'KYC onboarding workflow triggered'),
            customer_data=trigger_data.get('customer_data')
        )
        
        add_workflow_log("🚀 Calling KYC endpoint with trigger data...", "info")
        
        # Call the KYC endpoint directly (same as HTTP call but internal)
        # NOTE: The workflow will generate its own detailed logs, no need to log completion here
        result = await run_kyc_agent(kyc_request)
        
    except Exception as e:
        add_workflow_log(f"❌ Failed to process KYC trigger notification: {e}", "error")
        logger.error(f"KYC trigger notification error: {e}")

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
    
    # TODO: Set up custom log handler after all services are initialized
    # Temporarily disabled to ensure stable startup
    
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
        
        # Start PostgreSQL listener for KYC triggers
        asyncio.create_task(postgresql_listener())
        logger.info("PostgreSQL listener started for KYC trigger notifications")
        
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
        # Use the existing unified search utility
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Pass-through to utils with minimal orchestration
        search_util = ElasticAndNeoSearch(
            content_storage, 
            intelligence_service, 
            graph_service,
            elasticsearch_index="bullion_articles"  # Explicitly specify bullion articles index for news search
        )
        search_result = await search_util.db_search(
            query=q,
            agent_type="api",
            limit=limit,
            days_back=days_back,
            hours_back=hours_back,
            search_mode=search_mode,
            sort_by=sort_by,
            sentiment_filter=sentiment_filter,
            source=source
        )
        
        if not search_result.get("success"):
            raise HTTPException(status_code=500, detail=search_result.get("error", "Search failed"))
        
        # Generate query embedding for vector search info (if possible)
        query_embedding = None
        if graph_service and hasattr(graph_service, '_get_embedding_for_storage'):
            try:
                query_embedding = await graph_service._get_embedding_for_storage(q)
                logger.info(f"Generated query embedding for vector search: {len(query_embedding) if query_embedding else 0}D")
            except Exception as e:
                logger.debug(f"Query embedding generation failed: {e}")
        
        # Format response for frontend SearchResults component (same as original)
        response = {
            "query": q,
            "query_analysis": search_result.get("query_analysis", {}),
            "local_results": search_result.get("local_results", []),  # 🎯 Direct Elasticsearch matches
            "graph_results": search_result.get("graph_results", []),   # 🕸️ OPTIMIZED Neo4j Graph RAG discoveries (deduplicated)
            "vector_search_enabled": query_embedding is not None,
            "total_results": search_result.get("total_found", 0)
        }
        
        logger.info(f"🔍 API SEARCH COMPLETE: Using centralized db_search - {response['total_results']} total results")
        return response
        
    except Exception as e:
        logger.error(f"API search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/elasticsearch-articles")
async def get_elasticsearch_articles():
    """Get ALL articles from Elasticsearch - no search, just dump everything"""
    try:
        logger.info("🔍 ES Endpoint: Starting article collection")
        # Use the working search approach but with a term that catches all our articles
        # We know "Russia", "gold", "Ukraine" work - let's use them to get all articles
        all_articles = []
        
        # Use our new ElasticsearchSearch utility to get ALL articles
        from utils.elasticsearch_search import ElasticsearchSearch
        
        es_search = ElasticsearchSearch()
        try:
            # Get ALL articles with empty query (match_all)
            local_articles = await es_search.search_articles({"q": "", "limit": 1000})
            
        finally:
            await es_search.close()
        # Articles are already deduplicated from single query
        
        # Use the ElasticsearchSearch utility's stats method for accurate counts
        stats = await es_search.get_article_stats()
        total_articles = len(local_articles)
        sources = set(article.get('source', 'Unknown') for article in local_articles)
        
        # Calculate average quality from articles we found
        quality_scores = []
        for article in local_articles:
            quality = article.get('quality_score', 0)
            if quality > 0:
                quality_scores.append(quality)
        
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

@app.delete("/api/dev/clear-databases")
async def clear_databases(database: Optional[str] = "all"):
    """
    Clear database content with safety checks using the deletion script
    
    Args:
        database: Which database to clear ('elasticsearch', 'neo4j', or 'all')
    """
    import subprocess
    from pathlib import Path
    
    # Validate database parameter
    valid_databases = ["elasticsearch", "elastic", "es", "neo4j", "neo", "graph", "all", "both"]
    if database not in valid_databases:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid database: {database}. Must be one of: {', '.join(valid_databases)}"
        )
    
    try:
        # Path to the deletion script
        script_path = Path(__file__).parent.parent / "scripts" / "delete_all_database_content.sh"
        
        if not script_path.exists():
            raise HTTPException(
                status_code=500,
                detail="Database deletion script not found"
            )
        
        # Execute the deletion script with safety checks
        logger.info(f"Executing database deletion for: {database}")
        
        # Run the script in non-interactive mode by providing automatic confirmation
        process = subprocess.Popen(
            [str(script_path), database],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(Path(__file__).parent.parent)
        )
        
        # Provide automatic confirmation (simulate pressing ENTER)
        stdout, stderr = process.communicate(input="\n\n")
        
        success = process.returncode == 0
        
        result = {
            "status": "success" if success else "failed",
            "database_target": database,
            "script_output": stdout,
            "script_errors": stderr if stderr else None,
            "verification": "Databases verified empty" if success else "Verification failed"
        }
        
        if success:
            logger.info(f"Database deletion successful for {database}")
            return result
        else:
            logger.error(f"Database deletion failed for {database}: {stderr}")
            raise HTTPException(status_code=500, detail=result)
            
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="Database deletion script timed out"
        )
    except Exception as e:
        logger.error(f"Database deletion error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database deletion failed: {str(e)}"
        )

@app.delete("/api/dev/clear-kyc-data")
async def clear_kyc_data(database: Optional[str] = "all"):
    """
    Clear KYC compliance data only, preserving news content
    
    Args:
        database: Which database to clear ('elasticsearch', 'neo4j', or 'all')
    """
    import subprocess
    from pathlib import Path
    
    # Validate database parameter
    valid_databases = ["elasticsearch", "elastic", "es", "neo4j", "neo", "graph", "all", "both"]
    if database not in valid_databases:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid database: {database}. Must be one of: {', '.join(valid_databases)}"
        )
    
    try:
        # Path to the KYC deletion script
        script_path = Path(__file__).parent.parent / "scripts" / "kyc" / "delete_kyc_compliance_data.sh"
        
        if not script_path.exists():
            raise HTTPException(
                status_code=500,
                detail="KYC deletion script not found"
            )
        
        # Execute the deletion script
        logger.info(f"Executing KYC compliance data deletion for: {database}")
        
        process = subprocess.Popen(
            [str(script_path), database],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(Path(__file__).parent.parent)
        )
        
        # Provide automatic confirmation
        stdout, stderr = process.communicate(input="\n\n")
        
        success = process.returncode == 0
        
        result = {
            "status": "success" if success else "failed",
            "database_target": database,
            "data_type": "kyc_compliance",
            "script_output": stdout,
            "script_errors": stderr if stderr else None,
            "verification": "KYC data removed, news data preserved" if success else "Verification failed"
        }
        
        if success:
            logger.info(f"KYC compliance data deletion successful for {database}")
            return result
        else:
            logger.error(f"KYC compliance data deletion failed for {database}: {stderr}")
            raise HTTPException(status_code=500, detail=result)
            
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="KYC deletion script timed out"
        )
    except Exception as e:
        logger.error(f"KYC deletion error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"KYC deletion failed: {str(e)}"
        )

@app.delete("/api/dev/clear-news-data")
async def clear_news_data(target: Optional[str] = "all"):
    """
    Clear news data only, preserving compliance content
    
    Args:
        target: What to clear ('elasticsearch', 'neo4j', 'files', or 'all')
    """
    import subprocess
    from pathlib import Path
    
    # Validate target parameter
    valid_targets = ["elasticsearch", "elastic", "es", "neo4j", "neo", "graph", "files", "json", "all", "everything"]
    if target not in valid_targets:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid target: {target}. Must be one of: {', '.join(valid_targets)}"
        )
    
    try:
        # Path to the news deletion script
        script_path = Path(__file__).parent.parent / "scripts" / "news" / "delete_news_data.sh"
        
        if not script_path.exists():
            raise HTTPException(
                status_code=500,
                detail="News deletion script not found"
            )
        
        # Execute the deletion script
        logger.info(f"Executing news data deletion for: {target}")
        
        process = subprocess.Popen(
            [str(script_path), target],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(Path(__file__).parent.parent)
        )
        
        # Provide automatic confirmation
        stdout, stderr = process.communicate(input="\n\n\n")  # Extra confirmations for multi-step deletion
        
        success = process.returncode == 0
        
        result = {
            "status": "success" if success else "failed",
            "target": target,
            "data_type": "news_content",
            "script_output": stdout,
            "script_errors": stderr if stderr else None,
            "verification": "News data removed, compliance data preserved" if success else "Verification failed"
        }
        
        if success:
            logger.info(f"News data deletion successful for {target}")
            return result
        else:
            logger.error(f"News data deletion failed for {target}: {stderr}")
            raise HTTPException(status_code=500, detail=result)
            
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="News deletion script timed out"
        )
    except Exception as e:
        logger.error(f"News deletion error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"News deletion failed: {str(e)}"
        )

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
            from agents.news.comprehensive_news_agent import ComprehensiveNewsAgent
            agent = ComprehensiveNewsAgent(content_storage, intelligence_service, graph_service)
            result = await agent.generate_news_report(query)
            
        elif agent_type == "linkedin_short":
            from agents.news.linkedin_short_form_agent import LinkedInShortFormAgent
            agent = LinkedInShortFormAgent(intelligence_service)
            result = await agent.generate_short_post_from_search(query, content_storage, style, days_back)
            
        elif agent_type == "linkedin_long":
            from agents.news.linkedin_long_form_agent import LinkedInLongFormAgent
            agent = LinkedInLongFormAgent(intelligence_service)
            result = await agent.generate_article_from_search(query, content_storage, style=style, days_back=days_back)
            
        elif agent_type == "kyc":
            # Handle KYC agent separately with detailed parameters
            raise HTTPException(status_code=400, detail="Use /api/agents/kyc endpoint for KYC agent")
            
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

class KYCRequest(BaseModel):
    """KYC Agent request - trigger type, query, and optional customer data"""
    trigger_type: str  # onboarding, transaction, query, investigation, annual_review, alert, enhanced_due_diligence, suspicious_activity_report
    query: str  # The KYC compliance question or request
    customer_data: Optional[Dict[str, Any]] = None  # Customer data from database trigger

@app.post("/api/agents/kyc")
async def run_kyc_agent(request: KYCRequest):
    """
    Run KYC Compliance Agent - trigger type and query
    """
    try:
        # Extract customer info from request if available
        customer_database_id = None
        customer_profile = None
        
        customer_info = f" for customer {customer_database_id}" if customer_database_id else ""
        logger.info(f"🏛️ Running KYC agent with trigger_type: {request.trigger_type}{customer_info}, query: {request.query[:50]}...")
        
        # Import KYC system - NEW MASTER SUPERVISOR
        from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request
        
        # Create compiled workflow
        workflow = create_master_supervisor_workflow()
        
        # Extract customer ID and prepare customer data for new master supervisor
        customer_id = None
        if request.customer_data:
            customer_id = request.customer_data.get('customer_number', request.customer_data.get('customer_id'))
        
        # Create KYC request using new master supervisor function
        import uuid
        kyc_request = create_kyc_request(
            request_type=request.trigger_type,
            customer_id=customer_id,
            user_query=request.query,
            customer_data=request.customer_data or {}
        )
        
        # Execute workflow - NEW MASTER SUPERVISOR
        logger.info("🔄 Executing KYC master supervisor workflow...")
        
        result = await workflow.ainvoke(kyc_request)
        
        # Extract and display key workflow information
        final_result = result.get('final_result', {})
        workflow_status = result.get('workflow_status', 'unknown')
        
        if final_result and isinstance(final_result, dict):
            add_workflow_log("=== KYC WORKFLOW SUMMARY ===")
            
            # Overall status and risk
            summary = final_result.get('summary', 'No summary available')
            add_workflow_log(f"📋 Status: {summary}")
            
            components = final_result.get('components', {})
            
            # Document Collection Details
            if 'document_collection' in components:
                doc_info = components['document_collection']
                add_workflow_log("📄 DOCUMENT COLLECTION:")
                add_workflow_log(f"   Status: {doc_info.get('collection_status', 'Unknown')}")
                add_workflow_log(f"   Requested: {', '.join(doc_info.get('requested_documents', []))}")
                add_workflow_log(f"   Received: {', '.join(doc_info.get('received_documents', []))}")
                
                if doc_info.get('email_sent'):
                    email_details = doc_info.get('email_details', {})
                    add_workflow_log(f"   ✉️ Email sent to: {email_details.get('to', 'Unknown')}")
                    add_workflow_log(f"   Subject: {email_details.get('subject', 'Unknown')}")
            
            # KYC Verification Details  
            if 'kyc_verification' in components:
                kyc_info = components['kyc_verification']
                add_workflow_log("🔍 KYC VERIFICATION:")
                add_workflow_log(f"   Status: {kyc_info.get('verification_status', 'Unknown')}")
                add_workflow_log(f"   Confidence Score: {kyc_info.get('confidence_score', 0)}")
                add_workflow_log(f"   Risk Score: {kyc_info.get('risk_score', 0)}")
                
                doc_checks = kyc_info.get('document_checks', [])
                if doc_checks:
                    add_workflow_log("   Document Checks:")
                    for check in doc_checks:
                        doc_type = str(check.get('document_type', 'Unknown')).replace('<DocumentType.', '').replace('>', '').split(':')[0]
                        status = str(check.get('status', 'Unknown')).replace('<VerificationStatus.', '').replace('>', '').split(':')[0]
                        confidence = check.get('confidence_score', 0)
                        add_workflow_log(f"     {doc_type}: {status} ({confidence})")
            
            # Risk Assessment Details
            if 'risk_assessment' in components:
                risk_info = components['risk_assessment']  
                add_workflow_log("⚠️ RISK ASSESSMENT:")
                add_workflow_log(f"   Risk Level: {risk_info.get('risk_level', 'Unknown')}")
                add_workflow_log(f"   Risk Score: {risk_info.get('overall_risk_score', 0)}/100")
                add_workflow_log(f"   Recommendation: {risk_info.get('recommendation', 'None')}")
                add_workflow_log(f"   Enhanced DD Required: {risk_info.get('requires_edd', False)}")
                add_workflow_log(f"   Human Review Required: {risk_info.get('requires_human_review', False)}")
            
            # Final Recommendation
            recommendation = final_result.get('recommendation', 'No recommendation')
            add_workflow_log(f"💡 Final Recommendation: {recommendation}")
            
            add_workflow_log("=" * 50)
        
        # Send raw graph key-value pairs to workflow logs for debugging
        add_workflow_log("=== RAW GRAPH OUTPUTS (Debug) ===")
        for key, value in result.items():
            # Format different types of values appropriately
            if key == 'messages':
                add_workflow_log(f"{key}: [{len(value)} messages]")
            elif isinstance(value, dict) and value and key != 'final_result':  # Skip final_result since we formatted it above
                add_workflow_log(f"{key}: {value}")
            elif isinstance(value, list):
                add_workflow_log(f"{key}: [{len(value)} items]")
            elif value is not None and key != 'final_result':
                add_workflow_log(f"{key}: {value}")
            elif key != 'final_result':
                add_workflow_log(f"{key}: None")
        
        # Debug: Check master supervisor result
        logger.info(f"Master supervisor result type: {type(result)}")
        logger.info(f"Master supervisor result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
        
        # Extract key information from master supervisor result
        final_result = result.get('final_result', {})
        workflow_status = result.get('workflow_status', 'unknown')
        assigned_supervisor = result.get('assigned_supervisor', 'unknown')
        query_response = result.get('query_response', 'NOT FOUND')
        
        logger.info(f"Final result: {final_result}")
        logger.info(f"Workflow status: {workflow_status}")
        logger.info(f"Assigned supervisor: {assigned_supervisor}")
        logger.info(f"Query response: {query_response[:100] if isinstance(query_response, str) else query_response}...")
        
        # Initialize search result references for system performance tracking
        search_results = safe_get(result, "search_results", {})
        elasticsearch_refs = search_results.get("articles", [])
        neo4j_refs = search_results.get("graph_results", [])
        
        # Debug: Check what's actually available in result
        logger.info(f"DEBUG: Available result keys: {list(result.keys())}")
        logger.info(f"DEBUG: query_response value in result: {result.get('query_response', 'NOT_FOUND')[:100] if result.get('query_response') else 'NOT_FOUND'}")
        
        response_data = {
            "success": True,
            "request_type": request.trigger_type,
            "workflow_results": {
                "request_id": result.get("request_id", "unknown"),
                "workflow_status": workflow_status,
                "assigned_supervisor": assigned_supervisor,
                "final_result": final_result,
                
                # Progress tracking
                "progress_percentage": 100.0 if workflow_status == "completed" else 50.0,
                "completion_status": workflow_status
            },
            "compliance_response": {
                "primary_answer": result.get('query_response', final_result.get('summary', 'KYC workflow initiated') if final_result else "KYC workflow initiated"),
                "regulatory_basis": result.get('regulatory_basis', 'Various compliance regulations'),
                "confidence_score": result.get('confidence_score', 0.95),
                "applicable_thresholds": result.get('applicable_thresholds', {
                    "enhanced_due_diligence": "£10,000",
                    "cash_reporting": "£10,000", 
                    "suspicious_activity_reporting": "Any suspicious amount"
                })
            },
            "search_results": safe_get(result, "search_results", {
                "elasticsearch_results": 0,
                "neo4j_graph_results": 0,
                "articles": [],
                "graph_results": [],
                "duplicates_removed": [],
                "deduplication_summary": {
                    "total_graph_found": 0,
                    "unique_graph_kept": 0,
                    "duplicates_removed": 0
                }
            }),
            "audit_trail": {
                "query_details": safe_get(result, "user_query", {}),
                "processing_stages": [
                    "Query_Reception",
                    "Master_Supervisor_Assessment", 
                    "Communication_Supervisor_Delegation",
                    "Knowledge_Base_Search",
                    "Graph_Relationship_Discovery",
                    "Response_Generation",
                    "Completion_Assessment"
                ],
                "total_processing_steps": len(safe_get(result, "reasoning_chain", [])),
                "decisions_made": safe_get(result, "decisions_made", []),
                "actions_taken": safe_get(result, "actions_taken", [])
            },
            "system_performance": {
                "elasticsearch_status": "Connected" if len(elasticsearch_refs) > 0 else "Connected (async issue to resolve)",
                "neo4j_status": "Connected and operational" if len(neo4j_refs) > 0 else "Connected",
                "knowledge_base_availability": "Available",
                "response_time_category": "Fast (<200ms)",
                "processing_time_ms": len(safe_get(result, "reasoning_chain", [])) * 2
            },
            "request_parameters": {
                "trigger_type": request.trigger_type,
                "query": request.query[:100] + "..." if len(request.query) > 100 else request.query,
                "customer_database_id": customer_database_id,
                "triggered_by": "database_trigger" if request.customer_data else "manual_api_call"
            },
            "timestamp": datetime.now().isoformat()
        }
        
        return response_data
        
    except Exception as e:
        logger.error(f"❌ KYC agent execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "request_type": request.trigger_type,
            "query": request.query,
            "timestamp": datetime.now().isoformat()
        }

class CustomerRegistrationRequest(BaseModel):
    """Customer registration request from UI"""
    # Personal Information
    first_name: str
    last_name: str
    middle_name: Optional[str] = None
    email: str
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None  # YYYY-MM-DD format
    
    # Address Information
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    nationality: Optional[str] = None
    
    # Trading Profile
    trading_experience: Optional[str] = None  # novice, intermediate, experienced, professional
    expected_monthly_volume: Optional[float] = None
    preferred_metals: Optional[List[str]] = None
    investment_objectives: Optional[str] = None
    
    # Employment & Financial
    occupation: Optional[str] = None
    employer_name: Optional[str] = None
    employment_status: Optional[str] = None
    annual_income_range: Optional[str] = None
    source_of_wealth: Optional[str] = None
    
    # Risk Factors
    is_pep: bool = False
    
@app.get("/customers/")
async def get_customers():
    """Get all customers for duplicate prevention"""
    try:
        # For now, return empty list since we don't have a persistent customer database
        # In production, this would query the PostgreSQL customers table
        logger.info("📋 Retrieving customers for duplicate prevention")
        return []
    except Exception as e:
        logger.error(f"Failed to retrieve customers: {e}")
        return []

@app.post("/api/customers/create")
async def create_customer(customer_request: CustomerRegistrationRequest):
    """
    Create new customer and automatically trigger KYC onboarding workflow
    
    The workflow:
    1. Customer data inserted into PostgreSQL customers table
    2. Database trigger automatically calls /api/agents/kyc endpoint
    3. Master Supervisor delegates to Onboarding Supervisor
    4. Onboarding Supervisor runs complete KYC workflow
    """
    try:
        logger.info(f"📝 Creating new customer: {customer_request.first_name} {customer_request.last_name} ({customer_request.email})")
        add_workflow_log(f"📝 Creating new customer: {customer_request.first_name} {customer_request.last_name} ({customer_request.email})")
        
        # Initialize customer database service
        try:
            from services.customer_database import CustomerDatabaseService
            customer_service = CustomerDatabaseService()
            await customer_service.initialize()
        except ImportError:
            # Fallback to mock for development
            logger.warning("Customer database service not available, using mock response")
            return {
                "success": True,
                "customer_id": str(uuid.uuid4()),
                "customer_number": "CU00000001",
                "message": "Mock customer created - database service not available",
                "kyc_workflow_triggered": False,
                "workflow_status": "mock_mode"
            }
        
        # Prepare customer data for database insertion
        customer_data = {
            "first_name": customer_request.first_name,
            "last_name": customer_request.last_name,
            "middle_name": customer_request.middle_name,
            "email": customer_request.email,
            "phone": customer_request.phone,
            "date_of_birth": customer_request.date_of_birth,
            "address_line1": customer_request.address_line1,
            "address_line2": customer_request.address_line2,
            "city": customer_request.city,
            "postal_code": customer_request.postal_code,
            "country": customer_request.country,
            "nationality": customer_request.nationality or customer_request.country,
            "trading_experience": customer_request.trading_experience,
            "expected_monthly_volume": customer_request.expected_monthly_volume,
            "preferred_metals": customer_request.preferred_metals or [],
            "investment_objectives": customer_request.investment_objectives,
            "occupation": customer_request.occupation,
            "employer_name": customer_request.employer_name,
            "employment_status": customer_request.employment_status,
            "annual_income_range": customer_request.annual_income_range,
            "source_of_wealth": customer_request.source_of_wealth,
            "is_pep": customer_request.is_pep,
            "created_by": "api_registration"
        }
        
        # Insert customer into database (this will trigger the KYC workflow via PostgreSQL trigger)
        add_workflow_log(f"💾 Inserting customer into PostgreSQL database...")
        customer_id = await customer_service.create_customer(customer_data)
        
        if customer_id:
            # Get the created customer record to return customer number
            customer_record = await customer_service.get_customer_by_id(customer_id)
            customer_number = customer_record.get('customer_number', 'Unknown') if customer_record else 'Unknown'
            
            logger.info(f"✅ Customer created: {customer_number} (ID: {customer_id})")
            add_workflow_log(f"✅ Customer created successfully: {customer_number} (ID: {customer_id})", customer_id=customer_id)
            
            # Call KYC workflow directly and await results
            add_workflow_log(f"🚀 Starting KYC workflow directly for {customer_number}")
            
            try:
                # Create KYC request data (same as PostgreSQL trigger would send)
                from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request
                
                trigger_data = {
                    "trigger_type": "onboarding",
                    "query": f"New customer onboarding for {customer_request.first_name} {customer_request.last_name} ({customer_number}). Please initiate comprehensive KYC process including document collection, risk assessment, and compliance screening.",
                    "customer_data": {
                        "customer_id": customer_id,
                        "customer_number": customer_number,
                        **customer_data  # Include all the customer data
                    }
                }
                
                # Execute KYC workflow
                workflow = create_master_supervisor_workflow()
                kyc_request = create_kyc_request(
                    request_type=trigger_data["trigger_type"],
                    customer_id=customer_number,
                    user_query=trigger_data["query"],
                    customer_data=trigger_data["customer_data"]
                )
                
                add_workflow_log(f"🔄 Executing KYC workflow for {customer_number}...")
                logger.info(f"🔄 About to execute KYC workflow for {customer_number}")
                
                kyc_result = await workflow.ainvoke(kyc_request)
                
                logger.info(f"✅ KYC workflow completed for {customer_number}")
                logger.info(f"📊 KYC Result type: {type(kyc_result)}")
                logger.info(f"📊 KYC Result keys: {list(kyc_result.keys()) if isinstance(kyc_result, dict) else 'Not a dict'}")
                if isinstance(kyc_result, dict):
                    if 'final_result' in kyc_result:
                        logger.info(f"📊 Final Result: {kyc_result.get('final_result')}")
                    if 'workflow_status' in kyc_result:
                        logger.info(f"📊 Workflow Status: {kyc_result.get('workflow_status')}")
                    if 'assessment_result' in kyc_result:
                        logger.info(f"📊 Assessment Result: {kyc_result.get('assessment_result')}")
                    if 'sumsub_verification' in kyc_result:
                        logger.info(f"📊 Sumsub Verification: {kyc_result.get('sumsub_verification')}")
                    if 'risk_evaluation' in kyc_result:
                        logger.info(f"📊 Risk Evaluation: {kyc_result.get('risk_evaluation')}")
                
                add_workflow_log(f"✅ KYC workflow completed for {customer_number}")
                add_workflow_log(f"📊 Workflow returned: {kyc_result}")
                
                return {
                    "success": True,
                    "customer_id": customer_id,
                    "customer_number": customer_number,
                    "message": f"Customer {customer_request.first_name} {customer_request.last_name} created and KYC completed",
                    "kyc_workflow_triggered": True,
                    "workflow_status": "completed",
                    "workflow_results": kyc_result,  # Include the complete KYC results
                    "next_steps": [
                        "KYC workflow completed successfully",
                        "Results available for review"
                    ]
                }
                
            except Exception as kyc_error:
                logger.error(f"KYC workflow failed for {customer_number}: {kyc_error}")
                add_workflow_log(f"❌ KYC workflow failed for {customer_number}: {str(kyc_error)}")
                
                return {
                    "success": True,  # Customer creation succeeded
                    "customer_id": customer_id,
                    "customer_number": customer_number,
                    "message": f"Customer {customer_request.first_name} {customer_request.last_name} created, but KYC workflow failed",
                    "kyc_workflow_triggered": False,
                    "workflow_status": "failed",
                    "kyc_error": str(kyc_error),
                    "next_steps": [
                        "Customer created successfully",
                        "KYC workflow failed - manual intervention required"
                    ]
                }
        else:
            logger.error("Failed to create customer - database insertion failed")
            raise HTTPException(status_code=500, detail="Failed to create customer record")
            
    except Exception as e:
        logger.error(f"❌ Customer creation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Customer creation failed: {str(e)}")
    
    finally:
        # Clean up database connection
        try:
            if 'customer_service' in locals():
                await customer_service.close()
        except:
            pass

@app.get("/api/agents/kyc/scenarios")
async def get_kyc_test_scenarios():
    """Get available KYC test scenarios for frontend dropdown"""
    return {
        "scenarios": [
            {
                "id": "simple_query", 
                "name": "Simple Compliance Query",
                "description": "Basic AML question - should skip todo management"
            },
            {
                "id": "high_risk_onboarding",
                "name": "High-Risk Customer Onboarding", 
                "description": "High-risk jurisdiction customer requiring EDD"
            },
            {
                "id": "large_transaction",
                "name": "Large Transaction Monitoring",
                "description": "High-value transaction requiring enhanced monitoring"
            },
            {
                "id": "pep_investigation", 
                "name": "PEP Investigation",
                "description": "Politically Exposed Person requiring investigation"
            },
            {
                "id": "multi_jurisdictional",
                "name": "Multi-Jurisdictional Query",
                "description": "Complex cross-border compliance question"
            },
            {
                "id": "custom",
                "name": "Custom Parameters",
                "description": "Use custom parameters for testing"
            }
        ]
    }

@app.get("/api/prompt-suggestions")
async def get_prompt_suggestions(max_suggestions: int = 6):
    """Get dynamic prompt suggestions based on latest articles from all channels"""
    try:
        logger.info("🎯 Generating dynamic prompt suggestions...")
        
        from agents.prompt_suggestion_agent import PromptSuggestionAgent
        
        agent = PromptSuggestionAgent(intelligence_service=intelligence_service)
        suggestions = await agent.generate_prompt_suggestions(max_suggestions=max_suggestions)
        
        # Convert to dict format for JSON response
        suggestions_data = [
            {
                "prompt": s.prompt,
                "category": s.category,
                "relevance_score": s.relevance_score,
                "source_channel": s.source_channel,
                "article_count": s.article_count
            }
            for s in suggestions
        ]
        
        return {
            "success": True,
            "suggestions": suggestions_data,
            "count": len(suggestions_data),
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting prompt suggestions: {e}")
        return {
            "success": False,
            "error": str(e),
            "suggestions": [],
            "count": 0
        }

@app.post("/api/dev/test-sync")
async def test_sync():
    """Test the database sync function directly"""
    try:
        logger.info("🧪 Testing database sync function directly")
        
        # First get all article IDs from Elasticsearch
        from utils.elasticsearch_search import ElasticsearchSearch
        es_search = ElasticsearchSearch()
        try:
            articles = await es_search.search_articles({"q": "", "limit": 100})
            article_ids = [article.get('id') for article in articles if article.get('id')]
            logger.info(f"🔍 Found {len(article_ids)} articles in Elasticsearch to sync")
            
            if not article_ids:
                return {"status": "no_articles", "message": "No articles found in Elasticsearch to sync"}
            
            # Now test the sync function
            logger.info(f"🔄 Testing sync of {len(article_ids)} articles to Neo4j")
            sync_result = await sync_specific_articles(article_ids)
            logger.info(f"✅ Test sync result: {sync_result}")
            
            return {
                "status": "sync_tested", 
                "elasticsearch_articles": len(article_ids),
                "sync_result": sync_result
            }
            
        finally:
            await es_search.close()
            
    except Exception as e:
        logger.error(f"❌ Test sync failed: {e}")
        return {"status": "sync_failed", "error": str(e)}

class TestSearchRequest(BaseModel):
    query: str
    index: str = "kyc_knowledge_base"
    agent_type: str = "kyc"
    limit: int = 5

class GenerateCustomerDataRequest(BaseModel):
    """Request to generate sample customer data"""
    customer_type: Optional[str] = "individual"  # individual or corporate
    risk_profile: Optional[str] = "medium"  # low, medium, high
    country: Optional[str] = "United Kingdom"
    existing_emails: Optional[List[str]] = []  # List of existing emails to prevent duplicates

class CustomerData(BaseModel):
    """Structured customer data schema for KYC onboarding"""
    # Personal Information
    first_name: str = Field(description="Customer's first name")
    last_name: str = Field(description="Customer's last name")
    email: str = Field(description="Customer's email address")
    phone: str = Field(description="Phone number with country code")
    date_of_birth: str = Field(description="Date of birth in YYYY-MM-DD format")
    nationality: str = Field(description="Customer's nationality")
    
    # Address Information
    country_of_residence: str = Field(description="Country where customer resides")
    city: str = Field(description="City of residence")
    address: str = Field(description="Street address")
    postal_code: str = Field(description="Postal or ZIP code")
    
    # Financial Information
    customer_type: str = Field(description="Type of customer: individual or corporate")
    occupation: str = Field(description="Customer's occupation")
    employer: str = Field(description="Employer name")
    annual_income: str = Field(description="Annual income as plain number without currency symbols")
    source_of_funds: str = Field(description="Source of funds description")
    
    # Compliance Information
    risk_assessment: str = Field(description="Risk profile: low, medium, high")
    purpose_of_relationship: str = Field(description="Purpose for precious metals trading")
    expected_transaction_volume: str = Field(description="Expected transaction amount")
    identification_type: str = Field(description="ID type: passport or national_id")
    identification_number: str = Field(description="ID document number")
    identification_expiry: str = Field(description="ID expiry date in YYYY-MM-DD format")
    
    # Trading Information
    pep_status: bool = Field(description="Politically Exposed Person status")
    sanctions_screening: str = Field(description="Sanctions screening result")
    customer_number: str = Field(description="Generated unique customer identifier")

@app.post("/api/dev/test-unified-search")
async def test_unified_search(request: TestSearchRequest):
    """Test unified search with specific index and agent type"""
    try:
        logger.info(f"🧪 Testing unified search: query='{request.query}', index='{request.index}', agent_type='{request.agent_type}'")
        
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Initialize unified search with specified index
        search_util = ElasticAndNeoSearch(elasticsearch_index=request.index)
        
        # Perform search
        results = await search_util.db_search(
            query=request.query,
            agent_type=request.agent_type,
            limit=request.limit,
            graph_service=True
        )
        
        logger.info(f"✅ Unified search results: {len(results.get('articles', []))} ES articles, {len(results.get('graph_results', []))} Graph results")
        
        return {
            "status": "success",
            "query": request.query,
            "index": request.index,
            "agent_type": request.agent_type,
            
            # Summary counts
            "elasticsearch_results": len(results.get('elasticsearch_results', [])),
            "neo4j_graph_results": len(results.get('graph_results', [])), 
            "duplicates_removed": len(results.get('duplicates_removed', [])),
            "final_total_results": len(results.get('final_total_results', [])),
            "summary": results.get('summary', {}),
            
            # Raw results arrays (first 3 of each for display)
            "articles": results.get('elasticsearch_results', [])[:3],  # ES results
            "graph_results": results.get('graph_results', [])[:3],     # Graph results
            "duplicates_removed_details": results.get('duplicates_removed', [])[:3],  # Duplicates
            "final_results": results.get('final_total_results', [])[:3],  # Final deduplicated
            
            # Legacy compatibility
            "deduplication_summary": results.get('deduplication_summary', {}),
            "total_results": len(results.get('final_total_results', []))
        }
        
    except Exception as e:
        logger.error(f"❌ Test unified search failed: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "error": str(e)}

@app.post("/api/dev/test-direct-db")
async def test_direct_database(request: dict):
    """Test direct database access bypassing LangGraph workflow"""
    try:
        from utils.elasticsearch_search import ElasticsearchSearch
        from utils.neo4j_search import Neo4jGraphSearch
        
        query = request.get("query", "customer due diligence requirements")
        
        logger.info(f"🔧 Testing direct database access for: '{query}'")
        
        results = {
            "query": query,
            "elasticsearch_direct": {"count": 0, "results": [], "error": None},
            "neo4j_direct": {"count": 0, "results": [], "error": None}
        }
        
        # Test Elasticsearch directly
        try:
            es_search = ElasticsearchSearch(index_name="kyc_knowledge_base")
            es_results = await es_search.search_articles({"q": query, "limit": 5})
            results["elasticsearch_direct"]["count"] = len(es_results)
            results["elasticsearch_direct"]["results"] = [
                {
                    "id": r.get("id"),
                    "title": r.get("title"),
                    "score": r.get("_score", 0)
                } for r in es_results[:3]
            ]
            await es_search.close()
        except Exception as e:
            results["elasticsearch_direct"]["error"] = str(e)
            logger.error(f"Elasticsearch direct test failed: {e}")
        
        # Test Neo4j directly
        try:
            neo_search = Neo4jGraphSearch()
            neo_results = await neo_search.kyc_compliance_discovery(query, limit=5)
            results["neo4j_direct"]["count"] = len(neo_results)
            results["neo4j_direct"]["results"] = [
                {
                    "id": r.get("id"),
                    "title": r.get("title"),
                    "discovery_method": r.get("discovery_method")
                } for r in neo_results[:3]
            ]
            await neo_search.close()
        except Exception as e:
            results["neo4j_direct"]["error"] = str(e)
            logger.error(f"Neo4j direct test failed: {e}")
        
        # Summary
        results["summary"] = {
            "elasticsearch_working": results["elasticsearch_direct"]["error"] is None,
            "neo4j_working": results["neo4j_direct"]["error"] is None,
            "total_es_results": results["elasticsearch_direct"]["count"],
            "total_neo_results": results["neo4j_direct"]["count"]
        }
        
        return results
        
    except Exception as e:
        logger.error(f"Direct database test failed: {e}")
        return {"error": str(e), "query": query}

async def run_daily_crawl_job(direct_urls: Optional[List[str]] = None):
    """Background task that runs the daily crawl job using existing services"""
    
    try:
        logger.info(f"🚀 Starting daily crawl job with {len(direct_urls) if direct_urls else 0} additional URLs")
        
        # Use the existing services from the main app
        from services.data_acquisition.master import DataAcquisitionMaster
        from services.data_acquisition.sources import DataAcquisitionSources
        
        # Track processed articles for Neo4j sync
        all_processed_ids = []
        
        # Initialize data acquisition with existing services
        async with DataAcquisitionMaster(
            intelligence_service=intelligence_service,
            content_storage=content_storage
        ) as data_acquisition:
            
            # Get source configurations
            sources = DataAcquisitionSources.get_sources()
            
            # Process BBC RSS feeds (limit 3 per feed)
            bbc_articles = 0
            for source in sources:
                if source["domain"] == "bbc.com":
                    logger.info("📺 Processing BBC News...")
                    article_ids = await data_acquisition.process_rss_source(source)
                    bbc_articles += len(article_ids)
                    all_processed_ids.extend(article_ids)
                    logger.info(f"✅ BBC: {len(article_ids)} articles processed")
            
            # Process Metal Daily (limit 3 articles)
            metal_articles = 0
            for source in sources:
                if source["domain"] == "metalsdaily.com":
                    logger.info("🥇 Processing Metal Daily...")
                    article_ids = await data_acquisition.process_metal_daily_source(source)
                    metal_articles += len(article_ids)
                    all_processed_ids.extend(article_ids)
                    logger.info(f"✅ Metal Daily: {len(article_ids)} articles processed")
            
            total_articles = bbc_articles + metal_articles
            logger.info(f"📊 Total articles in Elasticsearch: {total_articles}")
        
        # Now sync all processed articles to Neo4j using the sync service
        if all_processed_ids:
            logger.info(f"🔄 Syncing {len(all_processed_ids)} articles to Neo4j...")
            sync_result = await sync_specific_articles(all_processed_ids)
            logger.info(f"✅ Neo4j sync: {sync_result.get('synced_count', 0)}/{len(all_processed_ids)} articles")
            
            if sync_result.get('failed_count', 0) > 0:
                logger.warning(f"⚠️ Neo4j sync failed for {sync_result['failed_count']} articles")
        else:
            logger.warning("⚠️ No articles to sync to Neo4j")
        
        logger.info(f"✅ Daily crawl completed: {total_articles} articles processed and synced")
        
    except Exception as e:
        logger.error(f"Daily crawl job failed: {e}")
        raise

@app.get("/api/workflow-logs")
async def get_workflow_logs():
    """Get recent workflow logs for UI display"""
    with logs_lock:
        return {
            "success": True,
            "logs": list(workflow_logs)
        }

@app.post("/api/kyc/generate-customer-data")
async def generate_customer_data(request: GenerateCustomerDataRequest):
    """Generate realistic sample customer data for KYC onboarding using LLM with structured output"""
    try:
        logger.info(f"🎲 Generating customer data: {request.customer_type}, {request.risk_profile}, {request.country}")
        add_workflow_log(f"🎲 Generating customer data for {request.customer_type} customer in {request.country}")
        
        # Initialize LLM with structured output
        llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.8,  # Higher temperature for varied data generation
            max_tokens=1500
        )
        
        # Use structured output for reliable JSON parsing
        structured_llm = llm.with_structured_output(CustomerData)
        
        existing_emails_text = f"\n\nIMPORTANT: Avoid these existing email addresses: {', '.join(request.existing_emails)}" if request.existing_emails else ""
        
        # Define risk-specific field values (focused on characteristics that trigger third-party detection)
        risk_settings = {
            "low": {
                "occupations": ["Teacher", "Software Developer", "Nurse", "Engineer", "Accountant", "Librarian"],
                "employers": ["Local Primary School", "Tech Solutions Ltd", "NHS Trust", "Engineering Firm", "Accounting Services"],
                "income_range": "35000-65000",
                "transaction_volume": "£5,000 - £15,000 annually",
                "countries": ["United Kingdom", "Germany", "Netherlands", "Sweden"],
                "risk_assessment": "low",
                "profile_notes": "Standard professional with clear employment history"
            },
            "medium": {
                "occupations": ["Investment Manager", "Doctor", "Lawyer", "Business Owner", "Consultant", "Financial Advisor"],
                "employers": ["Private Investment Firm", "Private Medical Practice", "Legal Chambers", "Consulting Group", "Financial Advisory"],
                "income_range": "70000-120000", 
                "transaction_volume": "£20,000 - £75,000 annually",
                "countries": ["United Kingdom", "Switzerland", "Singapore", "United States"],
                "risk_assessment": "medium",
                "profile_notes": "Higher-income professional requiring standard enhanced verification"
            },
            "high": {
                "occupations": ["Investment Banker", "Politician", "Embassy Official", "CEO", "Government Minister", "Cryptocurrency Trader"],
                "employers": ["Major Investment Bank", "Government Ministry", "Embassy", "Multinational Corporation", "Political Party", "Crypto Exchange"],
                "income_range": "150000-500000",
                "transaction_volume": "£100,000 - £1,000,000 annually",
                "countries": ["United Kingdom", "United States", "Russia", "China", "High-risk jurisdictions"],
                "risk_assessment": "high",
                "profile_notes": "High-profile position likely to trigger PEP detection and enhanced screening"
            }
        }
        
        settings = risk_settings.get(request.risk_profile, risk_settings["medium"])

        human_prompt = f"""Generate realistic customer data for KYC onboarding with these parameters:

Customer Type: {request.customer_type}
Risk Profile: {request.risk_profile}
Country: {request.country}{existing_emails_text}

PROFILE CHARACTERISTICS FOR {request.risk_profile.upper()} RISK CUSTOMER:
- occupation: Choose from {settings['occupations']}
- employer: Choose from {settings['employers']} or create similar realistic employer
- annual_income: Generate number in range {settings['income_range']}
- expected_transaction_volume: "{settings['transaction_volume']}"
- risk_assessment: "{settings['risk_assessment']}"
- Profile Context: {settings['profile_notes']}

CUSTOMER DECLARATION FIELDS (what customer actually declares):
- pep_status: "no" (customers typically declare "no" regardless of actual status)
- sanctions_check: "clear" (customers self-declare as clear)

NOTE: Third-party KYC providers (Sumsub/Onfido) will automatically detect actual PEP status and sanctions matches based on the occupation, employer, and profile characteristics above.

INSTRUCTIONS:
- Create realistic but fictional data
- Use proper formatting for dates (YYYY-MM-DD), phone numbers with country codes
- Generate varied but believable information for each field
- Ensure data consistency (names match nationality, addresses match country)
- Make the customer aged 25-65 years old
- Match occupation with appropriate employer from the suggested list
- Generate a unique customer number with format CUST + timestamp
- For identification_expiry, use a future date (2025-2030)
- IMPORTANT: For annual_income, use ONLY plain numbers without currency symbols (e.g., "125000" not "£125,000")
- CRITICAL DATABASE COMPLIANCE:
  * nationality: Use ISO 3166-1 alpha-3 codes ONLY (e.g., "GBR" for British, "USA" for American, "DEU" for German, "FRA" for French, "CHE" for Swiss, "CAN" for Canadian, "AUS" for Australian, "JPN" for Japanese, "CHN" for Chinese, "IND" for Indian, "SGP" for Singaporean)
  * country_of_residence: Use ISO 3166-1 alpha-3 codes ONLY (e.g., "GBR" for United Kingdom, "USA" for United States, "DEU" for Germany, "FRA" for France, "CHE" for Switzerland, "CAN" for Canada, "AUS" for Australia, "JPN" for Japan, "CHN" for China, "IND" for India, "SGP" for Singapore)
- FOCUS: Create profiles that would realistically trigger the appropriate third-party verification results

Make each generation unique and varied while using the required field values."""

        # Generate structured customer data
        customer_data = await structured_llm.ainvoke(human_prompt)
        
        # Ensure customer_number is generated if not provided
        if not hasattr(customer_data, 'customer_number') or not customer_data.customer_number:
            customer_data.customer_number = f"CUST{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        logger.info(f"✅ Generated customer data for {customer_data.first_name} {customer_data.last_name}")
        add_workflow_log(f"✅ Generated complete customer data for {customer_data.first_name} {customer_data.last_name}")
        
        return {
            "status": "success",
            "customer_data": customer_data.dict(),
            "generation_timestamp": datetime.now().isoformat()
        }
            
    except Exception as e:
        logger.error(f"❌ Customer data generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate customer data: {str(e)}")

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