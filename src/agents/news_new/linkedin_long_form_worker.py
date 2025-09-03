"""
LinkedIn Long Form Worker - Supervisor Integration
================================================

Worker node that integrates the existing LinkedInLongFormAgent with the supervisor architecture.
Connects to Elasticsearch DB for content search and generates professional LinkedIn content.
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Import existing services and agents
from services.base import LocalContentStorage
from services.news.intelligence import LocalIntelligenceService
from agents.news.linkedin_long_form_agent import LinkedInLongFormAgent

logger = logging.getLogger(__name__)

class LinkedInLongFormWorker:
    """Worker that wraps the existing LinkedInLongFormAgent for supervisor use"""
    
    def __init__(self):
        self.content_storage = None
        self.intelligence_service = None
        self.agent = None
        logger.info("LinkedIn Long Form Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services"""
        try:
            # Initialize content storage (Elasticsearch) - REQUIRED
            self.content_storage = LocalContentStorage()
            await self.content_storage.initialize()
            
            # Verify Elasticsearch is actually available - it's fundamental
            if not hasattr(self.content_storage, 'es') or self.content_storage.es is None:
                raise RuntimeError("Elasticsearch is not available - it's fundamental to news operations. Install with: pip install elasticsearch>=8.0.0")
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            # Create the LinkedIn agent
            self.agent = LinkedInLongFormAgent(
                intelligence_service=self.intelligence_service
            )
            
            logger.info("✅ LinkedIn services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ LinkedIn service initialization failed: {e}")
            raise
    
    async def generate_linkedin_content(
        self, 
        topic: str, 
        target_audience: str = "financial professionals",
        word_count: int = 400,
        tone: str = "professional",
        style: str = "thought_leadership"
    ) -> Dict[str, Any]:
        """
        Generate LinkedIn content using the existing agent
        
        Args:
            topic: Content topic
            target_audience: Target audience for content
            word_count: Target word count
            tone: Content tone
            style: Content style
            
        Returns:
            Structured result with LinkedIn content and metadata
        """
        logger.info(f"✍️ Generating LinkedIn content for topic: {topic}")
        logger.info(f"👥 Target audience: {target_audience}, Word count: {word_count}")
        
        try:
            # Initialize services if not already done
            if not self.agent:
                await self.initialize_services()
            
            # Generate LinkedIn article using existing agent
            content_result = await self.agent.generate_article_from_search(
                query=topic,
                content_storage=self.content_storage,
                theme=f"Professional insights on {topic}",
                style=style,
                days_back=7
            )
            
            if not content_result.get("success"):
                logger.error(f"❌ LinkedIn content generation failed: {content_result.get('error')}")
                return {
                    "success": False,
                    "error": content_result.get("error", "Unknown error"),
                    "agent_used": "linkedin_long_form_agent",
                    "timestamp": datetime.now().isoformat()
                }
            
            # Extract and structure the content
            article_content = content_result.get("article", {})
            
            # Structure LinkedIn content for supervisor
            linkedin_content = {
                "content": article_content.get("content", ""),  # Use 'content' key expected by test
                "post_content": article_content.get("content", ""),  # Keep both for compatibility
                "title": article_content.get("title", f"Professional Insights: {topic}"),
                "hook": article_content.get("hook", ""),
                "topic": topic,
                "target_audience": target_audience,  # Fix key name for test compatibility
                "audience": target_audience,
                "style": style,
                "tone": tone,
                "actual_word_count": len(article_content.get("content", "").split()),
                "target_word_count": word_count,
                "agent_used": "linkedin_long_form_agent",
                "elasticsearch_connected": True,
                "sources_used": len(content_result.get("sources", [])),
                "timestamp": datetime.now().isoformat()
            }
            
            # Generate hashtag suggestions based on topic
            hashtags = await self._generate_hashtags(topic)
            
            # Generate engagement strategy
            engagement_strategy = {
                "posting_time": "Tuesday-Thursday, 9-11 AM",
                "call_to_action": "What are your thoughts on this analysis? Share your perspective in the comments.",
                "engagement_hooks": [
                    "Ask for audience opinions",
                    "Share personal insights",
                    "Connect to current market events"
                ],
                "follow_up_content": f"Consider follow-up posts on related aspects of {topic}"
            }
            
            logger.info(f"✅ LinkedIn content generated - {linkedin_content['actual_word_count']} words")
            
            return {
                "success": True,
                "linkedin_content": linkedin_content,
                "hashtag_suggestions": hashtags,
                "engagement_strategy": engagement_strategy,
                "agent_used": "linkedin_long_form_agent",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ LinkedIn content generation failed: {e}")
            return {
                "success": False,
                "error": f"Content generation error: {str(e)}",
                "agent_used": "linkedin_long_form_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _generate_hashtags(self, topic: str) -> list:
        """Generate relevant hashtags for the topic"""
        try:
            # Use intelligence service to generate contextual hashtags
            hashtag_prompt = f"""Generate 8-10 relevant professional hashtags for a LinkedIn post about: {topic}

Focus on:
- Financial industry hashtags
- Professional networking hashtags  
- Topic-specific hashtags
- Engagement-driving hashtags

Return as a simple list of hashtags with # prefix."""

            from langchain_core.messages import HumanMessage
            response = await self.intelligence_service.llm.ainvoke([
                HumanMessage(content=hashtag_prompt)
            ])
            
            # Extract hashtags from response
            hashtags_text = response.content
            hashtags = [
                tag.strip() 
                for tag in hashtags_text.split('\n') 
                if tag.strip().startswith('#')
            ][:10]  # Limit to 10 hashtags
            
            # Fallback hashtags if generation fails
            if not hashtags:
                hashtags = [
                    "#Finance", "#Investment", "#PreciousMetals", 
                    "#MarketAnalysis", "#FinancialPlanning", "#LinkedIn",
                    "#ProfessionalInsights", "#MarketTrends"
                ]
            
            return hashtags
            
        except Exception as e:
            logger.warning(f"Hashtag generation failed: {e}")
            # Return default hashtags
            return [
                "#Finance", "#Investment", "#PreciousMetals",
                "#MarketAnalysis", "#LinkedIn", "#ProfessionalInsights"
            ]

# Factory function for easy integration
async def create_linkedin_long_form_worker():
    """Create and initialize a LinkedIn long form worker"""
    worker = LinkedInLongFormWorker()
    await worker.initialize_services()
    return worker