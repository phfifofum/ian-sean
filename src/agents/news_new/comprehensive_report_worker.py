"""
Comprehensive Report Worker - Supervisor Integration
==================================================

Worker node for generating comprehensive market analysis reports.
Connects to Elasticsearch DB and uses Claude Sonnet 4 for analysis.
"""

import logging
import asyncio
from typing import Dict, Any, List
from datetime import datetime

# Import existing services - following KYC agent pattern  
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService
from services.news.elasticsearch_storage import ElasticsearchContentStorage
from brand_guidelines.loader import load_brand_guidelines
from utils.llm_models import get_claude_4_sonnet, get_claude_4_opus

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
                limit=10,  # COMPREHENSIVE: Up to 10 articles for parallel processing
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
            logger.info(f"📚 COMPREHENSIVE: Search utility found {len(sources)} articles for dynamic parallel processing")
            
            # DYNAMIC PARALLEL PROCESSING: Process articles based on what was actually found
            logger.info(f"🔄 Starting dynamic parallel processing of {len(sources)} articles (up to 10 max)")
            
            # Process each article individually in parallel
            article_analyses = await self._process_articles_in_parallel(sources, query)
            
            # Final synthesis using Opus 4.1 with large context
            logger.info(f"🎯 Synthesizing {len(article_analyses)} analyses into comprehensive report")
            final_synthesis = await self._synthesize_comprehensive_report(article_analyses, query)
            
            return {
                "success": True,
                "report": final_synthesis["content"],
                "sources": sources,
                "article_analyses": article_analyses,
                "final_synthesis": final_synthesis,
                "synthesis_model": final_synthesis["synthesis_model"]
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
    
    async def _process_articles_in_parallel(self, articles: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        """Process each article individually in parallel using Sonnet"""
        logger.info(f"🔄 Processing {len(articles)} articles in parallel for comprehensive analysis")
        
        # Create tasks for parallel processing
        tasks = []
        for i, article in enumerate(articles):
            task = self._analyze_single_article(article, query, i+1)
            tasks.append(task)
        
        # Run all article analyses in parallel
        article_analyses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and log them
        valid_analyses = []
        for i, analysis in enumerate(article_analyses):
            if isinstance(analysis, Exception):
                logger.error(f"❌ Article {i+1} analysis failed: {analysis}")
            else:
                valid_analyses.append(analysis)
        
        logger.info(f"✅ Successfully processed {len(valid_analyses)}/{len(articles)} articles")
        return valid_analyses
    
    async def _analyze_single_article(self, article: Dict[str, Any], query: str, article_num: int) -> Dict[str, Any]:
        """Analyze a single article using Claude Sonnet"""
        logger.info(f"📰 Analyzing article {article_num}: {article.get('title', 'Unknown')}")
        
        from langchain_core.messages import SystemMessage, HumanMessage
        from pydantic import BaseModel, Field
        
        class ComprehensiveArticleAnalysis(BaseModel):
            reasoning: str = Field(description="Step-by-step thinking about brand guideline compliance, analysis approach, and how to extract comprehensive insights")
            key_insights: List[str] = Field(description="5-7 key insights from this article relevant to the query")
            critical_data: List[str] = Field(description="Important numbers, dates, and factual data points")
            market_analysis: str = Field(description="Analysis of market implications and trends")
            stakeholder_impact: str = Field(description="Impact on different market stakeholders")
            credibility_assessment: str = Field(description="Assessment of source credibility and potential bias")
            relevance_score: int = Field(description="Relevance to query on scale 1-10")
            brand_compliance_check: str = Field(description="Final assessment: any brand guideline violations in the analysis, or 'COMPLIANT' if none")
        
        content = article.get('content', article.get('summary', ''))
        title = article.get('title', 'Unknown')
        
        analysis_prompt = f"""Analyze this article comprehensively for: {query}
        
Article Title: {title}
Article Content: {content}

In the reasoning field, systematically check:
1. List specific brand guideline rules that apply to this analysis
2. Identify any AI patterns in my analysis approach
3. Check for banned phrases and dramatic structures
4. Verify analysis compliance before finalizing

EXAMPLES OF AI PATTERNS TO AVOID:

❌ BAD: "Here's what's really happening: central banks are diversifying reserves."
✅ GOOD: "Central banks are diversifying reserves away from dollar holdings."

❌ BAD: "That's not just inflation hedging. That's portfolio rebalancing."
✅ GOOD: "This represents portfolio rebalancing, not just inflation hedging."

❌ BAD: "Think about the implications: supply chains face new regulatory costs."
✅ GOOD: "New regulations will increase supply chain compliance costs."

Provide thorough analysis including all key insights, data points, market implications, and stakeholder impacts."""
        
        # Load brand guidelines
        brand_guidelines = load_brand_guidelines()
        system_prompt = f"You are a professional financial analyst conducting comprehensive article analysis for market reports.\n\n{brand_guidelines}"
        
        # Use Sonnet for individual article analysis
        llm = get_claude_4_sonnet(temperature=0.1)
        structured_llm = llm.with_structured_output(ComprehensiveArticleAnalysis)
        
        try:
            analysis = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=analysis_prompt)
            ])
            
            # Log reasoning to monitor Claude's thinking process
            logger.info(f"📧 COMPREHENSIVE ANALYSIS REASONING (Article {article_num}):")
            logger.info(f"📧 {analysis.reasoning}")
            logger.info(f"📧 BRAND COMPLIANCE CHECK: {analysis.brand_compliance_check}")
            
            return {
                "article_title": title,
                "article_url": article.get('url', ''),
                "analysis": analysis.dict(),
                "processed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to analyze article {article_num}: {e}")
            # Let it fail - no fallbacks during development
            raise
    
    async def _synthesize_comprehensive_report(self, article_analyses: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Synthesize all article analyses into comprehensive report using Opus 4.1"""
        logger.info(f"🎯 Synthesizing {len(article_analyses)} analyses into comprehensive report using Opus 4.1")
        
        from langchain_core.messages import SystemMessage, HumanMessage
        from pydantic import BaseModel, Field
        
        class ComprehensiveReportSynthesis(BaseModel):
            reasoning: str = Field(description="Extended thinking about report synthesis, brand compliance, structure, and how to create professional market analysis")
            executive_summary: str = Field(description="Executive summary of key findings")
            detailed_analysis: str = Field(description="Comprehensive analysis section with multiple subsections")
            market_outlook: str = Field(description="Market outlook and implications")
            key_trends: List[str] = Field(description="Top 5-7 key trends identified")
            stakeholder_implications: str = Field(description="Implications for different market participants")
            sources_referenced: List[str] = Field(description="URLs of sources actually referenced in report")
            brand_compliance_check: str = Field(description="Final brand guideline compliance assessment")
        
        # Compile all analyses into comprehensive context
        analyses_context = ""
        for i, analysis in enumerate(article_analyses):
            if analysis.get('analysis'):
                analyses_context += f"\n\nARTICLE {i+1}: {analysis['article_title']}\n"
                analyses_context += f"URL: {analysis['article_url']}\n"
                insights = analysis['analysis'].get('key_insights', [])
                analyses_context += f"Key Insights: {'; '.join(insights)}\n"
                data_points = analysis['analysis'].get('critical_data', [])
                analyses_context += f"Critical Data: {'; '.join(data_points)}\n"
                analyses_context += f"Market Analysis: {analysis['analysis'].get('market_analysis', '')}\n"
                analyses_context += f"Stakeholder Impact: {analysis['analysis'].get('stakeholder_impact', '')}\n"
                analyses_context += f"Relevance Score: {analysis['analysis'].get('relevance_score', 'N/A')}\n"
        
        synthesis_prompt = f"""Create a comprehensive market analysis report about: {query}

Based on these detailed article analyses:
{analyses_context}

In the reasoning field, systematically check:
1. List specific brand guideline rules that apply to market reports
2. Identify any AI patterns in my report structure and language
3. Check each section against banned phrases and dramatic patterns
4. Verify final report compliance before submitting

EXAMPLES OF AI PATTERNS TO AVOID:

❌ BAD: "Here's where things get complex: monetary policy shifts are creating new dynamics."
✅ GOOD: "Monetary policy shifts are creating new market dynamics."

❌ BAD: "That's not traditional correlation breakdown. That's regime change."
✅ GOOD: "This indicates regime change rather than traditional correlation breakdown."

❌ BAD: "Think about what this means for stakeholders: risk management frameworks need updating."
✅ GOOD: "Stakeholders will need to update their risk management frameworks."

Format: Professional market analysis report with:
- Executive summary
- Detailed analysis sections  
- Market outlook
- Key trends identified
- Stakeholder implications
- Specific data points and evidence from sources"""

        # Load brand guidelines
        brand_guidelines = load_brand_guidelines()
        system_prompt = f"""You are a senior financial market analyst creating comprehensive reports for institutional clients.

CRITICAL: Use the analyzed articles to create data-driven, evidence-based content. Reference real insights and data from the provided analyses.

{brand_guidelines}"""
        
        # Use Opus 4.1 for final synthesis with large context capability
        llm = get_claude_4_opus(temperature=0.1)
        structured_llm = llm.with_structured_output(ComprehensiveReportSynthesis)
        
        try:
            synthesis = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=synthesis_prompt)
            ])
            
            # Log reasoning to monitor Claude's synthesis thinking process
            logger.info(f"📧 COMPREHENSIVE SYNTHESIS REASONING:")
            logger.info(f"📧 {synthesis.reasoning}")
            logger.info(f"📧 BRAND COMPLIANCE CHECK: {synthesis.brand_compliance_check}")
            
            # Combine all sections into final report content
            final_content = f"""# {query} - Market Analysis Report

## Executive Summary

{synthesis.executive_summary}

## Detailed Analysis

{synthesis.detailed_analysis}

## Market Outlook

{synthesis.market_outlook}

## Key Trends Identified

{chr(10).join([f"• {trend}" for trend in synthesis.key_trends])}

## Stakeholder Implications

{synthesis.stakeholder_implications}
"""
            
            return {
                "content": final_content,
                "executive_summary": synthesis.executive_summary,
                "detailed_analysis": synthesis.detailed_analysis,
                "market_outlook": synthesis.market_outlook,
                "key_trends": synthesis.key_trends,
                "stakeholder_implications": synthesis.stakeholder_implications,
                "sources_referenced": synthesis.sources_referenced,
                "synthesis_model": "claude-opus-4-1",
                "word_count": len(final_content.split()),
                "created_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Comprehensive report synthesis failed: {e}")
            # Let it fail - no fallbacks during development
            raise

# Factory function for easy integration
async def create_comprehensive_report_worker():
    """Create and initialize a comprehensive report worker"""
    worker = ComprehensiveReportWorker()
    await worker.initialize_services()
    return worker