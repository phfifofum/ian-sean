"""
Neo4j Graph Search Utility
Centralized Graph RAG search functionality for discovering related articles
"""
import logging
import os
from typing import Dict, Any, List, Optional
from neo4j import AsyncGraphDatabase

logger = logging.getLogger(__name__)

class Neo4jGraphSearch:
    """
    Centralized Neo4j Graph RAG search utility
    Handles relationship-based article discovery
    """
    
    def __init__(self, neo4j_uri: str = None, neo4j_user: str = None, neo4j_password: str = None):
        # Use environment variables with fallbacks
        uri = neo4j_uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = neo4j_user or os.getenv("NEO4J_USER", "neo4j")
        password = neo4j_password or os.getenv("NEO4J_PASSWORD", "devpassword")
        
        self.driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
        logger.info("Neo4jGraphSearch initialized")
    
    async def graph_discover_articles(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Discover articles through graph relationships
        
        Args:
            query: Search query to find related articles
            limit: Maximum number of articles to return
            
        Returns:
            List of articles discovered through graph relationships
        """
        try:
            articles = []
            
            # Try different graph discovery strategies
            strategies = [
                self._entity_based_discovery,
                self._topic_based_discovery,
                self._source_based_discovery,
                self._relationship_based_discovery  # New: Find related articles through shared entities
            ]
            
            for strategy in strategies:
                strategy_results = await strategy(query, limit)
                articles.extend(strategy_results)
                
                # Stop if we have enough results
                if len(articles) >= limit:
                    break
            
            # Deduplicate and limit results
            seen_ids = set()
            unique_articles = []
            for article in articles:
                article_id = article.get('id')
                if article_id and article_id not in seen_ids:
                    seen_ids.add(article_id)
                    unique_articles.append(article)
                    if len(unique_articles) >= limit:
                        break
            
            logger.info(f"Graph discovery found {len(unique_articles)} articles for query: {query}")
            return unique_articles
            
        except Exception as e:
            logger.error(f"Neo4j graph search failed: {e}")
            return []
    
    async def _entity_based_discovery(self, query: str, limit: int) -> List[Dict]:
        """Discover articles through entity relationships"""
        query_cypher = """
        MATCH (e:Entity)
        WHERE toLower(e.name) CONTAINS toLower($search_term)
        MATCH (a:Article)-[:MENTIONS]->(e:Entity)
        RETURN a.id as id, a.title as title, a.url as url, a.source as source,
               a.published_date as published_date, a.summary as summary,
               a.sentiment as sentiment, a.quality_score as quality_score,
               "entity_match" as discovery_method, e.name as anchor_entity
        LIMIT $result_limit
        """
        
        async with self.driver.session() as session:
            result = await session.run(query_cypher, search_term=query, result_limit=limit)
            articles = []
            async for record in result:
                article = self._format_graph_result(record, "Entity Match")
                articles.append(article)
            return articles
    
    async def _topic_based_discovery(self, query: str, limit: int) -> List[Dict]:
        """Discover articles through topic relationships"""
        query_cypher = """
        MATCH (t:Topic)
        WHERE toLower(t.name) CONTAINS toLower($search_term)
        MATCH (a:Article)-[:COVERS]->(t:Topic)
        RETURN a.id as id, a.title as title, a.url as url, a.source as source,
               a.published_date as published_date, a.summary as summary,
               a.sentiment as sentiment, a.quality_score as quality_score,
               "topic_match" as discovery_method, t.name as anchor_topic
        LIMIT $result_limit
        """
        
        async with self.driver.session() as session:
            result = await session.run(query_cypher, search_term=query, result_limit=limit)
            articles = []
            async for record in result:
                article = self._format_graph_result(record, "Topic Match")
                articles.append(article)
            return articles
    
    async def _source_based_discovery(self, query: str, limit: int) -> List[Dict]:
        """Discover articles from relevant sources"""
        query_cypher = """
        MATCH (s:Source)
        WHERE toLower(s.domain) CONTAINS toLower($search_term) OR toLower(s.name) CONTAINS toLower($search_term)
        MATCH (a:Article)-[:PUBLISHED_BY]->(s:Source)
        RETURN a.id as id, a.title as title, a.url as url, a.source as source,
               a.published_date as published_date, a.summary as summary,
               a.sentiment as sentiment, a.quality_score as quality_score,
               "source_match" as discovery_method, s.domain as anchor_source
        LIMIT $result_limit
        """
        
        async with self.driver.session() as session:
            result = await session.run(query_cypher, search_term=query, result_limit=limit)
            articles = []
            async for record in result:
                article = self._format_graph_result(record, "Source Match")
                articles.append(article)
            return articles
    
    async def _relationship_based_discovery(self, query: str, limit: int) -> List[Dict]:
        """Discover related articles through shared entity/topic relationships (2-hop discovery)"""
        query_cypher = """
        // First find articles that directly match the query
        MATCH (e:Entity)
        WHERE toLower(e.name) CONTAINS toLower($search_term)
        MATCH (primary:Article)-[:MENTIONS]->(e:Entity)
        
        // Then find other articles that share entities with those primary articles
        MATCH (primary)-[:MENTIONS]->(shared:Entity)<-[:MENTIONS]-(related:Article)
        WHERE related.id <> primary.id  // Exclude the original articles
        AND NOT toLower(related.title) CONTAINS toLower($search_term)  // Exclude direct matches
        
        // Count shared entities to rank by relationship strength
        WITH related, count(DISTINCT shared) as shared_entity_count, 
             collect(DISTINCT shared.name)[0..3] as sample_shared_entities
        WHERE shared_entity_count >= 2  // Only articles with multiple shared entities
        
        RETURN related.id as id, related.title as title, related.url as url, 
               related.source as source, related.published_date as published_date,
               related.summary as summary, related.sentiment as sentiment, 
               related.quality_score as quality_score,
               "relationship_discovery" as discovery_method,
               shared_entity_count as relationship_strength,
               sample_shared_entities as shared_entities
        ORDER BY shared_entity_count DESC
        LIMIT $result_limit
        """
        
        async with self.driver.session() as session:
            result = await session.run(query_cypher, search_term=query, result_limit=limit)
            articles = []
            async for record in result:
                article = self._format_graph_result(record, "Related Articles")
                # Add relationship metadata
                article["relationship_strength"] = record.get("relationship_strength", 0)
                article["shared_entities"] = record.get("shared_entities", [])
                articles.append(article)
            return articles
    
    def _format_graph_result(self, record: Any, match_type: str) -> Dict:
        """Format Neo4j record into standard article format"""
        return {
            "id": record.get('id', ''),
            "title": record.get('title', ''),
            "url": record.get('url', ''),
            "source": record.get('source', ''),
            "published_date": record.get('published_date', ''),
            "summary": record.get('summary', ''),
            "sentiment": record.get('sentiment', 0.0),
            "quality_score": record.get('quality_score', 0),
            "discovery_method": record.get('discovery_method', ''),
            "anchor_entity": record.get('anchor_entity', ''),
            "anchor_topic": record.get('anchor_topic', ''),
            "anchor_source": record.get('anchor_source', ''),
            "match_type_label": f"🕸️ Graph RAG ({match_type})",
            "search_score": 0.0
        }
    
    async def get_graph_stats(self) -> Dict[str, Any]:
        """Get basic statistics about the graph"""
        try:
            stats_cypher = """
            MATCH (n) 
            RETURN 
                count(n) as total_nodes,
                count{(n:Article)} as articles,
                count{(n:Entity)} as entities,
                count{(n:Topic)} as topics,
                count{(n:Source)} as sources
            """
            
            async with self.driver.session() as session:
                result = await session.run(stats_cypher)
                record = await result.single()
                
                if record:
                    return {
                        "total_nodes": record['total_nodes'],
                        "articles": record['articles'],
                        "entities": record['entities'],
                        "topics": record['topics'],
                        "sources": record['sources']
                    }
                else:
                    return {
                        "total_nodes": 0,
                        "articles": 0,
                        "entities": 0,
                        "topics": 0,
                        "sources": 0
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get graph stats: {e}")
            return {
                "total_nodes": 0,
                "articles": 0,
                "entities": 0,
                "topics": 0,
                "sources": 0
            }
    
    async def close(self):
        """Close Neo4j connection"""
        if self.driver:
            await self.driver.close()

# Convenience function
async def search_neo4j_graph(query: str, limit: int = 10) -> List[Dict]:
    """
    Convenience function for Neo4j graph search
    
    Args:
        query: Search query
        limit: Maximum results
        
    Returns:
        List of articles discovered through graph relationships
    """
    graph_search = Neo4jGraphSearch()  # Will use environment variables
    try:
        return await graph_search.graph_discover_articles(query, limit)
    finally:
        await graph_search.close()