"""
LinkedIn Short-Form Content Agent
Creates engaging, concise LinkedIn posts from financial news with professional tone
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from utils.query_parser import parse_news_query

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
            # Parse query into structured search parameters
            search_params = await parse_news_query(query, "linkedin_short")
            logger.info(f"🔍 Parsed query for LinkedIn short: {query} → {search_params.get('q', query)}")
            
            # Use centralized search utility
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            search_util = ElasticAndNeoSearch(
                content_storage, 
                self.intelligence_service, 
                elasticsearch_index="bullion_articles"  # Explicitly specify bullion articles index
            )
            search_result = await search_util.db_search(
                query=search_params.get("q", query),
                agent_type="linkedin_short",
                days_back=search_params.get("days_back", days_back),
                hours_back=search_params.get("hours_back"),
                limit=search_params.get("limit", 5),
                search_mode=search_params.get("search_mode", "term"),
                sort_by=search_params.get("sort_by", "relevance"),
                sentiment_filter=search_params.get("sentiment_filter"),
                source_filter=search_params.get("source_filter"),
                topics_filter=search_params.get("topics_filter")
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
Create a compelling LinkedIn post following the EXACT format from the examples below.

ARTICLE DATA:
- Title: {title}
- Summary: {summary[:200]}...
- Source: {source}
- Topics: {', '.join(topics[:3])}
- Sentiment: {sentiment}
- URL: {article_data.get('url', '')}

STYLE: {style}

{examples}

Requirements:
- Follow the EXACT format: Strong hook → Main point → 3 bullet points → "Read more here: [URL]" → Closing line
- Complete format is more important than character count - NEVER truncate mid-sentence or mid-URL
- Use "The only real [topic] advice/signal/truth you need:" or "MARKET UPDATE:" or "BULLION MARKET UPDATE:" as hooks
- 3 concise bullet points with key facts/data
- Replace [article_url] with the actual article URL (MUST include complete working URL)
- Include relevant hashtags using "hashtag#[topic]" format
- Strong closing line that ties to precious metals/finance theme
- Professional tone for financial audience
- Prioritize complete, readable content over strict character limits

Generate the LinkedIn post following this EXACT structure:
"""
            
            # Use the intelligence service's LLM directly (temporary fix)
            response = await self.intelligence_service.llm.ainvoke(prompt)
            
            post_content = response.content.strip()
            
            # Remove quotes if Claude wrapped the response in them
            if post_content.startswith('"') and post_content.endswith('"'):
                post_content = post_content[1:-1]
            
            # Debug logging to trace truncation
            logger.info(f"🔍 RAW LLM RESPONSE LENGTH: {len(post_content)}")
            logger.info(f"🔍 RAW LLM RESPONSE (first 200 chars): {post_content[:200]}")
            logger.info(f"🔍 RAW LLM RESPONSE (last 100 chars): {post_content[-100:] if len(post_content) > 100 else post_content}")
            logger.info(f"🔍 RAW LLM CONTAINS FULL URL: {'https://' in post_content and not post_content.endswith('...')}")
            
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
EXAMPLE INPUT: Gold prices surge 3% as inflation fears mount, reaching $2,150/oz amid Fed uncertainty
EXAMPLE OUTPUT: "The only real market signal you need:

Watch the gold price.

3 key moves happening right now:

• Gold hits $2,150/oz (+3% today)
• Inflation fears driving safe-haven demand  
• Fed uncertainty creating volatility

Read more here: [article_url]

Physical assets in uncertain times."

EXAMPLE INPUT: Federal Reserve signals potential rate cuts, markets rally on dovish tone
EXAMPLE OUTPUT: "The only real Fed guidance that matters:

Actions, not words.

Rate cut signals creating market moves:

• Markets rally on dovish Fed tone
• Bond yields dropping across the curve
• Dollar weakening against major currencies

Read more here: [article_url]

Policy shifts drive precious metals demand."
""",
            
            "thought_leader": """
EXAMPLE INPUT: Cryptocurrency adoption increases among institutional investors, BlackRock leads with new crypto ETFs
EXAMPLE OUTPUT: "The only real crypto advice you need:

Follow the institutional money.

3 moves that prove crypto is mainstream:

• BlackRock launches new crypto ETFs
• Pension funds allocating 5% to digital assets
• Major banks offering crypto custody services

Read more here: [article_url]

When institutions move, markets follow."

EXAMPLE INPUT: ESG investing shows mixed performance results, sustainability metrics under scrutiny
EXAMPLE OUTPUT: "The only real ESG truth:

Measure what matters.

Performance reality check:

• Mixed results challenge ESG assumptions
• Sustainability metrics need standardization
• Investors demanding better transparency

Read more here: [article_url]

Purpose and profit don't always align."
""",
            
            "data_driven": """
EXAMPLE INPUT: S&P 500 reaches new all-time high of 4,850 points, tech sector leads gains
EXAMPLE OUTPUT: "MARKET UPDATE:

S&P 500 breaks records again.

Key numbers driving the rally:

📊 New ATH: 4,850 (+2.3% vs last month)
📊 Tech sector: +15% gains leading charge  
📊 P/E ratio: 24.5x (stretched valuations)

Read more here: [article_url]

Data suggests momentum, but watch valuations."

EXAMPLE INPUT: Oil prices drop 5% following OPEC production increase, supply dynamics shift
EXAMPLE OUTPUT: "ENERGY UPDATE:

Oil prices take a hit.

OPEC+ moves changing the game:

📉 Oil down 5% today ($78.50/barrel)
📉 Production up 500k barrels/day
📉 Supply dynamics shifting globally

Read more here: [article_url]

hashtag#Oil hashtag#Energy supply chain impacts ahead."
""",
            
            "bullion_market": """
EXAMPLE INPUT: Gold prices surge amid Fed rate uncertainty, silver and platinum follow
EXAMPLE OUTPUT: "BULLION MARKET UPDATE:

Jackson Hole signals rate uncertainty.

Global scramble for resources accelerating:

— hashtag#Gold: $2,150/oz (+3% today)
— hashtag#Silver: Following gold higher  
— hashtag#Platinum: Supply concerns mounting

Read more here: [article_url]

Physical assets in uncertain times."

EXAMPLE INPUT: Central banks increase gold reserves, de-dollarization trend continues
EXAMPLE OUTPUT: "The only real monetary truth:

Central banks are buying gold.

De-dollarization moves gaining momentum:

— CB gold reserves up 15% this year
— BRICS nations leading the charge
— Dollar dominance being questioned

Read more here: [article_url]

Follow the smart money."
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
        logger.info(f"🔍 _clean_post_content INPUT LENGTH: {len(content)}")
        logger.info(f"🔍 _clean_post_content INPUT ENDS WITH: {content[-50:] if len(content) > 50 else content}")
        
        # Remove extra whitespace and ensure proper formatting
        cleaned = ' '.join(content.split())
        
        logger.info(f"🔍 _clean_post_content OUTPUT LENGTH: {len(cleaned)}")
        logger.info(f"🔍 _clean_post_content OUTPUT ENDS WITH: {cleaned[-50:] if len(cleaned) > 50 else cleaned}")
        
        # No forced truncation - let the LLM handle length naturally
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