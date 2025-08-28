#!/usr/bin/env python3
"""
Test LLM-powered query expansion and map-reduce search
"""

import asyncio
import logging

# Configure logging to see the search process
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_llm_search_expansion():
    """Test Claude Sonnet 4 query expansion with map-reduce search"""
    
    print("🧪 TESTING LLM-POWERED QUERY EXPANSION")
    print("=" * 70)
    
    try:
        from src.utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Initialize search utility for KYC domain
        search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Test query expansion for KYC domain
        base_query = "cryptocurrency trading risk assessment"
        
        print(f"📋 BASE QUERY: '{base_query}'")
        print(f"🌍 DOMAIN: KYC/AML compliance")
        
        print(f"\n{'='*70}")
        print("🤖 STEP 1: LLM QUERY EXPANSION")
        print("="*70)
        
        # Test LLM-expanded search
        results = await search_util.llm_expanded_search(
            base_query=base_query,
            domain_context="kyc",
            agent_type="kyc",
            num_queries=5,
            limit_per_query=3,
            total_limit=10,
            search_mode="match"
        )
        
        print(f"\n{'='*70}")
        print("📊 FINAL RESULTS")
        print("="*70)
        
        if results.get('success'):
            stats = results.get('map_reduce_stats', {})
            articles = results.get('final_total_results', [])
            
            print(f"✅ SUCCESS!")
            print(f"   🔢 Queries generated: {stats.get('total_queries', 0)}")
            print(f"   ✅ Successful searches: {stats.get('successful_queries', 0)}")
            print(f"   ❌ Failed searches: {stats.get('failed_queries', 0)}")
            print(f"   📊 Total articles found: {stats.get('total_articles_found', 0)}")
            print(f"   🎯 Unique articles: {stats.get('unique_articles', 0)}")
            print(f"   ❌ Duplicates removed: {stats.get('duplicates_removed', 0)}")
            print(f"   📋 Final results: {len(articles)}")
            
            print(f"\n📋 FOUND POLICIES:")
            for i, article in enumerate(articles[:5]):  # Show first 5
                title = article.get('title', 'No title')
                source = article.get('source', 'Unknown source')
                score = article.get('_score', 0)
                print(f"   #{i+1}. {title}")
                print(f"       📊 Score: {score:.2f} | 🏢 Source: {source}")
            
            if len(articles) > 5:
                print(f"       ... and {len(articles) - 5} more results")
                
        else:
            print(f"❌ SEARCH FAILED: {results.get('error', 'Unknown error')}")
            
        print(f"\n{'='*70}")
        print("🧪 LLM QUERY EXPANSION TEST COMPLETED")
        print("="*70)
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm_search_expansion())