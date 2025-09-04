"""
LinkedIn Long-Form Content Agent
Creates comprehensive LinkedIn articles and thought leadership content from financial news
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from utils.query_parser import parse_news_query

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
            # Parse query into structured search parameters
            search_params = await parse_news_query(query, "linkedin_long")
            logger.info(f"🔍 Parsed query for LinkedIn long: {query} → {search_params.get('q', query)}")
            
            # Use centralized search utility
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            search_util = ElasticAndNeoSearch(
                content_storage, 
                self.intelligence_service, 
                elasticsearch_index="bullion_articles"  # Explicitly specify bullion articles index
            )
            search_result = await search_util.db_search(
                query=search_params.get("q", query),
                agent_type="linkedin_long",
                days_back=search_params.get("days_back", days_back),
                hours_back=search_params.get("hours_back"),
                limit=search_params.get("limit", 10),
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
Create a compelling LinkedIn post that challenges conventional thinking on the theme: "{theme}"

ARTICLE SOURCES:
{self._format_article_sources(article_summaries)}

STYLE: {style}

{examples}

Requirements:
- 400-800 words (LinkedIn post, not article)
- Direct, conversational tone without hyperbole
- Start with a clear, factual statement
- Support arguments with data and specific examples
- Include personal insights or industry experience
- Use short paragraphs for readability
- Avoid clichés and dramatic emphasis
- Avoid "it's not X, it's Y" constructions
- Avoid repetitive sentence structures
- End with a "Read more here: [ARTICLE_URL]" section with the primary source URL
- Include relevant hashtags
- Written like you're speaking directly to finance professionals
- MUST include source URLs for credibility

Generate a straightforward, long-form LinkedIn POST that informs and engages:
"""
            
            # Use the intelligence service's LLM directly (temporary fix)
            response = await self.intelligence_service.llm.ainvoke(prompt)
            
            article_content = response.content.strip()
            
            # Replace [ARTICLE_URL] placeholder with actual source URL
            primary_source_url = article_summaries[0].get('url', '') if article_summaries else ''
            if primary_source_url and '[ARTICLE_URL]' in article_content:
                article_content = article_content.replace('[ARTICLE_URL]', primary_source_url)
            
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
            
            # Use the intelligence service's LLM directly (temporary fix)
            response = await self.intelligence_service.llm.ainvoke(prompt)
            
            content = response.content.strip()
            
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
INPUT: Federal deficit spending reaches record levels, government debt increases dramatically
OUTPUT: The U.S. government has borrowed $1 Trillion in 48 days.

This is just an absurd amount and the problem most people don't comprehend the magnitude of that number.

Allegedly this economy is rocking but they spend like it's WW II. What will they do if there is actually a recession?

Government spending is up 10% year over year. Did the population grow by 10%? Did the roads get 10% better? Did income increase by 10%?

You would think with all these amazing news about the money from the tariffs coming in, all these immigrants deported who allegedly lived off the government and all the cuts of government waste we would see the opposite.

These are all peanuts compared to the spending on interest, military and entitlements but somehow people get all fired up about the peanuts.

If you think any of these peanuts tilts the needle you are being played. Look over there and don't look here. Good old divide and conquer strategy.

Nothing will stop this train.

You better brace for impact.

Read more here: [ARTICLE_URL]

Onward and Upward.

#Economics #GovernmentSpending #FiscalPolicy #MarketAnalysis""",
            
            "market_analysis": """
INPUT: Business strategy mistakes, confusing goals with strategy, leadership challenges
OUTPUT: Please tell me you aren't making this mistake.

It's the oldest error in the strategy book.
But it's also the most common.

(And the most damaging)

—> Confusing "strategy" with "goals"

I can't count the number of times I've heard things like this:

"Our strategy is to double our turnover"
"Our strategy is to become number one"
"Our strategy is to dominate new markets"
"Our strategy is to deliver excellence"

What do all of these "strategies" have in common?

You got it - they're not strategies at all. They're goals. They're wishes. They're things you'd LIKE to happen, but which offer no indication as to HOW they'll happen.

When you have a "strategy" like this, you know what you're doing?

You're abdicating responsibility.

You're saying to your team "hey, this is what I want you to do, but I'm not going to tell you how, you've just gotta figure that out".

This is not leadership.
This is cowardice.

A true strategy involves giving your team the solution. Telling them exactly what play is going to make this goal a reality, so they can go off and execute.

There's an easy trick to tell if you've done this well:

—> Nobody asks "how?"

The second someone asks how they're going to do something, you know you haven't done your job.

This is your job.
They're counting on you.
Don't let them down.

Read more here: [ARTICLE_URL]

#Strategy #Leadership #BusinessStrategy #Management""",
            
            "educational": """
INPUT: Employee management, team motivation, business leadership, AI impact on workforce
OUTPUT: Your business is nothing without its people. Make sure you treat them right.

Right now, lots of founders are getting excited about AI and treating their people as secondary. Or worse, disposable.

But tech trends come and go. A loyal and happy team is a more important driver of your company's success.

Here are some ways to motivate your team & empower every individual to do their best work.

🤝 Hand people responsibilities rather than tasks. Let them prove themselves without micromanagement.

🤝 Focus on constructive feedback & solutions rather than the cause of problems. That way your people will feel safe to admit when mistakes happen.

🤝 Avoid hierarchies and encourage ideas and contributions from all team members.

🤝 Be honest and transparent. Building trust takes time but is worth the time and effort you invest in building it.

🤝 Recognise people's efforts. People perform better when they feel their work is appreciated.

Putting your people first benefits everyone. Don't let exciting new tech distract you from how important that is.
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
        """Format article summaries for prompt with URLs"""
        formatted = []
        for i, article in enumerate(articles, 1):
            url_line = f"\nURL: {article['url']}" if article.get('url') else ""
            formatted.append(f"""
Article {i}: {article['title']}
Source: {article['source']}
Summary: {article['summary']}
Topics: {', '.join(article['topics'][:3])}
Sentiment: {article['sentiment']}{url_line}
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