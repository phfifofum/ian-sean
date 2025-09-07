"""
Elasticsearch Search Utility
Centralized search functionality for Elasticsearch operations
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from elasticsearch import AsyncElasticsearch

logger = logging.getLogger(__name__)

class ElasticsearchSearch:
    """
    Centralized Elasticsearch search utility
    Handles all search operations independently from storage services
    """
    
    def __init__(self, es_host: str = "localhost", es_port: int = 9200, index_name: str = None):
        self.es = AsyncElasticsearch([f"http://{es_host}:{es_port}"])
        self.index_name = index_name  # Must be provided by caller - no hardcoded default
        logger.info(f"ElasticsearchSearch initialized for {es_host}:{es_port} with index: {index_name}")
    
    async def search_articles(self, query_params: Dict[str, Any]) -> List[Dict]:
        """
        Execute article search with flexible parameters
        
        Args:
            query_params: Search parameters including q, limit, filters, etc.
            
        Returns:
            List of matching articles
        """
        try:
            # Build the search query
            search_query = self._build_search_query(query_params)
            
            # Execute search
            response = await self.es.search(
                index=self.index_name,
                body=search_query
            )
            
            # Format results
            articles = []
            for hit in response['hits']['hits']:
                article = self._format_search_result(hit)
                articles.append(article)
            
            logger.info(f"Found {len(articles)} articles for query: {query_params.get('q', 'N/A')}")
            return articles
            
        except Exception as e:
            logger.error(f"Elasticsearch search failed: {e}")
            return []
    
    def _build_search_query(self, params: Dict[str, Any]) -> Dict:
        """Build Elasticsearch query from parameters"""
        query_term = params.get('q', '')
        limit = params.get('limit', 20)
        search_mode = params.get('search_mode', 'term')
        sort_by = params.get('sort_by', 'relevance')
        
        # Base query structure
        if not query_term:
            # Match all if no search term
            query = {"match_all": {}}
        else:
            # Multi-field search with minimum_should_match for better relevance
            query = {
                "multi_match": {
                    "query": query_term,
                    "fields": [
                        "title^3.0",
                        "summary^2.0", 
                        "all_searchable_text^1.0",
                        "key_entities^1.5",
                        "topics^1.5"
                    ],
                    "type": "best_fields",
                    "fuzziness": "AUTO",
                    "operator": "or",
                    "minimum_should_match": "60%"
                }
            }
        
        # Build filters
        filters = []
        
        # Source filter
        if params.get('source'):
            filters.append({"term": {"source": params['source']}})
        
        # Date filters
        if params.get('days_back'):
            days_back = int(params['days_back'])
            from_date = (datetime.now() - timedelta(days=days_back)).isoformat()
            filters.append({"range": {"created_at": {"gte": from_date}}})
        
        if params.get('hours_back'):
            hours_back = int(params['hours_back'])
            from_date = (datetime.now() - timedelta(hours=hours_back)).isoformat()
            filters.append({"range": {"created_at": {"gte": from_date}}})
        
        # Sentiment filter
        if params.get('sentiment_filter'):
            sentiment = params['sentiment_filter']
            if sentiment == 'positive':
                filters.append({"range": {"sentiment": {"gt": 0.1}}})
            elif sentiment == 'negative':
                filters.append({"range": {"sentiment": {"lt": -0.1}}})
            elif sentiment == 'neutral':
                filters.append({"range": {"sentiment": {"gte": -0.1, "lte": 0.1}}})
        
        # Build final query
        if filters:
            search_query = {
                "bool": {
                    "must": [query],
                    "filter": filters
                }
            }
        else:
            search_query = query
        
        # Sort configuration
        sort_config = []
        if sort_by == 'date':
            sort_config = [{"created_at": {"order": "desc"}}]
        elif sort_by == 'quality':
            sort_config = [{"quality_score": {"order": "desc"}}]
        else:  # relevance
            sort_config = ["_score"]
        
        return {
            "query": search_query,
            "sort": sort_config,
            "size": limit,
            "_source": {
                "excludes": ["all_searchable_text"]  # Exclude large text field from results
            }
        }
    
    def _format_search_result(self, hit: Dict) -> Dict:
        """Format Elasticsearch hit into standard article format"""
        source = hit['_source']
        
        return {
            "id": hit['_id'],
            "title": source.get('title', ''),
            "url": source.get('url', ''),
            "source": source.get('source', ''),
            "author": source.get('author', ''),
            "published_date": source.get('published_date', ''),
            "created_at": source.get('created_at', ''),
            "summary": source.get('summary', ''),
            "content": source.get('content', ''),
            "topics": source.get('topics', []),
            "key_entities": source.get('key_entities', []),
            "people": source.get('people', []),
            "organizations": source.get('organizations', []),
            "locations": source.get('locations', []),
            "sentiment": source.get('sentiment', 0.0),
            "quality_score": source.get('quality_score', 0),
            "credibility_score": source.get('credibility_score', 0),
            "_score": hit.get('_score', 0),
            "match_type_label": "🎯 Elasticsearch"
        }
    
    async def get_article_stats(self) -> Dict[str, Any]:
        """Get basic statistics about stored articles"""
        try:
            # Simple count query
            count_response = await self.es.count(index=self.index_name)
            total_count = count_response.get('count', 0)
            
            if total_count == 0:
                return {
                    "total_articles": 0,
                    "sources_count": 0,
                    "latest_article": "N/A"
                }
            
            # Get basic aggregations (safe ones only)
            agg_response = await self.es.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "sources": {"terms": {"field": "source.keyword", "size": 20}},
                        "latest": {"max": {"field": "created_at"}}
                    }
                }
            )
            
            sources_count = len(agg_response['aggregations']['sources']['buckets'])
            latest_date = agg_response['aggregations']['latest']['value_as_string'] if agg_response['aggregations']['latest']['value'] else "N/A"
            
            return {
                "total_articles": total_count,
                "sources_count": sources_count,
                "latest_article": latest_date
            }
            
        except Exception as e:
            logger.error(f"Failed to get article stats: {e}")
            return {
                "total_articles": 0,
                "sources_count": 0,
                "latest_article": "N/A"
            }
    
    async def article_exists_in_index(self, article_id: str) -> bool:
        """
        Check if an article exists in the current index
        
        Args:
            article_id: The article ID to check
            
        Returns:
            True if article exists in current index, False otherwise
        """
        try:
            response = await self.es.exists(
                index=self.index_name,
                id=article_id
            )
            return response
            
        except Exception as e:
            logger.warning(f"Failed to check if article {article_id} exists in index {self.index_name}: {e}")
            return False
    
    async def close(self):
        """Close Elasticsearch connection"""
        if self.es:
            await self.es.close()

# Convenience function
async def search_elasticsearch(query_params: Dict[str, Any]) -> List[Dict]:
    """
    Convenience function for Elasticsearch search
    
    Args:
        query_params: Search parameters
        
    Returns:
        List of articles
    """
    search = ElasticsearchSearch()
    try:
        return await search.search_articles(query_params)
    finally:
        await search.close()