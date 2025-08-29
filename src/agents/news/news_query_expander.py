"""
News Query Expander
===================

News intelligence-specific query expansion specialist.
Generates related queries for comprehensive news coverage.
"""

import logging
import json
import re
from typing import List
from utils.query_expansion import BaseQueryExpander

logger = logging.getLogger(__name__)


class NewsQueryExpander(BaseQueryExpander):
    """
    News intelligence query expansion specialist.
    
    Generates related queries that cover different news angles including
    market impact, industry reactions, regulatory aspects, economic indicators,
    and geographic variations for comprehensive news coverage.
    """
    
    def get_domain_name(self) -> str:
        """Return domain name for logging"""
        return "news"
    
    async def expand_queries(self, base_query: str, num_queries: int) -> List[str]:
        """
        Generate news-specific related queries for comprehensive coverage.
        
        Uses Claude Sonnet 4 to generate queries that cover:
        - Market impact and analysis
        - Industry reactions and implications  
        - Regulatory and policy aspects
        - Economic indicators and trends
        - Geographic variations and global perspective
        
        Args:
            base_query: Original search query
            num_queries: Total number of queries to generate
            
        Returns:
            List of related queries including the original
        """
        logger.info(f"📰 News Query Expander: Generating {num_queries} queries for '{base_query}'")
        
        try:
            from utils.llm_models import get_worker_llm
            from langchain_core.messages import HumanMessage
            
            # News-specific expansion prompt
            prompt = f"""You are a news search specialist. Generate {num_queries-1} related search queries for comprehensive news coverage.

ORIGINAL QUERY: "{base_query}"

INSTRUCTIONS:
1. Include the original query as-is
2. Generate {num_queries-1} related queries covering different news angles:
   - Market impact and analysis
   - Industry reactions and implications  
   - Regulatory and policy aspects
   - Economic indicators and trends
   - Geographic variations and global perspective

Return ONLY a JSON list of strings with {num_queries} queries total.
Example: ["original query", "market impact query", "regulatory query", ...]"""

            # Generate queries using Claude Sonnet 4
            llm = get_worker_llm(temperature=0.3)  # Slight creativity for query variation
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            
            # Parse JSON response
            response_text = response.content.strip()
            logger.info(f"📰 News Expander raw LLM response: {response_text[:200]}...")
            
            # Extract JSON from response
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                queries = json.loads(json_text)
            else:
                # Fallback: try parsing entire response as JSON
                queries = json.loads(response_text)
            
            if isinstance(queries, list) and len(queries) >= 1:
                logger.info(f"📰 News Query Expander successfully generated {len(queries)} queries:")
                for i, query in enumerate(queries):
                    logger.info(f"   📋 Query #{i+1}: {query}")
                return queries
            else:
                raise ValueError("Invalid query format returned by LLM")
                
        except Exception as e:
            logger.error(f"❌ News Query Expander failed: {e}")
            # Fallback to original query
            logger.warning(f"📰 News Query Expander falling back to original query: {base_query}")
            return [base_query]