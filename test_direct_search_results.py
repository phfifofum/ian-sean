#!/usr/bin/env python3
"""
Direct test to see exact articles returned by LLM-expanded search
"""

import asyncio
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_direct_search_results():
    """Test direct search to see exactly which articles are returned"""
    
    print("🔍 TESTING DIRECT SEARCH RESULTS")
    print("=" * 70)
    
    try:
        from src.utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Initialize search utility
        search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Test the same query from the logs
        base_query = "Individual Customer Risk Score Matrix high volume cryptocurrency offshore email"
        
        print(f"📋 BASE QUERY: '{base_query}'")
        print(f"🔍 Using LLM expansion with 5 queries, 3 articles per query")
        
        # Execute the search
        results = await search_util.llm_expanded_search(
            base_query=base_query,
            domain_context="kyc",
            agent_type="kyc",
            num_queries=5,
            limit_per_query=3,
            total_limit=15,
            search_mode="match"
        )
        
        if results.get('success'):
            articles = results.get('final_total_results', [])
            stats = results.get('map_reduce_stats', {})
            
            print(f"\n📊 SEARCH STATISTICS:")
            print(f"   🔢 Queries generated: {stats.get('total_queries', 0)}")
            print(f"   ✅ Successful searches: {stats.get('successful_queries', 0)}")
            print(f"   📊 Total articles found: {stats.get('total_articles_found', 0)}")
            print(f"   ❌ Duplicates removed: {stats.get('duplicates_removed', 0)}")
            print(f"   📋 Final unique results: {len(articles)}")
            
            print(f"\n📚 EXACT ARTICLES RETURNED:")
            print("=" * 70)
            
            for i, article in enumerate(articles):
                title = article.get('title', 'No title')
                source = article.get('source', 'Unknown source')
                score = article.get('_score', 0)
                match_type = article.get('match_type_label', 'Standard')
                content_preview = article.get('content', '')[:150] + "..." if len(article.get('content', '')) > 150 else article.get('content', '')
                
                print(f"\n📄 ARTICLE #{i+1}:")
                print(f"   📋 Title: {title}")
                print(f"   🏢 Source: {source}")
                print(f"   📊 Score: {score:.2f}")
                print(f"   🔍 Match Type: {match_type}")
                print(f"   📝 Content Preview: {content_preview}")
                print(f"   {'─' * 50}")
                
            print(f"\n✅ SEARCH COMPLETED SUCCESSFULLY")
            
        else:
            print(f"❌ SEARCH FAILED: {results.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_direct_search_results())