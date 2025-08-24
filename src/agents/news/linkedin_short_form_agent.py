"""
LinkedIn Short-Form Content Agent
Creates engaging, concise LinkedIn posts from financial news with professional tone
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

class LinkedInShortFormAgent:
    """
    Agent specialized in creating short-form LinkedIn content (under 300 characters)
    Optimized for engagement with financial professionals and business audiences
    """
    
    def __init__(self, intelligence_service):
        self.intelligence_service = intelligence_service
        logger.info("LinkedIn Short-Form Agent initialized")
    
    async def generate_short_post_from_search(self, query: str, content_storage, style: str = "professional", days_back: int = 2) -> Dict[str, Any]:
        """
        Generate LinkedIn short post from search query using enhanced search
        
        Args:
            query: Search query to find relevant articles
            content_storage: Storage service for article search
            style: Content style for the post
            days_back: Number of days to look back for articles
            
        Returns:
            Dictionary with post content and metadata
        """
        try:
            # Use centralized search utility
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            search_util = ElasticAndNeoSearch(
                content_storage, 
                self.intelligence_service, 
                graph_service=None,  # LinkedIn agents don't need graph for now
                elasticsearch_index="bullion_articles"  # Explicitly specify bullion articles index
            )
            search_result = await search_util.db_search(
                query=query,
                agent_type="linkedin_short",
                days_back=days_back,
                limit=5
            )
            
            if not search_result.get("success"):
                return {
                    "success": False,
                    "error": f"Search failed: {search_result.get('error', 'Unknown error')}",
                    "suggestion": search_result.get("suggestion", "Try a broader search term")
                }
            
            articles = search_result.get("articles", [])
            if not articles:
                return {
                    "success": False,
                    "error": f"No articles found for query: {query}",
                    "suggestion": "Try a broader search term or increase the days_back parameter"
                }
            
            # Use the top article for post generation
            top_article = articles[0]
            post_result = await self.generate_short_post(top_article, style)
            
            # Add search metadata
            if post_result.get("success"):
                post_result["search_summary"] = search_result.get("search_summary", "")
                post_result["articles_found"] = len(articles)
            
            return post_result
            
        except Exception as e:
            logger.error(f"Search-based post generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_short_post(self, article_data: Dict[str, Any], style: str = "professional") -> Dict[str, Any]:
        """
        Generate engaging short-form LinkedIn post from article data
        
        Args:
            article_data: Article content and metadata
            style: Content style - "professional", "thought_leader", "data_driven", "conversational"
            
        Returns:
            Dictionary with post content, hashtags, and metadata
        """
        try:
            # Extract key information
            title = article_data.get('title', 'Financial Update')
            summary = article_data.get('summary', '')
            source = article_data.get('source', 'Financial News')
            topics = article_data.get('topics', [])
            sentiment = article_data.get('sentiment', 0.0)
            
            # Create style-specific prompt with one-shot examples
            examples = self._get_style_examples(style)
            
            prompt = f"""
Create a compelling LinkedIn short-form post (under 280 characters) from this financial news article.

ARTICLE DATA:
- Title: {title}
- Summary: {summary[:200]}...
- Source: {source}
- Topics: {', '.join(topics[:3])}
- Sentiment: {sentiment}

STYLE: {style}

{examples}

Requirements:
- Under 280 characters total
- Professional tone appropriate for LinkedIn
- Include 1-2 relevant financial hashtags
- Focus on key insight or market implication
- End with engaging question or call-to-action
- No clickbait language

Generate the LinkedIn post:
"""
            
            # Use the intelligence service's LLM directly (temporary fix)
            response = await self.intelligence_service.llm.ainvoke(prompt)
            
            post_content = response.content.strip()
            
            # Extract hashtags and clean content
            hashtags = self._extract_hashtags(post_content)
            clean_content = self._clean_post_content(post_content)
            
            return {
                "success": True,
                "post_content": clean_content,
                "hashtags": hashtags,
                "character_count": len(clean_content),
                "style": style,
                "source_article": {
                    "title": title,
                    "source": source,
                    "url": article_data.get('url', '')
                },
                "engagement_score": self._calculate_engagement_score(clean_content, topics, sentiment),
                "best_posting_times": ["9:00 AM", "12:00 PM", "3:00 PM"],  # Business hours
                "target_audience": self._determine_target_audience(topics)
            }
            
        except Exception as e:
            logger.error(f"Short-form post generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "fallback_post": f"Breaking: {title[:180]}... What are your thoughts? #Finance #Markets"
            }
    
    def _get_style_examples(self, style: str) -> str:
        """Get one-shot examples for different LinkedIn styles"""
        examples = {
            "professional": """
EXAMPLE INPUT: Gold prices surge 3% as inflation fears mount, reaching $2,150/oz
EXAMPLE OUTPUT: "Gold hits $2,150/oz as inflation concerns drive safe-haven demand 📈 Central bank policies remain under scrutiny. How are you positioning your portfolio? #Gold #Inflation"

EXAMPLE INPUT: Federal Reserve signals potential rate cuts in Q4 2024
EXAMPLE OUTPUT: "Fed hints at Q4 rate cuts - markets rally on dovish signals 🏦 Economic data will be crucial in coming months. What's your rate outlook? #FederalReserve #InterestRates"
""",
            
            "thought_leader": """
EXAMPLE INPUT: Cryptocurrency adoption increases among institutional investors
EXAMPLE OUTPUT: "Institutional crypto adoption isn't just a trend—it's a paradigm shift 🌐 Traditional finance is embracing digital assets faster than ever. The question isn't if, but when will your organization adapt? #Crypto #DigitalAssets"

EXAMPLE INPUT: ESG investing shows mixed performance results in 2024
EXAMPLE OUTPUT: "ESG performance data reveals a critical truth: purpose and profit aren't always aligned 📊 Smart investors are looking beyond the hype. How do you balance values with returns? #ESG #SustainableInvesting"
""",
            
            "data_driven": """
EXAMPLE INPUT: S&P 500 reaches new all-time high of 4,850 points
EXAMPLE OUTPUT: "📊 S&P 500: New ATH at 4,850 (+2.3% vs last month) • Tech sector leading with 15% gains • P/E ratio now at 24.5x Data suggests momentum, but valuations stretched. Thoughts? #SP500 #Markets"

EXAMPLE INPUT: Oil prices drop 5% following OPEC production increase
EXAMPLE OUTPUT: "📉 Oil prices: -5% today following OPEC+ decision • Production up 500k barrels/day • Current: $78.50/barrel vs $82.75 last week Supply dynamics shifting. Impact on energy stocks? #Oil #Energy"
""",
            
            "conversational": """
EXAMPLE INPUT: Real estate market shows signs of cooling in major cities
EXAMPLE OUTPUT: "Just saw the latest housing data - things are definitely cooling off in major cities 🏠 Inventory up 20%, prices stabilizing. Anyone else seeing this in your market? #RealEstate #Housing"

EXAMPLE INPUT: Small business confidence index drops to lowest level this year
EXAMPLE OUTPUT: "Small business owners are feeling the pressure right now 😟 Confidence index at year-low. As someone who works with SMBs daily, I'm seeing it firsthand. How's your business holding up? #SmallBusiness"
"""
        }
        
        return examples.get(style, examples["professional"])
    
    def _extract_hashtags(self, content: str) -> List[str]:
        """Extract hashtags from post content"""
        import re
        hashtags = re.findall(r'#\w+', content)
        return hashtags
    
    def _clean_post_content(self, content: str) -> str:
        """Clean and format post content"""
        # Remove extra whitespace and ensure proper formatting
        cleaned = ' '.join(content.split())
        
        # Ensure it's under 280 characters
        if len(cleaned) > 280:
            cleaned = cleaned[:277] + "..."
            
        return cleaned
    
    def _calculate_engagement_score(self, content: str, topics: List[str], sentiment: float) -> int:
        """Calculate predicted engagement score (1-10)"""
        score = 5  # Base score
        
        # Positive sentiment boost
        if sentiment > 0.3:
            score += 1
        elif sentiment < -0.3:
            score += 0.5  # Negative news can also drive engagement
        
        # Topic relevance
        high_engagement_topics = ['bitcoin', 'fed', 'inflation', 'gold', 'stocks', 'recession']
        for topic in topics:
            if any(hot_topic in topic.lower() for hot_topic in high_engagement_topics):
                score += 0.5
        
        # Content features
        if '?' in content:  # Questions drive engagement
            score += 1
        if any(emoji in content for emoji in ['📈', '📉', '💰', '🚀', '⚠️']):
            score += 0.5
        if len(content) > 150:  # Not too short
            score += 0.5
            
        return min(10, max(1, int(score)))
    
    def _determine_target_audience(self, topics: List[str]) -> List[str]:
        """Determine target audience based on topics"""
        audiences = []
        
        topic_mapping = {
            'cryptocurrency': ['Crypto Enthusiasts', 'Tech Professionals', 'Fintech'],
            'gold': ['Precious Metals Investors', 'Wealth Managers', 'Traditional Investors'],
            'stocks': ['Equity Investors', 'Financial Advisors', 'Retail Traders'],
            'real estate': ['Real Estate Professionals', 'Property Investors', 'Mortgage Brokers'],
            'federal reserve': ['Economists', 'Fixed Income Professionals', 'Policy Analysts'],
            'energy': ['Energy Sector Professionals', 'Commodity Traders', 'ESG Investors']
        }
        
        for topic in topics[:3]:  # Check first 3 topics
            for key, audience_list in topic_mapping.items():
                if key in topic.lower():
                    audiences.extend(audience_list)
        
        if not audiences:
            audiences = ['Finance Professionals', 'Business Leaders', 'Investors']
            
        return list(set(audiences))  # Remove duplicates

    async def generate_batch_posts(self, articles: List[Dict[str, Any]], max_posts: int = 5) -> List[Dict[str, Any]]:
        """
        Generate multiple short-form posts from a list of articles
        
        Args:
            articles: List of article data dictionaries
            max_posts: Maximum number of posts to generate
            
        Returns:
            List of generated post dictionaries
        """
        posts = []
        styles = ["professional", "thought_leader", "data_driven", "conversational"]
        
        for i, article in enumerate(articles[:max_posts]):
            style = styles[i % len(styles)]  # Rotate through styles
            post = await self.generate_short_post(article, style)
            if post.get("success"):
                posts.append(post)
            
        return posts

# Convenience function for quick post generation
async def create_short_linkedin_post(intelligence_service, article_data: Dict[str, Any], style: str = "professional") -> Dict[str, Any]:
    """
    Convenience function for generating LinkedIn short-form posts
    """
    agent = LinkedInShortFormAgent(intelligence_service)
    return await agent.generate_short_post(article_data, style)