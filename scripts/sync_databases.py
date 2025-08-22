#!/usr/bin/env python3
"""
Database Synchronization Script
Compare article IDs between Elasticsearch and Neo4j to find missing articles and sync them
"""
import asyncio
import sys
import json
import logging
import os
from pathlib import Path
from typing import Set, List, Dict, Any
from dotenv import load_dotenv

# Setup paths and load environment
sys.path.insert(0, "src")
load_dotenv()

from utils.elasticsearch_search import ElasticsearchSearch
from utils.neo4j_search import Neo4jGraphSearch
from services.elasticsearch_storage import ElasticsearchContentStorage
from services.graph_rag import EnhancedGraphRAGService

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def get_elasticsearch_article_ids() -> Set[str]:
    """Get all article IDs from Elasticsearch"""
    logger.info("🔍 Getting article IDs from Elasticsearch...")
    
    es_search = ElasticsearchSearch()
    try:
        articles = await es_search.search_articles({"q": "", "limit": 1000})  # Get all articles
        article_ids = {article.get('id') for article in articles if article.get('id')}
        logger.info(f"✅ Found {len(article_ids)} articles in Elasticsearch")
        return article_ids
    finally:
        await es_search.close()

async def get_neo4j_article_ids() -> Set[str]:
    """Get all article IDs from Neo4j"""
    logger.info("🕸️ Getting article IDs from Neo4j...")
    
    neo_search = Neo4jGraphSearch(
        neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        neo4j_user=os.getenv("NEO4J_USER", "neo4j"), 
        neo4j_password=os.getenv("NEO4J_PASSWORD", "devpassword")
    )
    try:
        async with neo_search.driver.session() as session:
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
        await neo_search.close()

async def get_article_by_id(article_id: str) -> Dict[str, Any]:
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

async def sync_article_to_neo4j(article_id: str, article_data: Dict[str, Any]) -> bool:
    """Sync a single article from Elasticsearch to Neo4j"""
    try:
        logger.info(f"📝 Syncing article to Neo4j: {article_data.get('title', 'Unknown')[:50]}...")
        
        # Initialize Neo4j service
        graph_service = EnhancedGraphRAGService()
        await graph_service.connect()
        
        # Extract LLM analysis from article data
        llm_analysis = article_data.get('llm_analysis', {})
        if isinstance(llm_analysis, str):
            try:
                llm_analysis = json.loads(llm_analysis)
            except:
                llm_analysis = {}
        
        # Store in Neo4j using the same method as during ingestion
        neo4j_id = await graph_service.store_article_with_enhanced_relationships(article_data, llm_analysis)
        logger.info(f"✅ Synced article {article_id} to Neo4j with ID: {neo4j_id}")
        
        await graph_service.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to sync article {article_id} to Neo4j: {e}")
        return False

async def main():
    """Main synchronization function"""
    logger.info("🔄 Starting database synchronization...")
    
    try:
        # Get article IDs from both databases
        es_ids = await get_elasticsearch_article_ids()
        neo4j_ids = await get_neo4j_article_ids()
        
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
            return
        
        # Sync missing articles to Neo4j
        logger.info(f"🔄 Syncing {len(missing_in_neo4j)} missing articles to Neo4j...")
        
        success_count = 0
        for article_id in missing_in_neo4j:
            logger.info(f"📄 Processing article: {article_id}")
            
            # Get article data from Elasticsearch
            article_data = await get_article_by_id(article_id)
            if not article_data:
                logger.error(f"❌ Could not retrieve article {article_id} from Elasticsearch")
                continue
            
            # Sync to Neo4j
            if await sync_article_to_neo4j(article_id, article_data):
                success_count += 1
            
            # Small delay to avoid overwhelming the database
            await asyncio.sleep(0.5)
        
        logger.info(f"🎉 SYNCHRONIZATION COMPLETE:")
        logger.info(f"   Successfully synced: {success_count}/{len(missing_in_neo4j)} articles")
        logger.info(f"   Failed: {len(missing_in_neo4j) - success_count} articles")
        
        if success_count == len(missing_in_neo4j):
            logger.info("✅ All missing articles successfully synchronized!")
        else:
            logger.warning(f"⚠️ {len(missing_in_neo4j) - success_count} articles failed to sync")
        
    except Exception as e:
        logger.error(f"❌ Synchronization failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)