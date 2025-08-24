"""
Database Synchronization Utility
Provides sync functionality to ensure Neo4j Graph RAG is populated with all articles from Elasticsearch
"""
import asyncio
import logging
import json
import os
from typing import Set, List, Dict, Any, Optional
from dotenv import load_dotenv

# Import services
from utils.elasticsearch_search import ElasticsearchSearch
from utils.neo4j_search import Neo4jGraphSearch
from services.news.graph_rag import EnhancedGraphRAGService

logger = logging.getLogger(__name__)

class DatabaseSyncService:
    """Service for syncing articles between Elasticsearch and Neo4j"""
    
    def __init__(self):
        self.es_search = None
        self.neo_search = None
        self.graph_service = None
    
    async def get_elasticsearch_article_ids(self) -> Set[str]:
        """Get all article IDs from Elasticsearch"""
        logger.info("🔍 Getting article IDs from Elasticsearch...")
        
        self.es_search = ElasticsearchSearch()
        try:
            articles = await self.es_search.search_articles({"q": "", "limit": 1000})  # Get all articles
            article_ids = {article.get('id') for article in articles if article.get('id')}
            logger.info(f"✅ Found {len(article_ids)} articles in Elasticsearch")
            return article_ids
        finally:
            if self.es_search:
                await self.es_search.close()
                self.es_search = None
    
    async def get_neo4j_article_ids(self) -> Set[str]:
        """Get all article IDs from Neo4j"""
        logger.info("🕸️ Getting article IDs from Neo4j...")
        
        self.neo_search = Neo4jGraphSearch(
            neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            neo4j_user=os.getenv("NEO4J_USER", "neo4j"), 
            neo4j_password=os.getenv("NEO4J_PASSWORD", "devpassword")
        )
        try:
            async with self.neo_search.driver.session() as session:
                query = """
                MATCH (a:Article)
                RETURN a.id as article_id
                """
                result = await session.run(query)
                article_ids = set()
                async for record in result:
                    if record['article_id']:
                        article_ids.add(record['article_id'])
                
                logger.info(f"✅ Found {len(article_ids)} articles in Neo4j")
                return article_ids
        finally:
            if self.neo_search:
                await self.neo_search.close()
                self.neo_search = None
    
    async def get_article_by_id(self, article_id: str) -> Optional[Dict[str, Any]]:
        """Get full article data by ID from Elasticsearch"""
        es_search = ElasticsearchSearch()
        try:
            # Use a direct Elasticsearch get by ID
            response = await es_search.es.get(index=es_search.index_name, id=article_id)
            if response.get('found'):
                article_data = response['_source']
                article_data['id'] = article_id
                return article_data
            else:
                logger.warning(f"Article {article_id} not found in Elasticsearch")
                return None
        except Exception as e:
            logger.error(f"Error getting article {article_id}: {e}")
            return None
        finally:
            await es_search.close()
    
    async def sync_article_to_neo4j(self, article_id: str, article_data: Dict[str, Any], graph_service: 'EnhancedGraphRAGService') -> bool:
        """Sync a single article from Elasticsearch to Neo4j using shared connection"""
        try:
            logger.info(f"📝 Syncing article to Neo4j: {article_data.get('title', 'Unknown')[:50]}...")
            
            # Extract LLM analysis from article data
            # Articles store analysis in separate fields, not in 'llm_analysis' object
            llm_analysis = article_data.get('llm_analysis')
            if llm_analysis and isinstance(llm_analysis, str):
                try:
                    llm_analysis = json.loads(llm_analysis)
                except:
                    llm_analysis = None
            
            # If no llm_analysis object, reconstruct from individual fields
            if not llm_analysis:
                llm_analysis = {
                    'key_entities': article_data.get('key_entities', []),
                    'topics': article_data.get('topics', []),
                    'people': article_data.get('people', []),
                    'organizations': article_data.get('organizations', []),
                    'locations': article_data.get('locations', []),
                    'sentiment': article_data.get('sentiment', 0.0),
                    'quality_score': article_data.get('quality_score', 0),
                    'credibility_score': article_data.get('credibility_score', 0),
                    'summary': article_data.get('summary', '')
                }
                logger.info(f"📊 Reconstructed analysis: {len(llm_analysis.get('key_entities', []))} entities, {len(llm_analysis.get('topics', []))} topics")
            
            # Store in Neo4j using the shared graph service connection
            neo4j_id = await graph_service.store_article_with_enhanced_relationships(article_data, llm_analysis)
            logger.info(f"✅ Synced article {article_id} to Neo4j with ID: {neo4j_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to sync article {article_id} to Neo4j: {e}")
            return False
    
    async def sync_missing_articles(self, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Sync articles that are in Elasticsearch but missing from Neo4j
        
        Args:
            limit: Optional limit on number of articles to sync
            
        Returns:
            Dict with sync results
        """
        logger.info("🔄 Starting database synchronization...")
        
        try:
            # Get article IDs from both databases
            es_ids = await self.get_elasticsearch_article_ids()
            neo4j_ids = await self.get_neo4j_article_ids()
            
            # Find missing articles
            missing_in_neo4j = es_ids - neo4j_ids
            missing_in_elasticsearch = neo4j_ids - es_ids
            
            logger.info(f"📊 SYNC ANALYSIS:")
            logger.info(f"   Elasticsearch: {len(es_ids)} articles")
            logger.info(f"   Neo4j: {len(neo4j_ids)} articles")
            logger.info(f"   Missing in Neo4j: {len(missing_in_neo4j)} articles")
            logger.info(f"   Missing in Elasticsearch: {len(missing_in_elasticsearch)} articles")
            
            if missing_in_elasticsearch:
                logger.warning(f"⚠️ Articles in Neo4j but missing in Elasticsearch: {list(missing_in_elasticsearch)}")
            
            if not missing_in_neo4j:
                logger.info("✅ All articles are synchronized!")
                return {
                    "status": "already_synced",
                    "elasticsearch_count": len(es_ids),
                    "neo4j_count": len(neo4j_ids),
                    "missing_count": 0,
                    "synced_count": 0
                }
            
            # Apply limit if specified
            articles_to_sync = list(missing_in_neo4j)
            if limit:
                articles_to_sync = articles_to_sync[:limit]
                logger.info(f"🔢 Limiting sync to {limit} articles")
            
            # Sync missing articles to Neo4j using shared connection
            logger.info(f"🔄 Syncing {len(articles_to_sync)} missing articles to Neo4j with shared connection...")
            
            success_count = 0
            
            # Create single Neo4j connection for the entire batch
            graph_service = None
            try:
                graph_service = EnhancedGraphRAGService()
                await graph_service.connect()
                logger.info("✅ Single Neo4j connection established for missing articles sync")
                
                for article_id in articles_to_sync:
                    logger.info(f"📄 Processing article: {article_id}")
                    
                    # Get article data from Elasticsearch
                    article_data = await self.get_article_by_id(article_id)
                    if not article_data:
                        logger.error(f"❌ Could not retrieve article {article_id} from Elasticsearch")
                        continue
                    
                    # Sync to Neo4j using shared connection
                    if await self.sync_article_to_neo4j(article_id, article_data, graph_service):
                        success_count += 1
                    
                    # Small delay to avoid overwhelming the database
                    await asyncio.sleep(0.1)
                    
            finally:
                # Always close the Neo4j connection
                if graph_service:
                    await graph_service.close()
                    logger.info("🔒 Neo4j connection closed after missing articles sync")
            
            logger.info(f"🎉 SYNCHRONIZATION COMPLETE:")
            logger.info(f"   Successfully synced: {success_count}/{len(articles_to_sync)} articles")
            logger.info(f"   Failed: {len(articles_to_sync) - success_count} articles")
            
            if success_count == len(articles_to_sync):
                logger.info("✅ All missing articles successfully synchronized!")
            else:
                logger.warning(f"⚠️ {len(articles_to_sync) - success_count} articles failed to sync")
            
            return {
                "status": "sync_completed",
                "elasticsearch_count": len(es_ids),
                "neo4j_count": len(neo4j_ids) + success_count,
                "missing_count": len(missing_in_neo4j),
                "synced_count": success_count,
                "failed_count": len(articles_to_sync) - success_count
            }
            
        except Exception as e:
            logger.error(f"❌ Synchronization failed: {e}")
            import traceback
            traceback.print_exc()
            return {
                "status": "sync_failed",
                "error": str(e)
            }

    async def sync_specific_articles(self, article_ids: List[str]) -> Dict[str, Any]:
        """
        Sync specific articles to Neo4j using single shared connection (used by data pipeline)
        
        Args:
            article_ids: List of article IDs to sync
            
        Returns:
            Dict with sync results
        """
        logger.info(f"🔄 Syncing {len(article_ids)} specific articles to Neo4j with shared connection...")
        
        success_count = 0
        failed_articles = []
        
        # Create single Neo4j connection for the entire batch
        graph_service = None
        try:
            graph_service = EnhancedGraphRAGService()
            await graph_service.connect()
            logger.info("✅ Single Neo4j connection established for batch sync")
            
            for article_id in article_ids:
                try:
                    # Get article data from Elasticsearch
                    article_data = await self.get_article_by_id(article_id)
                    if not article_data:
                        logger.error(f"❌ Could not retrieve article {article_id} from Elasticsearch")
                        failed_articles.append(article_id)
                        continue
                    
                    # Sync to Neo4j using shared connection
                    if await self.sync_article_to_neo4j(article_id, article_data, graph_service):
                        success_count += 1
                    else:
                        failed_articles.append(article_id)
                    
                    # Small delay to avoid overwhelming the database
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"❌ Failed to sync article {article_id}: {e}")
                    failed_articles.append(article_id)
            
        finally:
            # Always close the Neo4j connection
            if graph_service:
                await graph_service.close()
                logger.info("🔒 Neo4j connection closed after batch sync")
        
        logger.info(f"🎉 Specific article sync complete: {success_count}/{len(article_ids)} synced")
        
        return {
            "status": "sync_completed",
            "total_articles": len(article_ids),
            "synced_count": success_count,
            "failed_count": len(failed_articles),
            "failed_articles": failed_articles
        }


# Convenience functions for easy import
async def sync_missing_articles(limit: Optional[int] = None) -> Dict[str, Any]:
    """Convenience function to sync missing articles"""
    sync_service = DatabaseSyncService()
    return await sync_service.sync_missing_articles(limit)

async def sync_specific_articles(article_ids: List[str]) -> Dict[str, Any]:
    """Convenience function to sync specific articles"""
    sync_service = DatabaseSyncService()
    return await sync_service.sync_specific_articles(article_ids)