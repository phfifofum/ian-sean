"""
Query Parser Utility - Shared by News Agents
Converts natural language queries into structured search parameters using LLM
"""
import logging
import os
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic

logger = logging.getLogger(__name__)

class SearchParameters(BaseModel):
    """Structured search parameters matching actual search function signatures"""
    # Core search terms (cleaned of timeframe references)
    query: str = Field(description="Clean search terms without time references")
    
    # Time filters (matching elasticsearch_search.py and elastic_and_neo_search.py)
    days_back: Optional[int] = Field(description="Number of days to look back (7 for 'last week', 30 for 'last month')")
    hours_back: Optional[int] = Field(description="Number of hours to look back (24 for 'last 24 hours', 12 for 'last 12 hours')")
    
    # Content filters (matching actual search function parameters)
    sentiment_filter: Optional[str] = Field(description="positive, negative, or neutral")
    source_filter: Optional[str] = Field(description="Specific source domain")
    topics_filter: Optional[str] = Field(description="Comma-separated topic filters")
    
    # Search configuration (matching search function defaults)
    search_mode: str = Field(default="term", description="term, semantic, or topics")
    sort_by: str = Field(default="relevance", description="relevance, date, or popularity")
    limit: int = Field(default=20, description="Maximum results to return")

class QueryParser:
    """
    LLM-powered query parser for news agents
    Converts natural language to structured search parameters
    """
    
    def __init__(self):
        # Initialize Claude LLM for query parsing
        anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        if not anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")
        
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            api_key=anthropic_api_key,
            max_tokens=2000,
            temperature=0.1
        )
        
        logger.info("QueryParser initialized with Claude Sonnet")
    
    async def parse_user_query(self, user_query: str, agent_type: str = "comprehensive") -> SearchParameters:
        """
        Parse natural language query into structured search parameters
        
        Args:
            user_query: User's natural language search query
            agent_type: Type of agent (for context-specific parsing)
            
        Returns:
            SearchParameters object with structured search parameters
        """
        logger.info(f"Parsing query for {agent_type}: {user_query}")
        
        try:
            # Use structured output for reliable parameter extraction
            structured_llm = self.llm.with_structured_output(SearchParameters)
            
            prompt = f"""
            Parse this news search query: "{user_query}"
            Agent type: {agent_type}
            
            Instructions:
            1. Extract clean search terms (remove timeframe references like "last week", "yesterday")
            2. Detect timeframes and convert to days_back or hours_back:
               - "today", "last 24 hours", "past 24 hours" → hours_back: 24
               - "yesterday", "last 2 days" → days_back: 2  
               - "last week", "past week" → days_back: 7
               - "last month", "30 days" → days_back: 30
            3. Detect sentiment: "positive", "negative", or "neutral"
            4. Extract source domains if mentioned (e.g., "bloomberg.com", "reuters.com")
            5. Extract topic filters (financial topics, market segments)
            6. Set appropriate search_mode: "term" (default), "semantic" (for "similar to", "related to"), "topics" (for "about", "regarding")
            
            Examples:
            - "gold prices last week" → query: "gold prices", days_back: 7
            - "positive news about silver today" → query: "silver", hours_back: 24, sentiment_filter: "positive"
            - "Tesla earnings from Reuters" → query: "Tesla earnings", source_filter: "reuters.com"
            """
            
            search_params = await structured_llm.ainvoke(prompt)
            
            logger.info(f"✅ Parsed query: {user_query} → {search_params.query} (days_back: {search_params.days_back}, hours_back: {search_params.hours_back})")
            return search_params
            
        except Exception as e:
            logger.error(f"❌ Query parsing failed: {e}")
            # Return fallback parameters
            return SearchParameters(
                query=user_query,
                search_mode="term",
                sort_by="relevance",
                limit=20
            )
    
    def create_search_params_dict(self, search_params: SearchParameters) -> Dict[str, Any]:
        """
        Convert SearchParameters to dictionary format expected by search functions
        Rebuilds the query with time context so search utility can handle it naturally
        """
        # Rebuild the query with time context
        rebuilt_query = search_params.query
        
        # Add time context back to the query so search utility can parse it
        # Convert hours_back to days_back since search utility only supports days_back
        if search_params.hours_back is not None:
            days_equivalent = max(1, search_params.hours_back // 24)
            if search_params.hours_back <= 24:
                rebuilt_query += " last 24 hours"  # Let search utility parse this naturally
            else:
                rebuilt_query += f" last {days_equivalent} days"
        elif search_params.days_back is not None:
            if search_params.days_back == 1:
                rebuilt_query += " today"
            elif search_params.days_back == 2:
                rebuilt_query += " last 2 days"
            elif search_params.days_back == 7:
                rebuilt_query += " last week"
            elif search_params.days_back == 30:
                rebuilt_query += " last month"
            else:
                rebuilt_query += f" last {search_params.days_back} days"
        
        # Add sentiment context back to the query
        if search_params.sentiment_filter:
            rebuilt_query += f" {search_params.sentiment_filter} sentiment"
        
        # Add source context back to the query  
        if search_params.source_filter:
            rebuilt_query += f" from {search_params.source_filter}"
        
        # Add topic context back to the query
        if search_params.topics_filter:
            rebuilt_query += f" about {search_params.topics_filter}"
        
        params = {
            "q": rebuilt_query,  # Use rebuilt query with time/filter context
            "search_mode": search_params.search_mode,
            "sort_by": search_params.sort_by,
            "limit": search_params.limit
        }
        
        return params

# Singleton instance for agents to use
_query_parser = None

async def get_query_parser() -> QueryParser:
    """Get or create the query parser singleton"""
    global _query_parser
    if _query_parser is None:
        _query_parser = QueryParser()
    return _query_parser

async def parse_news_query(user_query: str, agent_type: str = "comprehensive") -> Dict[str, Any]:
    """
    Convenient function for agents to parse queries
    Returns dictionary ready for search functions
    """
    parser = await get_query_parser()
    search_params = await parser.parse_user_query(user_query, agent_type)
    return parser.create_search_params_dict(search_params)