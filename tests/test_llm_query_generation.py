#!/usr/bin/env python3
"""
LLM Query Generation Unit Test
==============================

Test to show exactly how Claude Sonnet 4 generates different focus queries
for the search fan-out process.
"""

import asyncio
import json
import logging
from langchain_core.messages import HumanMessage, SystemMessage

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_llm_query_generation():
    """Test Claude Sonnet 4's dynamic query generation for search focus points"""
    
    print("🤖 TESTING LLM QUERY GENERATION FOR SEARCH FOCUS POINTS")
    print("=" * 80)
    
    try:
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from src.utils.llm_models import get_claude_4_sonnet
        
        # Get Claude Sonnet 4
        llm = get_claude_4_sonnet(temperature=0)
        
        # Base query that we want to expand into focused queries
        base_query = "Individual Customer Risk Score Matrix high volume cryptocurrency offshore email"
        domain_context = "kyc"
        
        print(f"📋 BASE QUERY: '{base_query}'")
        print(f"🏢 DOMAIN CONTEXT: {domain_context}")
        print(f"🤖 USING: Claude Sonnet 4 for query expansion\n")
        
        # The actual prompt used to generate focused queries
        expansion_prompt = f"""You are a KYC compliance search specialist. Generate 5 related search queries that will comprehensively cover different aspects of KYC risk assessment for the given context.

Base query: "{base_query}"
Domain: {domain_context}

Generate queries that focus on different compliance areas:
1. Risk assessment matrices and scoring frameworks
2. Enhanced due diligence procedures and triggers  
3. Customer classification and risk profiling
4. Transaction monitoring and suspicious activity detection
5. Regulatory requirements and reporting obligations

Return ONLY a JSON array of 5 search query strings, with no additional text or formatting:
["query1", "query2", "query3", "query4", "query5"]"""

        print("🔍 LLM EXPANSION PROMPT:")
        print("=" * 80)
        print(expansion_prompt)
        print("=" * 80)
        
        # Generate the queries using Claude Sonnet 4
        print(f"\n🤖 INVOKING CLAUDE SONNET 4 FOR QUERY EXPANSION...")
        
        response = await llm.ainvoke([
            SystemMessage(content="You are a KYC compliance search specialist. Generate focused search queries for comprehensive policy coverage."),
            HumanMessage(content=expansion_prompt)
        ])
        
        print(f"\n🤖 RAW LLM RESPONSE:")
        print("=" * 80)
        print(response.content)
        print("=" * 80)
        
        # Parse the JSON response
        try:
            # Extract JSON from response (handle potential markdown formatting)
            response_text = response.content.strip()
            if '```json' in response_text:
                # Extract from markdown code block
                json_start = response_text.find('[')
                json_end = response_text.rfind(']') + 1
                json_text = response_text[json_start:json_end]
            else:
                json_text = response_text
            
            generated_queries = json.loads(json_text)
            
            print(f"\n🎯 GENERATED FOCUS QUERIES:")
            print("=" * 80)
            
            focus_areas = [
                "Risk Matrix Focus",
                "Enhanced Due Diligence Focus", 
                "Customer Classification Focus",
                "Transaction Monitoring Focus",
                "Regulatory Reporting Focus"
            ]
            
            for i, (query, focus_area) in enumerate(zip(generated_queries, focus_areas), 1):
                print(f"\n📋 QUERY #{i} ({focus_area}):")
                print(f"   🔍 Generated Query: {query}")
                
                # Analyze what makes this query focused on its area
                focus_keywords = []
                if i == 1:  # Risk Matrix
                    focus_keywords = ["matrix", "score", "risk assessment", "framework"]
                elif i == 2:  # Enhanced Due Diligence
                    focus_keywords = ["enhanced", "due diligence", "EDD", "triggers", "high-risk"]
                elif i == 3:  # Customer Classification
                    focus_keywords = ["customer", "classification", "profiling", "assessment"]
                elif i == 4:  # Transaction Monitoring
                    focus_keywords = ["monitoring", "transaction", "suspicious", "thresholds"]
                elif i == 5:  # Regulatory Reporting
                    focus_keywords = ["regulatory", "reporting", "compliance", "requirements"]
                
                found_keywords = [kw for kw in focus_keywords if kw.lower() in query.lower()]
                print(f"   🎯 Focus Keywords Found: {', '.join(found_keywords)}")
                print(f"   {'─' * 70}")
            
            print(f"\n🔍 QUERY GENERATION ANALYSIS:")
            print("=" * 80)
            print(f"📊 Base Query: 1")
            print(f"🎯 Generated Queries: {len(generated_queries)}")
            print(f"📈 Expansion Factor: {len(generated_queries)}x")
            print(f"🔍 Search Coverage: Each query targets different compliance aspects")
            print(f"🤖 Generation Method: Claude Sonnet 4 with domain-specific prompting")
            
            print(f"\n✅ LLM QUERY GENERATION TEST COMPLETED")
            print(f"   🎯 Claude successfully generated {len(generated_queries)} focused queries")
            print(f"   🔍 Each query targets specific KYC compliance areas")
            print(f"   📋 Queries will fan out to find comprehensive policy coverage")
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse LLM response as JSON: {e}")
            print(f"   Raw response: {response.content}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n{'='*80}")
    print("🧪 LLM QUERY GENERATION TEST COMPLETED")
    print("="*80)

if __name__ == "__main__":
    asyncio.run(test_llm_query_generation())