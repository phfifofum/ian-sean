#!/usr/bin/env python3
"""
Daily News Crawl Job
Automated daily crawling of BBC News and Metal Daily sources with optional direct URL support
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables FIRST, before any other imports
script_dir = Path(__file__).parent
project_dir = script_dir.parent
load_dotenv(project_dir / ".env")

# Now do other imports
import asyncio
import argparse
import logging
import sys
from datetime import datetime
from typing import List, Optional

# Add src to path for imports
src_dir = project_dir / "src"
sys.path.insert(0, str(src_dir))

from services.base import LocalSourceStorage, LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.data_acquisition.master import DataAcquisitionMaster
from services.data_acquisition.sources import DataAcquisitionSources
from services.graph_rag import EnhancedGraphRAGService

# Configure logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(script_dir / "logs" / f"daily_crawl_{datetime.now().strftime('%Y%m%d')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DailyCrawlJob:
    """Daily crawl job for BBC News and Metal Daily sources"""
    
    def __init__(self, direct_urls: Optional[List[str]] = None):
        self.direct_urls = direct_urls or []
        self.services_initialized = False
        
        # Initialize services
        self.source_storage = None
        self.content_storage = None
        self.intelligence_service = None
        self.data_acquisition = None
        self.graph_service = None
        
    async def initialize_services(self):
        """Initialize all required services"""
        if self.services_initialized:
            return
            
        logger.info("=== Daily Crawl Job - Initializing Services ===")
        
        # Debug: Check environment variable loading
        api_key = os.getenv('ANTHROPIC_API_KEY')
        logger.info(f"🔍 Debug: ANTHROPIC_API_KEY loaded: {bool(api_key)}")
        if not api_key:
            logger.error("❌ ANTHROPIC_API_KEY not found in environment")
            raise ValueError("ANTHROPIC_API_KEY not found in environment")
        
        try:
            # Initialize storage services (they auto-initialize in __init__)
            self.source_storage = LocalSourceStorage()
            self.content_storage = LocalContentStorage()
            
            # Initialize intelligence service with API key
            self.intelligence_service = LocalIntelligenceService(anthropic_api_key=api_key)
            
            # Initialize Graph RAG (optional - graceful degradation if Neo4j unavailable)
            try:
                self.graph_service = EnhancedGraphRAGService()
                logger.info("✅ Graph RAG service initialized")
            except Exception as e:
                logger.warning(f"⚠️ Graph RAG unavailable, continuing without: {e}")
                self.graph_service = None
            
            # Initialize data acquisition master with async context
            self.data_acquisition = DataAcquisitionMaster(
                intelligence_service=self.intelligence_service,
                content_storage=self.content_storage
            )
            # Initialize the async context to set up HTTP sessions
            await self.data_acquisition.__aenter__()
            
            self.services_initialized = True
            logger.info("✅ All services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize services: {e}")
            raise
    
    async def run_bbc_crawl(self) -> List[str]:
        """Run BBC News crawl specifically"""
        logger.info("📺 Starting BBC News crawl")
        
        # Get BBC source configuration
        sources = DataAcquisitionSources.get_sources()
        bbc_source = None
        for source in sources:
            if source["domain"] == "bbc.com":
                bbc_source = source
                break
        
        if not bbc_source:
            logger.error("❌ BBC source configuration not found")
            return []
        
        try:
            # Process BBC RSS source
            processed_ids = await self.data_acquisition.process_rss_source(bbc_source)
            logger.info(f"✅ BBC crawl completed - {len(processed_ids)} articles processed")
            return processed_ids
            
        except Exception as e:
            logger.error(f"❌ BBC crawl failed: {e}")
            return []
    
    async def run_metal_daily_crawl(self) -> List[str]:
        """Run Metal Daily redirect crawl specifically"""
        logger.info("🥇 Starting Metal Daily crawl")
        
        # Get Metal Daily source configuration
        sources = DataAcquisitionSources.get_sources()
        metal_daily_source = None
        for source in sources:
            if source["domain"] == "metalsdaily.com":
                metal_daily_source = source
                break
        
        if not metal_daily_source:
            logger.error("❌ Metal Daily source configuration not found")
            return []
        
        try:
            # Process Metal Daily source
            processed_ids = await self.data_acquisition.process_metal_daily_source(metal_daily_source)
            logger.info(f"✅ Metal Daily crawl completed - {len(processed_ids)} articles processed")
            return processed_ids
            
        except Exception as e:
            logger.error(f"❌ Metal Daily crawl failed: {e}")
            return []
    
    async def run_direct_url_crawl(self) -> List[str]:
        """Run direct URL crawl if URLs provided"""
        if not self.direct_urls:
            return []
        
        logger.info(f"🌐 Starting direct URL crawl for {len(self.direct_urls)} URLs")
        
        try:
            # Create temporary source configurations for direct URLs
            direct_sources = []
            for i, url in enumerate(self.direct_urls):
                from urllib.parse import urlparse
                parsed = urlparse(url)
                domain = parsed.netloc
                
                source_config = {
                    "domain": domain,
                    "name": f"Direct URL {i+1}",
                    "rss_feeds": [],
                    "direct_urls": [url],
                    "category": "direct_crawl",
                    "authority_score": 70,
                    "metadata": {
                        "ingestion_method": "direct_url",
                        "notes": "Direct URL provided via command line"
                    }
                }
                direct_sources.append(source_config)
            
            # Process direct URLs using website crawler
            processed_ids = await self.data_acquisition.process_websites(direct_sources)
            logger.info(f"✅ Direct URL crawl completed - {len(processed_ids)} articles processed")
            return processed_ids
            
        except Exception as e:
            logger.error(f"❌ Direct URL crawl failed: {e}")
            return []
    
    async def update_graph_rag(self, all_processed_ids: List[str]):
        """Update Graph RAG with newly processed articles"""
        if not self.graph_service or not all_processed_ids:
            return
        
        logger.info(f"🕸️ Updating Graph RAG with {len(all_processed_ids)} articles")
        
        try:
            for article_id in all_processed_ids:
                # Get article data
                article_data = await self.content_storage.get_article(article_id)
                if article_data and article_data.get('analysis'):
                    await self.graph_service.store_article_with_enhanced_relationships(
                        article_id=article_id,
                        article_data=article_data,
                        analysis_data=article_data['analysis']
                    )
            
            logger.info("✅ Graph RAG updated successfully")
            
        except Exception as e:
            logger.warning(f"⚠️ Graph RAG update failed: {e}")
    
    async def run(self) -> dict:
        """Run complete daily crawl job"""
        start_time = datetime.now()
        logger.info(f"🚀 Daily crawl job started at {start_time}")
        
        # Initialize services
        await self.initialize_services()
        
        # Track all processed articles
        all_processed_ids = []
        results = {
            "start_time": start_time.isoformat(),
            "bbc_articles": 0,
            "metal_daily_articles": 0,
            "direct_url_articles": 0,
            "total_articles": 0,
            "success": True,
            "errors": []
        }
        
        try:
            # Run BBC News crawl
            bbc_ids = await self.run_bbc_crawl()
            results["bbc_articles"] = len(bbc_ids)
            all_processed_ids.extend(bbc_ids)
            
            # Run Metal Daily crawl
            metal_ids = await self.run_metal_daily_crawl()
            results["metal_daily_articles"] = len(metal_ids)
            all_processed_ids.extend(metal_ids)
            
            # Run direct URL crawl if URLs provided
            if self.direct_urls:
                direct_ids = await self.run_direct_url_crawl()
                results["direct_url_articles"] = len(direct_ids)
                all_processed_ids.extend(direct_ids)
            
            # Update Graph RAG
            await self.update_graph_rag(all_processed_ids)
            
            # Calculate totals
            results["total_articles"] = len(all_processed_ids)
            
            end_time = datetime.now()
            duration = end_time - start_time
            results["end_time"] = end_time.isoformat()
            results["duration_seconds"] = duration.total_seconds()
            
            logger.info(f"✅ Daily crawl completed successfully!")
            logger.info(f"📊 Results: BBC: {results['bbc_articles']}, Metal Daily: {results['metal_daily_articles']}, Direct URLs: {results['direct_url_articles']}")
            logger.info(f"📊 Total: {results['total_articles']} articles processed in {duration}")
            
        except Exception as e:
            results["success"] = False
            results["errors"].append(str(e))
            logger.error(f"❌ Daily crawl failed: {e}")
            raise
        
        return results

async def main():
    """Main entry point with command line argument parsing"""
    parser = argparse.ArgumentParser(description="Daily News Crawl Job")
    parser.add_argument(
        "--urls",
        nargs="*",
        help="Optional direct URLs to crawl in addition to BBC and Metal Daily"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Set logging level"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform dry run without actually processing articles"
    )
    
    args = parser.parse_args()
    
    # Set logging level
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # Create logs directory if it doesn't exist
    logs_dir = Path(__file__).parent / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    if args.dry_run:
        logger.info("🔍 DRY RUN MODE - No articles will be processed")
        print("DRY RUN: Would crawl BBC News and Metal Daily")
        if args.urls:
            print(f"DRY RUN: Would also crawl {len(args.urls)} direct URLs")
        return
    
    # Run the daily crawl job
    job = DailyCrawlJob(direct_urls=args.urls)
    
    try:
        results = await job.run()
        
        # Print summary
        print(f"\n📊 Daily Crawl Summary:")
        print(f"BBC News articles: {results['bbc_articles']}")
        print(f"Metal Daily articles: {results['metal_daily_articles']}")
        if results['direct_url_articles'] > 0:
            print(f"Direct URL articles: {results['direct_url_articles']}")
        print(f"Total articles: {results['total_articles']}")
        print(f"Duration: {results['duration_seconds']:.1f} seconds")
        
        if results["success"]:
            print("✅ Job completed successfully!")
        else:
            print("❌ Job completed with errors")
            for error in results["errors"]:
                print(f"   Error: {error}")
        
    except KeyboardInterrupt:
        logger.info("🛑 Job interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Job failed with critical error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())