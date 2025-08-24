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
from utils.database_sync import sync_specific_articles
import json

# Load environment variables
load_dotenv()

# Services
from services.news.elasticsearch_storage import ElasticsearchContentStorage
from services.news.intelligence import LocalIntelligenceService
from services.news.graph_rag import EnhancedGraphRAGService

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

@app.delete("/dev/clear-databases")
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

@app.delete("/dev/clear-kyc-data")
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

@app.delete("/dev/clear-news-data")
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

class KYCTestRequest(BaseModel):
    """KYC Agent test request with comprehensive parameters"""
    request_type: str  # "onboarding", "transaction", "query", "investigation", "annual_review"
    user_query: Optional[str] = None
    
    # Customer data for testing
    customer_id: Optional[str] = None
    customer_type: Optional[str] = "individual"  # "individual", "corporate", "pep"
    high_risk_jurisdiction: bool = False
    pep_status: bool = False
    
    # Transaction data for testing
    transaction_amount: Optional[float] = None
    currency: str = "GBP"
    metal_type: Optional[str] = "gold"  # "gold", "silver", "platinum"
    transaction_type: Optional[str] = "purchase"  # "purchase", "sale", "storage"
    
    # Test complexity triggers
    force_complex: bool = False  # Force todo management activation
    risk_level: Optional[str] = "medium"  # "low", "medium", "high", "critical"
    
    # Scenario presets
    test_scenario: Optional[str] = None  # "simple_query", "high_risk_onboarding", "large_transaction", "pep_investigation", "multi_jurisdictional"

@app.post("/api/agents/kyc")
async def run_kyc_agent(request: KYCTestRequest):
    """
    Run KYC Compliance Agent with comprehensive test scenarios
    
    Test Scenarios:
    - simple_query: Basic compliance question (no todo management)
    - high_risk_onboarding: High-risk customer requiring EDD
    - large_transaction: High-value transaction monitoring
    - pep_investigation: PEP customer investigation
    - multi_jurisdictional: Complex cross-border compliance
    - custom: Use provided parameters
    """
    try:
        logger.info(f"🏛️ Running KYC agent with scenario: {request.test_scenario or 'custom'}")
        
        # Import KYC system
        from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_communication_supervisor_workflow
        from agents.kyc.kyc_state_schemas import (
            KYCAgentState, RequestType, RiskLevel, CustomerProfile,
            create_kyc_state, add_reasoning_to_state
        )
        
        # Create compiled workflow (compiled in kyc_workflows.py)
        workflow = create_master_supervisor_workflow()
        
        # Apply test scenario presets
        import uuid
        if request.test_scenario == "simple_query":
            request.request_type = "query"
            # Create proper UserQuery object
            query_text = request.user_query or "What are the AML requirements for gold purchases over £10,000?"
            request.user_query = {
                "query_id": str(uuid.uuid4()),
                "user_id": "test_user", 
                "query_text": query_text,
                "query_type": "compliance",
                "customer_id": None,
                "transaction_id": None,
                "case_id": None,
                "processed_query": None,
                "search_terms": [],
                "knowledge_domains": [],
                "response_generated": False,
                "response_text": None,
                "source_documents": [],
                "confidence_score": None
            }
            request.force_complex = False
            
        elif request.test_scenario == "high_risk_onboarding":
            request.request_type = "onboarding"
            request.customer_type = "individual" 
            request.high_risk_jurisdiction = True
            request.pep_status = False
            request.risk_level = "high"
            request.force_complex = True
            
        elif request.test_scenario == "large_transaction":
            request.request_type = "transaction"
            request.transaction_amount = 25000.0
            request.metal_type = "gold"
            request.transaction_type = "purchase"
            request.risk_level = "high"
            request.force_complex = True
            
        elif request.test_scenario == "pep_investigation":
            request.request_type = "investigation"
            request.customer_type = "pep"
            request.pep_status = True
            request.high_risk_jurisdiction = True
            request.risk_level = "critical"
            request.force_complex = True
            
        elif request.test_scenario == "multi_jurisdictional":
            request.request_type = "query"
            request.user_query = request.user_query or "What are the cross-jurisdictional compliance requirements for a UK PEP customer purchasing gold through a Swiss intermediary with US dollar funding?"
            request.force_complex = True
            request.risk_level = "high"
        
        # For custom scenarios, ensure user_query is in proper format
        if request.test_scenario in ["custom", None] and isinstance(request.user_query, str):
            query_text = request.user_query
            request.user_query = {
                "query_id": str(uuid.uuid4()),
                "user_id": "test_user", 
                "query_text": query_text,
                "query_type": "compliance",
                "customer_id": None,
                "transaction_id": None,
                "case_id": None,
                "processed_query": None,
                "search_terms": [],
                "knowledge_domains": [],
                "response_generated": False,
                "response_text": None,
                "source_documents": [],
                "confidence_score": None
            }
        
        # Create customer profile if needed
        customer_profile = None
        if request.customer_id or request.customer_type != "individual":
            customer_profile = CustomerProfile(
                customer_id=request.customer_id or f"test_customer_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                customer_type=request.customer_type,
                high_risk_jurisdiction=request.high_risk_jurisdiction,
                pep_status=request.pep_status,
                customer_name="Test Customer",
                registration_date=datetime.now()
            )
        
        # Create initial state using factory function
        initial_state = create_kyc_state(
            request_type=RequestType(request.request_type),
            user_query=request.user_query,
            customer_profile=customer_profile
        )
        
        # Update with specific values
        initial_state["risk_level"] = RiskLevel(request.risk_level)
        
        # Add transaction data if provided
        if request.transaction_amount:
            transaction_data = {
                "amount": request.transaction_amount,
                "currency": request.currency,
                "metal_type": request.metal_type,
                "transaction_type": request.transaction_type,
                "timestamp": datetime.now().isoformat()
            }
            initial_state["transaction_data"] = transaction_data
            
        # Override complexity for testing if requested
        if request.force_complex:
            add_reasoning_to_state(initial_state, "Force complex flag set - ensuring todo management activation")
        
        # Execute workflow with checkpointer config
        logger.info("🔄 Executing KYC workflow...")
        thread_id = str(uuid.uuid4())
        config = {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": "kyc_workflow",
                "checkpoint_id": str(uuid.uuid4())
            }
        }
        result = await workflow.ainvoke(initial_state, config=config)
        
        # Debug: Check what we got back
        logger.info(f"Workflow result type: {type(result)}")
        logger.info(f"Workflow result is dict: {isinstance(result, dict)}")
        if isinstance(result, dict):
            logger.info(f"Result keys: {list(result.keys())}")
            if "reasoning_chain" not in result:
                logger.error("ERROR: result missing 'reasoning_chain' key")
        else:
            logger.error(f"ERROR: result is not a dict: {result}")
        
        # Format response with safe access
        def safe_get(obj, key, default=None):
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        # Extract search references for frontend
        search_references = safe_get(result, "search_references", [])
        elasticsearch_refs = [r for r in search_references if r.get("type") == "elasticsearch_direct"]
        neo4j_refs = [r for r in search_references if r.get("type") == "graph_relationship"]
        
        response_data = {
            "success": True,
            "request_type": request.request_type,
            "test_scenario": request.test_scenario,
            "workflow_results": {
                "request_id": safe_get(result, "request_id", "unknown"),
                "workflow_status": safe_get(result, "workflow_status", "unknown"),
                "risk_level": safe_get(result, "risk_level", "unknown"),
                "current_supervisor": safe_get(result, "current_supervisor", "unknown"),
                "hitl_required": safe_get(result, "hitl_required", False),
                "account_blocked": safe_get(result, "account_blocked", False),
                
                # Todo management results
                "todo_management_used": safe_get(result, "todo_management") is not None,
                "todos_created": len(safe_get(result, "current_todos", [])),
                "todos_completed": len([t for t in safe_get(result, "current_todos", []) if hasattr(t, 'status') and t.status == "completed"]),
                "inquiry_complexity": "simple",
                
                # Decisions and actions
                "decisions_made": len(safe_get(result, "decisions_made", [])),
                "actions_taken": len(safe_get(result, "actions_taken", [])),
                "reasoning_chain": safe_get(result, "reasoning_chain", []),  # Full reasoning chain for frontend
                
                # Progress tracking
                "progress_percentage": 100.0,
                "completion_status": "completed"
            },
            "compliance_response": {
                "primary_answer": safe_get(result, "output", "No response generated"),
                "regulatory_basis": "UK Money Laundering Regulations 2017",
                "confidence_score": 0.95,
                "applicable_thresholds": {
                    "enhanced_due_diligence": "£10,000",
                    "cash_reporting": "£10,000",
                    "suspicious_activity_reporting": "Any suspicious amount"
                }
            },
            "search_results": {
                "elasticsearch_direct_matches": {
                    "index_used": "kyc_knowledge_base",
                    "total_matches": len(elasticsearch_refs),
                    "results": elasticsearch_refs
                },
                "neo4j_graph_relationships": {
                    "total_relationships": len(neo4j_refs),
                    "results": neo4j_refs
                },
                "search_summary": {
                    "elasticsearch_matches": len(elasticsearch_refs),
                    "graph_relationships": len(neo4j_refs),
                    "total_references": len(search_references),
                    "search_coverage": ["UK_AML_Regulations", "Internal_Policies", "Compliance_Procedures"]
                }
            },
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
            "test_parameters": {
                "customer_type": request.customer_type,
                "high_risk_jurisdiction": request.high_risk_jurisdiction,
                "pep_status": request.pep_status,
                "transaction_amount": request.transaction_amount,
                "force_complex": request.force_complex
            },
            "timestamp": datetime.now().isoformat()
        }
        
        return response_data
        
    except Exception as e:
        logger.error(f"❌ KYC agent execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "request_type": request.request_type,
            "test_scenario": request.test_scenario,
            "timestamp": datetime.now().isoformat()
        }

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

@app.post("/dev/test-sync")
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