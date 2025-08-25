"""
Prompt Suggestion Agent
Analyzes latest articles from all acquisition channels to generate relevant search prompts
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel, Field

from services.base import LocalContentStorage
from services.news.intelligence import LocalIntelligenceService
from utils.elasticsearch_search import ElasticsearchSearch

logger = logging.getLogger(__name__)

class PromptSuggestion(BaseModel):
    """Schema for prompt suggestions"""
    prompt: str = Field(description="Suggested search prompt for users")
    category: str = Field(description="Category of the prompt (trending, breaking, analysis, etc.)")
    relevance_score: float = Field(description="Relevance score 0-1 based on article recency and importance")
    source_channel: str = Field(description="Which acquisition channel this came from")
    article_count: int = Field(description="Number of related articles found")
    
class PromptSuggestionAnalysis(BaseModel):
    """Schema for LLM analysis of articles to generate prompts"""
    trending_topics: List[str] = Field(description="Top 5 trending topics from recent articles")
    breaking_news_keywords: List[str] = Field(description="Keywords from breaking or urgent news")
    market_focus_areas: List[str] = Field(description="Financial market areas getting attention")
    suggested_prompts: List[Dict[str, Any]] = Field(description="5-7 suggested search prompts with categories")
    channel_insights: Dict[str, str] = Field(description="Insights about each acquisition channel's content")

class PromptSuggestionAgent:
    """
    Agent that generates dynamic prompt suggestions based on latest articles
    """
    
    def __init__(self, intelligence_service: LocalIntelligenceService = None):
        self.intelligence_service = intelligence_service or LocalIntelligenceService()
        logger.info("PromptSuggestionAgent initialized")
    
    async def generate_prompt_suggestions(self, max_suggestions: int = 6) -> List[PromptSuggestion]:
        """
        Generate prompt suggestions based on latest articles from all channels
        
        Args:
            max_suggestions: Maximum number of prompt suggestions to return
            
        Returns:
            List of PromptSuggestion objects
        """
        try:
            logger.info("🎯 Generating dynamic prompt suggestions from latest articles...")
            
            # Get latest articles from each channel
            channel_articles = await self._get_latest_articles_by_channel()
            
            if not any(channel_articles.values()):
                logger.warning("No recent articles found, returning default prompts")
                return self._get_default_prompts()
            
            # Analyze articles with Claude to generate prompts
            analysis_text = self._prepare_analysis_text(channel_articles)
            prompt_analysis = await self._analyze_articles_for_prompts(analysis_text)
            
            # Convert to PromptSuggestion objects
            suggestions = self._convert_to_prompt_suggestions(prompt_analysis, channel_articles)
            
            # Limit and sort by relevance
            suggestions = sorted(suggestions, key=lambda x: x.relevance_score, reverse=True)[:max_suggestions]
            
            logger.info(f"✅ Generated {len(suggestions)} dynamic prompt suggestions")
            return suggestions
            
        except Exception as e:
            logger.error(f"❌ Error generating prompt suggestions: {e}")
            return self._get_default_prompts()
    
    async def _get_latest_articles_by_channel(self) -> Dict[str, List[Dict]]:
        """Get latest 3 articles from each acquisition channel"""
        channel_articles = {
            "rss_feeds": [],
            "website_crawler": [],
            "metal_daily": []
        }
        
        try:
            es_search = ElasticsearchSearch()
            
            # Get articles from last 7 days, grouped by source type
            cutoff_date = datetime.now() - timedelta(days=7)
            
            # Search with source filtering
            rss_articles = await es_search.search_articles({
                "q": "",
                "limit": 50,
                "source_filter": ["bbc.com", "techcrunch.com", "reuters.com"]  # RSS sources
            })
            
            website_articles = await es_search.search_articles({
                "q": "",
                "limit": 50,
                "source_filter": ["finance.yahoo.com", "bloomberg.com", "cmegroup.com"]  # Website sources
            })
            
            metal_daily_articles = await es_search.search_articles({
                "q": "",
                "limit": 50,
                "source_filter": ["metalsdaily.com"]  # Metal Daily source
            })
            
            await es_search.close()
            
            # Get latest 3 from each channel
            channel_articles["rss_feeds"] = rss_articles[:3] if rss_articles else []
            channel_articles["website_crawler"] = website_articles[:3] if website_articles else []
            channel_articles["metal_daily"] = metal_daily_articles[:3] if metal_daily_articles else []
            
            # If Metal Daily is empty, look for articles with metalsdaily references
            if not channel_articles["metal_daily"]:
                es_search = ElasticsearchSearch()
                metal_referenced = await es_search.search_articles({
                    "q": "gold OR silver OR metals OR precious",
                    "limit": 3
                })
                await es_search.close()
                channel_articles["metal_daily"] = metal_referenced[:3] if metal_referenced else []
            
            logger.info(f"📊 Articles by channel: RSS({len(channel_articles['rss_feeds'])}), "
                       f"Website({len(channel_articles['website_crawler'])}), "
                       f"Metal Daily({len(channel_articles['metal_daily'])})")
            
            return channel_articles
            
        except Exception as e:
            logger.error(f"Error fetching articles by channel: {e}")
            return channel_articles
    
    def _prepare_analysis_text(self, channel_articles: Dict[str, List[Dict]]) -> str:
        """Prepare text for Claude analysis"""
        analysis_text = "Recent articles from acquisition channels:\n\n"
        
        for channel, articles in channel_articles.items():
            if articles:
                analysis_text += f"=== {channel.upper().replace('_', ' ')} CHANNEL ===\n"
                for i, article in enumerate(articles, 1):
                    title = article.get('title', 'No title')
                    summary = article.get('summary', '')
                    entities = article.get('key_entities', [])
                    topics = article.get('key_topics', [])
                    
                    analysis_text += f"{i}. {title}\n"
                    if summary:
                        analysis_text += f"   Summary: {summary[:200]}...\n"
                    if entities:
                        analysis_text += f"   Entities: {', '.join(entities[:5])}\n"
                    if topics:
                        analysis_text += f"   Topics: {', '.join(topics[:3])}\n"
                    analysis_text += "\n"
                analysis_text += "\n"
        
        return analysis_text
    
    async def _analyze_articles_for_prompts(self, analysis_text: str) -> PromptSuggestionAnalysis:
        """Use Claude to analyze articles and generate prompt suggestions"""
        
        system_prompt = """You are a news intelligence analyst tasked with creating engaging search prompts for users based on recent articles. 

Analyze the provided articles and generate 5-7 search prompt suggestions that would help users explore the most interesting and relevant topics.

Focus on:
- Trending topics and breaking news
- Financial market developments  
- Geopolitical events affecting markets
- Technology and business developments
- Precious metals and commodity insights

Create prompts that are:
- Specific enough to return relevant results
- Engaging and likely to interest financial professionals
- Cover different categories (trending, analysis, breaking, market focus)
- 3-8 words long for optimal searchability

Categories to use:
- "trending" - Hot topics getting attention
- "breaking" - Recent urgent developments  
- "analysis" - Deep dive investigation topics
- "market_focus" - Specific market/sector analysis
- "geopolitical" - International relations affecting markets
- "technology" - Tech developments and innovations"""

        user_prompt = f"""Based on these recent articles from our acquisition channels:

{analysis_text}

Please analyze the content and provide suggestions for search prompts that would be most valuable to our users right now."""

        try:
            response = await self.intelligence_service.llm.with_structured_output(
                PromptSuggestionAnalysis
            ).ainvoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ])
            
            return response
            
        except Exception as e:
            logger.error(f"Error in Claude analysis: {e}")
            # Return fallback analysis
            return PromptSuggestionAnalysis(
                trending_topics=["gold prices", "market volatility", "central bank policy"],
                breaking_news_keywords=["breaking", "urgent", "alert"],
                market_focus_areas=["precious metals", "energy", "technology"],
                suggested_prompts=[
                    {"prompt": "gold price trends", "category": "market_focus"},
                    {"prompt": "breaking financial news", "category": "breaking"},
                    {"prompt": "central bank decisions", "category": "analysis"}
                ],
                channel_insights={
                    "rss_feeds": "General news coverage",
                    "website_crawler": "Financial market focus",
                    "metal_daily": "Precious metals specialization"
                }
            )
    
    def _convert_to_prompt_suggestions(self, analysis: PromptSuggestionAnalysis, 
                                     channel_articles: Dict[str, List[Dict]]) -> List[PromptSuggestion]:
        """Convert analysis results to PromptSuggestion objects"""
        suggestions = []
        
        # Determine which channel has the most recent activity
        channel_recency = {}
        for channel, articles in channel_articles.items():
            if articles:
                # Use number of articles as a simple recency metric
                channel_recency[channel] = len(articles)
        
        for prompt_data in analysis.suggested_prompts:
            # Determine source channel based on prompt content
            source_channel = self._determine_source_channel(prompt_data.get("prompt", ""), channel_recency)
            
            # Calculate relevance score based on category and channel activity
            relevance_score = self._calculate_relevance_score(
                prompt_data.get("category", "trending"),
                source_channel,
                channel_recency
            )
            
            # Estimate article count (simplified)
            article_count = sum(len(articles) for articles in channel_articles.values())
            
            suggestion = PromptSuggestion(
                prompt=prompt_data.get("prompt", ""),
                category=prompt_data.get("category", "trending"),
                relevance_score=relevance_score,
                source_channel=source_channel,
                article_count=max(1, article_count // 3)  # Rough estimate
            )
            
            suggestions.append(suggestion)
        
        return suggestions
    
    def _determine_source_channel(self, prompt: str, channel_recency: Dict[str, int]) -> str:
        """Determine which channel is most relevant for a prompt"""
        prompt_lower = prompt.lower()
        
        # Keywords that suggest Metal Daily
        if any(word in prompt_lower for word in ["gold", "silver", "metals", "precious", "commodity"]):
            return "metal_daily"
        
        # Keywords that suggest Website Crawler (financial sites)
        if any(word in prompt_lower for word in ["market", "trading", "finance", "stock", "bond"]):
            return "website_crawler"
        
        # Default to RSS feeds or channel with most activity
        if channel_recency:
            return max(channel_recency, key=channel_recency.get)
        
        return "rss_feeds"
    
    def _calculate_relevance_score(self, category: str, source_channel: str, 
                                 channel_recency: Dict[str, int]) -> float:
        """Calculate relevance score based on category and channel activity"""
        base_scores = {
            "breaking": 0.95,
            "trending": 0.85,
            "analysis": 0.75,
            "market_focus": 0.80,
            "geopolitical": 0.70,
            "technology": 0.65
        }
        
        base_score = base_scores.get(category, 0.60)
        
        # Boost score if the channel has recent activity
        if source_channel in channel_recency and channel_recency[source_channel] > 0:
            base_score += 0.1
        
        return min(0.99, base_score)  # Cap at 0.99
    
    def _get_default_prompts(self) -> List[PromptSuggestion]:
        """Return default prompts when no recent articles available"""
        return [
            PromptSuggestion(
                prompt="gold price analysis",
                category="market_focus",
                relevance_score=0.75,
                source_channel="metal_daily",
                article_count=1
            ),
            PromptSuggestion(
                prompt="breaking financial news",
                category="breaking",
                relevance_score=0.85,
                source_channel="rss_feeds",
                article_count=1
            ),
            PromptSuggestion(
                prompt="central bank policy",
                category="analysis",
                relevance_score=0.70,
                source_channel="website_crawler",
                article_count=1
            ),
            PromptSuggestion(
                prompt="market volatility trends",
                category="trending",
                relevance_score=0.80,
                source_channel="website_crawler",
                article_count=1
            )
        ]

# Convenience function
async def get_dynamic_prompts(max_suggestions: int = 6) -> List[PromptSuggestion]:
    """
    Convenience function to get dynamic prompt suggestions
    
    Args:
        max_suggestions: Maximum number of suggestions to return
        
    Returns:
        List of PromptSuggestion objects
    """
    agent = PromptSuggestionAgent()
    return await agent.generate_prompt_suggestions(max_suggestions)