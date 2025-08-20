"""
Base service abstractions for local → production transitions
Following the service abstraction pattern from the project plans
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import sqlite3
import logging
import aiofiles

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
    """Abstraction: Local files → S3 → Cloud storage"""
    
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

class NewsIntelligenceService(ABC):
    """Intelligence abstraction - always Claude Sonnet 4"""
    
    @abstractmethod
    async def analyze_content(self, content: str) -> dict:
        pass
    
    @abstractmethod
    async def interpret_query(self, query: str) -> dict:
        pass
    
    @abstractmethod
    async def build_relationships(self, articles: List[dict]) -> dict:
        pass
    
    @abstractmethod
    async def analyze_source(self, domain: str, sample_content: str) -> dict:
        pass

# Local development implementations
class LocalSourceStorage(SourceStorageService):
    """SQLite for local development"""
    
    def __init__(self, db_path: str = "./data/sources.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY,
                domain TEXT UNIQUE NOT NULL,
                name TEXT,
                rss_feeds TEXT, -- JSON string for simplicity
                metadata TEXT,  -- LLM-extracted metadata as JSON
                graph_relationships TEXT, -- Future Neo4j preparation
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    async def store_source(self, source: dict) -> str:
        """Store source in SQLite"""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("""
                INSERT OR REPLACE INTO sources 
                (domain, name, rss_feeds, metadata, graph_relationships)
                VALUES (?, ?, ?, ?, ?)
            """, (
                source['domain'],
                source.get('name', ''),
                json.dumps(source.get('rss_feeds', [])),
                json.dumps(source.get('metadata', {})),
                json.dumps(source.get('graph_relationships', {}))
            ))
            conn.commit()
            
            # Get the source ID
            cursor = conn.execute("SELECT id FROM sources WHERE domain = ?", (source['domain'],))
            source_id = str(cursor.fetchone()[0])
            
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
            
            if filters.get('id'):
                query += " AND id = ?"
                params.append(filters['id'])
            
            if filters.get('domain'):
                query += " AND domain = ?"
                params.append(filters['domain'])
            
            if filters.get('category'):
                query += " AND json_extract(metadata, '$.category') = ?"
                params.append(filters['category'])
            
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

class LocalContentStorage(ContentStorageService):
    """File system + SQLite for local development"""
    
    def __init__(self, base_path: str = "./data/articles"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.db_path = "./data/articles.db"
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database for article metadata"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id TEXT PRIMARY KEY,
                title TEXT,
                url TEXT UNIQUE,
                source TEXT,
                author TEXT,
                published_date TEXT,
                content_summary TEXT,
                llm_analysis TEXT,
                file_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    async def store_article(self, article: dict) -> str:
        """Store article in file system + SQLite metadata"""
        article_id = f"{article['source']}_{abs(hash(article['url']))}"
        
        # Store full content as JSON file
        file_path = self.base_path / f"{article_id}.json"
        async with aiofiles.open(file_path, 'w') as f:
            await f.write(json.dumps(article, indent=2, default=str))
        
        # Store metadata in SQLite
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("""
                INSERT OR REPLACE INTO articles 
                (id, title, url, source, author, published_date, content_summary, llm_analysis, file_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article_id,
                article.get('title', ''),
                article.get('url', ''),
                article.get('source', ''),
                article.get('author', ''),
                article.get('published_date', ''),
                article.get('summary', ''),
                json.dumps(article.get('llm_analysis', {})),
                str(file_path)
            ))
            conn.commit()
            
            logger.info(f"Stored article {article_id} from {article.get('source', 'unknown')}")
            return article_id
        finally:
            conn.close()
    
    async def get_article(self, article_id: str) -> Optional[dict]:
        """Get article by ID"""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute("SELECT file_path FROM articles WHERE id = ?", (article_id,))
            result = cursor.fetchone()
            
            if result:
                file_path = result[0]
                if Path(file_path).exists():
                    async with aiofiles.open(file_path, 'r') as f:
                        content = await f.read()
                        return json.loads(content)
            
            return None
        finally:
            conn.close()
    
    async def list_articles(self, filters: dict) -> List[dict]:
        """List articles with filters"""
        conn = sqlite3.connect(self.db_path)
        try:
            query = "SELECT * FROM articles WHERE 1=1"
            params = []
            
            if filters.get('source'):
                query += " AND source = ?"
                params.append(filters['source'])
            
            query += " ORDER BY created_at DESC"
            
            if filters.get('limit'):
                query += " LIMIT ?"
                params.append(filters['limit'])
            
            cursor = conn.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            
            results = []
            for row in cursor.fetchall():
                article_meta = dict(zip(columns, row))
                article_meta['llm_analysis'] = json.loads(article_meta['llm_analysis'] or '{}')
                results.append(article_meta)
            
            return results
        finally:
            conn.close()
    
    async def search_articles(self, query: dict) -> List[dict]:
        """Search articles using SQLite FTS"""
        conn = sqlite3.connect(self.db_path)
        try:
            search_term = query.get('q', '')
            
            cursor = conn.execute("""
                SELECT * FROM articles 
                WHERE title LIKE ? OR content_summary LIKE ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (f"%{search_term}%", f"%{search_term}%", query.get('limit', 20)))
            
            columns = [desc[0] for desc in cursor.description]
            results = []
            for row in cursor.fetchall():
                article_meta = dict(zip(columns, row))
                article_meta['llm_analysis'] = json.loads(article_meta['llm_analysis'] or '{}')
                results.append(article_meta)
            
            return results
        finally:
            conn.close()