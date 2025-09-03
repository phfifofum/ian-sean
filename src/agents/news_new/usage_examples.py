"""
News Master Supervisor Usage Examples
====================================

Simple examples showing how to use the news supervisor for different tasks.
"""

import asyncio
from news_workflows import create_news_master_workflow, create_news_request

async def example_comprehensive_research():
    """Example: Ask for comprehensive research on a topic"""
    print("🔍 Example: Comprehensive Research")
    
    # Create the workflow
    workflow = create_news_master_workflow()
    
    # Create a research request
    request = create_news_request(
        request_type="research_query",
        user_query="What are the current trends in cryptocurrency adoption by institutions?",
        content_format="comprehensive_report",
        search_keywords=["cryptocurrency", "institutional adoption", "Bitcoin", "Ethereum"],
        priority="high"
    )
    
    # Run the workflow
    result = await workflow.ainvoke(request)
    
    print(f"✅ Result: {result.get('workflow_status')}")
    if result.get('comprehensive_report'):
        print(f"📄 Report available with {len(result['comprehensive_report']['content'].split())} words")
    
    return result

async def example_linkedin_content():
    """Example: Generate LinkedIn content"""
    print("✍️ Example: LinkedIn Content Generation")
    
    workflow = create_news_master_workflow()
    
    request = create_news_request(
        request_type="content_generation",
        user_query="The future of sustainable investing in precious metals",
        content_format="linkedin_post",
        target_audience="investment professionals",
        word_count=300,
        tone="professional"
    )
    
    result = await workflow.ainvoke(request)
    
    print(f"✅ Result: {result.get('workflow_status')}")
    if result.get('linkedin_content'):
        print(f"📝 LinkedIn post generated with {result['linkedin_content']['word_count']} words")
    
    return result

async def example_quick_summary():
    """Example: Generate a quick summary"""
    print("📄 Example: Quick Summary Generation")
    
    workflow = create_news_master_workflow()
    
    request = create_news_request(
        request_type="content_generation",
        user_query="Today's key economic indicators and their impact on gold prices",
        content_format="short_summary",
        word_count=100
    )
    
    result = await workflow.ainvoke(request)
    
    print(f"✅ Result: {result.get('workflow_status')}")
    if result.get('short_content'):
        print(f"📋 Summary generated with {result['short_content']['word_count']} words")
    
    return result

async def example_daily_crawl():
    """Example: Run daily content crawl"""
    print("🔄 Example: Daily Content Crawl")
    
    workflow = create_news_master_workflow()
    
    request = create_news_request(
        request_type="daily_processing",
        time_range="today",
        source_types=["rss", "website_monitor"]
    )
    
    result = await workflow.ainvoke(request)
    
    print(f"✅ Result: {result.get('workflow_status')}")
    print(f"📊 Articles processed: {result.get('new_articles_count', 0)}")
    
    return result

async def main():
    """Run all examples"""
    print("📚 NEWS SUPERVISOR USAGE EXAMPLES")
    print("="*50)
    
    # Example 1: Research
    await example_comprehensive_research()
    print()
    
    # Example 2: LinkedIn content
    await example_linkedin_content()
    print()
    
    # Example 3: Quick summary
    await example_quick_summary()
    print()
    
    # Example 4: Daily crawl
    await example_daily_crawl()
    
    print("\n✅ All examples completed!")

if __name__ == "__main__":
    asyncio.run(main())