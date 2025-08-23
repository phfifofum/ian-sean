"""
News Services

Core services for the news intelligence system including:
- Data acquisition from multiple channels (RSS, websites, Metal Daily)
- Elasticsearch storage and search capabilities
- Graph RAG for relationship discovery
- AI-powered content analysis and intelligence

Key Services:
- data_acquisition/: Multi-channel content ingestion
- elasticsearch_storage.py: Advanced search and storage
- graph_rag.py: Knowledge graph and relationship analysis
- intelligence.py: AI content analysis and processing
"""

from .elasticsearch_storage import ElasticsearchStorageService
from .graph_rag import GraphRAGService
from .intelligence import IntelligenceService

__all__ = [
    'ElasticsearchStorageService',
    'GraphRAGService', 
    'IntelligenceService'
]