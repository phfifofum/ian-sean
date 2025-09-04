"""
Unit tests for LinkedIn Short Form Agent
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
import sys
import os
from typing import Dict, Any

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from agents.news.linkedin_short_form_agent import LinkedInShortFormAgent

class MockIntelligenceService:
    """Mock intelligence service for testing"""
    def __init__(self):
        self.llm = Mock()
        self.llm.ainvoke = AsyncMock()

class MockSearchResult:
    """Mock search result for testing"""
    def __init__(self, success=True, articles=None, search_summary=""):
        self.success = success
        self.articles = articles or []
        self.search_summary = search_summary

@pytest.fixture
def mock_intelligence_service():
    """Create mock intelligence service"""
    return MockIntelligenceService()

@pytest.fixture
def linkedin_agent(mock_intelligence_service):
    """Create LinkedIn agent with mock service"""
    return LinkedInShortFormAgent(mock_intelligence_service)

@pytest.fixture
def sample_article_data():
    """Sample article data for testing"""
    return {
        'title': 'Gold Prices Surge 3% as Inflation Fears Mount',
        'summary': 'Gold prices reached $2,150 per ounce today as investors flee to safe haven assets amid mounting inflation concerns and Federal Reserve uncertainty.',
        'source': 'Financial Times',
        'topics': ['gold', 'inflation', 'federal_reserve'],
        'sentiment': 0.2,
        'url': 'https://example.com/gold-prices-surge',
        'content': 'Full article content here...'
    }

@pytest.fixture
def mock_llm_response():
    """Mock LLM response"""
    mock_response = Mock()
    mock_response.content = '''The only real market signal you need:

Watch the gold price.

3 key moves happening right now:

• Gold hits $2,150/oz (+3% today)
• Inflation fears driving safe-haven demand  
• Fed uncertainty creating volatility

Read more here: https://example.com/gold-prices-surge

Physical assets in uncertain times.'''
    return mock_response

class TestLinkedInShortFormAgent:
    """Test cases for LinkedIn Short Form Agent"""

    def test_agent_initialization(self, mock_intelligence_service):
        """Test agent initialization"""
        agent = LinkedInShortFormAgent(mock_intelligence_service)
        assert agent.intelligence_service == mock_intelligence_service

    @pytest.mark.asyncio
    async def test_generate_short_post_success(self, linkedin_agent, sample_article_data, mock_llm_response):
        """Test successful short post generation"""
        # Setup mock LLM response
        linkedin_agent.intelligence_service.llm.ainvoke.return_value = mock_llm_response
        
        result = await linkedin_agent.generate_short_post(sample_article_data, "professional")
        
        assert result["success"] is True
        assert "post_content" in result
        assert "hashtags" in result
        assert "character_count" in result
        assert result["style"] == "professional"
        assert "source_article" in result
        assert result["source_article"]["title"] == sample_article_data["title"]

    @pytest.mark.asyncio
    async def test_generate_short_post_error_handling(self, linkedin_agent, sample_article_data):
        """Test error handling in post generation"""
        # Make LLM throw an error
        linkedin_agent.intelligence_service.llm.ainvoke.side_effect = Exception("LLM Error")
        
        result = await linkedin_agent.generate_short_post(sample_article_data, "professional")
        
        assert result["success"] is False
        assert "error" in result
        assert "fallback_post" in result

    def test_extract_hashtags(self, linkedin_agent):
        """Test hashtag extraction"""
        content = "This is a post about #gold and #silver #investing"
        hashtags = linkedin_agent._extract_hashtags(content)
        
        assert "#gold" in hashtags
        assert "#silver" in hashtags  
        assert "#investing" in hashtags
        assert len(hashtags) == 3

    def test_clean_post_content(self, linkedin_agent):
        """Test post content cleaning"""
        dirty_content = "  This   is  a   post   with    extra    spaces  "
        cleaned = linkedin_agent._clean_post_content(dirty_content)
        
        assert cleaned == "This is a post with extra spaces"
        assert "  " not in cleaned

    def test_calculate_engagement_score_positive_sentiment(self, linkedin_agent):
        """Test engagement score calculation with positive sentiment"""
        content = "Great news about gold prices! 📈"
        topics = ["gold", "investing"]
        sentiment = 0.5
        
        score = linkedin_agent._calculate_engagement_score(content, topics, sentiment)
        
        assert 1 <= score <= 10
        assert score >= 6  # Should get boosts for positive sentiment, hot topic, emoji

    def test_calculate_engagement_score_negative_sentiment(self, linkedin_agent):
        """Test engagement score calculation with negative sentiment"""
        content = "Market crash concerns"
        topics = ["stocks"]
        sentiment = -0.5
        
        score = linkedin_agent._calculate_engagement_score(content, topics, sentiment)
        
        assert 1 <= score <= 10

    def test_calculate_engagement_score_with_question(self, linkedin_agent):
        """Test engagement score boost for questions"""
        content = "What do you think about gold prices?"
        topics = ["gold"]
        sentiment = 0.0
        
        score = linkedin_agent._calculate_engagement_score(content, topics, sentiment)
        
        # Should get boost for question
        score_no_question = linkedin_agent._calculate_engagement_score("Gold prices are rising", topics, sentiment)
        assert score > score_no_question

    def test_determine_target_audience_gold(self, linkedin_agent):
        """Test target audience determination for gold topics"""
        topics = ["gold", "precious metals"]
        
        audiences = linkedin_agent._determine_target_audience(topics)
        
        assert "Precious Metals Investors" in audiences
        assert "Wealth Managers" in audiences

    def test_determine_target_audience_crypto(self, linkedin_agent):
        """Test target audience determination for crypto topics"""
        topics = ["cryptocurrency", "bitcoin"]
        
        audiences = linkedin_agent._determine_target_audience(topics)
        
        assert "Crypto Enthusiasts" in audiences
        assert "Tech Professionals" in audiences

    def test_determine_target_audience_default(self, linkedin_agent):
        """Test default target audience for unknown topics"""
        topics = ["unknown_topic"]
        
        audiences = linkedin_agent._determine_target_audience(topics)
        
        assert "Finance Professionals" in audiences
        assert "Business Leaders" in audiences

    def test_get_style_examples_professional(self, linkedin_agent):
        """Test getting professional style examples"""
        examples = linkedin_agent._get_style_examples("professional")
        
        assert "The only real market signal you need:" in examples
        assert "EXAMPLE INPUT:" in examples
        assert "EXAMPLE OUTPUT:" in examples

    def test_get_style_examples_data_driven(self, linkedin_agent):
        """Test getting data-driven style examples"""
        examples = linkedin_agent._get_style_examples("data_driven")
        
        assert "MARKET UPDATE:" in examples
        assert "📊" in examples

    def test_get_style_examples_unknown_style(self, linkedin_agent):
        """Test fallback to professional style for unknown style"""
        examples = linkedin_agent._get_style_examples("unknown_style")
        
        # Should fallback to professional
        professional_examples = linkedin_agent._get_style_examples("professional")
        assert examples == professional_examples

    @pytest.mark.asyncio
    async def test_generate_batch_posts(self, linkedin_agent, mock_llm_response):
        """Test batch post generation"""
        # Setup mock LLM response
        linkedin_agent.intelligence_service.llm.ainvoke.return_value = mock_llm_response
        
        articles = [
            {
                'title': 'Gold News 1',
                'summary': 'Gold summary 1',
                'source': 'Source 1',
                'topics': ['gold'],
                'sentiment': 0.5,
                'url': 'https://example1.com'
            },
            {
                'title': 'Silver News 2',
                'summary': 'Silver summary 2',
                'source': 'Source 2',
                'topics': ['silver'],
                'sentiment': 0.3,
                'url': 'https://example2.com'
            }
        ]
        
        posts = await linkedin_agent.generate_batch_posts(articles, max_posts=2)
        
        assert len(posts) == 2
        for post in posts:
            assert post.get("success") is True
            assert "post_content" in post

    @pytest.mark.asyncio
    async def test_generate_short_post_from_search_success(self, linkedin_agent, mock_llm_response):
        """Test successful post generation from search"""
        mock_content_storage = Mock()
        
        # Setup mock LLM response
        linkedin_agent.intelligence_service.llm.ainvoke.return_value = mock_llm_response
        
        # Mock the search utility
        with patch('agents.news.linkedin_short_form_agent.ElasticAndNeoSearch') as mock_search_class:
            mock_search = Mock()
            mock_search.db_search = AsyncMock(return_value={
                "success": True,
                "articles": [{
                    'title': 'Gold Prices Rise',
                    'summary': 'Gold prices increased today',
                    'source': 'Financial News',
                    'topics': ['gold'],
                    'sentiment': 0.5,
                    'url': 'https://example.com/gold'
                }],
                "search_summary": "Found relevant articles"
            })
            mock_search_class.return_value = mock_search
            
            result = await linkedin_agent.generate_short_post_from_search(
                "gold prices", mock_content_storage, "professional", 2
            )
            
            assert result["success"] is True
            assert "post_content" in result
            assert "search_summary" in result
            assert result["articles_found"] == 1

    @pytest.mark.asyncio
    async def test_generate_short_post_from_search_no_articles(self, linkedin_agent):
        """Test post generation from search with no results"""
        mock_content_storage = Mock()
        
        # Mock the search utility to return no articles
        with patch('agents.news.linkedin_short_form_agent.ElasticAndNeoSearch') as mock_search_class:
            mock_search = Mock()
            mock_search.db_search = AsyncMock(return_value={
                "success": True,
                "articles": [],
                "search_summary": "No articles found"
            })
            mock_search_class.return_value = mock_search
            
            result = await linkedin_agent.generate_short_post_from_search(
                "nonexistent topic", mock_content_storage, "professional", 2
            )
            
            assert result["success"] is False
            assert "No articles found" in result["error"]
            assert "suggestion" in result

    @pytest.mark.asyncio
    async def test_generate_short_post_from_search_search_failure(self, linkedin_agent):
        """Test post generation from search when search fails"""
        mock_content_storage = Mock()
        
        # Mock the search utility to return failure
        with patch('agents.news.linkedin_short_form_agent.ElasticAndNeoSearch') as mock_search_class:
            mock_search = Mock()
            mock_search.db_search = AsyncMock(return_value={
                "success": False,
                "error": "Search service unavailable",
                "suggestion": "Try again later"
            })
            mock_search_class.return_value = mock_search
            
            result = await linkedin_agent.generate_short_post_from_search(
                "gold prices", mock_content_storage, "professional", 2
            )
            
            assert result["success"] is False
            assert "Search failed" in result["error"]
            assert "suggestion" in result

    def test_convenience_function_import(self):
        """Test that the convenience function can be imported"""
        from agents.news.linkedin_short_form_agent import create_short_linkedin_post
        assert create_short_linkedin_post is not None

if __name__ == "__main__":
    # Run a simple test
    async def run_basic_test():
        print("Running basic LinkedIn Agent test...")
        
        mock_service = MockIntelligenceService()
        agent = LinkedInShortFormAgent(mock_service)
        
        # Test basic functionality
        sample_data = {
            'title': 'Test Article',
            'summary': 'Test summary',
            'source': 'Test Source',
            'topics': ['test'],
            'sentiment': 0.0,
            'url': 'https://test.com'
        }
        
        # Mock the LLM response
        mock_response = Mock()
        mock_response.content = "Test LinkedIn post content"
        mock_service.llm.ainvoke.return_value = mock_response
        
        try:
            result = await agent.generate_short_post(sample_data)
            print(f"✅ Basic test passed: {result.get('success', False)}")
            return True
        except Exception as e:
            print(f"❌ Basic test failed: {e}")
            return False
    
    # Run the basic test
    success = asyncio.run(run_basic_test())
    if success:
        print("\n🎉 LinkedIn Agent basic functionality works!")
    else:
        print("\n💥 LinkedIn Agent test failed!")