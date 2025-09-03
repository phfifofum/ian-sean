"""
Short Form Worker - Supervisor Integration
=========================================

Worker node for generating short-form content (summaries, bullet points, quick updates).
Uses the LinkedIn short form agent and intelligence services.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services - following KYC agent pattern
from elasticsearch import AsyncElasticsearch
from services.news.intelligence import LocalIntelligenceService

logger = logging.getLogger(__name__)

class ShortFormWorker:
    """Worker for generating short-form content"""
    
    def __init__(self):
        self.es_client = None
        self.intelligence_service = None
        logger.info("Short Form Worker initialized")
    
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
        content_format: str = "short_summary",
        word_count: int = 150,
        include_sources: bool = False
    ) -> Dict[str, Any]:
        """
        Generate short-form content
        
        Args:
            topic: Content topic
            content_format: Format (short_summary, research_brief, etc.)
            word_count: Target word count
            include_sources: Whether to include source citations
            
        Returns:
            Structured result with short content and metadata
        """
        logger.info(f"📄 Generating {content_format} for topic: {topic}")
        logger.info(f"📝 Target length: {word_count} words")
        
        try:
            # Initialize services if not already done
            if not self.intelligence_service:
                await self.initialize_services()
            
            # Search for relevant articles if sources are needed
            sources_context = ""
            sources_used = []
            
            if include_sources and self.es_client:
                try:
                    # Search for relevant articles using direct Elasticsearch
                    search_body = {
                        "query": {
                            "multi_match": {
                                "query": topic,
                                "fields": ["title^2", "summary", "content"]
                            }
                        },
                        "size": 5,
                        "_source": ["title", "summary", "url", "source_domain"]
                    }
                    
                    search_results = await self.es_client.search(
                        index="bullion_articles",
                        body=search_body
                    )
                    
                    hits = search_results.get("hits", {}).get("hits", [])
                    if hits:
                        sources_used = [hit["_source"] for hit in hits[:3]]  # Use top 3 sources
                        sources_context = "\n\nRelevant sources:\n" + "\n".join([
                            f"- {source.get('title', 'Unknown')}: {source.get('summary', '')[:100]}..."
                            for source in sources_used
                        ])
                        logger.info(f"📚 Found {len(sources_used)} relevant sources")
                    
                except Exception as search_error:
                    logger.warning(f"Source search failed: {search_error}")
            
            # Generate short content using Claude - keep it simple and direct
            if content_format == "short_form":
                content_prompt = f"""Write a financial market tweet about: {topic}

Rules:
- Under 280 characters
- Professional tone
- No explanations
- No apologies  
- Generate actual tweet content
- Focus on market insights

{sources_context}

Tweet:"""
            else:
                content_prompt = f"""Create a LinkedIn article about: {topic}

Requirements:
- Approximately {word_count} words
- Professional tone for financial industry
- Include market insights and analysis
- Structure with clear paragraphs

{sources_context}

Write the complete article content."""

            from langchain_core.messages import SystemMessage, HumanMessage
            
            # Use a more forceful system prompt to prevent explanations
            if content_format == "short_form":
                system_prompt = "You are a professional financial Twitter account. You MUST create actual tweet content. Never explain why you can't do something. Always generate a real financial tweet under 280 characters, even if sources are limited. Focus on general market insights if specific data isn't available."
            else:
                system_prompt = "You are a professional financial content writer specializing in LinkedIn articles for financial professionals."
            
            logger.info(f"📝 Sending prompt to Claude with {len(sources_used)} sources")
            logger.info(f"📝 Content format: {content_format}, Word count: {word_count}")
            
            response = await self.intelligence_service.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=content_prompt)
            ])
            
            content = response.content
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
            
            # Add source details if used
            if sources_used:
                short_content["sources"] = sources_used
                short_content["source_titles"] = [source.get('title', 'Unknown') for source in sources_used]
            
            logger.info(f"✅ Short content generated - {short_content['actual_word_count']} words, {len(key_takeaways)} takeaways")
            
            return {
                "success": True,
                "short_content": short_content,
                "key_takeaways": key_takeaways,
                "summary_bullets": summary_bullets,
                "agent_used": "short_form_agent",
                "timestamp": datetime.now().isoformat()
            }
            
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
async def create_short_form_worker():
    """Create and initialize a short form worker"""
    worker = ShortFormWorker()
    await worker.initialize_services()
    return worker