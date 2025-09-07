"""
News Master Supervisor - LLM-First News Intelligence System
=========================================================

A master supervisor that routes to specialized news agents:
- Comprehensive News Agent: Full research and analysis
- LinkedIn Long Form Agent: Professional content generation
- Short Form Agent: Quick summaries and updates
- Daily Crawl Agent: Automated content collection

Uses LLM-driven routing with tool nodes, same structure as KYC supervisor.
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated, Literal
from datetime import datetime
import logging
import operator
from enum import Enum

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from pydantic import BaseModel, Field
from utils.llm_models import get_supervisor_llm
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.types import Command

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== ENUMS ====================

class NewsAgentType(Enum):
    """Types of news agents available"""
    COMPREHENSIVE = "comprehensive_news_agent"
    LINKEDIN_LONG = "linkedin_long_form_agent" 
    SHORT_FORM = "short_form_agent"
    DAILY_CRAWL = "daily_crawl_agent"

class NewsRequestType(Enum):
    """Types of news requests"""
    RESEARCH_QUERY = "research_query"          # User research question
    CONTENT_GENERATION = "content_generation"  # Generate content (LinkedIn/short)
    DAILY_PROCESSING = "daily_processing"      # Automated daily crawl
    ANALYSIS_REQUEST = "analysis_request"      # Deep analysis of topics

class ContentFormat(Enum):
    """Content format types"""
    COMPREHENSIVE_REPORT = "comprehensive_report"
    LINKEDIN_POST = "linkedin_post"
    SHORT_SUMMARY = "short_summary"
    DAILY_DIGEST = "daily_digest"
    RESEARCH_BRIEF = "research_brief"

# ==================== STATE SCHEMA ====================

class NewsMasterState(TypedDict):
    """Master news state for routing between agents"""
    
    # SHARED KEYS - Core workflow management
    messages: Annotated[List[BaseMessage], add_messages]
    request_id: str
    request_type: str  # NewsRequestType value
    user_query: Optional[str]
    priority: str  # 'low', 'medium', 'high', 'urgent'
    
    # MASTER WORKFLOW TRACKING
    assigned_agent: Optional[str]  # Current agent working on request
    workflow_status: str  # 'pending', 'processing', 'completed', 'failed'
    
    # AGENT COMPLETION TRACKING
    comprehensive_agent_status: str  # 'not_required', 'processing', 'task_complete', 'failed'
    linkedin_agent_status: str       # 'not_required', 'processing', 'task_complete', 'failed'
    short_form_agent_status: str     # 'not_required', 'processing', 'task_complete', 'failed'
    daily_crawl_agent_status: str    # 'not_required', 'processing', 'task_complete', 'failed'
    
    # REQUEST PARAMETERS
    content_format: Optional[str]    # ContentFormat value - what type of output is needed
    target_audience: Optional[str]   # Who the content is for
    tone: Optional[str]             # Tone/style preferences
    word_count: Optional[int]       # Target word count for content
    include_sources: bool           # Whether to include source citations
    
    # SEARCH AND CONTENT PARAMETERS
    search_keywords: List[str]      # Keywords for search/analysis
    time_range: Optional[str]       # Time range for content (e.g., "last_week", "today")
    source_types: List[str]         # Types of sources to include
    geographic_focus: Optional[str] # Geographic region focus
    
    # AGENT RESULTS - Comprehensive News Agent
    search_results: Optional[Dict[str, Any]]           # Search results and analysis
    content_analysis: Optional[Dict[str, Any]]         # Content analysis results
    comprehensive_report: Optional[Dict[str, Any]]     # Full comprehensive report
    comprehensive_article_analyses: Optional[List[Dict[str, Any]]]  # Parallel article analyses
    comprehensive_final_synthesis: Optional[Dict[str, Any]]  # Opus 4.1 final synthesis
    research_references: Optional[List[Dict[str, Any]]] # Research citations
    
    # AGENT RESULTS - LinkedIn Long Form Agent  
    linkedin_content: Optional[Dict[str, Any]]         # Generated LinkedIn content
    linkedin_article_analyses: Optional[List[Dict[str, Any]]]  # Parallel article analyses
    linkedin_final_synthesis: Optional[Dict[str, Any]]  # Opus 4.1 final synthesis
    engagement_strategy: Optional[Dict[str, Any]]      # Engagement recommendations
    hashtag_suggestions: List[str]                     # Suggested hashtags
    
    # AGENT RESULTS - Short Form Agent
    short_content: Optional[Dict[str, Any]]            # Short-form content
    key_takeaways: List[str]                          # Key points extracted
    summary_bullets: List[str]                        # Bullet point summaries
    
    # AGENT RESULTS - Daily Crawl Agent
    crawl_results: Optional[Dict[str, Any]]            # Daily crawl results
    new_articles_count: int                           # Number of new articles
    trending_topics: List[str]                        # Trending topics identified
    content_alerts: List[Dict[str, Any]]              # Important content alerts
    
    # SOURCE TRACKING - Shared across all agents
    sources_used: Optional[List[Dict[str, Any]]]      # Sources actually used in content generation
    sources_found: Optional[List[Dict[str, Any]]]     # All sources discovered by search
    sources_count_used: Optional[int]                 # Count of sources actually used
    sources_count_found: Optional[int]                # Count of total sources found
    
    # MASTER COMPLETION
    final_result: Optional[Dict[str, Any]]            # Final formatted result
    confidence_score: Optional[float]                 # Confidence in result quality
    processing_time: Optional[float]                  # Total processing time
    error_details: Optional[str]                      # Error information if failed

# ==================== TOOLS ====================

@tool
def route_to_news_agent(
    agent_name: Literal["comprehensive_news_agent", "linkedin_long_form_agent", "short_form_agent", "daily_crawl_agent", "END"],
    task_description: str,
    reasoning: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    priority: str = "medium"
) -> Command[str]:
    """Route news request to specialized agent or end workflow.
    
    Available agents:
    - comprehensive_news_agent: Deep research, analysis, comprehensive reports
    - linkedin_long_form_agent: Professional LinkedIn content generation
    - short_form_agent: Quick summaries, bullet points, brief updates
    - daily_crawl_agent: Automated content collection and trending analysis
    - END: Complete workflow and return results
    
    ROUTING RULES:
    - research_query + comprehensive format → comprehensive_news_agent
    - content_generation + linkedin format → linkedin_long_form_agent  
    - content_generation + short format → short_form_agent
    - daily_processing → daily_crawl_agent
    - Workflow complete → END
    """
    if agent_name == "END":
        # End the workflow
        return Command(
            goto=END,
            update={
                "workflow_status": "completed",
                "messages": [
                    ToolMessage(
                        content=f"News workflow completed: {task_description}. Reasoning: {reasoning}",
                        tool_call_id=tool_call_id
                    )
                ]
            }
        )
    else:
        # Route to agent
        status_update = {
            "assigned_agent": agent_name,
            "workflow_status": "processing",
            "priority": priority,
        }
        
        # Set the specific agent status to "processing" when routing to it
        if agent_name == "comprehensive_news_agent":
            status_update["comprehensive_agent_status"] = "processing"
        elif agent_name == "linkedin_long_form_agent":
            status_update["linkedin_agent_status"] = "processing"
        elif agent_name == "short_form_agent":
            status_update["short_form_agent_status"] = "processing"
        elif agent_name == "daily_crawl_agent":
            status_update["daily_crawl_agent_status"] = "processing"
        
        # Add routing message
        status_update["messages"] = [
            ToolMessage(
                content=f"Routing to {agent_name}: {task_description}. Reasoning: {reasoning}",
                tool_call_id=tool_call_id
            )
        ]
        
        return Command(
            goto=agent_name,
            update=status_update
        )

# ==================== NODES ====================

async def news_master_supervisor_node(state: NewsMasterState) -> Dict[str, Any]:
    """Master supervisor that triages news requests to appropriate agents"""
    logger.info("=== NEWS MASTER SUPERVISOR STARTING ===")
    
    # Extract key state values
    request_type = state.get("request_type")
    user_query = state.get("user_query")
    content_format = state.get("content_format")
    workflow_status = state.get("workflow_status", "pending")
    
    logger.info(f"📋 Request Analysis:")
    logger.info(f"   Type: {request_type}")
    logger.info(f"   Query: {user_query}")
    logger.info(f"   Format: {content_format}")
    logger.info(f"   Status: {workflow_status}")
    
    # Check agent completion statuses
    comprehensive_status = state.get("comprehensive_agent_status", "not_required")
    linkedin_status = state.get("linkedin_agent_status", "not_required")
    short_form_status = state.get("short_form_agent_status", "not_required")
    daily_crawl_status = state.get("daily_crawl_agent_status", "not_required")
    
    logger.info(f"📊 Agent Statuses: comprehensive={comprehensive_status}, linkedin={linkedin_status}, short_form={short_form_status}, daily_crawl={daily_crawl_status}")
    
    # WORKFLOW COMPLETION LOGIC
    workflow_complete = False
    completion_message = ""
    
    if request_type == "research_query":
        if comprehensive_status == "task_complete":
            workflow_complete = True
            completion_message = "Research query completed with comprehensive analysis"
    
    elif request_type == "content_generation":
        if content_format == "linkedin_post" and linkedin_status == "task_complete":
            workflow_complete = True
            completion_message = "LinkedIn content generation completed"
        elif content_format in ["short_summary", "research_brief"] and short_form_status == "task_complete":
            workflow_complete = True
            completion_message = "Short-form content generation completed"
    
    elif request_type == "daily_processing":
        if daily_crawl_status == "task_complete":
            workflow_complete = True
            completion_message = "Daily processing completed"
    
    elif request_type == "analysis_request":
        if comprehensive_status == "task_complete":
            workflow_complete = True
            completion_message = "Analysis request completed"
    
    elif request_type == "query_analysis":
        # For query_analysis requests, any agent completing successfully should trigger completion
        if comprehensive_status == "task_complete":
            workflow_complete = True
            completion_message = "Query analysis completed with comprehensive research"
        elif linkedin_status == "task_complete":
            workflow_complete = True
            completion_message = "Query analysis completed with LinkedIn content generation"
        elif short_form_status == "task_complete":
            workflow_complete = True
            completion_message = "Query analysis completed with short-form content"
        elif daily_crawl_status == "task_complete":
            workflow_complete = True
            completion_message = "Query analysis completed with daily processing"
    
    # Return completed workflow if done
    if workflow_complete:
        logger.info(f"✅ WORKFLOW COMPLETE: {completion_message}")
        llm = get_supervisor_llm(tools=[route_to_news_agent])
        
        system_msg = f"""You are completing a news workflow. The workflow is complete with the following result:
        
        {completion_message}
        
        Use the route_to_news_agent tool to end the workflow by routing to "END"."""
        
        response = await llm.ainvoke([
            SystemMessage(content=system_msg),
            HumanMessage(content=f"Complete this workflow: {completion_message}")
        ])
        
        return {
            "workflow_status": "completed",
            "messages": [response]
        }
    
    # Create LLM for routing decisions
    llm = get_supervisor_llm(tools=[route_to_news_agent])
    
    # Build routing context
    search_keywords = state.get("search_keywords", [])
    target_audience = state.get("target_audience", "general")
    word_count = state.get("word_count")
    
    context = f"""
    NEWS MASTER SUPERVISOR ROUTING ANALYSIS
    
    Request Details:
    - Request Type: {request_type}
    - User Query: {user_query or 'None'}
    - Content Format: {content_format or 'Not specified'}
    - Priority: {state.get('priority', 'medium')}
    
    Content Parameters:
    - Target Audience: {target_audience}
    - Word Count: {word_count or 'Not specified'}
    - Search Keywords: {', '.join(search_keywords) if search_keywords else 'None'}
    - Include Sources: {state.get('include_sources', True)}
    - Time Range: {state.get('time_range', 'Not specified')}
    
    Agent Status Tracking:
    - Comprehensive Agent: {comprehensive_status}
    - LinkedIn Agent: {linkedin_status}
    - Short Form Agent: {short_form_status}
    - Daily Crawl Agent: {daily_crawl_status}
    
    Current Assignment: {state.get('assigned_agent', 'None')}
    Workflow Status: {workflow_status}
    """
    
    # Create routing prompt with failure handling and improved request understanding
    system_msg = """You are a NEWS MASTER SUPERVISOR managing specialized news agents.

YOUR ROLE:
- Analyze news requests and route to appropriate agent using route_to_news_agent tool
- Provide clear reasoning for routing decisions
- NEVER perform work yourself - only delegate and orchestrate
- HANDLE AGENT FAILURES by routing to alternative agents

CONTENT TYPE IDENTIFICATION (3 TYPES ONLY):

📝 SHORT FORM LINKEDIN (→ short_form_agent):
- "short LinkedIn post", "LinkedIn quick post", "brief LinkedIn content"
- "short form LinkedIn", "concise LinkedIn post", "LinkedIn snippet"
- "LinkedIn update", "quick LinkedIn share", "short professional post"

📰 LONG FORM LINKEDIN (→ linkedin_long_form_agent):
- "long form LinkedIn", "LinkedIn article", "LinkedIn long post"
- "comprehensive LinkedIn post", "detailed LinkedIn content"
- "LinkedIn thought leadership", "professional LinkedIn article"
- "in-depth LinkedIn post", "LinkedIn industry analysis"

📊 COMPREHENSIVE NEWS REPORT (→ comprehensive_news_agent):
- "comprehensive report", "detailed analysis", "in-depth research"
- "comp news report", "full analysis", "thorough investigation"
- "research report", "complete analysis", "comprehensive news"
- "detailed news report", "full research", "market analysis report"

ROUTING LOGIC (3 TYPES ONLY):
1. SHORT FORM LINKEDIN: "short" + "LinkedIn" keywords → short_form_agent
2. LONG FORM LINKEDIN: "long form" OR "LinkedIn article" OR "comprehensive LinkedIn" → linkedin_long_form_agent
3. COMPREHENSIVE NEWS: "comprehensive", "report", "analysis", "research" (without LinkedIn) → comprehensive_news_agent

PRIORITY ORDER:
- LinkedIn keywords (short/long) take precedence over general content keywords
- "Long form LinkedIn" overrides general "comprehensive" keywords
- "Short LinkedIn" overrides general "brief" keywords
- Default: comprehensive_news_agent for unclear requests

FAILURE HANDLING:
- comprehensive_news_agent fails → linkedin_long_form_agent (alternative detailed content)
- linkedin_long_form_agent fails → short_form_agent (shorter LinkedIn content)
- short_form_agent fails → comprehensive_news_agent (non-LinkedIn alternative)
- All agents fail → END with error

AGENT CAPABILITIES:
- comprehensive_news_agent: Multi-source research, detailed news reports, market analysis
- linkedin_long_form_agent: Professional LinkedIn articles, thought leadership content
- short_form_agent: Concise LinkedIn posts, professional social content

Use route_to_news_agent with:
- agent_name: Target agent based on request analysis
- task_description: Specific task with format and audience details
- reasoning: Why this agent matches the request type and keywords
- priority: Based on urgency and complexity"""
    
    human_msg = f"""Analyze this news request and route to the appropriate agent:

{context}

Which specialized agent should handle this request? Use the route_to_news_agent tool with clear reasoning."""
    
    logger.info("💬 News Master Supervisor Analysis:")
    logger.info(f"📊 {context}")
    
    response = await llm.ainvoke([
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg)
    ])
    
    logger.info("🧠 News master supervisor made routing decision")
    logger.info(f"💬 LLM Response: {response}")
    
    return {
        "messages": [response]
    }

# Import the separate worker files
from .comprehensive_report_worker import create_comprehensive_report_worker
from .linkedin_article_worker import create_linkedin_article_worker
from .short_linkedin_worker import create_short_linkedin_worker
from .daily_crawl_worker import create_daily_crawl_worker

# ==================== WORKER NODES ====================

async def comprehensive_news_agent_node(state: NewsMasterState) -> Dict[str, Any]:
    """Comprehensive news agent using dedicated worker"""
    logger.info("=== COMPREHENSIVE NEWS AGENT STARTING ===")
    
    user_query = state.get("user_query", "")
    search_keywords = state.get("search_keywords", [])
    
    logger.info(f"🔍 Research Query: {user_query}")
    logger.info(f"📌 Keywords: {search_keywords}")
    
    try:
        # Create and initialize the worker
        worker = await create_comprehensive_report_worker()
        
        # Process research query - use parsed time range from supervisor
        time_range = state.get("time_range")
        days_back = 7  # Default fallback
        
        # Convert time range to days_back
        if time_range:
            if "24 hours" in time_range or "today" in time_range:
                days_back = 1
            elif "2 days" in time_range:
                days_back = 2  
            elif "3 days" in time_range:
                days_back = 3
            elif "week" in time_range:
                days_back = 7
            elif "month" in time_range:
                days_back = 30
            logger.info(f"📅 Using parsed time range '{time_range}' → {days_back} days back")
        
        result = await worker.process_research_query(
            user_query=user_query,
            search_keywords=search_keywords,
            days_back=days_back
        )
        
        if result.get("success"):
            logger.info("✅ Comprehensive news analysis completed")
            return {
                "comprehensive_agent_status": "task_complete",
                "comprehensive_report": result["comprehensive_report"],
                "comprehensive_article_analyses": result.get("comprehensive_report", {}).get("article_analyses", []),
                "comprehensive_final_synthesis": result.get("comprehensive_report", {}).get("final_synthesis", {}),
                "search_results": {"query": user_query, "results_found": True},
                "sources_used": result.get("sources_used", []),
                "sources_found": result.get("sources_found", []),
                "sources_count_used": result.get("sources_count_used", 0),
                "sources_count_found": result.get("sources_count_found", 0),
                "final_result": result["comprehensive_report"],
                "confidence_score": 0.9,
                "messages": [HumanMessage(content=f"COMPREHENSIVE_NEWS_AGENT TASK COMPLETE: Research analysis finished for: {user_query}")]
            }
        else:
            return {
                "comprehensive_agent_status": "failed",
                "error_details": f"Comprehensive agent error: {result.get('error')}",
                "messages": [HumanMessage(content=f"COMPREHENSIVE_NEWS_AGENT FAILED: {result.get('error')}")]
            }
        
    except Exception as e:
        logger.error(f"❌ Comprehensive news agent failed: {e}")
        return {
            "comprehensive_agent_status": "failed",
            "error_details": f"Worker error: {str(e)}",
            "messages": [HumanMessage(content=f"COMPREHENSIVE_NEWS_AGENT FAILED: {str(e)}")]
        }

async def linkedin_long_form_agent_node(state: NewsMasterState) -> Dict[str, Any]:
    """LinkedIn long-form content generation using dedicated worker"""
    logger.info("=== LINKEDIN LONG FORM AGENT STARTING ===")
    
    user_query = state.get("user_query", "")
    target_audience = state.get("target_audience", "financial professionals")
    word_count = state.get("word_count", 400)
    
    logger.info(f"✍️ Content Topic: {user_query}")
    logger.info(f"👥 Audience: {target_audience}")
    logger.info(f"📝 Target Length: {word_count} words")
    
    try:
        # Create and initialize the worker
        worker = await create_linkedin_article_worker()
        
        # Generate LinkedIn article - use parsed time range from supervisor
        time_range = state.get("time_range")
        days_back = 7  # Default fallback
        
        # Convert time range to days_back  
        if time_range:
            if "24 hours" in time_range or "today" in time_range:
                days_back = 1
            elif "2 days" in time_range:
                days_back = 2  
            elif "3 days" in time_range:
                days_back = 3
            elif "week" in time_range:
                days_back = 7
            elif "month" in time_range:
                days_back = 30
            logger.info(f"📅 LINKEDIN ARTICLE: Using parsed time range '{time_range}' → {days_back} days back")
        
        result = await worker.generate_linkedin_article(
            topic=user_query,
            word_count=word_count,
            style="thought_leadership",
            include_sources=True,
            days_back=days_back
        )
        
        if result.get("success"):
            logger.info("✅ LinkedIn content generation completed")
            return {
                "linkedin_agent_status": "task_complete",
                "linkedin_content": result["linkedin_content"],
                "linkedin_article_analyses": result.get("article_analyses", []),
                "linkedin_final_synthesis": result.get("final_synthesis", {}),
                "hashtag_suggestions": result.get("hashtag_suggestions", []),
                "engagement_strategy": result.get("engagement_strategy", {}),
                "sources_used": result.get("sources_used", []),
                "sources_found": result.get("sources_found", []),
                "sources_count_used": result.get("sources_count_used", 0),
                "sources_count_found": result.get("sources_count_found", 0),
                "final_result": result["linkedin_content"],
                "confidence_score": 0.85,
                "messages": [HumanMessage(content=f"LINKEDIN_LONG_FORM_AGENT TASK COMPLETE: Content created for: {user_query}")]
            }
        else:
            return {
                "linkedin_agent_status": "failed",
                "error_details": f"LinkedIn agent error: {result.get('error')}",
                "messages": [HumanMessage(content=f"LINKEDIN_LONG_FORM_AGENT FAILED: {result.get('error')}")]
            }
        
    except Exception as e:
        logger.error(f"❌ LinkedIn agent failed: {e}")
        return {
            "linkedin_agent_status": "failed",
            "error_details": f"Worker error: {str(e)}",
            "messages": [HumanMessage(content=f"LINKEDIN_LONG_FORM_AGENT FAILED: {str(e)}")]
        }

async def short_form_agent_node(state: NewsMasterState) -> Dict[str, Any]:
    """Short-form content generation using dedicated worker"""
    logger.info("=== SHORT FORM AGENT STARTING ===")
    
    # Detect format from query - keep it simple
    user_query = state.get("user_query", "")
    query_lower = user_query.lower()
    if "long" in query_lower or "article" in query_lower or "comprehensive" in query_lower:
        content_format = "long_form"
        word_count = 800  # Long LinkedIn article
    else:
        content_format = "short_form" 
        word_count = 280  # Short tweet-style content
    
    logger.info(f"📄 Content Topic: {user_query}")
    logger.info(f"📋 Format: {content_format}")
    logger.info(f"📝 Target Length: {word_count} words")
    
    try:
        # Create and initialize the worker
        worker = await create_short_linkedin_worker()
        
        # Generate short-form content - use parsed time range from supervisor
        time_range = state.get("time_range")
        days_back = 7  # Default fallback
        
        # Convert time range to days_back  
        if time_range:
            if "24 hours" in time_range or "today" in time_range:
                days_back = 1
            elif "2 days" in time_range:
                days_back = 2  
            elif "3 days" in time_range:
                days_back = 3
            elif "week" in time_range:
                days_back = 7
            elif "month" in time_range:
                days_back = 30
            logger.info(f"📅 SHORT FORM: Using parsed time range '{time_range}' → {days_back} days back")
        
        result = await worker.generate_short_content(
            topic=user_query,
            content_format=content_format,
            word_count=word_count,
            include_sources=True,
            days_back=days_back
        )
        
        if result.get("success"):
            logger.info("✅ Short-form content generation completed")
            return {
                "short_form_agent_status": "task_complete",
                "short_content": result["short_content"],
                "key_takeaways": result.get("key_takeaways", []),
                "summary_bullets": result.get("summary_bullets", []),
                "sources_used": result.get("sources_used", []),
                "sources_found": result.get("sources_found", []),
                "sources_count_used": result.get("sources_count_used", 0),
                "sources_count_found": result.get("sources_count_found", 0),
                "final_result": result["short_content"],
                "confidence_score": 0.8,
                "messages": [HumanMessage(content=f"SHORT_FORM_AGENT TASK COMPLETE: Content created for: {user_query}")]
            }
        else:
            return {
                "short_form_agent_status": "failed",
                "error_details": f"Short form agent error: {result.get('error')}",
                "messages": [HumanMessage(content=f"SHORT_FORM_AGENT FAILED: {result.get('error')}")]
            }
        
    except Exception as e:
        logger.error(f"❌ Short form agent failed: {e}")
        return {
            "short_form_agent_status": "failed",
            "error_details": f"Worker error: {str(e)}",
            "messages": [HumanMessage(content=f"SHORT_FORM_AGENT FAILED: {str(e)}")]
        }

async def daily_crawl_agent_node(state: NewsMasterState) -> Dict[str, Any]:
    """Daily crawl agent using dedicated worker"""
    logger.info("=== DAILY CRAWL AGENT STARTING ===")
    
    time_range = state.get("time_range", "today")
    source_types = state.get("source_types", ["rss", "website_monitor", "metal_daily"])
    analyze_trends = state.get("analyze_trends", True)
    
    logger.info(f"⏰ Time Range: {time_range}")
    logger.info(f"📡 Source Types: {source_types}")
    
    try:
        # Create and initialize the worker
        worker = await create_daily_crawl_worker()
        
        # Run daily crawl
        result = await worker.run_daily_crawl(
            time_range=time_range,
            source_types=source_types,
            analyze_trends=analyze_trends
        )
        
        if result.get("success"):
            logger.info(f"✅ Daily crawl completed - {result.get('new_articles_count', 0)} articles processed")
            return {
                "daily_crawl_agent_status": "task_complete",
                "crawl_results": result["crawl_results"],
                "new_articles_count": result.get("new_articles_count", 0),
                "trending_topics": result.get("trending_topics", []),
                "content_alerts": result.get("content_alerts", []),
                "final_result": result["crawl_results"],
                "confidence_score": 0.95,
                "messages": [HumanMessage(content=f"DAILY_CRAWL_AGENT TASK COMPLETE: Processed {result.get('new_articles_count', 0)} articles")]
            }
        else:
            return {
                "daily_crawl_agent_status": "failed",
                "error_details": f"Daily crawl error: {result.get('error')}",
                "messages": [HumanMessage(content=f"DAILY_CRAWL_AGENT FAILED: {result.get('error')}")]
            }
        
    except Exception as e:
        logger.error(f"❌ Daily crawl agent failed: {e}")
        return {
            "daily_crawl_agent_status": "failed",
            "error_details": f"Worker error: {str(e)}",
            "messages": [HumanMessage(content=f"DAILY_CRAWL_AGENT FAILED: {str(e)}")]
        }

# ==================== GRAPH BUILDER ====================

def create_news_master_workflow():
    """Create news master supervisor workflow"""
    
    # Create graph
    workflow = StateGraph(NewsMasterState)
    
    # Add master supervisor node
    workflow.add_node("news_master_supervisor", news_master_supervisor_node)
    
    # Add supervisor tools node for routing
    supervisor_tools = ToolNode([route_to_news_agent])
    workflow.add_node("supervisor_tools", supervisor_tools)
    
    # Add worker nodes
    workflow.add_node("comprehensive_news_agent", comprehensive_news_agent_node)
    workflow.add_node("linkedin_long_form_agent", linkedin_long_form_agent_node)
    workflow.add_node("short_form_agent", short_form_agent_node)
    workflow.add_node("daily_crawl_agent", daily_crawl_agent_node)
    
    # Set entry point
    workflow.set_entry_point("news_master_supervisor")
    
    # Master supervisor routing
    workflow.add_conditional_edges(
        "news_master_supervisor",
        tools_condition,
        {"tools": "supervisor_tools", END: END}
    )
    
    # Tool routing back to workers (Command pattern handles this)
    # Workers route back to supervisor for completion checking
    workflow.add_edge("comprehensive_news_agent", "news_master_supervisor")
    workflow.add_edge("linkedin_long_form_agent", "news_master_supervisor")
    workflow.add_edge("short_form_agent", "news_master_supervisor")
    workflow.add_edge("daily_crawl_agent", "news_master_supervisor")
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_news_request(
    request_type: str,
    user_query: Optional[str] = None,
    content_format: Optional[str] = None,
    **kwargs
) -> NewsMasterState:
    """Create a news master request"""
    import uuid
    
    return NewsMasterState(
        messages=[],
        request_id=str(uuid.uuid4()),
        request_type=request_type,
        user_query=user_query,
        priority=kwargs.get("priority", "medium"),
        assigned_agent=None,
        workflow_status="pending",
        
        # Initialize agent statuses
        comprehensive_agent_status="not_required",
        linkedin_agent_status="not_required", 
        short_form_agent_status="not_required",
        daily_crawl_agent_status="not_required",
        
        # Content parameters
        content_format=content_format,
        target_audience=kwargs.get("target_audience"),
        tone=kwargs.get("tone"),
        word_count=kwargs.get("word_count"),
        include_sources=kwargs.get("include_sources", True),
        
        # Search parameters
        search_keywords=kwargs.get("search_keywords", []),
        time_range=kwargs.get("time_range"),
        source_types=kwargs.get("source_types", []),
        geographic_focus=kwargs.get("geographic_focus"),
        
        # Initialize results
        search_results=None,
        content_analysis=None,
        comprehensive_report=None,
        research_references=None,
        linkedin_content=None,
        engagement_strategy=None,
        hashtag_suggestions=[],
        short_content=None,
        key_takeaways=[],
        summary_bullets=[],
        crawl_results=None,
        new_articles_count=0,
        trending_topics=[],
        content_alerts=[],
        
        # Master completion
        final_result=None,
        confidence_score=None,
        processing_time=None,
        error_details=None
    )

# ==================== TESTING ====================

async def test_news_supervisor():
    """Test the news master supervisor"""
    logger.info("🧪 Testing News Master Supervisor")
    
    # Test comprehensive research request
    research_request = create_news_request(
        request_type="research_query",
        user_query="What are the latest trends in gold market volatility?",
        content_format="comprehensive_report",
        search_keywords=["gold", "volatility", "market trends"],
        priority="high"
    )
    
    print("\n=== News Master Supervisor Test ===")
    print(f"✅ Successfully created request: {research_request['request_id']}")
    print(f"Request Type: {research_request['request_type']}")
    print(f"Query: {research_request['user_query']}")
    print(f"Format: {research_request['content_format']}")
    print("✅ News supervisor structure validated")
    
    # Create and test workflow
    workflow = create_news_master_workflow()
    print("✅ Workflow compiled successfully")
    
    return research_request

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_news_supervisor())