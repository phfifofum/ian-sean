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
    Handles relationship-based discovery for any domain model
    """
    
    def __init__(self, neo4j_uri: str = None, neo4j_user: str = None, neo4j_password: str = None, domain_config: dict = None):
        # Use environment variables with fallbacks
        uri = neo4j_uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = neo4j_user or os.getenv("NEO4J_USER", "neo4j")
        password = neo4j_password or os.getenv("NEO4J_PASSWORD", "devpassword")
        
        self.driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
        self.domain_config = domain_config or {}  # Domain-specific configuration passed by caller
        logger.info(f"Neo4jGraphSearch initialized with domain: {domain_config.get('name', 'generic') if domain_config else 'generic'}")
    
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
            
            # Use domain-specific discovery strategies if configured
            if self.domain_config and self.domain_config.get('discovery_strategies'):
                strategies = self.domain_config['discovery_strategies']
            else:
                # Default to news article discovery strategies
                strategies = [
                    self._entity_based_discovery,
                    self._topic_based_discovery,
                    self._source_based_discovery,
                    self._relationship_based_discovery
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
        # Get node labels from domain config or use defaults
        entity_label = self.domain_config.get('entity_label', 'Entity')
        article_label = self.domain_config.get('article_label', 'Article')
        mentions_relationship = self.domain_config.get('mentions_relationship', 'MENTIONS')
        
        query_cypher = f"""
        MATCH (e:{entity_label})
        WHERE toLower(e.name) CONTAINS toLower($search_term)
        MATCH (a:{article_label})-[:{mentions_relationship}]->(e:{entity_label})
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
        # Get node labels from domain config or use defaults
        topic_label = self.domain_config.get('topic_label', 'Topic')
        article_label = self.domain_config.get('article_label', 'Article')
        covers_relationship = self.domain_config.get('covers_relationship', 'COVERS')
        
        query_cypher = f"""
        MATCH (t:{topic_label})
        WHERE toLower(t.name) CONTAINS toLower($search_term)
        MATCH (a:{article_label})-[:{covers_relationship}]->(t:{topic_label})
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
        # Get node labels from domain config or use defaults
        source_label = self.domain_config.get('source_label', 'Source')
        article_label = self.domain_config.get('article_label', 'Article')
        published_by_relationship = self.domain_config.get('published_by_relationship', 'PUBLISHED_BY')
        
        query_cypher = f"""
        MATCH (s:{source_label})
        WHERE toLower(s.domain) CONTAINS toLower($search_term) OR toLower(s.name) CONTAINS toLower($search_term)
        MATCH (a:{article_label})-[:{published_by_relationship}]->(s:{source_label})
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
        # Get node labels from domain config or use defaults
        entity_label = self.domain_config.get('entity_label', 'Entity')
        article_label = self.domain_config.get('article_label', 'Article')
        mentions_relationship = self.domain_config.get('mentions_relationship', 'MENTIONS')
        
        query_cypher = f"""
        // First find articles that directly match the query
        MATCH (e:{entity_label})
        WHERE toLower(e.name) CONTAINS toLower($search_term)
        MATCH (primary:{article_label})-[:{mentions_relationship}]->(e:{entity_label})
        
        // Then find other articles that share entities with those primary articles
        MATCH (primary)-[:{mentions_relationship}]->(shared:{entity_label})<-[:{mentions_relationship}]-(related:{article_label})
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
    
    async def kyc_compliance_discovery(self, query: str, limit: int = 5) -> List[Dict]:
        """
        Discover KYC compliance relationships through graph traversal
        Returns actual Elasticsearch document UUIDs from kyc_knowledge_base
        
        Args:
            query: Search query for compliance topics
            limit: Maximum number of results to return
            
        Returns:
            List of compliance relationships with actual ES document UUIDs
        """
        try:
            # Import here to avoid circular imports
            from src.utils.elasticsearch_search import ElasticsearchSearch
            
            results = []
            es_search = ElasticsearchSearch(index_name="kyc_knowledge_base")
            
            try:
                # Strategy 1: Find all nodes with content/title matching search term
                cypher_query = """
                MATCH (n)
                WHERE (n.content IS NOT NULL AND toLower(n.content) CONTAINS toLower($search_term))
                   OR (n.title IS NOT NULL AND toLower(n.title) CONTAINS toLower($search_term))
                RETURN n.id as node_id, n.title as title, 
                       n.authority as authority, n.department as department,
                       n.category as category, n.content as content,
                       labels(n) as node_labels
                LIMIT $result_limit
                """
                
                async with self.driver.session() as session:
                    neo_result = await session.run(cypher_query, search_term=query, result_limit=limit)
                    
                    async for record in neo_result:
                        # For Neo4j nodes that have UUIDs (new nodes), use them directly
                        node_id = record["node_id"]
                        node_title = record["title"]
                        node_labels = record["node_labels"]
                        
                        # Determine if this is a UUID (new nodes) or old-style ID
                        if node_id and ('-' in str(node_id) or len(str(node_id)) > 20):
                            # This is a UUID - use it directly as ES document ID
                            compliance_result = {
                                "id": node_id,  # Use actual Neo4j UUID which matches ES UUID
                                "relationship_type": "GRAPH_DISCOVERY",
                                "title": node_title,
                                "source": record.get("authority") or record.get("department", "Unknown"),
                                "authority": record.get("authority", ""),
                                "department": record.get("department", ""),
                                "category": record.get("category", ""),
                                "node_labels": node_labels,
                                "relationship_strength": 0.9,
                                "match_reason": f"Neo4j discovered document '{node_title}' with content related to '{query}'",
                                "discovery_method": "KYC Graph Discovery",
                                "_score": 0.9,
                                "match_type_label": f"🕸️ Graph RAG ({'/'.join(node_labels)})"
                            }
                            results.append(compliance_result)
                        else:
                            # Old-style ID - try to find matching ES document by content similarity
                            search_terms = node_title.lower() if node_title else ""
                            if "due diligence" in search_terms:
                                es_query = "due diligence"
                            elif "money laundering" in search_terms:
                                es_query = "money laundering"
                            else:
                                es_query = " ".join(node_title.split()[:3]) if node_title else query
                            
                            # Search in ES for matching document
                            query_params = {'q': es_query, 'limit': 1}
                            es_docs = await es_search.search_articles(query_params)
                            
                            if es_docs:
                                es_doc = es_docs[0]
                                compliance_result = {
                                    "id": es_doc.get('id'),  # Use actual ES UUID
                                    "relationship_type": "LEGACY_GRAPH_MATCH",
                                    "title": es_doc.get('title', ''),
                                    "source": es_doc.get('source', ''),
                                    "authority": record.get("authority", ""),
                                    "category": record.get("category", ""),
                                    "relationship_strength": 0.8,
                                    "match_reason": f"Neo4j legacy node '{node_title}' matched to document related to '{query}'",
                                    "discovery_method": "KYC Legacy Graph Match",
                                    "_score": 0.8,
                                    "match_type_label": f"🕸️ Graph RAG (Legacy {'/'.join(node_labels)})"
                                }
                                results.append(compliance_result)
                
                # Strategy 2: Find policy-type documents directly in ES 
                policy_query_params = {
                    'q': f"{query} policy OR {query} procedure",
                    'limit': limit
                }
                policy_docs = await es_search.search_articles(policy_query_params)
                
                for doc in policy_docs:
                    if doc.get('document_type') in ['internal_policy', 'aml_policy']:
                        compliance_result = {
                            "id": doc.get('id'),  # Use actual ES UUID
                            "relationship_type": "POLICY_DOCUMENT",
                            "title": doc.get('title', ''),
                            "source": doc.get('source', ''),
                            "department": "Compliance",
                            "relationship_strength": 0.85,
                            "match_reason": f"Found policy document '{doc.get('title', '')}' related to '{query}'",
                            "discovery_method": "KYC Document Search",
                            "_score": 0.85,
                            "match_type_label": "🕸️ Graph RAG (Policy)"
                        }
                        results.append(compliance_result)
                
                logger.info(f"KYC compliance discovery found {len(results)} relationships with actual ES UUIDs")
                return results[:limit]  # Limit final results
                
            finally:
                await es_search.close()
            
        except Exception as e:
            logger.error(f"KYC compliance discovery failed: {e}")
            return []
    
    async def close(self):
        """Close Neo4j connection"""
        if self.driver:
            await self.driver.close()
            logger.info("Neo4j connection closed")
    
    async def close(self):
        """Close Neo4j connection"""
        if self.driver:
            await self.driver.close()

# Convenience function
async def search_neo4j_graph(query: str, limit: int = 10, domain_config: dict = None) -> List[Dict]:
    """
    Convenience function for Neo4j graph search
    
    Args:
        query: Search query
        limit: Maximum results
        domain_config: Domain-specific configuration for node labels and relationships
        
    Returns:
        List of articles discovered through graph relationships
    """
    graph_search = Neo4jGraphSearch(domain_config=domain_config)  # Will use environment variables
    try:
        return await graph_search.graph_discover_articles(query, limit)
    finally:
        await graph_search.close()