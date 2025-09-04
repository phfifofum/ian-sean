"""
Comprehensive Report Worker - Supervisor Integration
==================================================

Worker node for generating comprehensive market analysis reports.
Connects to Elasticsearch DB and uses Claude Sonnet 4 for analysis.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services - following KYC agent pattern  
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService
from services.news.elasticsearch_storage import ElasticsearchContentStorage
from brand_guidelines.loader import load_brand_guidelines
from utils.llm_models import get_claude_4_opus

logger = logging.getLogger(__name__)

class ComprehensiveReportWorker:
    """Worker for generating comprehensive market analysis reports"""
    
    def __init__(self):
        self.es_client = None
        self.intelligence_service = None
        logger.info("Comprehensive Report Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services - following KYC agent pattern"""
        try:
            # Initialize Elasticsearch client directly (like KYC agents)
            self.es_client = AsyncElasticsearch(["http://localhost:9200"])
            
            # Test connection
            await self.es_client.info()
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            # Initialize storage service directly
            # Note: ComprehensiveNewsAgent functionality is now built into this worker
            self.content_storage = ElasticsearchContentStorage()
            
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
            days_back: Number of days to look back for articles (fallback if no time params in query)
            
        Returns:
            Structured result with report content and metadata
        """
        logger.info(f"🔍 Processing research query: {user_query}")
        
        try:
            # Initialize services if not already done
            if not self.intelligence_service:
                await self.initialize_services()
            
            # Enhance query with keywords if provided 
            enhanced_query = user_query
            if search_keywords:
                enhanced_query += f" {' '.join(search_keywords)}"
                logger.info(f"📌 Enhanced query with keywords: {enhanced_query}")
            
            # The comprehensive news agent will parse the query itself and extract time parameters
            # We should not interfere with that process to avoid double parsing issues
            logger.info(f"⏰ Letting comprehensive news agent handle time parsing for: {enhanced_query}")
            
            # Optionally expand the query for better coverage
            # BUT we need to preserve the original query's time parameters
            final_query = enhanced_query
            try:
                from agents.news_new.news_query_expander import NewsQueryExpander
                query_expander = NewsQueryExpander()
                expanded_queries = await query_expander.expand_queries(enhanced_query, 3)
                # Use the most comprehensive expanded query if available
                if len(expanded_queries) > 1:
                    expanded_query = expanded_queries[1]
                    # Preserve time filtering from original query if present
                    original_lower = enhanced_query.lower()
                    expanded_lower = expanded_query.lower()
                    
                    # Check if original had time references but expanded doesn't
                    time_keywords = ["last 24 hours", "yesterday", "today", "last week", "past week", 
                                   "last month", "past month", "last 2 days", "past 24 hours", 
                                   "last 12 hours", "this week", "this month"]
                    
                    original_has_time = any(time_word in original_lower for time_word in time_keywords)
                    expanded_has_time = any(time_word in expanded_lower for time_word in time_keywords)
                    
                    if original_has_time and not expanded_has_time:
                        # Extract time portion from original and add to expanded
                        for time_word in time_keywords:
                            if time_word in original_lower:
                                final_query = f"{expanded_query} {time_word}"
                                logger.info(f"📈 Preserving time filter '{time_word}' in expanded query")
                                break
                    else:
                        final_query = expanded_query
                    
                    logger.info(f"📈 Using expanded query: {final_query}")
            except Exception as expand_error:
                logger.warning(f"Query expansion failed, using original: {expand_error}")
            
            # Generate comprehensive report using direct implementation
            # Search for relevant articles and generate comprehensive report
            report_result = await self._generate_comprehensive_report(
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
                "timestamp": datetime.now().isoformat(),
                # Common source structure for all news agents
                "sources_used": report_result.get("sources", []),  # For comprehensive, all found sources are considered used
                "sources_found": report_result.get("sources", []),
                "sources_count_used": len(report_result.get("sources", [])),
                "sources_count_found": len(report_result.get("sources", []))
            }
            
        except Exception as e:
            logger.error(f"❌ Research query processing failed: {e}")
            return {
                "success": False,
                "error": f"Processing error: {str(e)}",
                "agent_used": "comprehensive_news_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _generate_comprehensive_report(self, query: str, days_back: int = 7) -> Dict[str, Any]:
        """
        Generate a comprehensive news report by searching articles and creating analysis
        """
        try:
            # Use LLM query parser to extract time parameters from the query
            from utils.query_parser import parse_news_query
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            logger.info(f"📅 COMPREHENSIVE: Parsing query for time parameters: {query}")
            
            # Parse the query and rebuild with time/topic/source context
            search_params = await parse_news_query(query, agent_type="comprehensive")
            logger.info(f"📅 COMPREHENSIVE: Rebuilt query with context: {search_params.get('q')}")
            
            # Initialize search utility with proper Elasticsearch index and news domain config
            search_util = ElasticAndNeoSearch(
                elasticsearch_index="bullion_articles",
                neo4j_domain_config={
                    'name': 'financial_news',
                    'entity_types': ['article', 'source', 'topic', 'entity'],
                    'relationship_types': ['COVERS', 'MENTIONS', 'PUBLISHED_BY', 'RELATED_TO'],
                    'discovery_method': 'standard'
                }
            )
            
            # Use the rebuilt query (query parser reconstructed it with all context)
            search_result = await search_util.db_search(
                query=search_params.get("q", query),
                agent_type="comprehensive",
                limit=10,  # COMPREHENSIVE: Use more sources for comprehensive analysis
                search_mode=search_params.get("search_mode", "term"),
                sort_by=search_params.get("sort_by", "relevance"),
                days_back=search_params.get("days_back"),
                sentiment_filter=search_params.get("sentiment_filter"),
                source_filter=search_params.get("source_filter"),
                topics_filter=search_params.get("topics_filter")
            )
            
            logger.info(f"🔍 DEBUG: Search result success: {search_result.get('success')}")
            logger.info(f"🔍 DEBUG: Search result keys: {list(search_result.keys())}")
            logger.info(f"🔍 DEBUG: final_total_results count: {len(search_result.get('final_total_results', []))}")
            
            if not search_result.get("success") or not search_result.get("final_total_results"):
                logger.warning(f"⚠️ Search failed or no results: success={search_result.get('success')}, final_total_results={len(search_result.get('final_total_results', []))}")
                return {
                    "success": False,
                    "error": "No relevant articles found",
                    "sources": []
                }
            
            # Extract articles data from search utility results
            sources = search_result["final_total_results"]
            logger.info(f"📚 COMPREHENSIVE: Search utility found {len(sources)} deduplicated sources")
            
            # Generate comprehensive report using Claude
            report_content = await self._generate_report_with_llm(query, sources)
            
            return {
                "success": True,
                "report": report_content,
                "sources": sources
            }
            
        except Exception as e:
            logger.error(f"Report generation error: {e}")
            return {
                "success": False,
                "error": f"Report generation failed: {str(e)}",
                "sources": []
            }
    
    async def _generate_report_with_llm(self, query: str, sources: list) -> str:
        """Generate comprehensive report using Claude LLM"""
        try:
            from langchain_core.messages import SystemMessage, HumanMessage
            
            # Prepare sources context
            sources_context = "\n\n".join([
                f"Article {i+1}:\nTitle: {source.get('title', 'Unknown')}\n"
                f"Summary: {source.get('summary', 'No summary')}\n"
                f"Source: {source.get('source_domain', 'Unknown')}"
                for i, source in enumerate(sources[:5])  # Limit to top 5 sources
            ])
            
            report_prompt = f"""Based on the following news articles, create a comprehensive news report about: {query}

Sources:
{sources_context}

Please create a professional news report that:
1. Synthesizes information from multiple sources
2. Identifies key trends and insights
3. Provides analysis and context
4. Maintains objectivity and accuracy

Generate a well-structured comprehensive report:"""

            # Load brand guidelines and create system prompt
            brand_guidelines = load_brand_guidelines()
            system_prompt = f"You are a professional financial news analyst creating comprehensive market reports.\n\nIMPORTANT: Follow these writing guidelines strictly:\n\n{brand_guidelines}"
            
            logger.info(f"📝 SYSTEM PROMPT: {system_prompt}")
            logger.info(f"📝 CONTENT PROMPT: {report_prompt}")
            
            # Use Claude 4.1 Opus for better content generation
            opus_llm = get_claude_4_opus()
            response = await opus_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=report_prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"LLM report generation failed: {e}")
            return f"Unable to generate comprehensive report: {str(e)}"

# Factory function for easy integration
async def create_comprehensive_report_worker():
    """Create and initialize a comprehensive report worker"""
    worker = ComprehensiveReportWorker()
    await worker.initialize_services()
    return worker