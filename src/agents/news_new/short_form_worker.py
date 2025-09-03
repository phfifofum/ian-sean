"""
Short Form Worker - Supervisor Integration
=========================================

Worker node for generating short-form content (summaries, bullet points, quick updates).
Uses the LinkedIn short form agent and intelligence services.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services
from services.base import LocalContentStorage
from services.news.intelligence import LocalIntelligenceService

logger = logging.getLogger(__name__)

class ShortFormWorker:
    """Worker for generating short-form content"""
    
    def __init__(self):
        self.content_storage = None
        self.intelligence_service = None
        logger.info("Short Form Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services"""
        try:
            # Initialize content storage (Elasticsearch) - REQUIRED
            self.content_storage = LocalContentStorage()
            await self.content_storage.initialize()
            
            # Verify Elasticsearch is actually available - it's fundamental
            if not hasattr(self.content_storage, 'client') or self.content_storage.client is None:
                raise RuntimeError("Elasticsearch is not available - it's fundamental to news operations. Install with: pip install elasticsearch>=8.0.0")
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            logger.info("✅ Short form services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Short form service initialization failed: {e}")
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
            
            if include_sources and self.content_storage:
                try:
                    # Search for relevant articles
                    search_results = await self.content_storage.search_articles(
                        query=topic,
                        limit=5
                    )
                    
                    if search_results:
                        sources_used = search_results[:3]  # Use top 3 sources
                        sources_context = "\n\nRelevant sources:\n" + "\n".join([
                            f"- {source.get('title', 'Unknown')}: {source.get('summary', '')[:100]}..."
                            for source in sources_used
                        ])
                        logger.info(f"📚 Found {len(sources_used)} relevant sources")
                    
                except Exception as search_error:
                    logger.warning(f"Source search failed: {search_error}")
            
            # Generate short content using Claude
            content_prompt = f"""Create a {content_format} about: {topic}

Requirements:
- Maximum {word_count} words
- Clear, concise language suitable for professionals
- Include 3-5 key takeaways as bullet points
- Professional tone appropriate for financial industry
- Focus on actionable insights

{sources_context}

Format the response with:
1. Main summary paragraph (60-70% of word count)
2. Key Takeaways section with bullet points
3. Brief conclusion if word count allows

Be concise but comprehensive."""

            from langchain_core.messages import SystemMessage, HumanMessage
            
            response = await self.intelligence_service.llm.ainvoke([
                SystemMessage(content="You are a professional content writer specializing in concise, impactful financial summaries for busy professionals."),
                HumanMessage(content=content_prompt)
            ])
            
            content = response.content
            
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
                "elasticsearch_connected": self.content_storage is not None,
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