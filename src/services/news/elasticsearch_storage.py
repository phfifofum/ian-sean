"""
Elasticsearch Content Storage Service
Replaces SQLite completely - handles all article storage and search
Works hand-in-hand with Neo4j Graph RAG for relationship discovery
"""
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
import asyncio

try:
    from elasticsearch import AsyncElasticsearch
    from elasticsearch.exceptions import NotFoundError, ConnectionError
    ELASTICSEARCH_AVAILABLE = True
except ImportError:
    ELASTICSEARCH_AVAILABLE = False
    AsyncElasticsearch = None

from ..base import ContentStorageService

logger = logging.getLogger(__name__)

class ElasticsearchContentStorage(ContentStorageService):
    """
    Elasticsearch-powered content storage replacing SQLite
    - Full article storage with rich metadata
    - Advanced search capabilities 
    - LLM entity/topic indexing
    - Works with Neo4j for relationship routing
    """
    
    def __init__(self, es_hosts: List[str] = None, index_name: str = "bullion_articles"):
        if not ELASTICSEARCH_AVAILABLE:
            raise ImportError("elasticsearch package not available. Install with: pip install elasticsearch>=8.0.0")
        
        self.hosts = es_hosts or ["http://localhost:9200"]
        self.index_name = index_name
        self.es = AsyncElasticsearch(self.hosts)
        self.initialized = False
        
        logger.info(f"ElasticsearchContentStorage initialized with hosts: {self.hosts}")
    
    async def initialize(self):
        """Public initialization method - ensures index is created"""
        await self._ensure_index()
    
    async def _ensure_index(self):
        """Create index with optimal mapping for our article structure"""
        if self.initialized:
            return
            
        try:
            # Try to get index info instead of using exists() which has issues
            try:
                await self.es.indices.get(index=self.index_name)
                logger.info(f"Elasticsearch index '{self.index_name}' already exists")
                self.initialized = True
                return
            except Exception:
                # Index doesn't exist, create it
                logger.info(f"Creating new Elasticsearch index '{self.index_name}'")
            
            # Professional Elasticsearch mapping following 2025 best practices
            mapping = {
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "content_analyzer": {
                                "type": "standard",
                                "stopwords": "_english_"
                            },
                            "search_analyzer": {
                                "type": "standard",
                                "stopwords": "_english_"
                            }
                        }
                    }
                },
                "mappings": {
                    "properties": {
                        # Core content fields with proper analyzers and boosting
                        "title": {
                            "type": "text",
                            "analyzer": "content_analyzer",
                            "search_analyzer": "search_analyzer",
                            "fields": {
                                "keyword": {"type": "keyword"},
                                "suggest": {"type": "completion"}
                            }
                        },
                        "content": {
                            "type": "text",
                            "analyzer": "content_analyzer",
                            "search_analyzer": "search_analyzer"
                        },
                        "summary": {
                            "type": "text",
                            "analyzer": "content_analyzer",
                            "search_analyzer": "search_analyzer"
                        },
                        "all_searchable_text": {
                            "type": "text",
                            "analyzer": "content_analyzer",
                            "search_analyzer": "search_analyzer"
                        },
                        
                        # Metadata fields
                        "url": {"type": "keyword"},
                        "source": {"type": "keyword"},
                        "author": {"type": "keyword"},
                        "published_date": {"type": "date"},
                        "created_at": {"type": "date"},
                        "language": {"type": "keyword"},
                        
                        # LLM Analysis fields (now searchable for aggregations and filtering)
                        "key_entities": {"type": "keyword"},
                        "people": {"type": "keyword"},
                        "organizations": {"type": "keyword"},
                        "locations": {"type": "keyword"},
                        "main_topics": {"type": "keyword"},
                        "topics": {"type": "keyword"},
                        "related_topics": {"type": "keyword", "index": False},
                        "entity_connections": {"type": "object", "enabled": False},
                        
                        # Analysis metrics
                        "sentiment": {"type": "float"},
                        "credibility_score": {"type": "integer"},
                        "quality_score": {"type": "integer"},
                        "article_type": {"type": "keyword"},
                        "reading_time": {"type": "integer"},
                        "word_count": {"type": "integer"},
                        "bias_indicators": {"type": "text", "index": False},
                        "credibility_indicators": {"type": "text", "index": False},
                        "breaking_news": {"type": "boolean"},
                        "source_fit": {"type": "integer"},
                        
                        # Media content
                        "images": {"type": "text", "index": False},
                        "video_transcript": {"type": "text"},
                        
                        # Graph integration
                        "neo4j_article_id": {"type": "keyword"},
                        "graph_relationships_count": {"type": "integer"},
                        
                        # Legacy compatibility
                        "content_summary": {"type": "text", "copy_to": "summary"},
                        "llm_analysis": {"type": "object", "enabled": False}
                    }
                }
            }
            
            await self.es.indices.create(index=self.index_name, body=mapping)
            logger.info(f"Created Elasticsearch index '{self.index_name}' with optimized mapping")
            self.initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch index: {e}")
            raise
    
    async def store_article(self, article: dict) -> str:
        """Store article in Elasticsearch with rich indexing"""
        await self._ensure_index()
        
        # Use provided UUID or generate new one for consistent ID across all systems
        import uuid
        article_id = article.get('id') or str(uuid.uuid4())
        article['id'] = article_id
        
        # Prepare document for Elasticsearch
        doc = self._prepare_elasticsearch_document(article, article_id)
        
        try:
            # Store in Elasticsearch
            await self.es.index(
                index=self.index_name,
                id=article_id,
                body=doc,
                refresh='wait_for'  # Make immediately searchable
            )
            
            logger.info(f"Stored article {article_id} in Elasticsearch")
            return article_id
            
        except Exception as e:
            logger.error(f"Failed to store article {article_id} in Elasticsearch: {e}")
            raise
    
    def _prepare_elasticsearch_document(self, article: dict, article_id: str) -> dict:
        """Transform article data using unified schema for Elasticsearch storage"""
        
        # Extract unified analysis - either nested in llm_analysis or direct
        analysis = article.get('llm_analysis', {})
        if not analysis:
            # Check if analysis fields are directly in article (new unified schema)
            analysis = article
        
        # Direct field mapping from unified schema
        title = analysis.get('title', article.get('title', ''))
        content = analysis.get('content', article.get('content', ''))
        summary = analysis.get('summary', article.get('summary', ''))
        author = analysis.get('author', article.get('author', ''))
        
        # Entity extraction (unified schema has both individual and combined)
        people = analysis.get('people', [])
        organizations = analysis.get('organizations', [])
        locations = analysis.get('locations', [])
        key_entities = analysis.get('key_entities', [])
        
        # If key_entities is empty, combine individual entity types
        if not key_entities and (people or organizations or locations):
            key_entities = list(set(people + organizations + locations))
        
        # Topic analysis
        topics = analysis.get('topics', [])
        related_topics = analysis.get('related_topics', [])
        
        # Combine all searchable text
        # PURE CONTENT SEARCH - no entity/topic data
        searchable_parts = [
            title,
            summary,
            content[:10000],  # Limit content size  
            author,
        ]
        
        all_searchable_text = ' '.join(filter(None, searchable_parts))
        
        # Prepare unified Elasticsearch document
        doc = {
            # Core fields from unified schema
            "title": title,
            "url": article.get('url', ''),
            "source": article.get('source', ''),
            "author": author,
            "published_date": self._parse_date(analysis.get('published_date') or article.get('published_date')),
            "created_at": datetime.utcnow().isoformat(),
            
            # Content from unified schema
            "content": content,
            "summary": summary,
            "language": analysis.get('language', 'en'),
            
            # Entity and topic data stored for Graph RAG but NOT searchable in Elasticsearch
            # This creates separation: Elasticsearch searches content, Neo4j uses stored entities/topics for relationships
            "key_entities": analysis.get('key_entities', []),
            "people": analysis.get('people', []),
            "organizations": analysis.get('organizations', []),
            "locations": analysis.get('locations', []),
            "main_topics": analysis.get('main_topics', []),
            "topics": analysis.get('topics', []),
            "related_topics": analysis.get('related_topics', []),
            "entity_connections": analysis.get('entity_connections', []),
            
            # Analysis metrics from unified schema
            "sentiment": analysis.get('sentiment', 0.0),
            "credibility_score": analysis.get('credibility_score', 0),
            "quality_score": analysis.get('content_quality', 0),
            "article_type": analysis.get('article_type', ''),
            "reading_time": analysis.get('reading_time', 0),
            "word_count": analysis.get('word_count', 0),
            "bias_indicators": analysis.get('bias_indicators', []),
            "credibility_indicators": analysis.get('credibility_indicators', []),
            "breaking_news": analysis.get('breaking_news', False),
            "source_fit": analysis.get('source_fit', 0),
            
            # Multimedia from unified schema
            "images": analysis.get('images', article.get('images', [])),
            "video_transcript": analysis.get('video_transcript', article.get('video_transcript', '')),
            
            # Search optimization
            "all_searchable_text": all_searchable_text,
            
            # Neo4j integration
            "neo4j_article_id": f"article_{abs(hash(article.get('url', article_id)))}",
            "graph_relationships_count": 0
        }
        
        return doc
    
    def _parse_date(self, date_str) -> Optional[str]:
        """Parse various date formats to ISO format"""
        if not date_str:
            return None
            
        try:
            if isinstance(date_str, str):
                # Handle ISO format
                if 'T' in date_str:
                    return datetime.fromisoformat(date_str.replace('Z', '+00:00')).isoformat()
                # Handle simple date format
                return datetime.strptime(date_str, '%Y-%m-%d').isoformat()
            return date_str
        except Exception:
            logger.warning(f"Could not parse date: {date_str}")
            return None
    
    async def search_articles(self, query: dict) -> List[dict]:
        """
        Enhanced Elasticsearch search with date filtering, multiple search modes, and advanced options
        
        Query Parameters:
        - q: Search term (required)
        - limit: Result limit (default: 20)
        - source: Filter by source domain
        - days_back: Filter articles from last N days (e.g., 2 for last 2 days)
        - hours_back: Filter articles from last N hours  
        - date_from: Start date (YYYY-MM-DD format)
        - date_to: End date (YYYY-MM-DD format)
        - search_mode: 'term', 'semantic', 'topics', 'sentiment' (default: 'term')
        - sort_by: 'relevance', 'date', 'quality' (default: 'relevance')
        - sentiment_filter: 'positive', 'negative', 'neutral'
        - topics: Filter by topics (comma-separated)
        """
        await self._ensure_index()
        
        search_term = query.get('q', '').strip()
        limit = query.get('limit', 20)
        source_filter = query.get('source')
        search_mode = query.get('search_mode', 'term')
        sort_by = query.get('sort_by', 'relevance')
        
        # Date filtering parameters
        days_back = query.get('days_back')
        hours_back = query.get('hours_back')
        date_from = query.get('date_from')
        date_to = query.get('date_to')
        
        # Advanced filtering parameters
        sentiment_filter = query.get('sentiment_filter')
        topics_filter = query.get('topics')
        
        if not search_term:
            # Return recent articles when no query
            return await self._get_recent_articles(limit, source_filter, days_back, hours_back, date_from, date_to)
        
        # Build comprehensive Elasticsearch query with all filters
        es_query = self._build_enhanced_search_query(
            search_term, source_filter, search_mode, 
            days_back, hours_back, date_from, date_to,
            sentiment_filter, topics_filter
        )
        
        # Build sort configuration
        sort_config = self._build_sort_config(sort_by)
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "query": es_query,
                    "size": limit,
                    "sort": sort_config,
                    "highlight": {
                        "fields": {
                            "title": {},
                            "summary": {},
                            "all_searchable_text": {"fragment_size": 150}
                        }
                    },
                    "aggs": {
                        "sources": {"terms": {"field": "source", "size": 10}},
                        "date_histogram": {
                            "date_histogram": {
                                "field": "created_at",
                                "calendar_interval": "day"
                            }
                        }
                    }
                }
            )
            
            articles = []
            for hit in response['hits']['hits']:
                article = self._format_search_result(hit)
                articles.append(article)
            
            # Add aggregation metadata
            aggregations = response.get('aggregations', {})
            
            logger.info(f"Enhanced search for '{search_term}' (mode: {search_mode}, filters: {self._describe_filters(query)}) found {len(articles)} results")
            return articles
            
        except Exception as e:
            logger.error(f"Enhanced Elasticsearch search failed: {e}")
            return []
    
    def _build_search_query(self, search_term: str, source_filter: Optional[str] = None) -> dict:
        """Build professional Elasticsearch multi_match query following 2025 best practices"""
        
        # Primary multi_match query with field boosting (from mapping)
        must_queries = [
            {
                "multi_match": {
                    "query": search_term,
                    "fields": [
                        "title^3.0",           # Highest priority - titles
                        "summary^2.5",         # High priority - summaries 
                        "all_searchable_text^1.2",  # Medium priority - combined content
                        "content^1.0",         # Base priority - full content
                        "video_transcript^0.8" # Lower priority - video content
                    ],
                    "type": "best_fields",     # Best match wins (vs most_fields)
                    "fuzziness": "AUTO",       # Handle typos automatically
                    "operator": "or",          # At least one term must match
                    "minimum_should_match": "75%" # 75% of terms should match for multi-word queries
                }
            }
        ]
        
        # Add fuzzy fallback for very poor matches
        should_queries = [
            {
                "multi_match": {
                    "query": search_term,
                    "fields": ["title^2.0", "summary^1.5", "all_searchable_text^1.0"],
                    "type": "phrase",
                    "boost": 1.5  # Boost exact phrases
                }
            },
            {
                "multi_match": {
                    "query": search_term, 
                    "fields": ["title^1.0", "all_searchable_text^0.8"],
                    "type": "cross_fields",
                    "operator": "and",  # All terms must match somewhere across fields
                    "boost": 0.5  # Low boost for cross-field matches
                }
            }
        ]
        
        # Build final bool query
        query = {
            "bool": {
                "must": must_queries,
                "should": should_queries,
                "minimum_should_match": 1
            }
        }
        
        # Add source filter if specified
        if source_filter:
            query["bool"]["filter"] = [{"term": {"source": source_filter}}]
        
        return query
    
    def _build_enhanced_search_query(self, search_term: str, source_filter: Optional[str], search_mode: str,
                                   days_back: Optional[int], hours_back: Optional[int], 
                                   date_from: Optional[str], date_to: Optional[str],
                                   sentiment_filter: Optional[str], topics_filter: Optional[str]) -> dict:
        """Build comprehensive Elasticsearch query with all filters"""
        from datetime import datetime, timedelta
        
        # Base query based on search mode
        if search_mode == 'term':
            base_query = {
                "multi_match": {
                    "query": search_term,
                    "fields": [
                        "title^3",      # Title most important
                        "summary^2",    # Summary second
                        "all_searchable_text^1",  # Full content baseline
                        "topics^1.5",   # Topics important
                        "source^0.5"    # Source less important
                    ],
                    "type": "best_fields",
                    "fuzziness": "AUTO",
                    "operator": "or"
                }
            }
        elif search_mode == 'semantic':
            base_query = {
                "multi_match": {
                    "query": search_term,
                    "fields": ["summary^2", "all_searchable_text"],
                    "type": "phrase",
                    "slop": 2
                }
            }
        elif search_mode == 'topics':
            base_query = {
                "match": {
                    "topics": {
                        "query": search_term,
                        "operator": "or"
                    }
                }
            }
        elif search_mode == 'sentiment':
            # Search in sentiment-related content
            base_query = {
                "multi_match": {
                    "query": search_term,
                    "fields": ["bias_indicators", "summary", "title"]
                }
            }
        else:
            base_query = {"match_all": {}}
        
        # Build filters
        filters = []
        
        # Source filter
        if source_filter:
            filters.append({"term": {"source": source_filter}})
        
        # Date filters
        date_range = {}
        if days_back:
            from_date = datetime.now() - timedelta(days=int(days_back))
            date_range["gte"] = from_date.isoformat()
        elif hours_back:
            from_date = datetime.now() - timedelta(hours=int(hours_back))
            date_range["gte"] = from_date.isoformat()
        elif date_from:
            date_range["gte"] = f"{date_from}T00:00:00"
        if date_to:
            date_range["lte"] = f"{date_to}T23:59:59"
        
        if date_range:
            filters.append({"range": {"created_at": date_range}})
        
        # Sentiment filter
        if sentiment_filter:
            if sentiment_filter == 'positive':
                filters.append({"range": {"sentiment": {"gte": 0.1}}})
            elif sentiment_filter == 'negative':
                filters.append({"range": {"sentiment": {"lte": -0.1}}})
            elif sentiment_filter == 'neutral':
                filters.append({"range": {"sentiment": {"gte": -0.1, "lte": 0.1}}})
        
        # Topics filter
        if topics_filter:
            topic_list = [topic.strip() for topic in topics_filter.split(',')]
            filters.append({"terms": {"topics.keyword": topic_list}})
        
        # Combine query and filters
        if filters:
            return {
                "bool": {
                    "must": [base_query],
                    "filter": filters
                }
            }
        else:
            return base_query
    
    def _build_sort_config(self, sort_by: str) -> List[dict]:
        """Build sort configuration based on sort_by parameter"""
        if sort_by == 'date':
            return [{"created_at": {"order": "desc"}}]
        elif sort_by == 'quality':
            return [
                {"content_quality": {"order": "desc"}},
                {"_score": {"order": "desc"}},
                {"created_at": {"order": "desc"}}
            ]
        else:  # relevance (default)
            return [
                {"_score": {"order": "desc"}},
                {"created_at": {"order": "desc"}}
            ]
    
    def _describe_filters(self, query: dict) -> str:
        """Create human-readable description of applied filters"""
        filters = []
        
        if query.get('source'):
            filters.append(f"source:{query['source']}")
        if query.get('days_back'):
            filters.append(f"last_{query['days_back']}_days")
        if query.get('hours_back'):
            filters.append(f"last_{query['hours_back']}_hours")
        if query.get('date_from') or query.get('date_to'):
            date_range = f"{query.get('date_from', 'start')}_to_{query.get('date_to', 'now')}"
            filters.append(f"dates:{date_range}")
        if query.get('sentiment_filter'):
            filters.append(f"sentiment:{query['sentiment_filter']}")
        if query.get('topics'):
            filters.append(f"topics:{query['topics']}")
        
        return ', '.join(filters) if filters else 'none'

    async def _get_recent_articles(self, limit: int, source_filter: Optional[str] = None, 
                                 days_back: Optional[int] = None, hours_back: Optional[int] = None,
                                 date_from: Optional[str] = None, date_to: Optional[str] = None) -> List[dict]:
        """Get recent articles when no search query provided"""
        
        query = {"match_all": {}}
        
        if source_filter:
            query = {
                "bool": {
                    "must": [{"match_all": {}}],
                    "filter": [{"term": {"source": source_filter}}]
                }
            }
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "query": query,
                    "size": limit,
                    "sort": [{"created_at": {"order": "desc"}}]
                }
            )
            
            articles = []
            for hit in response['hits']['hits']:
                article = self._format_search_result(hit)
                articles.append(article)
            
            return articles
            
        except Exception as e:
            logger.error(f"Failed to get recent articles: {e}")
            return []
    
    def _format_search_result(self, hit: dict) -> dict:
        """Format Elasticsearch hit to match expected article structure"""
        source = hit['_source']
        
        # Detect which fields matched for labeling
        highlights = hit.get('highlight', {})
        matched_fields = []
        
        if 'title' in highlights:
            matched_fields.append('Title')
        if 'summary' in highlights:
            matched_fields.append('Summary') 
        if 'all_searchable_text' in highlights:
            matched_fields.append('Content')
        
        # Create match type label
        match_type_label = "🎯 Elastic"
        
        # Convert Elasticsearch document back to expected format
        article = {
            'id': hit['_id'],
            'title': source.get('title', ''),
            'url': source.get('url', ''),
            'source': source.get('source', ''),
            'author': source.get('author', ''),
            'published_date': source.get('published_date', ''),
            'content_summary': source.get('summary', ''),
            'created_at': source.get('created_at', ''),
            
            # Add match field information
            'match_fields': matched_fields,
            'match_type_label': match_type_label,
            
            # Unified schema: include analysis fields at root level
            'content': source.get('content', ''),
            'summary': source.get('summary', ''),
            'key_entities': source.get('key_entities', []),
            'people': source.get('people', []),
            'organizations': source.get('organizations', []),
            'locations': source.get('locations', []),
            'main_topics': source.get('main_topics', []),
            'topics': source.get('topics', []),
            'related_topics': source.get('related_topics', []),
            'sentiment': source.get('sentiment', 0.0),
            'credibility_score': source.get('credibility_score', 0),
            'quality_score': source.get('quality_score', 0),
            'article_type': source.get('article_type', ''),
            'language': source.get('language', 'en'),
            'reading_time': source.get('reading_time', 0),
            'word_count': source.get('word_count', 0),
            'bias_indicators': source.get('bias_indicators', []),
            'credibility_indicators': source.get('credibility_indicators', []),
            'breaking_news': source.get('breaking_news', False),
            'entity_connections': source.get('entity_connections', []),
            'source_fit': source.get('source_fit', 0),
            'images': source.get('images', []),
            'video_transcript': source.get('video_transcript', ''),
            
            # Legacy compatibility: nested llm_analysis object
            'llm_analysis': {
                'sentiment': source.get('sentiment', 0.0),
                'credibility_score': source.get('credibility_score', 0),
                'article_type': source.get('article_type', ''),
                'key_entities': source.get('key_entities', []),
                'main_topics': source.get('main_topics', []),
                'people': source.get('people', []),
                'organizations': source.get('organizations', []),
                'locations': source.get('locations', []),
                'topics': source.get('topics', [])
            },
            
            # Add Elasticsearch-specific data
            'search_score': hit.get('_score', 0.0),  # _score not available for get operations
            'neo4j_article_id': source.get('neo4j_article_id'),
        }
        
        # Add highlights if available
        if 'highlight' in hit:
            article['highlights'] = hit['highlight']
        
        return article
    
    async def get_article(self, article_id: str) -> Optional[dict]:
        """Get single article by ID"""
        await self._ensure_index()
        
        try:
            response = await self.es.get(index=self.index_name, id=article_id)
            return self._format_search_result(response)
        except NotFoundError:
            return None
        except Exception as e:
            logger.error(f"Failed to get article {article_id}: {e}")
            return None
    
    async def get_article_by_neo4j_id(self, neo4j_id: str) -> Optional[dict]:
        """Get article by Neo4j ID (for Graph RAG routing)"""
        await self._ensure_index()
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "query": {"term": {"neo4j_article_id": neo4j_id}},
                    "size": 1
                }
            )
            
            if response['hits']['hits']:
                return self._format_search_result(response['hits']['hits'][0])
            return None
            
        except Exception as e:
            logger.error(f"Failed to get article by Neo4j ID {neo4j_id}: {e}")
            return None
    
    async def url_exists(self, url: str) -> bool:
        """Check if URL already exists (for deduplication)"""
        await self._ensure_index()
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "query": {"match_phrase": {"url": url}},
                    "size": 0  # Only need count
                }
            )
            return response['hits']['total']['value'] > 0
        except Exception as e:
            logger.error(f"Failed to check URL existence: {e}")
            return False
    
    async def list_articles(self, filters: dict) -> List[dict]:
        """List articles with filters (replaces SQLite functionality)"""
        await self._ensure_index()
        
        query_parts = []
        
        if filters.get('source'):
            query_parts.append({"term": {"source": filters['source']}})
        
        if filters.get('q'):
            return await self.search_articles(filters)
        
        query = {"match_all": {}}
        if query_parts:
            query = {"bool": {"filter": query_parts}}
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "query": query,
                    "size": filters.get('limit', 100),
                    "sort": [{"created_at": {"order": "desc"}}]
                }
            )
            
            articles = []
            for hit in response['hits']['hits']:
                article = self._format_search_result(hit)
                articles.append(article)
            
            return articles
            
        except Exception as e:
            logger.error(f"Failed to list articles: {e}")
            return []
    
    async def update_graph_relationships_count(self, article_id: str, count: int):
        """Update relationship count from Neo4j (for analytics)"""
        await self._ensure_index()
        
        try:
            await self.es.update(
                index=self.index_name,
                id=article_id,
                body={"doc": {"graph_relationships_count": count}}
            )
        except Exception as e:
            logger.warning(f"Failed to update relationship count for {article_id}: {e}")
    
    async def get_analytics_summary(self) -> dict:
        """Get analytics summary (leveraging Elasticsearch aggregations)"""
        await self._ensure_index()
        
        try:
            response = await self.es.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "total_articles": {"value_count": {"field": "url"}},
                        "sources": {"terms": {"field": "source", "size": 20}},
                        "article_types": {"terms": {"field": "article_type", "size": 10}},
                        "sentiment_avg": {"avg": {"field": "sentiment"}},
                        "recent_articles": {
                            "date_histogram": {
                                "field": "created_at",
                                "calendar_interval": "day"
                            }
                        }
                    }
                }
            )
            
            return {
                "total_articles": response['aggregations']['total_articles']['value'],
                "sources": [{"name": bucket['key'], "count": bucket['doc_count']} 
                           for bucket in response['aggregations']['sources']['buckets']],
                "article_types": [{"name": bucket['key'], "count": bucket['doc_count']} 
                                 for bucket in response['aggregations']['article_types']['buckets']],
                "average_sentiment": response['aggregations']['sentiment_avg']['value'],
                "top_entities": [{"name": bucket['key'], "count": bucket['doc_count']} 
                               for bucket in response['aggregations']['top_entities']['buckets']],
                "top_topics": [{"name": bucket['key'], "count": bucket['doc_count']} 
                              for bucket in response['aggregations']['top_topics']['buckets']],
                "articles_by_day": [{"date": bucket['key_as_string'], "count": bucket['doc_count']} 
                                   for bucket in response['aggregations']['recent_articles']['buckets']]
            }
        except Exception as e:
            logger.error(f"Failed to get analytics: {e}")
            return {}
    
    async def get_article_count(self) -> int:
        """Get total count of articles in the index"""
        try:
            response = await self.es.count(index=self.index_name)
            return response.get('count', 0)
        except Exception as e:
            logger.error(f"Failed to get article count: {e}")
            return 0
    
    async def close(self):
        """Close Elasticsearch connection"""
        if hasattr(self, 'es') and self.es:
            await self.es.close()