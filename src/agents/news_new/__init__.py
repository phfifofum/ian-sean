"""
News Master Supervisor Module
============================

LLM-First News Intelligence System with supervisor architecture.

Available workflows:
- News Master Supervisor: Routes to specialized news agents
- Comprehensive News Agent: Deep research and analysis
- LinkedIn Long Form Agent: Professional content generation  
- Short Form Agent: Quick summaries and updates
- Daily Crawl Agent: Automated content collection
"""

from .news_workflows import (
    NewsMasterState,
    NewsAgentType,
    NewsRequestType,
    ContentFormat,
    create_news_master_workflow,
    create_news_request,
    test_news_supervisor
)

__all__ = [
    "NewsMasterState",
    "NewsAgentType", 
    "NewsRequestType",
    "ContentFormat",
    "create_news_master_workflow",
    "create_news_request",
    "test_news_supervisor"
]