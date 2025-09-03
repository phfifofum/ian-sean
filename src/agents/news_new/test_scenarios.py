"""
News Master Supervisor Test Scenarios
=====================================

Test different workflows and routing scenarios for the news supervisor.
"""

import asyncio
import logging
from datetime import datetime
from news_workflows import create_news_master_workflow, create_news_request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_comprehensive_research():
    """Test comprehensive news research workflow"""
    print("\n" + "="*80)
    print("🔍 TESTING COMPREHENSIVE RESEARCH WORKFLOW")
    print("="*80)
    
    # Create research request
    request = create_news_request(
        request_type="research_query",
        user_query="What are the latest developments in central bank gold policies?",
        content_format="comprehensive_report",
        search_keywords=["central bank", "gold policy", "monetary policy"],
        priority="high",
        include_sources=True,
        time_range="last_month"
    )
    
    print(f"📋 Query: {request['user_query']}")
    print(f"🎯 Expected Route: comprehensive_news_agent")
    print(f"📊 Keywords: {request['search_keywords']}")
    
    # Create and run workflow
    workflow = create_news_master_workflow()
    
    try:
        result = await workflow.ainvoke(request)
        
        print(f"\n✅ WORKFLOW COMPLETED")
        print(f"Status: {result.get('workflow_status')}")
        print(f"Agent Used: {result.get('assigned_agent')}")
        print(f"Comprehensive Agent Status: {result.get('comprehensive_agent_status')}")
        
        if result.get('comprehensive_report'):
            report = result['comprehensive_report']
            print(f"📄 Report Generated: {report.get('agent_used')}")
            print(f"📝 Content Length: {len(report.get('content', '').split())} words")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_linkedin_content_generation():
    """Test LinkedIn content generation workflow"""
    print("\n" + "="*80)
    print("✍️ TESTING LINKEDIN CONTENT GENERATION WORKFLOW")
    print("="*80)
    
    # Create LinkedIn content request
    request = create_news_request(
        request_type="content_generation",
        user_query="The impact of inflation on precious metals investments",
        content_format="linkedin_post",
        target_audience="financial professionals",
        word_count=400,
        tone="professional",
        priority="medium"
    )
    
    print(f"📋 Topic: {request['user_query']}")
    print(f"🎯 Expected Route: linkedin_long_form_agent")
    print(f"👥 Audience: {request['target_audience']}")
    print(f"📝 Target Length: {request['word_count']} words")
    
    # Create and run workflow
    workflow = create_news_master_workflow()
    
    try:
        result = await workflow.ainvoke(request)
        
        print(f"\n✅ WORKFLOW COMPLETED")
        print(f"Status: {result.get('workflow_status')}")
        print(f"Agent Used: {result.get('assigned_agent')}")
        print(f"LinkedIn Agent Status: {result.get('linkedin_agent_status')}")
        
        if result.get('linkedin_content'):
            content = result['linkedin_content']
            print(f"📄 Content Generated: {content.get('agent_used')}")
            print(f"📝 Actual Length: {content.get('word_count')} words")
        
        if result.get('hashtag_suggestions'):
            print(f"🏷️ Hashtags: {', '.join(result['hashtag_suggestions'])}")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_short_form_summary():
    """Test short-form content generation workflow"""
    print("\n" + "="*80)
    print("📄 TESTING SHORT-FORM SUMMARY WORKFLOW")
    print("="*80)
    
    # Create short-form request
    request = create_news_request(
        request_type="content_generation",
        user_query="Weekly gold market roundup - key price movements and trends",
        content_format="short_summary",
        word_count=150,
        priority="medium",
        include_sources=False
    )
    
    print(f"📋 Topic: {request['user_query']}")
    print(f"🎯 Expected Route: short_form_agent")
    print(f"📝 Target Length: {request['word_count']} words")
    
    # Create and run workflow
    workflow = create_news_master_workflow()
    
    try:
        result = await workflow.ainvoke(request)
        
        print(f"\n✅ WORKFLOW COMPLETED")
        print(f"Status: {result.get('workflow_status')}")
        print(f"Agent Used: {result.get('assigned_agent')}")
        print(f"Short Form Agent Status: {result.get('short_form_agent_status')}")
        
        if result.get('short_content'):
            content = result['short_content']
            print(f"📄 Summary Generated: {content.get('agent_used')}")
            print(f"📝 Actual Length: {content.get('word_count')} words")
        
        if result.get('key_takeaways'):
            takeaways = result['key_takeaways']
            print(f"🎯 Key Takeaways: {len(takeaways)} points")
            for i, takeaway in enumerate(takeaways[:3], 1):
                print(f"   {i}. {takeaway}")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_daily_crawl_processing():
    """Test daily crawl processing workflow"""
    print("\n" + "="*80)
    print("🔄 TESTING DAILY CRAWL PROCESSING WORKFLOW")
    print("="*80)
    
    # Create daily processing request
    request = create_news_request(
        request_type="daily_processing",
        time_range="today",
        source_types=["rss", "website_monitor"],
        priority="low"
    )
    
    print(f"⏰ Time Range: {request['time_range']}")
    print(f"🎯 Expected Route: daily_crawl_agent")
    print(f"📡 Sources: {request['source_types']}")
    
    # Create and run workflow
    workflow = create_news_master_workflow()
    
    try:
        result = await workflow.ainvoke(request)
        
        print(f"\n✅ WORKFLOW COMPLETED")
        print(f"Status: {result.get('workflow_status')}")
        print(f"Agent Used: {result.get('assigned_agent')}")
        print(f"Daily Crawl Agent Status: {result.get('daily_crawl_agent_status')}")
        
        if result.get('crawl_results'):
            crawl = result['crawl_results']
            print(f"📊 Articles Collected: {result.get('new_articles_count', 0)}")
            print(f"📡 Sources Processed: {', '.join(crawl.get('sources_processed', []))}")
        
        if result.get('trending_topics'):
            topics = result['trending_topics']
            print(f"📈 Trending Topics: {len(topics)}")
            for topic in topics[:3]:
                print(f"   • {topic}")
        
        if result.get('content_alerts'):
            alerts = result['content_alerts']
            print(f"🚨 Content Alerts: {len(alerts)}")
            for alert in alerts:
                print(f"   • {alert.get('title')} [{alert.get('priority')}]")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def run_all_test_scenarios():
    """Run all test scenarios"""
    print("🧪🧪🧪 NEWS MASTER SUPERVISOR - COMPLETE TEST SUITE 🧪🧪🧪")
    print("Testing all routing scenarios and agent workflows")
    
    results = {}
    
    # Test 1: Comprehensive Research
    print(f"\n🔍 TEST 1/4: Comprehensive Research")
    results['comprehensive'] = await test_comprehensive_research()
    
    # Test 2: LinkedIn Content Generation  
    print(f"\n✍️ TEST 2/4: LinkedIn Content Generation")
    results['linkedin'] = await test_linkedin_content_generation()
    
    # Test 3: Short Form Summary
    print(f"\n📄 TEST 3/4: Short Form Summary")
    results['short_form'] = await test_short_form_summary()
    
    # Test 4: Daily Crawl Processing
    print(f"\n🔄 TEST 4/4: Daily Crawl Processing")
    results['daily_crawl'] = await test_daily_crawl_processing()
    
    # Summary
    print("\n" + "="*80)
    print("🎯 TEST SUITE SUMMARY")
    print("="*80)
    
    successful_tests = 0
    total_tests = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result and result.get('workflow_status') == 'completed' else "❌ FAILED"
        print(f"{test_name.upper()}: {status}")
        if result and result.get('workflow_status') == 'completed':
            successful_tests += 1
    
    print(f"\n📊 OVERALL RESULT: {successful_tests}/{total_tests} tests passed")
    
    if successful_tests == total_tests:
        print("🎉 ALL TESTS PASSED - News Master Supervisor is fully functional!")
    else:
        print("⚠️ Some tests failed - check logs above for details")
    
    return results

if __name__ == "__main__":
    # Run complete test suite
    asyncio.run(run_all_test_scenarios())