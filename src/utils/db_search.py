"""
Search Utility
Centralized search functionality with enhanced filtering and intelligent query processing
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class SearchUtil:
    """
    Centralized search utility with enhanced filtering and intelligent query processing
    Provides consistent search functionality for agents, UI, and direct API usage
    """
    
    def __init__(self, content_storage, intelligence_service=None):
        self.content_storage = content_storage
        self.intelligence_service = intelligence_service
        logger.info("Search Utility initialized")
    
    async def db_search(
        self, 
        query: str, 
        agent_type: str = "comprehensive",
        days_back: Optional[int] = None,
        hours_back: Optional[int] = None,
        limit: int = 20,
        search_mode: str = "term",
        sort_by: str = "relevance",
        sentiment_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
        topics_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Enhanced database search with intelligent filtering
        
        Args:
            query: Search query
            agent_type: Type of agent requesting search
            days_back: Filter articles from last N days
            hours_back: Filter articles from last N hours
            limit: Maximum number of results
            search_mode: Search mode (term, semantic, topics, sentiment)
            sort_by: Sort criteria (relevance, date, quality)
            sentiment_filter: Filter by sentiment (positive, negative, neutral)
            source_filter: Filter by source domain
            topics_filter: Filter by topics (comma-separated)
            
        Returns:
            Dictionary with search results and metadata
        """
        try:
            logger.info(f"Database search: {agent_type} requesting search for '{query}'")
            
            # Set agent-specific defaults
            search_params = self._get_agent_search_defaults(agent_type, query, limit)
            
            # Override with provided parameters
            if days_back is not None:
                search_params["days_back"] = days_back
            if hours_back is not None:
                search_params["hours_back"] = hours_back
            if search_mode != "term":
                search_params["search_mode"] = search_mode
            if sort_by != "relevance":
                search_params["sort_by"] = sort_by
            if sentiment_filter:
                search_params["sentiment_filter"] = sentiment_filter
            if source_filter:
                search_params["source_filter"] = source_filter
            if topics_filter:
                search_params["topics"] = topics_filter
            
            # Enhance query with intelligent processing
            enhanced_params = await self._enhance_search_params(search_params)
            
            # Perform the search
            articles = await self.content_storage.search_articles(enhanced_params)
            
            # Post-process results for agent type
            processed_results = self._process_results_for_agent(articles, agent_type, query)
            
            return {
                "success": True,
                "query": query,
                "agent_type": agent_type,
                "articles": processed_results,
                "search_params": enhanced_params,
                "total_found": len(processed_results),
                "search_summary": self._generate_search_summary(enhanced_params, len(processed_results))
            }
            
        except Exception as e:
            logger.error(f"Agent search failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "search_type": agent_type,
                "articles": [],
                "suggestion": "Try a broader search term or adjust the time range"
            }
    
    def _get_agent_search_defaults(self, agent_type: str, query: str, limit: int) -> Dict[str, Any]:
        """Get default search parameters optimized for each agent type"""
        base_params = {
            "q": query,
            "limit": limit,
            "search_mode": "term",
            "sort_by": "relevance"
        }
        
        if agent_type == "comprehensive":
            # Comprehensive news wants broad, recent coverage
            base_params.update({
                "days_back": 7,  # Look back a week for comprehensive view
                "limit": min(limit, 25),  # More articles for comprehensive analysis
                "sort_by": "relevance"
            })
            
        elif agent_type == "linkedin_short":
            # Short-form LinkedIn wants recent, high-impact content
            base_params.update({
                "days_back": 2,  # Very recent for social media relevance
                "limit": min(limit, 5),  # Fewer articles, focus on best
                "sort_by": "relevance"
            })
            
        elif agent_type == "linkedin_long":
            # Long-form LinkedIn wants comprehensive, quality content
            base_params.update({
                "days_back": 14,  # Longer timeframe for thought leadership
                "limit": min(limit, 15),  # More articles for comprehensive analysis
                "sort_by": "quality"  # Quality over recency for thought leadership
            })
            
        return base_params
    
    async def _enhance_search_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance search parameters with intelligent query processing"""
        enhanced = params.copy()
        query = params.get("q", "")
        query_lower = query.lower()
        
        # Auto-detect time filters from natural language
        if not params.get("days_back") and not params.get("hours_back"):
            if any(phrase in query_lower for phrase in ["last 2 days", "past 2 days", "2 days"]):
                enhanced["days_back"] = 2
            elif any(phrase in query_lower for phrase in ["last week", "past week", "7 days"]):
                enhanced["days_back"] = 7
            elif any(phrase in query_lower for phrase in ["today", "24 hours", "last day"]):
                enhanced["hours_back"] = 24
            elif any(phrase in query_lower for phrase in ["this month", "30 days"]):
                enhanced["days_back"] = 30
        
        # Auto-detect sentiment filters
        if not params.get("sentiment_filter"):
            if any(phrase in query_lower for phrase in ["positive", "good news", "bullish", "surge", "gains"]):
                enhanced["sentiment_filter"] = "positive"
            elif any(phrase in query_lower for phrase in ["negative", "bad news", "bearish", "concerns", "crash", "decline"]):
                enhanced["sentiment_filter"] = "negative"
        
        # Auto-detect search mode based on query structure
        if not params.get("search_mode") or params.get("search_mode") == "term":
            if any(phrase in query_lower for phrase in ["topics about", "themes on", "categories"]):
                enhanced["search_mode"] = "topics"
            elif any(phrase in query_lower for phrase in ["similar to", "like", "related to"]):
                enhanced["search_mode"] = "semantic"
        
        # Use intelligence service to further enhance query if available
        if self.intelligence_service and hasattr(self.intelligence_service, 'interpret_query'):
            try:
                query_analysis = await self.intelligence_service.interpret_query(query)
                
                # Extract additional insights from LLM query analysis
                if query_analysis.get('time_range'):
                    time_range = query_analysis['time_range']
                    if 'days' in time_range and not enhanced.get('days_back'):
                        import re
                        days_match = re.search(r'(\d+)\s*days?', time_range)
                        if days_match:
                            enhanced["days_back"] = int(days_match.group(1))
                
                if query_analysis.get('entities') and not enhanced.get('topics'):
                    entities = query_analysis['entities'][:3]  # Top 3 entities
                    enhanced["topics"] = ','.join(entities)
                    
            except Exception as e:
                logger.debug(f"Query enhancement failed: {e}")
        
        return enhanced
    
    def _process_results_for_agent(self, articles: List[Dict], agent_type: str, query: str) -> List[Dict]:
        """Post-process search results based on agent type requirements"""
        if not articles:
            return []
        
        processed = []
        
        for article in articles:
            # Create standardized article format
            processed_article = {
                "id": article.get("id", ""),
                "title": article.get("title", "Unknown Title"),
                "summary": article.get("summary", ""),
                "content": article.get("content", ""),
                "url": article.get("url", ""),
                "source": article.get("source", "Unknown Source"),
                "published_date": article.get("published_date", article.get("created_at", "")),
                "topics": article.get("topics", []),
                "sentiment": article.get("sentiment", 0.0),
                "content_quality": article.get("content_quality", 50),
                "credibility_score": article.get("credibility_score", 50),
                "llm_analysis": article.get("llm_analysis", {}),
                "relevance_score": article.get("_score", 0)  # Elasticsearch score
            }
            
            # Add agent-specific enhancements
            if agent_type == "linkedin_short":
                # Add social media optimization data
                processed_article.update({
                    "engagement_potential": self._calculate_engagement_potential(processed_article),
                    "hashtag_suggestions": self._suggest_hashtags(processed_article),
                    "posting_time_recommendations": ["9:00 AM", "12:00 PM", "3:00 PM"]
                })
                
            elif agent_type == "linkedin_long":
                # Add thought leadership optimization data
                processed_article.update({
                    "thought_leadership_potential": self._calculate_thought_leadership_potential(processed_article),
                    "key_insights": self._extract_key_insights(processed_article),
                    "target_audiences": self._determine_target_audiences(processed_article)
                })
                
            elif agent_type == "comprehensive":
                # Add comprehensive reporting data
                processed_article.update({
                    "story_importance": self._classify_story_importance(processed_article),
                    "cross_references": self._find_cross_references(processed_article, articles),
                    "timeline_position": self._determine_timeline_position(processed_article)
                })
            
            processed.append(processed_article)
        
        # Sort based on agent preferences
        if agent_type == "linkedin_short":
            # Sort by engagement potential and recency
            processed.sort(key=lambda x: (x.get("engagement_potential", 0), x.get("relevance_score", 0)), reverse=True)
        elif agent_type == "linkedin_long":
            # Sort by thought leadership potential and quality
            processed.sort(key=lambda x: (x.get("thought_leadership_potential", 0), x.get("content_quality", 0)), reverse=True)
        elif agent_type == "comprehensive":
            # Sort by story importance and relevance
            processed.sort(key=lambda x: (x.get("story_importance", 0), x.get("relevance_score", 0)), reverse=True)
        
        return processed
    
    def _calculate_engagement_potential(self, article: Dict) -> int:
        """Calculate engagement potential for LinkedIn short-form content"""
        score = 5  # Base score
        
        sentiment = article.get("sentiment", 0.0)
        if abs(sentiment) > 0.3:  # Strong sentiment drives engagement
            score += 2
        
        topics = article.get("topics", [])
        high_engagement_topics = ["bitcoin", "gold", "fed", "inflation", "market", "stocks"]
        if any(topic.lower() in str(topics).lower() for topic in high_engagement_topics):
            score += 2
        
        quality = article.get("content_quality", 50)
        if quality > 80:
            score += 1
        
        return min(10, score)
    
    def _suggest_hashtags(self, article: Dict) -> List[str]:
        """Suggest relevant hashtags for LinkedIn posts"""
        hashtags = []
        topics = article.get("topics", [])
        
        # Map topics to LinkedIn hashtags
        topic_mapping = {
            "bitcoin": "#Bitcoin #Cryptocurrency #DigitalAssets",
            "gold": "#Gold #PreciousMetals #Investing", 
            "fed": "#FederalReserve #MonetaryPolicy #Economics",
            "inflation": "#Inflation #Economy #Finance",
            "market": "#Markets #Trading #Finance"
        }
        
        for topic in topics[:3]:  # Limit to top 3 topics
            topic_lower = topic.lower()
            for key, tags in topic_mapping.items():
                if key in topic_lower:
                    hashtags.extend(tags.split())
                    break
        
        # Add general finance hashtags if no specific ones found
        if not hashtags:
            hashtags = ["#Finance", "#Markets", "#Business", "#Investment"]
        
        return list(set(hashtags))[:5]  # Limit to 5 unique hashtags
    
    def _calculate_thought_leadership_potential(self, article: Dict) -> int:
        """Calculate thought leadership potential for LinkedIn long-form content"""
        score = 5  # Base score
        
        quality = article.get("content_quality", 50)
        if quality > 85:
            score += 3
        elif quality > 70:
            score += 1
        
        credibility = article.get("credibility_score", 50)
        if credibility > 80:
            score += 2
        
        # Look for analytical/opinion content indicators
        content = article.get("content", "").lower()
        if any(phrase in content for phrase in ["analysis", "outlook", "prediction", "forecast", "strategy"]):
            score += 1
        
        return min(10, score)
    
    def _extract_key_insights(self, article: Dict) -> List[str]:
        """Extract key insights for thought leadership content"""
        insights = []
        
        # Use LLM analysis if available
        llm_analysis = article.get("llm_analysis", {})
        if llm_analysis.get("key_points"):
            insights.extend(llm_analysis["key_points"][:3])
        
        # Fallback to topic-based insights
        if not insights:
            topics = article.get("topics", [])[:3]
            insights = [f"Market implications of {topic}" for topic in topics]
        
        return insights
    
    def _determine_target_audiences(self, article: Dict) -> List[str]:
        """Determine target audiences for LinkedIn content"""
        audiences = set()
        topics = article.get("topics", [])
        
        audience_mapping = {
            "cryptocurrency": ["Fintech Professionals", "Crypto Investors"],
            "gold": ["Wealth Managers", "Precious Metals Investors"], 
            "federal reserve": ["Economists", "Policy Analysts"],
            "markets": ["Financial Advisors", "Investment Professionals"]
        }
        
        for topic in topics:
            topic_lower = topic.lower()
            for key, audience_list in audience_mapping.items():
                if key in topic_lower:
                    audiences.update(audience_list)
        
        if not audiences:
            audiences = {"Finance Professionals", "Business Leaders"}
        
        return list(audiences)
    
    def _classify_story_importance(self, article: Dict) -> int:
        """Classify story importance for comprehensive news"""
        score = 5  # Base score
        
        # Recent articles are more important
        published_date = article.get("published_date", "")
        if published_date:
            try:
                from datetime import datetime, timedelta
                if isinstance(published_date, str):
                    # Try to parse the date
                    pub_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
                    if pub_date > datetime.now() - timedelta(days=1):
                        score += 3  # Breaking news
                    elif pub_date > datetime.now() - timedelta(days=3):
                        score += 2  # Recent news
            except:
                pass
        
        # High quality and credibility boost importance
        quality = article.get("content_quality", 50)
        credibility = article.get("credibility_score", 50)
        if quality > 80 and credibility > 80:
            score += 2
        
        # Strong sentiment indicates important developments
        sentiment = abs(article.get("sentiment", 0.0))
        if sentiment > 0.5:
            score += 1
        
        return min(10, score)
    
    def _find_cross_references(self, article: Dict, all_articles: List[Dict]) -> List[str]:
        """Find cross-references between articles"""
        references = []
        article_topics = set(article.get("topics", []))
        
        for other_article in all_articles[:10]:  # Limit to first 10 for performance
            if other_article.get("id") == article.get("id"):
                continue
                
            other_topics = set(other_article.get("topics", []))
            common_topics = article_topics.intersection(other_topics)
            
            if len(common_topics) >= 2:  # At least 2 topics in common
                references.append(other_article.get("title", "Related Article"))
        
        return references[:3]  # Limit to 3 cross-references
    
    def _determine_timeline_position(self, article: Dict) -> str:
        """Determine where article fits in timeline"""
        published_date = article.get("published_date", "")
        if not published_date:
            return "historical"
        
        try:
            from datetime import datetime, timedelta
            if isinstance(published_date, str):
                pub_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
                now = datetime.now()
                
                if pub_date > now - timedelta(hours=6):
                    return "breaking"
                elif pub_date > now - timedelta(days=1):
                    return "recent"
                elif pub_date > now - timedelta(days=7):
                    return "current"
                else:
                    return "background"
        except:
            pass
        
        return "historical"
    
    def _generate_search_summary(self, params: Dict[str, Any], result_count: int) -> str:
        """Generate human-readable search summary"""
        query = params.get("q", "unknown")
        summary_parts = [f"Found {result_count} articles about '{query}'"]
        
        if params.get("days_back"):
            summary_parts.append(f"from last {params['days_back']} days")
        elif params.get("hours_back"):
            summary_parts.append(f"from last {params['hours_back']} hours")
        
        if params.get("sentiment_filter"):
            summary_parts.append(f"with {params['sentiment_filter']} sentiment")
        
        if params.get("source"):
            summary_parts.append(f"from {params['source']}")
        
        if params.get("topics"):
            topics = params['topics'].replace(',', ', ')
            summary_parts.append(f"covering topics: {topics}")
        
        return " ".join(summary_parts)

# Convenience function for quick database searches
async def db_search(content_storage, intelligence_service, query: str, search_type: str = "comprehensive", **kwargs) -> Dict[str, Any]:
    """
    Convenience function for database searches
    """
    search_util = SearchUtil(content_storage, intelligence_service)
    return await search_util.db_search(query, search_type, **kwargs)