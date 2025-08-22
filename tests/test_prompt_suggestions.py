#!/usr/bin/env python3
"""
Test Script for Prompt Suggestion System
Run this in a separate terminal to test the dynamic prompt generation
"""
import asyncio
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.prompt_suggestion_agent import PromptSuggestionAgent
from services.intelligence import LocalIntelligenceService
from utils.elasticsearch_search import ElasticsearchSearch
from utils.neo4j_search import Neo4jGraphSearch

async def test_prompt_suggestions():
    """Test the prompt suggestion agent with real data"""
    print("🧪 Testing Prompt Suggestion System")
    print("=" * 50)
    
    try:
        # Test 1: Check if we have articles in the database
        print("1️⃣ Checking article database...")
        es_search = ElasticsearchSearch()
        try:
            articles = await es_search.search_articles({"q": "", "limit": 10})
            print(f"   ✅ Found {len(articles)} articles in Elasticsearch")
            
            if articles:
                print("   📄 Sample articles:")
                for i, article in enumerate(articles[:3], 1):
                    title = article.get('title', 'No title')[:60] + '...'
                    source = article.get('source_domain', 'Unknown')
                    print(f"      {i}. {title} (from {source})")
            else:
                print("   ⚠️  No articles found - prompt suggestions will use fallbacks")
        finally:
            await es_search.close()
        
        print()
        
        # Test 2: Check Neo4j connection
        print("2️⃣ Checking Neo4j Graph RAG...")
        try:
            neo_search = Neo4jGraphSearch()
            stats = await neo_search.get_graph_stats()
            print(f"   ✅ Neo4j connected: {stats['articles']} articles, {stats['entities']} entities")
            await neo_search.close()
        except Exception as e:
            print(f"   ⚠️  Neo4j not available: {e}")
        
        print()
        
        # Test 3: Generate prompt suggestions
        print("3️⃣ Generating dynamic prompt suggestions...")
        intelligence_service = LocalIntelligenceService()
        agent = PromptSuggestionAgent(intelligence_service)
        
        suggestions = await agent.generate_prompt_suggestions(max_suggestions=8)
        
        print(f"   ✅ Generated {len(suggestions)} prompt suggestions:")
        print()
        
        for i, suggestion in enumerate(suggestions, 1):
            print(f"   {i}. 🎯 \"{suggestion.prompt}\"")
            print(f"      Category: {suggestion.category}")
            print(f"      Source Channel: {suggestion.source_channel.replace('_', ' ').title()}")
            print(f"      Relevance Score: {suggestion.relevance_score:.2f}")
            print(f"      Article Count: {suggestion.article_count}")
            print()
        
        # Test 4: Test API endpoint simulation
        print("4️⃣ Simulating API endpoint response...")
        api_response = {
            "success": True,
            "suggestions": [
                {
                    "prompt": s.prompt,
                    "category": s.category,
                    "relevance_score": s.relevance_score,
                    "source_channel": s.source_channel,
                    "article_count": s.article_count
                }
                for s in suggestions
            ],
            "count": len(suggestions),
            "generated_at": "2025-01-01T12:00:00Z"
        }
        
        print("   📊 API Response (JSON):")
        print(json.dumps(api_response, indent=2))
        
        print()
        print("✅ Prompt Suggestion System Test Complete!")
        print()
        print("🚀 You can now:")
        print("   1. Start the FastAPI server: python src/main.py")
        print("   2. Test the API endpoint: curl http://localhost:8000/api/prompt-suggestions")
        print("   3. Use the frontend to see dynamic prompts with refresh button")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_prompt_suggestions())
    sys.exit(0 if success else 1)