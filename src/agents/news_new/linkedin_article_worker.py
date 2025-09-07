"""
LinkedIn Article Worker - Supervisor Integration
===============================================

Worker node for generating long-form LinkedIn articles for professional audiences.
Focuses on detailed analysis and thought leadership content (800-1500 words).
"""

import logging
import asyncio
from typing import Dict, Any, List
from datetime import datetime

# Import existing services - following KYC agent pattern
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService
from brand_guidelines.loader import load_brand_guidelines
from utils.llm_models import get_claude_4_sonnet, get_claude_4_opus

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
                        limit=3,  # LINKEDIN ARTICLE: Up to 3 articles for parallel processing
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
                        
                        logger.info(f"📚 LINKEDIN ARTICLE: Search utility found {len(sources_used)} articles for dynamic parallel processing")
                    
                except Exception as search_error:
                    logger.warning(f"Source search failed: {search_error}")
            
            # DYNAMIC PARALLEL PROCESSING: Process articles based on what was actually found
            if len(sources_used) > 0:
                logger.info(f"🔄 Starting dynamic parallel processing of {len(sources_used)} articles (up to 3 max)")
                
                # Process each article individually in parallel
                article_analyses = await self._process_articles_in_parallel(sources_used, topic)
                
                # Final synthesis using Opus 4.1 with large context
                logger.info(f"🎯 Synthesizing {len(article_analyses)} analyses into final LinkedIn article")
                final_synthesis = await self._synthesize_linkedin_article(article_analyses, topic, word_count, style)
                
                # Add hashtag suggestions
                hashtags = await self._generate_hashtags(topic)
                
                # Structure the complete result
                linkedin_content = {
                    "content": final_synthesis["content"],
                    "title": final_synthesis["title"],
                    "topic": topic,
                    "style": style,
                    "actual_word_count": final_synthesis["word_count"],
                    "target_word_count": word_count,
                    "sources_included": include_sources,
                    "sources_found": len(sources_used),
                    "engagement_strategy": final_synthesis["engagement_strategy"],
                    "brand_compliance": final_synthesis["brand_compliance"],
                    "synthesis_model": final_synthesis["synthesis_model"],
                    "agent_used": "linkedin_article_agent",
                    "elasticsearch_connected": self.es_client is not None,
                    "timestamp": datetime.now().isoformat()
                }
                
                logger.info(f"✅ LinkedIn article generated via parallel processing - {final_synthesis['word_count']} words from {len(article_analyses)} analyses")
                
                # Create consistent structure for workflow
                return {
                    "success": True,
                    "linkedin_content": linkedin_content,
                    "article_analyses": article_analyses,  # Individual article analyses
                    "final_synthesis": final_synthesis,    # Opus 4.1 synthesis
                    "hashtag_suggestions": hashtags,
                    "agent_used": "linkedin_article_agent",
                    "timestamp": datetime.now().isoformat(),
                    # Source tracking
                    "sources_used": final_synthesis.get("sources_referenced", sources_used),  # URLs actually referenced
                    "sources_found": sources_used,  # All sources discovered
                    "sources_count_used": len(final_synthesis.get("sources_referenced", sources_used)),
                    "sources_count_found": len(sources_used)
                }
            
            # Fallback: No sources found, generate content without sources
            logger.warning("⚠️ No sources found, generating fallback LinkedIn content")
            from langchain_core.messages import SystemMessage, HumanMessage
            from pydantic import BaseModel, Field
            
            class FallbackLinkedInResponse(BaseModel):
                content: str = Field(description=f"LinkedIn article content ({word_count} words)")
                title: str = Field(description="Compelling article title")
                
            # Load brand guidelines for fallback
            brand_guidelines = load_brand_guidelines()
            system_prompt = f"You are a professional LinkedIn thought leader. Generate insightful content even without specific sources.\n\n{brand_guidelines}"
            
            fallback_prompt = f"""Write a professional LinkedIn article about: {topic}

Target: {word_count} words
Style: {style}

Since no specific sources are available, draw from general industry knowledge and provide valuable insights for precious metals professionals."""

            llm = get_claude_4_sonnet(temperature=0.2)
            structured_llm = llm.with_structured_output(FallbackLinkedInResponse)
            
            response = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=fallback_prompt)
            ])
            
            # Add hashtag suggestions
            hashtags = await self._generate_hashtags(topic)
            
            linkedin_content = {
                "content": response.content,
                "title": response.title,
                "topic": topic,
                "style": style,
                "actual_word_count": len(response.content.split()),
                "target_word_count": word_count,
                "sources_included": False,
                "sources_found": 0,
                "agent_used": "linkedin_article_agent",
                "fallback_mode": True,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Fallback LinkedIn article generated - {linkedin_content['actual_word_count']} words")
            
            return {
                "success": True,
                "linkedin_content": linkedin_content,
                "hashtag_suggestions": hashtags,
                "agent_used": "linkedin_article_agent",
                "timestamp": datetime.now().isoformat(),
                "sources_used": [],
                "sources_found": [],
                "sources_count_used": 0,
                "sources_count_found": 0
            }
            
        except Exception as e:
            logger.error(f"❌ LinkedIn article generation failed: {e}")
            return {
                "success": False,
                "error": f"Content generation error: {str(e)}",
                "agent_used": "linkedin_article_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _process_articles_in_parallel(self, articles: List[Dict[str, Any]], topic: str) -> List[Dict[str, Any]]:
        """Process each article individually in parallel using Sonnet"""
        logger.info(f"🔄 Processing {len(articles)} articles in parallel")
        
        # Create tasks for parallel processing
        tasks = []
        for i, article in enumerate(articles):
            task = self._analyze_single_article(article, topic, i+1)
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
    
    async def _analyze_single_article(self, article: Dict[str, Any], topic: str, article_num: int) -> Dict[str, Any]:
        """Analyze a single article using Claude Sonnet"""
        logger.info(f"📰 Analyzing article {article_num}: {article.get('title', 'Unknown')}")
        
        from langchain_core.messages import SystemMessage, HumanMessage
        from pydantic import BaseModel, Field
        
        class ArticleAnalysis(BaseModel):
            reasoning: str = Field(description="Step-by-step thinking about brand guideline compliance, what patterns to avoid, and how to extract insights properly")
            key_insights: List[str] = Field(description="3-5 key insights from this article relevant to the topic")
            relevant_quotes: List[str] = Field(description="2-3 most relevant quotes or data points")
            market_implications: str = Field(description="What this article suggests about market trends")
            linkedin_relevance: str = Field(description="How this relates to professional/dealer operations")
            source_credibility: str = Field(description="Assessment of source credibility and bias")
            brand_compliance_check: str = Field(description="Final assessment: any brand guideline violations in the analysis, or 'COMPLIANT' if none")
        
        content = article.get('content', article.get('summary', ''))
        title = article.get('title', 'Unknown')
        
        analysis_prompt = f"""Analyze this article for LinkedIn content about: {topic}
        
Article Title: {title}
Article Content: {content}

In the reasoning field, systematically check:
1. List specific brand guideline rules that apply to this content analysis
2. Identify any AI patterns in my analysis approach
3. Check for banned phrases and patterns in extracted insights
4. Verify compliance before finalizing

EXAMPLES OF AI PATTERNS TO AVOID:

❌ BAD: "Here's what makes this significant: gold is outperforming expectations."
✅ GOOD: "Gold rose 26% year-to-date, outperforming the S&P 500."

❌ BAD: "That's not just market noise. That's a fundamental shift."
✅ GOOD: "This represents a fundamental shift in market dynamics."

❌ BAD: "Think about the operational reality: margins are compressing while compliance costs rise."
✅ GOOD: "Dealer margins are compressing as compliance costs increase."

Then extract the most relevant insights, quotes, and data points for a professional audience."""
        
        # Load brand guidelines
        brand_guidelines = load_brand_guidelines()
        system_prompt = f"You are a professional financial analyst extracting insights for LinkedIn content.\n\n{brand_guidelines}"
        
        # Use Sonnet for individual article analysis
        llm = get_claude_4_sonnet(temperature=0.1)
        structured_llm = llm.with_structured_output(ArticleAnalysis)
        
        try:
            analysis = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=analysis_prompt)
            ])
            
            # Log reasoning to monitor Claude's thinking process
            logger.info(f"📧 LINKEDIN ARTICLE ANALYSIS REASONING (Article {article_num}):")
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
            return {
                "article_title": title,
                "article_url": article.get('url', ''),
                "analysis": None,
                "error": str(e),
                "processed_at": datetime.now().isoformat()
            }
    
    async def _synthesize_linkedin_article(self, article_analyses: List[Dict[str, Any]], topic: str, word_count: int, style: str) -> Dict[str, Any]:
        """Synthesize all article analyses into final LinkedIn article using Opus 4.1"""
        logger.info(f"🎯 Synthesizing {len(article_analyses)} analyses into LinkedIn article using Opus 4.1")
        
        from langchain_core.messages import SystemMessage, HumanMessage
        from pydantic import BaseModel, Field
        
        class LinkedInSynthesis(BaseModel):
            reasoning: str = Field(description="Extended thinking about brand guideline compliance, content strategy, and how to synthesize analyses while avoiding AI patterns")
            title: str = Field(description="Compelling LinkedIn article title")
            content: str = Field(description=f"Complete LinkedIn article content ({word_count} words)")
            key_sources_used: List[str] = Field(description="URLs of sources actually referenced in content")
            engagement_strategy: str = Field(description="Strategy for maximizing LinkedIn engagement")
            brand_compliance: str = Field(description="Final brand guideline compliance assessment")
        
        # Compile all analyses into context
        analyses_context = ""
        for i, analysis in enumerate(article_analyses):
            if analysis.get('analysis'):
                analyses_context += f"\n\nARTICLE {i+1}: {analysis['article_title']}\n"
                analyses_context += f"URL: {analysis['article_url']}\n"
                insights = analysis['analysis'].get('key_insights', [])
                analyses_context += f"Key Insights: {'; '.join(insights)}\n"
                quotes = analysis['analysis'].get('relevant_quotes', [])
                analyses_context += f"Relevant Quotes: {'; '.join(quotes)}\n"
                analyses_context += f"Market Implications: {analysis['analysis'].get('market_implications', '')}\n"
                analyses_context += f"LinkedIn Relevance: {analysis['analysis'].get('linkedin_relevance', '')}\n"
        
        synthesis_prompt = f"""Create a comprehensive LinkedIn article about: {topic}

Target: {word_count} words
Style: {style}

Based on these article analyses:
{analyses_context}

In the reasoning field, systematically check:
1. List specific brand guideline rules that apply to LinkedIn content
2. Identify any AI patterns in my draft before writing
3. Check each sentence against banned phrases and patterns
4. Verify final content compliance before submitting

EXAMPLES OF AI PATTERNS TO AVOID:

❌ BAD: "Here's where it gets interesting: institutions are treating gold differently."
✅ GOOD: "Institutions now treat gold as a core holding, not just a crisis hedge."

❌ BAD: "That's not a coincidence. That's strategic positioning."
✅ GOOD: "This reflects strategic positioning by institutional investors."

❌ BAD: "Think about what this means for dealers: inventory management becomes complex."
✅ GOOD: "For dealers, this creates more complex inventory management challenges."

Format: Professional LinkedIn article with strong opening, clear structure, specific data from sources, and engaging conclusion."""

        # Load brand guidelines
        brand_guidelines = load_brand_guidelines()
        system_prompt = f"""You are a professional LinkedIn thought leader creating comprehensive articles for the financial industry.

CRITICAL: Use the analyzed articles to create specific, data-driven content. Reference real insights and quotes from the provided analyses.

{brand_guidelines}"""
        
        # Use Opus 4.1 for final synthesis
        llm = get_claude_4_opus(temperature=0.2)
        structured_llm = llm.with_structured_output(LinkedInSynthesis)
        
        try:
            synthesis = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=synthesis_prompt)
            ])
            
            # Log reasoning to monitor Claude's synthesis thinking process
            logger.info(f"📧 LINKEDIN SYNTHESIS REASONING:")
            logger.info(f"📧 {synthesis.reasoning}")
            logger.info(f"📧 BRAND COMPLIANCE CHECK: {synthesis.brand_compliance}")
            
            return {
                "title": synthesis.title,
                "content": synthesis.content,
                "word_count": len(synthesis.content.split()),
                "sources_referenced": synthesis.key_sources_used,
                "engagement_strategy": synthesis.engagement_strategy,
                "brand_compliance": synthesis.brand_compliance,
                "synthesis_model": "claude-opus-4-1",
                "created_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ LinkedIn synthesis failed: {e}")
            raise
    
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