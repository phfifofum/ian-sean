"""
Base service abstractions for local → production transitions
Elasticsearch replaces SQLite as the primary content storage
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import sqlite3
import logging

logger = logging.getLogger(__name__)

class SourceStorageService(ABC):
    """Abstraction layer: SQLite → Neo4j → PostgreSQL"""
    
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

class LocalSourceStorage(SourceStorageService):
    """SQLite-based source storage for local development"""
    
    def __init__(self, db_path: str = "./data/sources.db"):
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database for source metadata"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE,
                name TEXT,
                rss_feeds TEXT,
                metadata TEXT,
                authority_score INTEGER DEFAULT 0,
                graph_relationships TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    async def store_source(self, source: dict) -> str:
        """Store source metadata"""
        conn = sqlite3.connect(self.db_path)
        try:
            # Insert or update source
            cursor = conn.execute("""
                INSERT OR REPLACE INTO sources 
                (domain, name, rss_feeds, metadata, authority_score, graph_relationships)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                source['domain'],
                source.get('name', ''),
                json.dumps(source.get('rss_feeds', [])),
                json.dumps(source.get('metadata', {})),
                source.get('authority_score', 0),
                json.dumps(source.get('graph_relationships', {}))
            ))
            
            conn.commit()
            
            # Get the ID of inserted/updated source
            source_id = str(cursor.lastrowid)
            logger.info(f"Stored source {source['domain']} with ID {source_id}")
            return source_id
            
        finally:
            conn.close()
    
    async def query_sources(self, filters: dict) -> List[dict]:
        """Query sources with filters"""
        conn = sqlite3.connect(self.db_path)
        try:
            query = "SELECT * FROM sources WHERE 1=1"
            params = []
            
            if filters.get('domain'):
                query += " AND domain = ?"
                params.append(filters['domain'])
            
            if filters.get('id'):
                query += " AND id = ?"
                params.append(filters['id'])
            
            query += " ORDER BY created_at DESC"
            
            if filters.get('limit'):
                query += " LIMIT ?"
                params.append(filters['limit'])
            
            cursor = conn.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            
            results = []
            for row in cursor.fetchall():
                source = dict(zip(columns, row))
                # Parse JSON fields
                source['rss_feeds'] = json.loads(source['rss_feeds'] or '[]')
                source['metadata'] = json.loads(source['metadata'] or '{}')
                source['graph_relationships'] = json.loads(source['graph_relationships'] or '{}')
                results.append(source)
            
            return results
        finally:
            conn.close()
    
    async def update_source(self, source_id: str, updates: dict) -> bool:
        """Update source metadata"""
        conn = sqlite3.connect(self.db_path)
        try:
            # Build dynamic update query
            set_clause = []
            params = []
            
            for key, value in updates.items():
                if key in ['name', 'domain']:
                    set_clause.append(f"{key} = ?")
                    params.append(value)
                elif key in ['rss_feeds', 'metadata', 'graph_relationships']:
                    set_clause.append(f"{key} = ?")
                    params.append(json.dumps(value))
            
            if set_clause:
                query = f"UPDATE sources SET {', '.join(set_clause)} WHERE id = ?"
                params.append(source_id)
                conn.execute(query, params)
                conn.commit()
                return True
            
            return False
        finally:
            conn.close()
    
    async def get_source(self, source_id: str) -> Optional[dict]:
        """Get single source by ID"""
        sources = await self.query_sources({'id': source_id})
        return sources[0] if sources else None


# Import Elasticsearch storage as the primary implementation
try:
    from .elasticsearch_storage import ElasticsearchContentStorage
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