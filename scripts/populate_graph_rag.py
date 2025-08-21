#!/usr/bin/env python3
"""
Populate Graph RAG with existing Elasticsearch articles
This script will take all articles from Elasticsearch and add them to Neo4j Graph RAG
"""
import os
import asyncio
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
script_dir = Path(__file__).parent
project_dir = script_dir.parent
load_dotenv(project_dir / ".env")

import sys
src_dir = project_dir / "src"
sys.path.insert(0, str(src_dir))

from services.base import LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def populate_graph_rag():
    """Populate Graph RAG with existing Elasticsearch articles"""
    logger.info("🕸️ Starting Graph RAG population from Elasticsearch")
    
    # Initialize services
    content_storage = LocalContentStorage()
    
    # Get API key for intelligence service
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        logger.error("❌ ANTHROPIC_API_KEY not found")
        return
    
    intelligence_service = LocalIntelligenceService(anthropic_api_key=api_key)
    
    # Initialize Graph RAG
    try:
        graph_service = EnhancedGraphRAGService()
        await graph_service.connect()  # CRITICAL: Must call connect() to initialize driver
        logger.info("✅ Connected to Neo4j Graph RAG")
    except Exception as e:
        logger.error(f"❌ Failed to connect to Graph RAG: {e}")
        raise  # ERROR OUT - this is critical for testing
    
    try:
        # Get all articles from Elasticsearch
        logger.info("📊 Fetching all articles from Elasticsearch...")
        all_articles = await content_storage.list_articles({"limit": 1000})
        logger.info(f"Found {len(all_articles)} articles in Elasticsearch")
        
        if not all_articles:
            logger.warning("No articles found in Elasticsearch")
            return
            
        # Process each article and add to Graph RAG
        success_count = 0
        for i, article in enumerate(all_articles, 1):
            try:
                article_id = article.get('id')
                if not article_id:
                    logger.warning(f"Article {i} missing ID, skipping")
                    continue
                    
                logger.info(f"🔄 Processing article {i}/{len(all_articles)}: {article.get('title', 'Unknown')[:50]}...")
                
                # Get full article data for analysis
                full_article = await content_storage.get_article(article_id)
                if not full_article:
                    logger.warning(f"Could not retrieve full article data for {article_id}")
                    continue
                
                # Check analysis data using unified schema approach
                main_topics = full_article.get('main_topics', [])
                topics = full_article.get('topics', [])
                key_entities = full_article.get('key_entities', [])
                people = full_article.get('people', [])
                organizations = full_article.get('organizations', [])
                locations = full_article.get('locations', [])
                
                # Unified schema: entities are primarily in key_entities field
                has_topics = bool(main_topics or topics)
                has_entities = bool(key_entities or people or organizations or locations)
                
                # Debug the fields
                logger.info(f"🔍 Debug {article_id}: key_entities={len(key_entities)}, main_topics={len(main_topics)}, topics={len(topics)}, people={len(people)}")
                logger.info(f"🔍 has_topics={has_topics}, has_entities={has_entities}")
                
                # For unified schema, key_entities is the primary field
                if key_entities:
                    logger.info(f"✅ Article has unified analysis: {len(key_entities)} key_entities")
                elif has_topics or has_entities:
                    logger.info(f"✅ Article has legacy analysis: topics={len(main_topics or topics)}, entities={len(people + organizations + locations)}")
                else:
                    logger.warning(f"❌ Skipping {article_id} - no topic or entity analysis data")
                    continue
                
                # Create combined analysis data structure for Graph RAG
                # For unified schema, ensure we use the available data
                combined_topics = topics or main_topics or []
                combined_entities = key_entities or (people + organizations + locations) or []
                
                llm_analysis = {
                    'topics': combined_topics,
                    'main_topics': main_topics,
                    'key_entities': key_entities,
                    'people': full_article.get('people', []),
                    'organizations': full_article.get('organizations', []),
                    'locations': full_article.get('locations', []),
                    'sentiment': full_article.get('sentiment', 0.0),
                    'quality_score': full_article.get('quality_score', 0)
                }
                
                # Add article to Graph RAG using the enhanced method
                await graph_service.store_article_with_enhanced_relationships(
                    article=full_article,
                    analysis=llm_analysis
                )
                
                success_count += 1
                logger.info(f"✅ Added article {i}/{len(all_articles)} to Graph RAG")
                
                # Small delay to avoid overwhelming Neo4j
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"❌ Failed to process article {i}: {e}")
                raise  # ERROR OUT for testing - don't continue if articles fail
        
        logger.info(f"🎉 Graph RAG population complete! Successfully processed {success_count}/{len(all_articles)} articles")
        
        # CRITICAL: Fail if no articles were processed
        if success_count == 0:
            raise RuntimeError(f"❌ CRITICAL FAILURE: 0/{len(all_articles)} articles were processed successfully!")
        
        # Test the graph by running a simple query
        logger.info("🔍 Testing Graph RAG with sample search...")
        try:
            test_result = await graph_service.enhanced_search("gold", search_type="hybrid")
            if test_result and test_result.get("results"):
                related_count = len(test_result["results"].get("graph_results", []))
                logger.info(f"✅ Graph RAG test successful! Found {related_count} related articles for 'gold'")
            else:
                logger.warning("⚠️ Graph RAG test returned no results")
        except Exception as e:
            logger.error(f"❌ Graph RAG test failed: {e}")
            
    except Exception as e:
        logger.error(f"❌ Graph RAG population failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(populate_graph_rag())