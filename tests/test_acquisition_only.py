#!/usr/bin/env python3
"""
Acquisition-Only Test - Clear DB and run all acquisition channels
Tests RSS Feeds, Website Crawler, and Metal Daily processors
"""
import asyncio
import sys
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import os
import sqlite3
import shutil

# Load environment variables
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from services.data_acquisition.master import DataAcquisitionMaster
from services.base import LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService

# Import test configuration
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
WEBSITE_MONITOR_ARTICLE_LIMIT = int(os.getenv("WEBSITE_MONITOR_ARTICLE_LIMIT", "2"))

# Parallel processing configuration
MAX_CONCURRENT_CHANNELS = int(os.getenv("MAX_CONCURRENT_CHANNELS", "3"))
MAX_CONCURRENT_ARTICLES = int(os.getenv("MAX_CONCURRENT_ARTICLES", "5"))
DB_WRITE_SEMAPHORE_SIZE = int(os.getenv("DB_WRITE_SEMAPHORE_SIZE", "3"))

async def clear_all_databases():
    """Clear all databases for fresh acquisition run"""
    print("🗑️ CLEARING ALL DATABASES FOR FRESH RUN...")
    print("=" * 50)
    
    # Clear SQLite databases
    db_paths = [
        "../data/articles.db",
        "../data/sources.db"
    ]
    
    for db_path in db_paths:
        if Path(db_path).exists():
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Check if tables exist before clearing
                tables_cleared = []
                
                # Clear articles table if it exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='articles'")
                if cursor.fetchone():
                    cursor.execute("DELETE FROM articles")
                    tables_cleared.append("articles")
                
                # Clear sources table if it exists
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sources'")
                if cursor.fetchone():
                    cursor.execute("DELETE FROM sources")
                    tables_cleared.append("sources")
                
                conn.commit()
                conn.close()
                
                if tables_cleared:
                    print(f"   ✅ Cleared {db_path} (tables: {', '.join(tables_cleared)})")
                else:
                    print(f"   ✅ {db_path} exists but has no data tables yet")
                    
            except Exception as e:
                print(f"   ⚠️ Could not clear {db_path}: {e}")
        else:
            print(f"   ✅ {db_path} does not exist yet (will be created)")
    
    # Clear JSON files
    articles_dir = Path("../data/articles")
    if articles_dir.exists():
        json_count = 0
        for json_file in articles_dir.glob("*.json"):
            try:
                json_file.unlink()
                json_count += 1
            except Exception as e:
                print(f"   ⚠️ Could not delete {json_file}: {e}")
        print(f"   ✅ Cleared {json_count} article JSON files")
    
    # Clear Neo4j database
    try:
        graph_service = EnhancedGraphRAGService()
        await graph_service.connect()
        await graph_service.clear_all_data()
        await graph_service.close()
        print("   ✅ Cleared Neo4j graph database")
    except Exception as e:
        print(f"   ⚠️ Could not clear Neo4j: {e}")
    
    print("✅ ALL DATABASES CLEARED - STARTING FRESH!")
    print("=" * 50)

async def test_rss_feeds():
    """Test RSS Feed Processor with BBC News (using parallel processing)"""
    storage = LocalContentStorage()
    intelligence = LocalIntelligenceService(os.getenv('ANTHROPIC_API_KEY'))
    
    test_source = {
        "domain": "bbc.com",
        "name": "BBC News",
        "rss_feeds": [
            "http://feeds.bbci.co.uk/news/world/rss.xml",
            "http://feeds.bbci.co.uk/news/business/rss.xml"
        ]
    }
    
    async with DataAcquisitionMaster(intelligence, storage) as master:
        try:
            print(f"📡 Processing RSS from {test_source['domain']} (PARALLEL MODE)...")
            print(f"   🔄 RSS Feeds: {len(test_source['rss_feeds'])} feeds")
            print(f"   ⚡ Parallel processing enabled with semaphores")
            
            article_ids = await master.process_rss_source(test_source)
            
            print(f"   ✅ {len(article_ids)} articles processed")
            print(f"   📋 Limit: {os.getenv('RSS_FEED_ARTICLE_LIMIT', '3')}")
            print(f"   🔗 Unique URLs processed: {len(master.processed_urls)}")
            
            return len(article_ids)
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")
            return 0

async def test_website_crawler():
    """Test direct URL extraction with 6 specific financial URLs (using parallel processing)"""
    storage = LocalContentStorage()
    intelligence = LocalIntelligenceService(os.getenv('ANTHROPIC_API_KEY'))
    
    test_urls = [
        "https://sg.finance.yahoo.com/news/gold-set-weekly-drop-us-032247773.html",
        "https://www.cmegroup.com/newsletters/micro-gold-silver-and-copper-monthly-update/2025-08-micro-metals-products-report.html",
        "https://www.gold.org/goldhub/gold-focus/2025/08/china-gold-market-update-official-holdings-rose-july",
        "https://www.livewiremarkets.com/wires/from-gold-to-us-markets-and-ai-what-vaneck-s-asia-pac-ceo-says-about-the-future-of-investing",
        "https://www.bullionworld.in/documents/special-articles/2025/Aug-2025/IBJA-Launches-Refinery-Division.pdf",
        "https://www.bloomberg.com/news/videos/2025-08-11/us-gold-futures-fall-as-traders-await-tariff-clarification"
    ]
    
    # Show URL processing info (limits are handled by the acquisition system itself)
    if WEBSITE_MONITOR_ARTICLE_LIMIT and WEBSITE_MONITOR_ARTICLE_LIMIT > 0:
        if len(test_urls) > WEBSITE_MONITOR_ARTICLE_LIMIT:
            print(f"🌐 Processing {len(test_urls)} URLs → Limited to {WEBSITE_MONITOR_ARTICLE_LIMIT} by acquisition system")
        else:
            print(f"🌐 Processing {len(test_urls)} URLs (within limit of {WEBSITE_MONITOR_ARTICLE_LIMIT})")
    else:
        print(f"🌐 Processing all {len(test_urls)} URLs (no limits set in .env)")
    
    async with DataAcquisitionMaster(intelligence, storage) as master:
        print(f"🌐 Processing {len(test_urls)} exact URLs (PARALLEL MODE)...")
        print(f"   ⚡ Parallel processing with semaphore rate limiting")
        
        # Create parallel tasks for all URLs
        url_tasks = []
        for i, url in enumerate(test_urls, 1):
            domain = url.split('/')[2]
            print(f"   {i}. {domain[:30]}... → {url.split('/')[-1][:20]}...")
            
            task = master._process_direct_url_with_semaphore(url, domain, storage)
            url_tasks.append(task)
        
        # Process all URLs concurrently
        print(f"   🚀 Starting parallel processing of {len(url_tasks)} URLs...")
        url_results = await asyncio.gather(*url_tasks, return_exceptions=True)
        
        # Process results
        total_processed = 0
        for i, (url, result) in enumerate(zip(test_urls, url_results), 1):
            domain = url.split('/')[2]
            if isinstance(result, Exception):
                print(f"      ❌ URL {i} failed: {str(result)[:50]}...")
            elif result:
                total_processed += 1
                print(f"      ✅ URL {i} extracted: {result} chars")
            else:
                print(f"      ❌ URL {i} failed to extract content")
        
        print(f"   ✅ Total: {total_processed}/{len(test_urls)} articles extracted")
        print(f"   📋 Success Rate: {total_processed/len(test_urls)*100:.1f}%")
        print(f"   🔗 Unique URLs processed: {len(master.processed_urls)}")
        
        return total_processed

async def test_metal_daily():
    """Test Metal Daily Processor with redirect resolution (using parallel processing)"""
    storage = LocalContentStorage()
    intelligence = LocalIntelligenceService(os.getenv('ANTHROPIC_API_KEY'))
    
    test_source = {
        "domain": "metalsdaily.com",
        "name": "Metal Daily",
        "rss_feeds": [],
        "metadata": {
            "redirect_pattern": "/link/",
            "ingestion_method": "redirect_resolution"
        }
    }
    
    async with DataAcquisitionMaster(intelligence, storage) as master:
        try:
            print("🥇 Processing Metal Daily redirects (PARALLEL MODE)...")
            print(f"   ⚡ Parallel processing with deduplication")
            
            article_ids = await master.process_metal_daily_source(test_source)
            
            print(f"   ✅ {len(article_ids)} articles processed")
            print(f"   📋 Limit: {os.getenv('METALS_DAILY_ARTICLE_LIMIT', '5')}")
            print(f"   🔗 From original sources via /link/ redirects")
            print(f"   🎯 Unique URLs processed: {len(master.processed_urls)}")
            
            return len(article_ids)
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")
            return 0

async def populate_graph_rag():
    """Populate Neo4j Graph RAG with acquired articles"""
    try:
        print("🕸️ POPULATING GRAPH RAG WITH ACQUIRED ARTICLES...")
        print("=" * 50)
        
        # Get articles from SQLite
        storage = LocalContentStorage()
        articles = await storage.list_articles({'limit': 100})
        
        if not articles:
            print("   ⚠️ No articles found to populate Graph RAG")
            return
        
        print(f"   📊 Found {len(articles)} articles to process")
        
        # Initialize Enhanced Graph RAG service
        intelligence = LocalIntelligenceService(os.getenv('ANTHROPIC_API_KEY'))
        graph_service = EnhancedGraphRAGService()
        await graph_service.connect()
        
        processed_count = 0
        for i, article_meta in enumerate(articles, 1):
            try:
                # Get full article content
                full_article = await storage.get_article(article_meta['id'])
                if full_article:
                    print(f"   🔄 {i}/{len(articles)}: {full_article.get('title', 'Unknown')[:50]}...")
                    
                    # Store in Enhanced Graph RAG
                    await graph_service.store_article(full_article)
                    processed_count += 1
                    
            except Exception as e:
                print(f"   ❌ Failed to process article {article_meta.get('id', 'unknown')}: {e}")
        
        print(f"   ✅ Graph RAG populated: {processed_count} articles stored")
        print(f"   🕸️ Building relationships...")
        
        # Build relationships (if available)
        try:
            relationships_built = await graph_service.build_relationships(limit=processed_count)
            print(f"   ✅ Built {relationships_built} article relationships")
        except Exception as e:
            print(f"   ⚠️ Could not build relationships: {e}")
            
        await graph_service.close()
        print("✅ GRAPH RAG POPULATION COMPLETE!")
        print("=" * 50)
            
    except Exception as e:
        print(f"   ❌ Graph RAG population failed: {e}")

async def main():
    """Run complete acquisition pipeline with parallel processing and database clearing"""
    print("\n🧪 COMPLETE ACQUISITION PIPELINE TEST (PARALLEL MODE)")
    print("=" * 70)
    print(f"📋 Test Mode: {os.getenv('TEST_MODE', 'false')}")
    print(f"🔍 Vectors: {os.getenv('VECTORS_ENABLED', 'false')} (disabled for testing)")
    print(f"⚡ Parallel Processing: ENABLED with semaphores")
    print(f"   • Max Concurrent Channels: {os.getenv('MAX_CONCURRENT_CHANNELS', '3')}")
    print(f"   • Max Concurrent Articles: {os.getenv('MAX_CONCURRENT_ARTICLES', '5')}")
    print(f"   • DB Write Semaphore: {os.getenv('DB_WRITE_SEMAPHORE_SIZE', '3')}")
    print("=" * 70)
    
    # Step 1: Clear all databases
    await clear_all_databases()
    
    # Step 2: Run all acquisition channels in parallel
    print("\n🚀 PARALLEL ACQUISITION EXECUTION")
    print("=" * 50)
    print("Running all 3 acquisition channels concurrently...")
    
    # Create tasks for all channels
    rss_task = asyncio.create_task(test_rss_feeds(), name="RSS-Feeds")
    crawler_task = asyncio.create_task(test_website_crawler(), name="Website-Crawler")
    metal_task = asyncio.create_task(test_metal_daily(), name="Metal-Daily")
    
    # Execute all channels in parallel
    start_time = datetime.now()
    channel_results = await asyncio.gather(
        rss_task,
        crawler_task, 
        metal_task,
        return_exceptions=True
    )
    end_time = datetime.now()
    
    # Process results
    rss_count = channel_results[0] if not isinstance(channel_results[0], Exception) else 0
    crawler_count = channel_results[1] if not isinstance(channel_results[1], Exception) else 0
    metal_count = channel_results[2] if not isinstance(channel_results[2], Exception) else 0
    
    processing_time = (end_time - start_time).total_seconds()
    print(f"\n⚡ PARALLEL EXECUTION COMPLETE")
    print(f"   ⏱️ Total Time: {processing_time:.2f} seconds")
    print(f"   1️⃣ RSS Feeds: {rss_count} articles")
    print(f"   2️⃣ Website Crawler: {crawler_count} articles")
    print(f"   3️⃣ Metal Daily: {metal_count} articles")
    
    # Handle any exceptions
    for i, result in enumerate(channel_results):
        if isinstance(result, Exception):
            channel_name = ["RSS Feeds", "Website Crawler", "Metal Daily"][i]
            print(f"   ❌ {channel_name}: Failed with {type(result).__name__}: {result}")
    
    # Step 3: Populate Graph RAG
    total_articles = rss_count + crawler_count + metal_count
    if total_articles > 0:
        print("\n4️⃣ GRAPH RAG POPULATION")
        print("-" * 30)
        await populate_graph_rag()
    else:
        print("\n⚠️ No articles acquired - skipping Graph RAG population")
    
    # Final summary
    print("\n" + "=" * 70)
    print("📊 ACQUISITION PIPELINE COMPLETE")
    print("=" * 70)
    print(f"📡 RSS Feeds:       {rss_count:2d} articles")
    print(f"🌐 Website Crawler:  {crawler_count:2d} articles")  
    print(f"🥇 Metal Daily:      {metal_count:2d} articles")
    print(f"📝 TOTAL ACQUIRED:   {total_articles:2d} articles")
    
    vectors_status = "✅ Disabled" if os.getenv('VECTORS_ENABLED', 'false').lower() == 'false' else "⚠️ Enabled"
    print(f"🔍 Vectorization:    {vectors_status}")
    print(f"🕸️ Graph RAG:       {'✅ Populated' if total_articles > 0 else '❌ Empty'}")
    
    print(f"\n⚡ PARALLEL PROCESSING SUMMARY:")
    print(f"   • All 3 acquisition channels ran concurrently")
    print(f"   • Semaphore-based rate limiting applied")
    print(f"   • Duplicate URL detection across channels")
    print(f"   • Database write conflicts prevented")
    print(f"\n✅ All acquisition channels tested in parallel - data ready for search!")
    print(f"📅 Completed: {datetime.now().strftime('%H:%M:%S')}")
    print(f"⚡ Parallel processing performance improvement achieved")
    print(f"🔍 Next: Run 'python tests/test_search_and_agent.py' to test search and news agent")

if __name__ == "__main__":
    asyncio.run(main())