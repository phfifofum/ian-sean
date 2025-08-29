#!/usr/bin/env python3
"""
Search Fan-Out Deduplication Unit Test
======================================

Unit test to show exactly which articles are returned during the LLM-expanded 
search fan-out and how deduplication works across multiple queries.
"""

import asyncio
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_search_fanout_deduplication():
    """Test the search fan-out and deduplication process in detail"""
    
    print("🔍 TESTING SEARCH FAN-OUT AND DEDUPLICATION")
    print("=" * 80)
    
    try:
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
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
        
        # Test query that should generate multiple related searches
        base_query = "Individual Customer Risk Score Matrix high volume cryptocurrency offshore email"
        
        print(f"📋 BASE QUERY: '{base_query}'")
        print(f"🔍 Testing LLM expansion with detailed article tracking\n")
        
        # Let's test the individual queries that would be generated manually
        # to see the fan-out and deduplication process
        test_queries = [
            "Individual Customer Risk Score Matrix high volume cryptocurrency offshore email",
            "Enhanced due diligence triggers cryptocurrency transactions offshore jurisdictions high risk customers",
            "Customer risk assessment procedures digital assets virtual currency AML compliance monitoring", 
            "High risk customer classification criteria offshore banking cryptocurrency exchange regulatory requirements",
            "Transaction monitoring thresholds cryptocurrency volume limits suspicious activity reporting documentation"
        ]
        
        print(f"🔍 TESTING {len(test_queries)} QUERIES FOR FAN-OUT ANALYSIS:")
        for i, query in enumerate(test_queries, 1):
            print(f"   📋 Query #{i}: {query}")
        
        # Execute searches for each query individually to track articles
        all_query_results = {}
        total_articles_found = 0
        
        print(f"\n{'='*80}")
        print("🔄 EXECUTING FAN-OUT SEARCHES:")
        print("="*80)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n📋 EXECUTING QUERY #{i}:")
            print(f"   🔍 Query: {query}")
            
            result = await search_util.db_search(
                query=query,
                agent_type="kyc",
                limit=3,  # Limit per query
                search_mode="match",
                sort_by="relevance"
            )
            
            if result.get('success', False):
                articles = result.get('articles', [])
                all_query_results[query] = articles
                total_articles_found += len(articles)
                
                print(f"   ✅ Found {len(articles)} articles:")
                for j, article in enumerate(articles):
                    title = article.get('title', 'No title')
                    score = article.get('_score', 0)
                    source = article.get('source', 'Unknown')
                    print(f"      📄 #{j+1}: {title} (score: {score:.2f}) - {source}")
            else:
                print(f"   ❌ Query failed: {result.get('error', 'Unknown error')}")
        
        # Now perform deduplication analysis
        print(f"\n{'='*80}")
        print("🔄 DEDUPLICATION ANALYSIS:")
        print("="*80)
        
        # Collect all articles and deduplicate by title
        all_articles = []
        title_to_first_occurrence = {}
        
        for query, articles in all_query_results.items():
            for article in articles:
                title = article.get('title', 'No title')
                if title not in title_to_first_occurrence:
                    title_to_first_occurrence[title] = article
                    all_articles.append(article)
        
        duplicates_removed = total_articles_found - len(all_articles)
        
        # Create results structure similar to what would be returned
        results = {
            'success': True,
            'final_total_results': all_articles,
            'map_reduce_stats': {
                'total_queries': len(test_queries),
                'successful_queries': len([r for r in all_query_results.values() if r]),
                'total_articles_found': total_articles_found,
                'duplicates_removed': duplicates_removed,
                'final_unique_results': len(all_articles)
            },
            'query_breakdown': all_query_results
        }
        
        if results.get('success'):
            articles = results.get('final_total_results', [])
            stats = results.get('map_reduce_stats', {})
            query_breakdown = results.get('query_breakdown', {})
            
            print("📊 SEARCH STATISTICS:")
            print(f"   🔢 Queries generated: {stats.get('total_queries', 0)}")
            print(f"   ✅ Successful searches: {stats.get('successful_queries', 0)}")
            print(f"   📊 Total articles found: {stats.get('total_articles_found', 0)}")
            print(f"   ❌ Duplicates removed: {stats.get('duplicates_removed', 0)}")
            print(f"   📋 Final unique results: {len(articles)}")
            
            print(f"\n{'='*80}")
            print("🔍 QUERY-BY-QUERY BREAKDOWN:")
            print("="*80)
            
            # Show per-query results if available in breakdown
            if query_breakdown:
                for i, (query, query_results) in enumerate(query_breakdown.items(), 1):
                    print(f"\n📋 QUERY #{i}: {query}")
                    print(f"   📊 Articles found: {len(query_results)}")
                    for j, article in enumerate(query_results):
                        title = article.get('title', 'No title')
                        score = article.get('_score', 0)
                        source = article.get('source', 'Unknown')
                        print(f"      📄 #{j+1}: {title} (score: {score:.2f}) - {source}")
                    print(f"   {'─' * 60}")
            
            print(f"\n{'='*80}")
            print("📚 ALL UNIQUE ARTICLES AFTER DEDUPLICATION:")
            print("="*80)
            
            # Group articles by title to show what got deduplicated
            title_counts = {}
            for article in articles:
                title = article.get('title', 'No title')
                title_counts[title] = title_counts.get(title, 0) + 1
            
            # Show final deduplicated results
            for i, article in enumerate(articles):
                title = article.get('title', 'No title')
                source = article.get('source', 'Unknown source')
                score = article.get('_score', 0)
                match_type = article.get('match_type_label', 'Standard')
                content_length = len(article.get('content', ''))
                
                print(f"\n📄 ARTICLE #{i+1}:")
                print(f"   📋 Title: {title}")
                print(f"   🏢 Source: {source}")
                print(f"   📊 Relevance Score: {score:.2f}")
                print(f"   🔍 Match Type: {match_type}")
                print(f"   📝 Content Length: {content_length} characters")
                
                # Show content preview
                content_preview = article.get('content', '')[:200] + "..." if len(article.get('content', '')) > 200 else article.get('content', '')
                print(f"   📄 Content Preview: {content_preview}")
                print(f"   {'─' * 70}")
                
            print(f"\n{'='*80}")
            print("🔍 DEDUPLICATION ANALYSIS:")
            print("="*80)
            
            # Show which articles appeared multiple times (got deduplicated)
            duplicated_titles = {title: count for title, count in title_counts.items() if count > 1}
            
            if duplicated_titles:
                print("❌ ARTICLES THAT WOULD HAVE BEEN DUPLICATED:")
                for title, original_count in duplicated_titles.items():
                    print(f"   📄 '{title}': appeared {original_count} times, kept 1 copy")
            else:
                print("✅ No duplicate articles found across queries")
                
            print(f"\n📊 DEDUPLICATION SUMMARY:")
            print(f"   🔢 Total articles before deduplication: {stats.get('total_articles_found', 0)}")
            print(f"   ❌ Duplicate articles removed: {stats.get('duplicates_removed', 0)}")
            print(f"   ✅ Unique articles retained: {len(articles)}")
            print(f"   📈 Deduplication efficiency: {(stats.get('duplicates_removed', 0) / stats.get('total_articles_found', 1)) * 100:.1f}%")
            
            print(f"\n{'='*80}")
            print("🎯 POLICY COVERAGE ANALYSIS:")
            print("="*80)
            
            # Analyze what types of policies were found
            policy_types = {}
            internal_policies = 0
            external_sources = 0
            
            for article in articles:
                source = article.get('source', 'Unknown')
                title = article.get('title', 'No title')
                
                if 'Internal Policy' in source:
                    internal_policies += 1
                    policy_type = 'Internal Risk Matrix'
                elif 'Matrix' in title:
                    policy_type = 'Risk Score Matrix'
                elif 'Due Diligence' in title:
                    policy_type = 'Due Diligence Procedure'
                elif 'Monitoring' in title:
                    policy_type = 'Transaction Monitoring'
                elif 'Reporting' in title:
                    policy_type = 'Regulatory Reporting'
                else:
                    policy_type = 'General Compliance'
                    external_sources += 1
                
                policy_types[policy_type] = policy_types.get(policy_type, 0) + 1
            
            print(f"📋 POLICY TYPE BREAKDOWN:")
            for policy_type, count in sorted(policy_types.items()):
                print(f"   📄 {policy_type}: {count} documents")
                
            print(f"\n🏢 SOURCE BREAKDOWN:")
            print(f"   🔒 Internal Policies: {internal_policies}")
            print(f"   🌐 External Sources: {external_sources}")
            
            print(f"\n✅ SEARCH FAN-OUT AND DEDUPLICATION TEST COMPLETED")
            
        else:
            print(f"❌ SEARCH FAILED: {results.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n{'='*80}")
    print("🧪 SEARCH FAN-OUT DEDUPLICATION TEST COMPLETED")
    print("="*80)

if __name__ == "__main__":
    asyncio.run(test_search_fanout_deduplication())