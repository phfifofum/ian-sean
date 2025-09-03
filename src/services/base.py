"""
Base service abstractions for local → production transitions
Elasticsearch replaces SQLite as the primary content storage
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import json
import logging

logger = logging.getLogger(__name__)

class SourceStorageService(ABC):
    """Abstraction layer: Elasticsearch → Neo4j → PostgreSQL"""
    
    @abstractmethod
    async def store_source(self, source: dict) -> str:
        pass

    @abstractmethod
    async def query_sources(self, filters: dict) -> List[dict]:
        pass
    
    @abstractmethod
    async def update_source(self, source_id: str, updates: dict) -> bool:
        pass
    
    @abstractmethod
    async def get_source(self, source_id: str) -> Optional[dict]:
        pass

class ContentStorageService(ABC):
    """Abstraction layer: Elasticsearch primary, Neo4j relationships"""
    
    @abstractmethod
    async def store_article(self, article: dict) -> str:
        pass
    
    @abstractmethod
    async def get_article(self, article_id: str) -> Optional[dict]:
        pass
    
    @abstractmethod
    async def list_articles(self, filters: dict) -> List[dict]:
        pass
    
    @abstractmethod
    async def search_articles(self, query: dict) -> List[dict]:
        pass
    
    @abstractmethod
    async def url_exists(self, url: str) -> bool:
        pass

class NewsIntelligenceService(ABC):
    """Intelligence abstraction - always Claude Sonnet 4"""
    
    @abstractmethod
    async def analyze_content(self, content: str, url: str = "", source: str = "") -> dict:
        pass
    
    @abstractmethod
    async def interpret_query(self, user_query: str) -> dict:
        pass

# SQLite storage removed - system now uses Elasticsearch only
# Source metadata can be stored directly in Elasticsearch alongside articles


# Import Elasticsearch storage as the primary implementation
try:
    from .news.elasticsearch_storage import ElasticsearchContentStorage
    # Alias for backward compatibility
    LocalContentStorage = ElasticsearchContentStorage
    ELASTICSEARCH_AVAILABLE = True
    logger.info("Elasticsearch storage available as primary content storage")
except ImportError:
    ELASTICSEARCH_AVAILABLE = False
    logger.warning("Elasticsearch storage not available - install with: pip install elasticsearch>=8.0.0")
    
    # Fallback placeholder if Elasticsearch not available
    class LocalContentStorage(ContentStorageService):
        """Placeholder - Elasticsearch storage not available"""
        
        def __init__(self, *args, **kwargs):
            raise ImportError(
                "Elasticsearch storage not available. Install with: "
                "pip install elasticsearch>=8.0.0"
            )
        
        async def store_article(self, article: dict) -> str:
            raise NotImplementedError("Elasticsearch not available")
        
        async def get_article(self, article_id: str) -> Optional[dict]:
            raise NotImplementedError("Elasticsearch not available")
        
        async def list_articles(self, filters: dict) -> List[dict]:
            raise NotImplementedError("Elasticsearch not available")
        
        async def search_articles(self, query: dict) -> List[dict]:
            raise NotImplementedError("Elasticsearch not available")
        
        async def url_exists(self, url: str) -> bool:
            raise NotImplementedError("Elasticsearch not available")