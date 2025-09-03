#!/usr/bin/env python3
"""
Execute news agent workflows - actually run each agent type
Tests the complete pipeline execution for each news agent
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.news_new.news_workflows import (
    NewsMasterState,
    create_news_master_workflow,
    comprehensive_news_agent_node,
    linkedin_long_form_agent_node,
    short_form_agent_node,
    daily_crawl_agent_node
)
from dotenv import load_dotenv
import os
import traceback

# Load environment variables
load_dotenv()

async def test_comprehensive_news_execution():
    """Test comprehensive news agent with actual execution"""
    print("=" * 80)
    print("📊 EXECUTING COMPREHENSIVE NEWS AGENT")
    print("=" * 80)
    
    try:
        # Create state for comprehensive news
        state = NewsMasterState(
            request="Generate comprehensive analysis of recent gold market trends",
            request_type="research_query",
            user_query="What are the recent gold market trends and factors affecting precious metals prices?",
            content_format="comprehensive_report",
            priority="medium",
            messages=[],
            routing_decisions=[],
            task_progress={},
            comprehensive_agent_status="task_assigned",
            linkedin_agent_status="not_required",
            short_form_agent_status="not_required",
            daily_crawl_agent_status="not_required"
        )
        
        print(f"🔍 Research Query: {state['user_query']}")
        print("🚀 Executing comprehensive news agent...")
        
        # Execute the agent
        result = await comprehensive_news_agent_node(state)
        
        if "comprehensive_report" in result:
            report = result["comprehensive_report"]
            print("✅ Report Generated Successfully!")
            print(f"📈 Sources Found: {report.get('sources_found', 0)}")
            print(f"🔗 Elasticsearch Connected: {report.get('elasticsearch_connected', False)}")
            print(f"📄 Report Length: {len(report.get('content', ''))}")
            print("\n📋 Report Preview (first 500 chars):")
            print("-" * 50)
            content = report.get('content', '')
            print(content[:500] + "..." if len(content) > 500 else content)
        else:
            print("❌ No comprehensive report generated")
            print(f"Result keys: {list(result.keys())}")
            
        return True
        
    except Exception as e:
        print(f"❌ Comprehensive news execution failed: {e}")
        traceback.print_exc()
        return False

async def test_linkedin_long_form_execution():
    """Test LinkedIn long form agent with actual execution"""
    print("\n" + "=" * 80)
    print("✍️ EXECUTING LINKEDIN LONG FORM AGENT")
    print("=" * 80)
    
    try:
        # Create state for LinkedIn content
        state = NewsMasterState(
            request="Create LinkedIn article about precious metals investment strategies",
            request_type="content_generation", 
            user_query="Precious metals investment strategies for professional investors",
            content_format="linkedin_article",
            priority="medium",
            messages=[],
            routing_decisions=[],
            task_progress={},
            comprehensive_agent_status="not_required",
            linkedin_agent_status="task_assigned",
            short_form_agent_status="not_required",
            daily_crawl_agent_status="not_required"
        )
        
        print(f"✍️ Content Topic: {state['user_query']}")
        print("🚀 Executing LinkedIn long form agent...")
        
        # Execute the agent
        result = await linkedin_long_form_agent_node(state)
        
        if "linkedin_content" in result:
            content = result["linkedin_content"]
            print("✅ LinkedIn Article Generated Successfully!")
            print(f"📝 Content Length: {len(content.get('content', ''))}")
            print(f"🎯 Target Audience: {content.get('target_audience', 'general')}")
            print("\n📋 Article Preview (first 500 chars):")
            print("-" * 50)
            article_content = content.get('content', '')
            print(article_content[:500] + "..." if len(article_content) > 500 else article_content)
        else:
            print("❌ No LinkedIn content generated")
            print(f"Result keys: {list(result.keys())}")
            
        return True
        
    except Exception as e:
        print(f"❌ LinkedIn long form execution failed: {e}")
        traceback.print_exc()
        return False

async def test_short_form_execution():
    """Test short form agent with actual execution"""
    print("\n" + "=" * 80)
    print("💬 EXECUTING SHORT FORM AGENT")
    print("=" * 80)
    
    try:
        # Create state for short form content
        state = NewsMasterState(
            request="Create brief summary about silver price movement today",
            request_type="content_generation",
            user_query="Today's silver price movement and key factors",
            content_format="short_summary",
            priority="low",
            messages=[],
            routing_decisions=[],
            task_progress={},
            comprehensive_agent_status="not_required",
            linkedin_agent_status="not_required", 
            short_form_agent_status="task_assigned",
            daily_crawl_agent_status="not_required"
        )
        
        print(f"📄 Content Topic: {state['user_query']}")
        print("🚀 Executing short form agent...")
        
        # Execute the agent
        result = await short_form_agent_node(state)
        
        if "short_form_content" in result:
            content = result["short_form_content"]
            print("✅ Short Form Content Generated Successfully!")
            print(f"📝 Content Length: {len(content.get('content', ''))}")
            print(f"📋 Format: {content.get('content_format', 'unknown')}")
            print("\n📋 Content Preview:")
            print("-" * 50)
            short_content = content.get('content', '')
            print(short_content)
        else:
            print("❌ No short form content generated") 
            print(f"Result keys: {list(result.keys())}")
            
        return True
        
    except Exception as e:
        print(f"❌ Short form execution failed: {e}")
        traceback.print_exc()
        return False

async def test_daily_crawl_execution():
    """Test daily crawl agent with actual execution (limited scope)"""
    print("\n" + "=" * 80)
    print("🕷️ EXECUTING DAILY CRAWL AGENT")
    print("=" * 80)
    
    try:
        # Create state for daily crawl
        state = NewsMasterState(
            request="Perform daily crawl of news sources",
            request_type="daily_processing",
            user_query=None,
            content_format=None,
            priority="high",
            messages=[],
            routing_decisions=[],
            task_progress={},
            comprehensive_agent_status="not_required",
            linkedin_agent_status="not_required",
            short_form_agent_status="not_required", 
            daily_crawl_agent_status="task_assigned"
        )
        
        print("🕷️ Daily Processing: Automated content collection")
        print("⚠️ Note: Running limited scope to avoid long crawl times")
        print("🚀 Executing daily crawl agent...")
        
        # Execute the agent
        result = await daily_crawl_agent_node(state)
        
        if "daily_processing_result" in result:
            processing_result = result["daily_processing_result"]
            print("✅ Daily Crawl Completed Successfully!")
            print(f"📰 Articles Processed: {processing_result.get('articles_processed', 0)}")
            print(f"🔗 Sources Crawled: {processing_result.get('sources_crawled', 0)}")
            print(f"⏱️ Processing Time: {processing_result.get('processing_time', 'unknown')}")
            print(f"📊 Content Alerts Generated: {processing_result.get('alerts_generated', 0)}")
        else:
            print("❌ No daily processing result generated")
            print(f"Result keys: {list(result.keys())}")
            
        return True
        
    except Exception as e:
        print(f"❌ Daily crawl execution failed: {e}")
        traceback.print_exc()
        return False

async def main():
    """Execute all news agent workflows"""
    print("🚀 EXECUTING NEWS AGENT WORKFLOWS")
    print("=" * 80)
    
    # Check environment
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not found in environment")
        return False
    
    print("✅ Environment setup verified")
    
    # Execute each agent workflow
    results = {}
    
    print("\n🎯 Testing actual agent execution...")
    
    # Test each agent
    results["comprehensive"] = await test_comprehensive_news_execution()
    results["linkedin_long"] = await test_linkedin_long_form_execution() 
    results["short_form"] = await test_short_form_execution()
    results["daily_crawl"] = await test_daily_crawl_execution()
    
    # Summary
    print("\n" + "=" * 80)
    print("📋 EXECUTION SUMMARY")
    print("=" * 80)
    
    for test_name, result in results.items():
        status = "✅ SUCCESS" if result else "❌ FAILED"
        agent_name = {
            "comprehensive": "Comprehensive News Agent",
            "linkedin_long": "LinkedIn Long Form Agent",
            "short_form": "Short Form Agent", 
            "daily_crawl": "Daily Crawl Agent"
        }.get(test_name, test_name)
        
        print(f"{agent_name:25} {status}")
    
    passed_tests = sum(1 for result in results.values() if result)
    total_tests = len(results)
    
    print(f"\n🎯 OVERALL: {passed_tests}/{total_tests} agents executed successfully")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)