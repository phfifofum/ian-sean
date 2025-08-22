"""
LinkedIn Long-Form Content Agent
Creates comprehensive LinkedIn articles and thought leadership content from financial news
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

class LinkedInLongFormAgent:
    """
    Agent specialized in creating long-form LinkedIn content (articles, thought leadership posts)
    Designed for establishing expertise and driving deeper professional conversations
    """
    
    def __init__(self, intelligence_service):
        self.intelligence_service = intelligence_service
        logger.info("LinkedIn Long-Form Agent initialized")
    
    async def generate_article_from_search(self, query: str, content_storage, theme: str = None, style: str = "thought_leadership", days_back: int = 7) -> Dict[str, Any]:
        """
        Generate LinkedIn article from search query using enhanced search
        
        Args:
            query: Search query to find relevant articles
            content_storage: Storage service for article search
            theme: Central theme for the article (auto-generated if not provided)
            style: Content style for the article
            days_back: Number of days to look back for articles
            
        Returns:
            Dictionary with article content and metadata
        """
        try:
            # Use centralized search utility
            from utils.db_search import SearchUtil
            
            search_util = SearchUtil(content_storage, self.intelligence_service)
            search_result = await search_util.db_search(
                query=query,
                agent_type="linkedin_long",
                days_back=days_back,
                limit=10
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
            
            # Auto-generate theme if not provided
            if not theme:
                theme = f"Market Analysis: {query.title()}"
            
            # Use the found articles for comprehensive article generation
            article_result = await self.generate_article(articles, theme, style)
            
            # Add search metadata
            if article_result.get("success"):
                article_result["search_summary"] = search_result.get("search_summary", "")
                article_result["articles_analyzed"] = len(articles)
            
            return article_result
            
        except Exception as e:
            logger.error(f"Search-based article generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def generate_article(self, articles: List[Dict[str, Any]], theme: str, style: str = "thought_leadership") -> Dict[str, Any]:
        """
        Generate comprehensive LinkedIn article from multiple news sources
        
        Args:
            articles: List of related articles to synthesize
            theme: Central theme/topic for the article
            style: Content style - "thought_leadership", "market_analysis", "educational", "industry_insight"
            
        Returns:
            Dictionary with article content, title, and metadata
        """
        try:
            # Synthesize key information from articles
            article_summaries = []
            all_topics = []
            sources = []
            
            for article in articles[:5]:  # Limit to 5 articles for focus
                article_summaries.append({
                    'title': article.get('title', ''),
                    'summary': article.get('summary', ''),
                    'source': article.get('source', ''),
                    'topics': article.get('topics', []),
                    'sentiment': article.get('sentiment', 0.0),
                    'url': article.get('url', '')
                })
                all_topics.extend(article.get('topics', []))
                sources.append(article.get('source', ''))
            
            # Get style-specific examples and structure
            examples = self._get_article_examples(style)
            
            prompt = f"""
Create a comprehensive LinkedIn article on the theme: "{theme}"

ARTICLE SOURCES:
{self._format_article_sources(article_summaries)}

STYLE: {style}

{examples}

Requirements:
- 800-1200 words
- Professional, engaging tone
- Clear structure with headers
- Data-driven insights where possible  
- Actionable takeaways for professionals
- Proper LinkedIn formatting
- Include relevant hashtags (5-8)
- End with thought-provoking questions for engagement

Generate the complete LinkedIn article:
"""
            
            response = await self.intelligence_service.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=3000,
                temperature=0.8,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            article_content = response.content[0].text.strip()
            
            # Extract components
            title = self._extract_title(article_content)
            hashtags = self._extract_hashtags(article_content)
            sections = self._parse_sections(article_content)
            
            return {
                "success": True,
                "title": title,
                "content": article_content,
                "sections": sections,
                "hashtags": hashtags,
                "word_count": len(article_content.split()),
                "reading_time": self._calculate_reading_time(article_content),
                "style": style,
                "theme": theme,
                "source_articles": len(article_summaries),
                "sources": list(set(sources)),
                "engagement_features": self._identify_engagement_features(article_content),
                "target_audience": self._determine_long_form_audience(all_topics),
                "publishing_recommendations": {
                    "best_days": ["Tuesday", "Wednesday", "Thursday"],
                    "best_times": ["10:00 AM", "2:00 PM"],
                    "expected_reach": "High - Long-form content typically gets 3x engagement",
                    "follow_up_actions": [
                        "Share key insights in comments",
                        "Create visual summary for separate post",
                        "Engage with readers in first 2 hours"
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"Long-form article generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "fallback_outline": self._generate_fallback_outline(theme)
            }
    
    async def generate_thought_leadership_post(self, article_data: Dict[str, Any], perspective: str = "contrarian") -> Dict[str, Any]:
        """
        Generate thought leadership post with unique perspective
        
        Args:
            article_data: Single article to build perspective around
            perspective: Angle - "contrarian", "futurist", "data_driven", "industry_veteran"
            
        Returns:
            Dictionary with thought leadership content
        """
        try:
            title = article_data.get('title', '')
            summary = article_data.get('summary', '')
            topics = article_data.get('topics', [])
            
            examples = self._get_perspective_examples(perspective)
            
            prompt = f"""
Create a thought-provoking LinkedIn post that takes a {perspective} perspective on this news:

ARTICLE: {title}
SUMMARY: {summary}
TOPICS: {', '.join(topics[:3])}

{examples}

Requirements:
- 400-600 words
- Strong opening hook
- Unique perspective that challenges conventional thinking
- Personal insights or industry experience
- 2-3 supporting points with examples
- Clear call-to-action for discussion
- Professional but engaging tone

Generate the thought leadership post:
"""
            
            response = await self.intelligence_service.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                temperature=0.9,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            content = response.content[0].text.strip()
            
            return {
                "success": True,
                "content": content,
                "perspective": perspective,
                "word_count": len(content.split()),
                "reading_time": self._calculate_reading_time(content),
                "engagement_score": self._calculate_long_form_engagement_score(content),
                "key_arguments": self._extract_key_arguments(content),
                "hashtags": self._extract_hashtags(content)
            }
            
        except Exception as e:
            logger.error(f"Thought leadership post generation failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _get_article_examples(self, style: str) -> str:
        """Get structure examples for different article styles"""
        examples = {
            "thought_leadership": """
EXAMPLE STRUCTURE:
Title: "The Hidden Cost of Market Volatility: What Every Investor Needs to Know"

Opening Hook: "Last week's market turbulence revealed something troubling: most investors are playing a game they don't understand."

Section 1: The Current Landscape
- Data point: Market volatility increased 40% YoY
- Personal observation from 15 years in finance

Section 2: The Deeper Issue
- Why traditional advice fails in current environment
- 3 specific examples from recent client experiences

Section 3: A Better Framework
- Alternative approach with actionable steps
- Expected outcomes and timeline

Conclusion: "The question isn't whether markets will remain volatile—it's whether you'll be prepared."

Questions: "How are you adapting your investment strategy? What's worked for you in volatile markets?"

#InvestmentStrategy #MarketVolatility #WealthManagement #FinancialPlanning #RiskManagement
""",
            
            "market_analysis": """
EXAMPLE STRUCTURE:
Title: "Fed Policy Shift: Three Scenarios Every Professional Should Consider"

Executive Summary: "The Federal Reserve's recent signals suggest a major policy shift. Here's what the data tells us—and what it doesn't."

Section 1: What Just Happened
- Timeline of key Fed communications
- Market reactions by sector
- Historical context (similar situations in 1995, 2007, 2019)

Section 2: Three Possible Scenarios
Scenario A: Soft Landing (40% probability)
- Key indicators to watch
- Investment implications

Scenario B: Delayed Recession (35% probability)
- Warning signs
- Defensive positioning

Scenario C: Policy Error (25% probability)
- Historical precedents
- Crisis preparation

Action Items:
1. Rebalance portfolios by month-end
2. Increase cash positions
3. Review risk tolerance with clients

#FederalReserve #MonetaryPolicy #EconomicForecast #PortfolioManagement #MarketAnalysis
""",
            
            "educational": """
EXAMPLE STRUCTURE:
Title: "Understanding Inflation: A Finance Professional's Guide to the Real Impact"

Why This Matters: "Inflation isn't just a number—it's reshaping how we think about money, savings, and investment strategies."

The Basics (for context):
- CPI vs Core CPI vs PCE
- How inflation is measured
- Historical perspective (1970s vs today)

The Professional Impact:
- Client portfolio implications
- Asset allocation adjustments
- Communication strategies for different client types

Real-World Application:
- Case study: Retiree portfolio adjustment
- Case study: Young professional savings strategy
- Case study: Business owner cash management

Advanced Considerations:
- Currency hedging
- Real asset allocation
- International diversification

Key Takeaways:
1. Monitor multiple inflation measures
2. Adjust client communications
3. Rebalance with inflation in mind

#InflationHedging #FinancialEducation #PortfolioManagement #WealthManagement #EconomicEducation
""",
            
            "industry_insight": """
EXAMPLE STRUCTURE:
Title: "The Fintech Revolution: What Traditional Finance Is Getting Wrong"

Industry Context: "After 20 years in traditional banking and 5 years watching fintech disruption, here's what I'm seeing."

The Disconnect:
- Traditional firms: Focus on compliance and risk
- Fintech: Focus on user experience and speed
- Reality: Both approaches have critical flaws

What's Really Happening:
- Customer expectations have permanently shifted
- Regulatory landscape is adapting faster than expected
- Technology integration is becoming table stakes

Three Strategic Mistakes I'm Seeing:
1. Treating fintech as a threat instead of a partner
2. Underestimating regulatory fintech solutions
3. Overcomplicating customer experience

The Path Forward:
- Hybrid models that blend stability with innovation
- Strategic partnerships over competition
- Customer-first technology implementation

Looking Ahead: "The firms that survive won't be the biggest or the most innovative—they'll be the most adaptable."

#FintechRevolution #BankingInnovation #FinancialServices #DigitalTransformation #IndustryTrends
"""
        }
        
        return examples.get(style, examples["thought_leadership"])
    
    def _get_perspective_examples(self, perspective: str) -> str:
        """Get examples for different thought leadership perspectives"""
        examples = {
            "contrarian": """
EXAMPLE CONTRARIAN APPROACH:
News: "Bitcoin reaches new all-time high"
Contrarian Take: "While everyone's celebrating Bitcoin's new high, I'm concerned we're missing the real story. Here's why this rally might be the last thing crypto needs right now..."
- Point 1: Excessive institutional adoption creates systemic risk
- Point 2: Regulatory attention increases when prices peak  
- Point 3: True believers get priced out by speculators
""",
            
            "futurist": """
EXAMPLE FUTURIST APPROACH:
News: "Bank branch closures accelerate in 2024"
Futurist Take: "Bank branch closures aren't just cost-cutting—they're the first domino in a complete reimagining of financial services. Here's what comes next..."
- Point 1: AI advisors will replace 80% of traditional banking roles
- Point 2: Physical presence shifts to community financial centers
- Point 3: Banking becomes embedded in other services
""",
            
            "data_driven": """
EXAMPLE DATA-DRIVEN APPROACH:
News: "Small business confidence drops to yearly low"
Data-Driven Take: "The headlines focus on sentiment, but the numbers tell a different story. I analyzed 10,000 small business financials—here's what the data actually shows..."
- Point 1: Revenue streams diversified 40% vs. pre-pandemic
- Point 2: Cash reserves up 60% despite 'low confidence'
- Point 3: Technology spending increased 200% in service businesses
""",
            
            "industry_veteran": """
EXAMPLE VETERAN APPROACH:
News: "New cryptocurrency regulations proposed"
Veteran Take: "I've seen this movie before. In 1999, we said the same things about dot-com regulation. In 2007, about mortgage securities. Here's what history teaches us..."
- Point 1: Early regulation always misses the mark
- Point 2: Innovation moves faster than policy
- Point 3: Smart money adapts while others argue
"""
        }
        
        return examples.get(perspective, examples["contrarian"])
    
    def _format_article_sources(self, articles: List[Dict]) -> str:
        """Format article summaries for prompt"""
        formatted = []
        for i, article in enumerate(articles, 1):
            formatted.append(f"""
Article {i}: {article['title']}
Source: {article['source']}
Summary: {article['summary']}
Topics: {', '.join(article['topics'][:3])}
Sentiment: {article['sentiment']}
""")
        return '\n'.join(formatted)
    
    def _extract_title(self, content: str) -> str:
        """Extract title from article content"""
        lines = content.split('\n')
        for line in lines[:5]:  # Check first 5 lines
            if line.strip() and not line.startswith('#'):
                return line.strip().replace('Title:', '').replace('**', '').strip()
        return "Professional Financial Insights"
    
    def _extract_hashtags(self, content: str) -> List[str]:
        """Extract hashtags from content"""
        import re
        hashtags = re.findall(r'#\w+', content)
        return list(set(hashtags))  # Remove duplicates
    
    def _parse_sections(self, content: str) -> List[Dict[str, str]]:
        """Parse content into sections"""
        sections = []
        current_section = {"title": "Introduction", "content": ""}
        
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith('#') or line.strip().endswith(':'):
                if current_section["content"].strip():
                    sections.append(current_section)
                current_section = {
                    "title": line.strip().replace('#', '').replace(':', '').strip(),
                    "content": ""
                }
            else:
                current_section["content"] += line + '\n'
        
        if current_section["content"].strip():
            sections.append(current_section)
            
        return sections
    
    def _calculate_reading_time(self, content: str) -> str:
        """Calculate estimated reading time"""
        words = len(content.split())
        minutes = max(1, words // 200)  # Average reading speed: 200 words/minute
        return f"{minutes} min read"
    
    def _calculate_long_form_engagement_score(self, content: str) -> int:
        """Calculate engagement score for long-form content"""
        score = 5  # Base score
        
        # Length optimization
        word_count = len(content.split())
        if 400 <= word_count <= 800:  # Sweet spot
            score += 2
        elif word_count > 800:
            score += 1
        
        # Engagement features
        if '?' in content:
            score += 1
        if content.count('?') > 2:  # Multiple questions
            score += 1
        if any(word in content.lower() for word in ['data', 'study', 'research', 'analysis']):
            score += 1
        if any(phrase in content.lower() for phrase in ['in my experience', 'i believe', 'here\'s what']):
            score += 1
            
        return min(10, max(1, int(score)))
    
    def _extract_key_arguments(self, content: str) -> List[str]:
        """Extract main arguments/points from content"""
        # Simple extraction based on numbered points and strong statements
        arguments = []
        lines = content.split('\n')
        
        for line in lines:
            # Look for numbered points, bullet points, or strong statements
            if any(line.strip().startswith(marker) for marker in ['1.', '2.', '3.', '-', '•']):
                arguments.append(line.strip())
            elif line.strip().startswith('Point') or 'argument' in line.lower():
                arguments.append(line.strip())
                
        return arguments[:5]  # Limit to top 5 arguments
    
    def _determine_long_form_audience(self, topics: List[str]) -> List[str]:
        """Determine target audience for long-form content"""
        audiences = set()
        
        # More sophisticated audience mapping for long-form content
        senior_topics = ['strategy', 'leadership', 'market outlook', 'economic policy']
        technical_topics = ['blockchain', 'fintech', 'data analysis', 'quantitative']
        wealth_topics = ['investment', 'portfolio', 'wealth', 'retirement']
        
        for topic in topics:
            topic_lower = topic.lower()
            if any(senior in topic_lower for senior in senior_topics):
                audiences.update(['C-Suite Executives', 'Senior Financial Leaders', 'Investment Committee Members'])
            if any(tech in topic_lower for tech in technical_topics):
                audiences.update(['Fintech Professionals', 'Quantitative Analysts', 'Technology Leaders'])
            if any(wealth in topic_lower for wealth in wealth_topics):
                audiences.update(['Wealth Managers', 'Financial Advisors', 'Investment Professionals'])
        
        if not audiences:
            audiences = {'Finance Professionals', 'Business Leaders', 'Investment Community'}
            
        return list(audiences)
    
    def _identify_engagement_features(self, content: str) -> List[str]:
        """Identify features that drive engagement"""
        features = []
        
        if '?' in content:
            features.append("Interactive questions")
        if content.count('\n\n') > 5:
            features.append("Well-structured formatting")
        if any(word in content.lower() for word in ['data', 'study', 'research']):
            features.append("Data-driven insights")
        if any(phrase in content.lower() for phrase in ['experience', 'i believe', 'in practice']):
            features.append("Personal expertise")
        if len(content.split()) > 600:
            features.append("Comprehensive analysis")
        if '#' in content:
            features.append("Strategic hashtag use")
            
        return features
    
    def _generate_fallback_outline(self, theme: str) -> Dict[str, Any]:
        """Generate basic outline if full generation fails"""
        return {
            "title": f"Professional Insights: {theme}",
            "sections": [
                {"title": "Current Market Context", "content": "Overview of recent developments"},
                {"title": "Key Implications", "content": "Analysis of impact on professionals"},
                {"title": "Strategic Considerations", "content": "Actionable insights and recommendations"},
                {"title": "Looking Forward", "content": "Future outlook and preparation"}
            ],
            "hashtags": ["#Finance", "#ProfessionalInsights", "#MarketAnalysis"],
            "call_to_action": "What's your perspective on these developments?"
        }

# Convenience functions
async def create_linkedin_article(intelligence_service, articles: List[Dict[str, Any]], theme: str, style: str = "thought_leadership") -> Dict[str, Any]:
    """Convenience function for generating LinkedIn articles"""
    agent = LinkedInLongFormAgent(intelligence_service)
    return await agent.generate_article(articles, theme, style)

async def create_thought_leadership_post(intelligence_service, article_data: Dict[str, Any], perspective: str = "contrarian") -> Dict[str, Any]:
    """Convenience function for generating thought leadership posts"""
    agent = LinkedInLongFormAgent(intelligence_service)
    return await agent.generate_thought_leadership_post(article_data, perspective)