"""
Comprehensive News Worker - Supervisor Integration
================================================

Worker node that integrates the existing ComprehensiveNewsAgent with the supervisor architecture.
Connects to Elasticsearch DB and uses the full news intelligence pipeline.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services - following KYC agent pattern  
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService

logger = logging.getLogger(__name__)

class ComprehensiveNewsWorker:
    """Worker that wraps the existing ComprehensiveNewsAgent for supervisor use"""
    
    def __init__(self):
        self.es_client = None
        self.intelligence_service = None
        self.agent = None  # Add missing agent attribute
        logger.info("Comprehensive News Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services - following KYC agent pattern"""
        try:
            # Initialize Elasticsearch client directly (like KYC agents)
            self.es_client = AsyncElasticsearch(["http://localhost:9200"])
            
            # Test connection
            await self.es_client.info()
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            # Initialize the comprehensive news agent with all required parameters
            from agents.news.comprehensive_news_agent import ComprehensiveNewsAgent
            
            # Create a mock content storage object for the agent
            class MockContentStorage:
                def __init__(self, es_client):
                    self.es = es_client
            
            mock_storage = MockContentStorage(self.es_client)
            
            # Initialize with content_storage, intelligence_service, and optional graph_service
            self.agent = ComprehensiveNewsAgent(
                content_storage=mock_storage,
                intelligence_service=self.intelligence_service,
                graph_service=None  # Optional parameter
            )
            
            logger.info("✅ Comprehensive services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Comprehensive service initialization failed: {e}")
            logger.error(f"❌ Exception type: {type(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            raise
    
    async def process_research_query(self, user_query: str, search_keywords: list = None, days_back: int = 7) -> Dict[str, Any]:
        """
        Process a research query using the comprehensive news agent
        
        Args:
            user_query: User's research question
            search_keywords: Additional keywords to enhance search
            days_back: Number of days to look back for articles
            
        Returns:
            Structured result with report content and metadata
        """
        logger.info(f"🔍 Processing research query: {user_query}")
        
        try:
            # Initialize services if not already done
            if not self.agent:
                await self.initialize_services()
            
            # Enhance query with keywords if provided
            enhanced_query = user_query
            if search_keywords:
                enhanced_query += f" {' '.join(search_keywords)}"
                logger.info(f"📌 Enhanced query with keywords: {enhanced_query}")
            
            # Optionally expand the query for better coverage
            final_query = enhanced_query
            try:
                from agents.news_new.news_query_expander import NewsQueryExpander
                query_expander = NewsQueryExpander()
                expanded_queries = await query_expander.expand_queries(enhanced_query, 3)
                # Use the most comprehensive expanded query if available
                if len(expanded_queries) > 1:
                    final_query = expanded_queries[1]  # Use first expanded query for better coverage
                    logger.info(f"📈 Using expanded query: {final_query}")
            except Exception as expand_error:
                logger.warning(f"Query expansion failed, using original: {expand_error}")
            
            # Generate comprehensive report using existing agent
            report_result = await self.agent.generate_news_report(
                query=final_query,
                days_back=days_back
            )
            
            if not report_result.get("success"):
                logger.error(f"❌ Report generation failed: {report_result.get('error')}")
                return {
                    "success": False,
                    "error": report_result.get("error", "Unknown error"),
                    "agent_used": "comprehensive_news_agent",
                    "timestamp": datetime.now().isoformat()
                }
            
            # Structure the result for supervisor
            comprehensive_report = {
                "query": user_query,
                "enhanced_query": enhanced_query,
                "content": report_result.get("report", ""),
                "sources_found": len(report_result.get("sources", [])),
                "processing_log": report_result.get("processing_log", []),
                "agent_used": "comprehensive_news_agent",
                "elasticsearch_connected": True,
                "graph_connected": False,
                "processing_time": "calculated",
                "timestamp": datetime.now().isoformat()
            }
            
            # Add source details if available
            if "sources" in report_result:
                comprehensive_report["sources"] = report_result["sources"]
                comprehensive_report["source_types"] = list(set([
                    source.get("source_type", "unknown") 
                    for source in report_result["sources"]
                ]))
            
            logger.info(f"✅ Research query completed - {comprehensive_report['sources_found']} sources analyzed")
            
            return {
                "success": True,
                "comprehensive_report": comprehensive_report,
                "agent_used": "comprehensive_news_agent",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Research query processing failed: {e}")
            return {
                "success": False,
                "error": f"Processing error: {str(e)}",
                "agent_used": "comprehensive_news_agent",
                "timestamp": datetime.now().isoformat()
            }

# Factory function for easy integration
async def create_comprehensive_news_worker():
    """Create and initialize a comprehensive news worker"""
    worker = ComprehensiveNewsWorker()
    await worker.initialize_services()
    return worker