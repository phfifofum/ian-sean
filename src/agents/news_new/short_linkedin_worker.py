"""
Short LinkedIn Worker - Supervisor Integration
=============================================

Worker node for generating short LinkedIn post content for professional audiences.
Focuses on concise, engaging financial market insights under 300 characters.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services - following KYC agent pattern
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService
from brand_guidelines.loader import load_brand_guidelines

logger = logging.getLogger(__name__)

class ShortLinkedInWorker:
    """Worker for generating short LinkedIn post content"""
    
    def __init__(self):
        self.es_client = None
        self.intelligence_service = None
        logger.info("Short LinkedIn Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services - following KYC agent pattern"""
        try:
            # Initialize Elasticsearch client directly (like KYC agents)
            self.es_client = AsyncElasticsearch(["http://localhost:9200"])
            
            # Test connection
            await self.es_client.info()
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            logger.info("✅ Short form services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Short form service initialization failed: {e}")
            logger.error(f"❌ Exception type: {type(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            raise
    
    async def generate_short_content(
        self,
        topic: str,
        content_format: str = "short_linkedin_post",
        word_count: int = 150,
        include_sources: bool = False,
        days_back: int = 7
    ) -> Dict[str, Any]:
        """
        Generate short LinkedIn post content
        
        Args:
            topic: Content topic
            content_format: Format (always short LinkedIn post)
            word_count: Target word count (ignored - always generates short posts)
            include_sources: Whether to include source citations
            
        Returns:
            Structured result with short LinkedIn post content and metadata
        """
        logger.info(f"📄 Generating short LinkedIn post for topic: {topic}")
        logger.info(f"📝 Target: Professional LinkedIn post under 300 characters")
        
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
                    
                    logger.info(f"📅 SHORT FORM: Parsing query for time parameters: {topic}")
                    
                    # Parse the topic and rebuild with time/topic/source context
                    search_params = await parse_news_query(topic, agent_type="linkedin_short")
                    logger.info(f"📅 SHORT FORM: Rebuilt query with context: {search_params.get('q')}")
                    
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
                        query=search_params.get("q", topic),
                        agent_type="linkedin_short",
                        limit=1,  # SHORT FORM: Only get 1 article
                        search_mode=search_params.get("search_mode", "term"),
                        sort_by=search_params.get("sort_by", "relevance"),
                        days_back=search_params.get("days_back"),
                        sentiment_filter=search_params.get("sentiment_filter"),
                        source_filter=search_params.get("source_filter"),
                        topics_filter=search_params.get("topics_filter")
                    )
                    
                    if search_result.get("success") and search_result.get("final_total_results"):
                        sources_used = search_result["final_total_results"][:1]  # SHORT FORM: Only use 1 source
                        
                        # DEBUG: Log what fields are actually in the search utility source
                        if sources_used:
                            logger.info(f"📚 DEBUG: Search utility source fields: {list(sources_used[0].keys())}")
                            logger.info(f"📚 DEBUG: published_date value: {sources_used[0].get('published_date', 'NOT FOUND')}")
                        
                        sources_context = "\n\nRelevant source:\n" + "\n".join([
                            f"TITLE: {source.get('title', 'Unknown')}\nCONTENT: {source.get('content', source.get('summary', 'No content available'))}"
                            for source in sources_used
                        ])
                        logger.info(f"📚 SHORT FORM: Search utility found and using {len(sources_used)} deduplicated source")
                    
                except Exception as search_error:
                    logger.warning(f"Source search failed: {search_error}")
            
            # Generate short content using Claude - ALWAYS generate short form content
            # This is the SHORT FORM worker - it only generates short content regardless of parameters
            # Use structured output to get both content and sources used
            from langchain_core.messages import SystemMessage, HumanMessage
            from pydantic import BaseModel, Field
            from typing import List

            class LinkedInPostResponse(BaseModel):
                reasoning: str = Field(description="Step-by-step thinking about brand guideline compliance and AI pattern avoidance")
                content: str = Field(description="The LinkedIn post content (max 150 characters, must reference specific news details)")
                sources_referenced: List[int] = Field(description="List of source numbers (1-based) that were actually used to create this content")
                brand_compliance_check: str = Field(description="Final assessment: any brand guideline violations, or 'COMPLIANT' if none")

            content_prompt = f"""Write a short LinkedIn post about: {topic}

In the reasoning field, systematically check:
1. List specific brand guideline rules that apply to short LinkedIn posts
2. Identify any AI patterns in my draft content
3. Check against banned phrases and dramatic structures
4. Verify compliance within 150 character limit

EXAMPLES OF AI PATTERNS TO AVOID:

❌ BAD: "Here's what's interesting: Gold hit new highs this week."
✅ GOOD: "Gold rose 26% YTD, outperforming S&P 500."

❌ BAD: "That's not coincidence. That's institutional buying."
✅ GOOD: "Institutional gold buying drove the rally."

❌ BAD: "Think about this: dealers face margin pressure."
✅ GOOD: "Dealer margins compress as costs rise."

CRITICAL RULES:
- Maximum 150 characters
- Must reference the SPECIFIC article with concrete details (institution names, exact numbers, dates)
- No generic content - tie directly to the real news provided
- Use ONLY the source provided below

Available source (USE THIS ONE SOURCE):
{sources_context}

Create a post that starts with specific news details from this source, not generic market commentary."""
            
            # Load brand guidelines and create system prompt
            brand_guidelines = load_brand_guidelines()
            
            # ALWAYS use short form system prompt - this is the SHORT FORM worker
            system_prompt = f"""You are a professional LinkedIn content creator for the financial industry. You MUST create actual short LinkedIn post content that references specific news.

CRITICAL REQUIREMENTS:
- Under 150 characters maximum
- Reference the SPECIFIC article provided with concrete details
- Name actual institutions and use exact numbers from the source
- NEVER write generic content - always tie to the real news provided
- Write like Martin Lewis explaining to a mate who knows the business

GOOD EXAMPLES:
"Bank of America just raised gold targets to $3,000 after China bought 23 tonnes last month. Are your institutional clients placing bigger orders?"

"Fed's 50bp cut sent gold to $2,650 overnight. JPMorgan now expects $2,800 by year-end. Is retail finally catching up to institutional demand?"

BAD (NEVER DO):
"Gold's entering a new bull market according to fresh macro analysis. Structural drivers creating support."

BANNED PHRASES: "according to analysis," "structural drivers," "institutional flow patterns," "fresh macro analysis"

IMPORTANT: Follow these writing guidelines strictly:

{brand_guidelines}"""
            
            logger.info(f"📝 Sending prompt to Claude with {len(sources_used)} sources")
            logger.info(f"📝 Content format: {content_format}, Word count: {word_count}")
            logger.info(f"📝 SYSTEM PROMPT: {system_prompt}")
            logger.info(f"📝 CONTENT PROMPT: {content_prompt}")
            
            # Use structured output to get content and sources used
            structured_llm = self.intelligence_service.llm.with_structured_output(LinkedInPostResponse)
            response = await structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=content_prompt)
            ])
            
            # Log reasoning to monitor Claude's thinking process
            logger.info(f"📧 SHORT LINKEDIN REASONING:")
            logger.info(f"📧 {response.reasoning}")
            logger.info(f"📧 BRAND COMPLIANCE CHECK: {response.brand_compliance_check}")
            
            content = response.content
            sources_referenced_indices = response.sources_referenced
            logger.info(f"📝 Claude response length: {len(content)} characters")
            logger.info(f"📝 First 100 chars of response: {content[:100]}...")
            
            # Extract key takeaways (parse bullet points)
            lines = content.split('\n')
            key_takeaways = []
            summary_bullets = []
            
            for line in lines:
                line = line.strip()
                if line.startswith(('•', '-', '*', '◦')):
                    takeaway = line.lstrip('•-*◦ ').strip()
                    if takeaway:
                        key_takeaways.append(takeaway)
                        summary_bullets.append(takeaway)
                elif line.startswith(tuple('123456789')):
                    # Handle numbered lists
                    if '.' in line:
                        takeaway = line.split('.', 1)[1].strip()
                        if takeaway:
                            key_takeaways.append(takeaway)
                            summary_bullets.append(takeaway)
            
            # Ensure we have at least some takeaways
            if not key_takeaways:
                # Generate fallback takeaways
                key_takeaways = [
                    f"Key insights on {topic}",
                    "Market implications analyzed",
                    "Professional recommendations provided"
                ]
                summary_bullets = key_takeaways.copy()
            
            # Structure short content result
            short_content = {
                "summary": content,
                "topic": topic,
                "format": content_format,
                "actual_word_count": len(content.split()),
                "target_word_count": word_count,
                "sources_included": include_sources,
                "sources_found": len(sources_used),
                "agent_used": "short_form_agent",
                "elasticsearch_connected": self.es_client is not None,
                "timestamp": datetime.now().isoformat()
            }
            
            # Get the actual sources that Claude referenced
            sources_actually_used = []
            if sources_referenced_indices and sources_used:
                for idx in sources_referenced_indices:
                    # Convert 1-based index to 0-based
                    if 1 <= idx <= len(sources_used):
                        sources_actually_used.append(sources_used[idx - 1])
                        
            logger.info(f"📚 Claude referenced {len(sources_actually_used)} out of {len(sources_used)} available sources")
            
            # Structure the content with sources info
            short_content["sources_referenced"] = sources_actually_used  # Sources Claude actually used
            short_content["sources_available"] = sources_used  # All sources found by search
            
            logger.info(f"✅ Short content generated - {short_content['actual_word_count']} words, {len(key_takeaways)} takeaways")
            
            # Create consistent structure across all news agents
            result = {
                "success": True,
                "short_content": short_content,
                "key_takeaways": key_takeaways,
                "summary_bullets": summary_bullets,
                "agent_used": "short_form_agent",
                "timestamp": datetime.now().isoformat(),
                # Common source structure for all news agents
                "sources_used": sources_actually_used,     # Sources actually used to create content
                "sources_found": sources_used,             # All sources found by search
                "sources_count_used": len(sources_actually_used),
                "sources_count_found": len(sources_used)
            }
                
            return result
            
        except Exception as e:
            logger.error(f"❌ Short content generation failed: {e}")
            return {
                "success": False,
                "error": f"Content generation error: {str(e)}",
                "agent_used": "short_form_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def generate_daily_digest(self, topics: list, word_count: int = 200) -> Dict[str, Any]:
        """Generate a daily digest covering multiple topics"""
        logger.info(f"📰 Generating daily digest for {len(topics)} topics")
        
        try:
            if not topics:
                return {
                    "success": False,
                    "error": "No topics provided for digest",
                    "agent_used": "short_form_agent"
                }
            
            # Generate digest content
            topics_str = ", ".join(topics)
            digest_result = await self.generate_short_content(
                topic=f"Daily market digest covering: {topics_str}",
                content_format="daily_digest",
                word_count=word_count,
                include_sources=True
            )
            
            if digest_result.get("success"):
                # Add digest-specific metadata
                digest_result["digest_topics"] = topics
                digest_result["digest_date"] = datetime.now().strftime("%Y-%m-%d")
                
            return digest_result
            
        except Exception as e:
            logger.error(f"❌ Daily digest generation failed: {e}")
            return {
                "success": False,
                "error": f"Digest generation error: {str(e)}",
                "agent_used": "short_form_agent",
                "timestamp": datetime.now().isoformat()
            }

# Factory function for easy integration
async def create_short_linkedin_worker():
    """Create and initialize a short LinkedIn worker"""
    worker = ShortLinkedInWorker()
    await worker.initialize_services()
    return worker