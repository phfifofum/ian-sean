#!/usr/bin/env python3
"""
Test Unified Search System
Tests the combination of Elasticsearch and Neo4j Graph RAG search with proper deduplication
"""

import asyncio
import sys
import os
sys.path.append('/Users/ian/s2s-agent/saas-agents/src')

from utils.elastic_and_neo_search import ElasticAndNeoSearch

async def test_unified_search():
    """Test the unified search combining Elasticsearch and Neo4j Graph RAG"""
    
    print('🚀 Testing Unified Search (Elasticsearch + Neo4j Graph RAG)')
    print('=' * 60)
    
    # Configure for KYC domain with compliance discovery
    kyc_neo4j_config = {
        'name': 'kyc_compliance',
        'discovery_method': 'compliance',
        'elasticsearch_index': 'kyc_knowledge_base'
    }
    
    # Initialize unified search
    unified_search = ElasticAndNeoSearch(
        elasticsearch_index='kyc_knowledge_base',
        neo4j_domain_config=kyc_neo4j_config
    )
    
    test_queries = ['high risk', 'PEP', 'risk assessment', 'documentation']
    
    for query in test_queries:
        print(f'\n🔍 Testing query: "{query}"')
        print('-' * 40)
        
        try:
            # Use the main search method that combines both systems
            results = await unified_search.db_search(
                query=query,
                agent_type='kyc_agent',
                limit=5
            )
            
            print(f'📊 Results Summary:')
            
            # Debug: print all available keys
            print(f'   Available result keys: {list(results.keys())}')
            
            # Handle different possible key formats  
            es_results = results.get("elasticsearch_results", results.get("local_results", []))
            graph_results = results.get("graph_results", [])
            total_articles = len(results.get("articles", []))
            duplicates = results.get("duplicates_removed", results.get("duplicates_count", "unknown"))
            
            print(f'   Elasticsearch: {len(es_results) if isinstance(es_results, list) else "unknown"} articles')
            print(f'   Neo4j Graph RAG: {len(graph_results)} articles') 
            print(f'   Combined Total: {total_articles} articles')
            print(f'   Duplicates Removed: {duplicates}')
            
            # Debug Graph RAG results
            if len(graph_results) > 0:
                print(f'   Graph RAG Results Preview:')
                for i, graph_article in enumerate(graph_results[:2], 1):
                    print(f'     {i}. {graph_article.get("title", "No title")[:50]}...')
            else:
                print('   📊 Neo4j Graph RAG returned 0 results - checking why...')
            
            if results['articles']:
                print(f'\n📄 Top 3 Combined Results:')
                for i, article in enumerate(results['articles'][:3], 1):
                    source_type = 'ES' if '🎯' in article.get('match_type_label', '') else 'Graph RAG'
                    print(f'   {i}. [{source_type}] {article.get("title", "No title")[:70]}...')
                    if article.get('entity_count'):
                        print(f'      Graph RAG: Connected via {article["entity_count"]} entities')
            else:
                print('   No results found')
                
        except Exception as e:
            print(f'❌ Error testing query "{query}": {e}')
            import traceback
            traceback.print_exc()
    
    print('\n✅ Unified search test completed')
    print('\nThis test demonstrates:')
    print('• Elasticsearch finding articles by text content')
    print('• Neo4j Graph RAG finding articles through entity relationships')
    print('• Proper deduplication of overlapping results')
    print('• Combined scoring and ranking from both systems')

if __name__ == "__main__":
    asyncio.run(test_unified_search())