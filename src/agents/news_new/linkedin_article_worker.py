"""
LinkedIn Article Worker - Supervisor Integration
===============================================

Worker node for generating long-form LinkedIn articles for professional audiences.
Focuses on detailed analysis and thought leadership content (800-1500 words).
"""

import logging
from typing import Dict, Any, List
from datetime import datetime

# Import existing services - following KYC agent pattern
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService
from brand_guidelines.loader import load_brand_guidelines
from utils.llm_models import get_claude_4_opus

logger = logging.getLogger(__name__)

class LinkedInArticleWorker:
    """Worker for generating long-form LinkedIn articles"""
    
    def __init__(self):
        self.es_client = None
        self.intelligence_service = None
        logger.info("LinkedIn Article Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services - following KYC agent pattern"""
        try:
            # Initialize Elasticsearch client directly (like other workers)
            self.es_client = AsyncElasticsearch(["http://localhost:9200"])
            
            # Test connection
            await self.es_client.info()
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            logger.info("✅ LinkedIn article services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ LinkedIn article service initialization failed: {e}")
            logger.error(f"❌ Exception type: {type(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            raise
    
    async def generate_linkedin_article(
        self,
        topic: str,
        word_count: int = 1000,
        style: str = "thought_leadership",
        include_sources: bool = True,
        days_back: int = 7
    ) -> Dict[str, Any]:
        """
        Generate long-form LinkedIn article content
        
        Args:
            topic: Article topic
            word_count: Target word count (800-1500)
            style: Writing style (thought_leadership, analysis, etc.)
            include_sources: Whether to include source citations
            
        Returns:
            Structured result with LinkedIn article content and metadata
        """
        logger.info(f"📝 Generating LinkedIn article for topic: {topic}")
        logger.info(f"📊 Target: {word_count} words, Style: {style}")
        
        try:
            # Initialize services if not already done
            if not self.intelligence_service:
                await self.initialize_services()
            
            # Search for relevant articles if sources are needed
            sources_context = ""
            sources_used = []
            
            if include_sources:
                try:
                    # Use LLM query parser to extract time parameters from the topic
                    from utils.query_parser import parse_news_query
                    from utils.elastic_and_neo_search import ElasticAndNeoSearch
                    
                    logger.info(f"📅 LINKEDIN ARTICLE: Parsing query for time parameters: {topic}")
                    
                    # Parse the topic and rebuild query with time context
                    search_params = await parse_news_query(topic, agent_type="linkedin_long")
                    logger.info(f"📅 LINKEDIN ARTICLE: Rebuilt query with time context: {search_params.get('q')}")
                    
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
                    
                    # Use the rebuilt query (query parser reconstructed it with time context)
                    search_result = await search_util.db_search(
                        query=search_params.get("q", topic),
                        agent_type="linkedin_long",
                        limit=5,  # LONG FORM: Use multiple sources for comprehensive analysis
                        search_mode=search_params.get("search_mode", "term"),
                        sort_by=search_params.get("sort_by", "relevance"),
                        days_back=search_params.get("days_back"),
                        sentiment_filter=search_params.get("sentiment_filter"),
                        source_filter=search_params.get("source_filter"),
                        topics_filter=search_params.get("topics_filter")
                    )
                    
                    if search_result.get("success") and search_result.get("final_total_results"):
                        sources_used = search_result["final_total_results"]
                        
                        # DEBUG: Log all article titles to check for duplicates  
                        logger.info(f"📚 DEBUG: Search utility results - {len(sources_used)} articles:")
                        for i, source in enumerate(sources_used):
                            logger.info(f"📚 DEBUG: Article {i+1}: '{source.get('title', 'NO TITLE')}'")
                            logger.info(f"📚 DEBUG: URL {i+1}: {source.get('url', 'NO URL')}")
                        
                        sources_context = "\\n\\nRelevant sources:\\n" + "\\n".join([
                            f"- {source.get('title', 'Unknown')}: {source.get('summary', '')[:200]}..."
                            for source in sources_used
                        ])
                        logger.info(f"📚 LONG FORM: Search utility found and using {len(sources_used)} deduplicated sources")
                    
                except Exception as search_error:
                    logger.warning(f"Source search failed: {search_error}")
            
            # Generate long-form content using Claude - ALWAYS generate article-length content
            from langchain_core.messages import SystemMessage, HumanMessage
            from pydantic import BaseModel, Field
            from typing import List

            class LinkedInArticleResponse(BaseModel):
                reasoning: str = Field(description="Your step-by-step thinking process about brand guideline compliance, including what patterns to avoid")
                content: str = Field(description="The LinkedIn article content (800-1500 words)")
                title: str = Field(description="Compelling article title")
                sources_referenced: List[int] = Field(description="List of source numbers (1-based) that were actually used to create this content")
                brand_compliance_check: str = Field(description="Final assessment: any brand guideline violations found in the content, or 'COMPLIANT' if none")

            content_prompt = f"""Write a professional LinkedIn article about: {topic}

Rules:
- Target {word_count} words (800-1500 word range)
- Write like Martin Lewis - direct, conversational, practical
- NEVER use em dashes or hyphens for asides - use brackets instead
- NEVER use "it's not X, it's Y" sentence structures
- NO corporate speak like "this represents," "this signals"
- Include comprehensive analysis and insights
- Structure with clear sections and subheadings
- Generate a compelling title
- Use the sources provided below for factual backing

Available sources:
{sources_context}

IMPORTANT: In the reasoning field, show your step-by-step thinking about brand guideline compliance. Think through:
- How to avoid "it's not X, it's Y" or "That's not X. That's Y" patterns
- Using brackets instead of em dashes or hyphens for asides
- Avoiding corporate speak like "this represents," "this signals"
- Writing in Martin Lewis style - direct, conversational, practical
- Avoiding dramatic contrasting structures

Include your thinking process in the reasoning field, then write compliant content."""
            
            # Load brand guidelines and create system prompt
            brand_guidelines = load_brand_guidelines()
            
            # ALWAYS use long form system prompt - this is the LINKEDIN ARTICLE worker
            system_prompt = f"You are a professional LinkedIn thought leader and content creator for the financial industry. You MUST create actual long-form LinkedIn article content. Never explain why you can't do something. Always generate a real professional LinkedIn article of {word_count} words, even if sources are limited. Focus on deep analysis, market insights, and thought leadership.\n\nIMPORTANT: Follow these writing guidelines strictly:\n\n{brand_guidelines}"
            
            logger.info(f"📝 Sending prompt to Claude with {len(sources_used)} sources")
            logger.info(f"📝 Content format: LinkedIn Article, Word count: {word_count}")
            logger.info(f"📝 SYSTEM PROMPT: {system_prompt}")
            logger.info(f"📝 CONTENT PROMPT: {content_prompt}")
            
            # Use Claude 4.1 Opus with structured output for better content generation
            opus_llm = get_claude_4_opus()
            structured_llm = opus_llm.with_structured_output(LinkedInArticleResponse)
            response = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=content_prompt)
            ])
            
            reasoning = response.reasoning
            content = response.content
            title = response.title
            sources_referenced_indices = response.sources_referenced
            brand_compliance = response.brand_compliance_check
            logger.info(f"📝 Claude response length: {len(content.split())} words")
            logger.info(f"📝 Article title: {title}")
            logger.info(f"📝 REASONING: {reasoning}")
            logger.info(f"📝 BRAND COMPLIANCE CHECK: {brand_compliance}")
            
            # Get the actual sources that Claude referenced
            sources_actually_used = []
            if sources_referenced_indices and sources_used:
                for idx in sources_referenced_indices:
                    # Convert 1-based index to 0-based
                    if 1 <= idx <= len(sources_used):
                        sources_actually_used.append(sources_used[idx - 1])
                        
            logger.info(f"📚 Claude referenced {len(sources_actually_used)} out of {len(sources_used)} available sources")
            
            # Structure LinkedIn article result
            linkedin_content = {
                "content": content,
                "title": title,
                "topic": topic,
                "style": style,
                "actual_word_count": len(content.split()),
                "target_word_count": word_count,
                "sources_included": include_sources,
                "sources_found": len(sources_used),
                "sources": sources_actually_used,  # Add actual sources for UI display
                "agent_used": "linkedin_article_agent",
                "elasticsearch_connected": self.es_client is not None,
                "timestamp": datetime.now().isoformat()
            }
            
            # Add hashtag suggestions
            hashtags = await self._generate_hashtags(topic)
            
            logger.info(f"✅ LinkedIn article generated - {linkedin_content['actual_word_count']} words")
            
            # Create consistent structure across all news agents
            result = {
                "success": True,
                "linkedin_content": linkedin_content,
                "hashtag_suggestions": hashtags,
                "agent_used": "linkedin_article_agent",
                "timestamp": datetime.now().isoformat(),
                # Common source structure for all news agents
                "sources_used": sources_actually_used,     # Sources actually used to create content
                "sources_found": sources_used,             # All sources found by search
                "sources_count_used": len(sources_actually_used),
                "sources_count_found": len(sources_used)
            }
                
            return result
            
        except Exception as e:
            logger.error(f"❌ LinkedIn article generation failed: {e}")
            return {
                "success": False,
                "error": f"Content generation error: {str(e)}",
                "agent_used": "linkedin_article_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _generate_hashtags(self, topic: str) -> list:
        """Generate relevant hashtags for the topic"""
        try:
            # Use intelligence service to generate contextual hashtags
            hashtag_prompt = f"""Generate 8-10 relevant professional hashtags for a LinkedIn article about: {topic}

Focus on:
- Financial industry hashtags
- Professional networking hashtags  
- Topic-specific hashtags
- Engagement-driving hashtags

Return as a simple list of hashtags with # prefix."""

            from langchain_core.messages import SystemMessage, HumanMessage
            
            # Load brand guidelines
            brand_guidelines = load_brand_guidelines()
            system_prompt = f"You are a professional LinkedIn content strategist.\\n\\n{brand_guidelines}"
            
            response = await self.intelligence_service.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=hashtag_prompt)
            ])
            
            # Extract hashtags from response
            hashtags_text = response.content
            hashtags = [
                tag.strip() 
                for tag in hashtags_text.split('\\n') 
                if tag.strip().startswith('#')
            ][:10]  # Limit to 10 hashtags
            
            # Fallback hashtags if generation fails
            if not hashtags:
                hashtags = [
                    "#Finance", "#Investment", "#PreciousMetals", 
                    "#MarketAnalysis", "#FinancialPlanning", "#LinkedIn",
                    "#ProfessionalInsights", "#MarketTrends", "#ThoughtLeadership"
                ]
            
            return hashtags
            
        except Exception as e:
            logger.warning(f"Hashtag generation failed: {e}")
            # Return default hashtags
            return [
                "#Finance", "#Investment", "#PreciousMetals",
                "#MarketAnalysis", "#LinkedIn", "#ProfessionalInsights",
                "#ThoughtLeadership"
            ]

# Factory function for easy integration
async def create_linkedin_article_worker():
    """Create and initialize a LinkedIn article worker"""
    worker = LinkedInArticleWorker()
    await worker.initialize_services()
    return worker