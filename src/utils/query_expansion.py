"""
Generic Query Expansion Interface
=================================

Provides abstract interface for domain-specific query expansion strategies.
Each domain (KYC, news, etc.) implements their own expansion logic.
"""

from abc import ABC, abstractmethod
from typing import List


class BaseQueryExpander(ABC):
    """
    Abstract interface for domain-specific query expansion.
    
    Each domain implements this interface to provide their own
    expansion strategies and expertise.
    """
    
    @abstractmethod
    async def expand_queries(self, base_query: str, num_queries: int) -> List[str]:
        """
        Generate domain-specific related queries for comprehensive search coverage.
        
        Args:
            base_query: Original search query to expand
            num_queries: Total number of queries to generate (including original)
            
        Returns:
            List of related queries including the original query
        """
        pass
    
    @abstractmethod
    def get_domain_name(self) -> str:
        """
        Return domain name for logging and identification.
        
        Returns:
            Domain name (e.g., "kyc", "news", "general")
        """
        pass