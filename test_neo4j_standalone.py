#!/usr/bin/env python3
"""
Standalone Neo4j Test Script
Run this in a separate terminal to test Neo4j Graph RAG functionality

Usage:
    source .venv/bin/activate
    python test_neo4j_standalone.py
"""

import asyncio
import sys
import json
sys.path.append('/Users/ian/s2s-agent/saas-agents/src')

from utils.neo4j_search import Neo4jGraphSearch

async def test_neo4j_comprehensive():
    """Comprehensive Neo4j testing to see what works and what articles are suggested"""
    
    print("="*80)
    print("🕸️  NEO4J GRAPH RAG COMPREHENSIVE TEST")
    print("="*80)
    
    # Initialize Neo4j search
    neo4j_search = Neo4jGraphSearch(
        domain_config={
            'name': 'kyc_compliance',
            'entity_types': ['policy', 'regulation', 'requirement'],
            'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES'],
            'elasticsearch_index': 'kyc_knowledge_base'
        }
    )
    
    try:
        print("✅ Neo4j connection established")
        
        # Test 1: Database content overview
        print("\n" + "="*60)
        print("📊 DATABASE CONTENT OVERVIEW")
        print("="*60)
        
        async with neo4j_search.driver.session() as session:
            result = await session.run('MATCH (n) RETURN labels(n) as node_labels, count(n) as count ORDER BY count DESC')
            print("Node types in Neo4j:")
            total_nodes = 0
            async for record in result:
                labels = record['node_labels']
                count = record['count']
                total_nodes += count
                print(f"   {labels[0] if labels else 'Unknown'}: {count} nodes")
            print(f"\n📈 Total nodes: {total_nodes}")
        
        # Test 2: Sample content inspection
        print("\n" + "="*60)
        print("🔍 SAMPLE CONTENT INSPECTION")
        print("="*60)
        
        async with neo4j_search.driver.session() as session:
            result = await session.run('''
                MATCH (n)
                WHERE n.title IS NOT NULL AND n.content IS NOT NULL
                RETURN n.title as title, labels(n) as labels, 
                       substring(n.content, 0, 100) as content_preview
                LIMIT 5
            ''')
            
            print("Sample documents with content:")
            async for record in result:
                title = record['title']
                labels = record['labels']
                content = record['content_preview']
                print(f"\n   📄 {labels[0]}: {title[:50]}...")
                print(f"      Content: {content.strip()}...")
        
        # Test 3: Graph RAG Entity-Based Search Demonstration
        print("\n" + "="*60)
        print("🧠 GRAPH RAG ENTITY-BASED SEARCH")
        print("="*60)
        
        search_queries = [
            ("high risk", "high_risk"),
            ("PEP", ["pep", "politically_exposed"]),
            ("risk assessment", "risk"),
            ("documentation", "documentation")
        ]
        
        async with neo4j_search.driver.session() as session:
            for query_name, search_terms in search_queries:
                print(f"\n--- Graph RAG Search: '{query_name}' ---")
                
                # Convert single string to list for uniform handling
                if isinstance(search_terms, str):
                    search_terms = [search_terms]
                
                # Build WHERE clause for multiple terms
                where_conditions = []
                for term in search_terms:
                    where_conditions.append(f"toLower(entity.name) CONTAINS \"{term}\"")
                where_clause = " OR ".join(where_conditions)
                
                # Graph traversal query: Find articles through connected entities
                graph_query = f'''
                    MATCH (article:Article)-[r]->(entity)
                    WHERE {where_clause}
                    RETURN DISTINCT article.id as article_id, 
                           article.title as title,
                           collect(DISTINCT {{
                               entity_type: labels(entity)[0],
                               entity_name: entity.name,
                               relationship: type(r)
                           }}) as connected_entities
                    LIMIT 3
                '''
                
                result = await session.run(graph_query)
                
                articles = []
                async for record in result:
                    articles.append({
                        'id': record['article_id'],
                        'title': record['title'],
                        'entities': record['connected_entities']
                    })
                
                if articles:
                    print(f"📊 Found {len(articles)} articles via Graph RAG:")
                    for i, article in enumerate(articles, 1):
                        print(f"   {i}. 📄 {article['title'][:60]}...")
                        print(f"      Connected via {len(article['entities'])} entities:")
                        for entity in article['entities'][:3]:  # Show first 3 entities
                            print(f"         • {entity['entity_type']}: {entity['entity_name']} ({entity['relationship']})")
                        if len(article['entities']) > 3:
                            print(f"         ... and {len(article['entities']) - 3} more entities")
                else:
                    print("📊 No articles found via Graph RAG")
        
        # Test 4: Entity Relationship Analysis
        print("\n" + "="*60)
        print("🔗 ENTITY RELATIONSHIP ANALYSIS")
        print("="*60)
        
        async with neo4j_search.driver.session() as session:
            # Show entity relationship patterns
            result = await session.run('''
                MATCH (article:Article)-[r]->(entity)
                RETURN type(r) as relationship_type, 
                       labels(entity)[0] as entity_type,
                       count(*) as frequency
                ORDER BY frequency DESC
                LIMIT 8
            ''')
            
            print("📈 Most common Article → Entity relationships:")
            async for record in result:
                rel_type = record['relationship_type']
                entity_type = record['entity_type']
                frequency = record['frequency']
                print(f"   {rel_type} → {entity_type}: {frequency} connections")
            
            # Show sample entity interconnections
            result = await session.run('''
                MATCH (e1)-[r]->(e2)
                WHERE NOT "Article" IN labels(e1) AND NOT "Article" IN labels(e2)
                RETURN labels(e1)[0] as from_type, e1.name as from_name,
                       type(r) as relationship,
                       labels(e2)[0] as to_type, e2.name as to_name
                LIMIT 5
            ''')
            
            print("\n🔗 Sample Entity → Entity relationships:")
            entity_connections = []
            async for record in result:
                entity_connections.append({
                    'from_type': record['from_type'],
                    'from_name': record['from_name'],
                    'relationship': record['relationship'],
                    'to_type': record['to_type'],
                    'to_name': record['to_name']
                })
            
            if entity_connections:
                for conn in entity_connections:
                    print(f"   {conn['from_type']}: {conn['from_name']}")
                    print(f"   └─ {conn['relationship']} → {conn['to_type']}: {conn['to_name']}")
            else:
                print("   No direct entity-to-entity relationships found")
        
        # Test 5: Full article structure inspection
        print("\n" + "="*60)
        print("📋 FULL ARTICLE STRUCTURE")
        print("="*60)
        
        async with neo4j_search.driver.session() as session:
            result = await session.run('''
                MATCH (n)
                WHERE n.title CONTAINS "Customer Risk"
                RETURN n
                LIMIT 1
            ''')
            
            async for record in result:
                node = record['n']
                print("Sample node properties:")
                for key, value in node.items():
                    if isinstance(value, str) and len(value) > 100:
                        print(f"   {key}: {value[:100]}... ({len(value)} chars)")
                    else:
                        print(f"   {key}: {value}")
                break
        
        await neo4j_search.close()
        
        print("\n" + "="*80)
        print("✅ NEO4J COMPREHENSIVE TEST COMPLETED")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Starting Neo4j comprehensive test...")
    print("Make sure to activate the virtual environment first:")
    print("  source .venv/bin/activate")
    print("")
    
    asyncio.run(test_neo4j_comprehensive())