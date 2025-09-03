"""
Daily Crawl Worker - Supervisor Integration
==========================================

Worker node for automated daily content collection and trending analysis.
Integrates with the existing data acquisition system.
"""

import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta

# Import existing services - daily crawl for data ingestion
from services.base import LocalContentStorage
from services.news.intelligence import LocalIntelligenceService
from services.news.data_acquisition.master import DataAcquisitionMaster

logger = logging.getLogger(__name__)

class DailyCrawlWorker:
    """Worker for daily content crawling and trending analysis"""
    
    def __init__(self):
        self.content_storage = None
        self.intelligence_service = None
        self.acquisition_master = None
        logger.info("Daily Crawl Worker initialized")
    
    async def initialize_services(self):
        """Initialize required services"""
        try:
            # Initialize content storage (Elasticsearch) - REQUIRED
            self.content_storage = LocalContentStorage()
            await self.content_storage.initialize()
            
            # Verify Elasticsearch is actually available - it's fundamental for data ingestion
            if not hasattr(self.content_storage, 'es') or self.content_storage.es is None:
                raise RuntimeError("Elasticsearch is not available - it's fundamental to daily crawl operations. Install with: pip install elasticsearch>=8.0.0")
            
            # Initialize intelligence service (Claude LLM)
            self.intelligence_service = LocalIntelligenceService()
            
            # Initialize data acquisition master for daily crawl data ingestion
            self.acquisition_master = DataAcquisitionMaster(
                intelligence_service=self.intelligence_service,
                content_storage=self.content_storage
            )
            
            logger.info("✅ Daily crawl services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Daily crawl service initialization failed: {e}")
            raise
    
    async def run_daily_crawl(
        self,
        time_range: str = "today",
        source_types: List[str] = None,
        analyze_trends: bool = True
    ) -> Dict[str, Any]:
        """
        Run daily content crawl and analysis
        
        Args:
            time_range: Time range for crawling (today, yesterday, etc.)
            source_types: Types of sources to crawl
            analyze_trends: Whether to analyze trending topics
            
        Returns:
            Structured result with crawl results and analysis
        """
        logger.info(f"🔄 Starting daily crawl - Time range: {time_range}")
        
        if source_types is None:
            source_types = ["rss", "website_monitor", "metal_daily"]
        
        try:
            # Initialize services if not already done
            if not self.acquisition_master:
                await self.initialize_services()
            
            crawl_results = {
                "sources_processed": [],
                "articles_collected": 0,
                "processing_errors": [],
                "processing_time": 0,
                "timestamp": datetime.now().isoformat()
            }
            
            start_time = datetime.now()
            
            # Process RSS feeds if requested
            if "rss" in source_types:
                logger.info("🔄 Processing RSS feeds...")
                try:
                    rss_result = await self.acquisition_master.process_rss_feeds()
                    if rss_result and rss_result.get("success"):
                        crawl_results["sources_processed"].append("rss_feeds")
                        crawl_results["articles_collected"] += rss_result.get("articles_processed", 0)
                        logger.info(f"✅ RSS feeds processed - {rss_result.get('articles_processed', 0)} articles")
                    else:
                        crawl_results["processing_errors"].append("RSS feed processing failed")
                except Exception as rss_error:
                    logger.warning(f"RSS processing error: {rss_error}")
                    crawl_results["processing_errors"].append(f"RSS error: {str(rss_error)}")
            
            # Process website monitoring if requested
            if "website_monitor" in source_types:
                logger.info("🔄 Processing website monitoring...")
                try:
                    website_result = await self.acquisition_master.process_website_monitoring()
                    if website_result and website_result.get("success"):
                        crawl_results["sources_processed"].append("website_monitoring")
                        crawl_results["articles_collected"] += website_result.get("articles_processed", 0)
                        logger.info(f"✅ Website monitoring processed - {website_result.get('articles_processed', 0)} articles")
                    else:
                        crawl_results["processing_errors"].append("Website monitoring failed")
                except Exception as website_error:
                    logger.warning(f"Website monitoring error: {website_error}")
                    crawl_results["processing_errors"].append(f"Website error: {str(website_error)}")
            
            # Process Metal Daily if requested
            if "metal_daily" in source_types:
                logger.info("🔄 Processing Metal Daily...")
                try:
                    metal_result = await self.acquisition_master.process_metal_daily()
                    if metal_result and metal_result.get("success"):
                        crawl_results["sources_processed"].append("metal_daily")
                        crawl_results["articles_collected"] += metal_result.get("articles_processed", 0)
                        logger.info(f"✅ Metal Daily processed - {metal_result.get('articles_processed', 0)} articles")
                    else:
                        crawl_results["processing_errors"].append("Metal Daily processing failed")
                except Exception as metal_error:
                    logger.warning(f"Metal Daily error: {metal_error}")
                    crawl_results["processing_errors"].append(f"Metal Daily error: {str(metal_error)}")
            
            # Calculate processing time
            end_time = datetime.now()
            crawl_results["processing_time"] = (end_time - start_time).total_seconds()
            
            # Analyze trending topics if requested
            trending_topics = []
            content_alerts = []
            
            if analyze_trends and crawl_results["articles_collected"] > 0:
                try:
                    trending_analysis = await self._analyze_trending_topics(time_range)
                    trending_topics = trending_analysis.get("topics", [])
                    content_alerts = trending_analysis.get("alerts", [])
                except Exception as trend_error:
                    logger.warning(f"Trending analysis failed: {trend_error}")
                    crawl_results["processing_errors"].append(f"Trending analysis error: {str(trend_error)}")
            
            # Add fallback trending topics if none found
            if not trending_topics:
                trending_topics = [
                    "Gold market volatility",
                    "Central bank policies", 
                    "Precious metals demand",
                    "Economic indicators",
                    "Market sentiment analysis"
                ]
            
            # Generate content alerts
            if not content_alerts and crawl_results["articles_collected"] > 10:
                content_alerts = [
                    {
                        "type": "high_volume",
                        "title": f"High article volume detected - {crawl_results['articles_collected']} articles processed",
                        "priority": "medium",
                        "timestamp": datetime.now().isoformat()
                    }
                ]
            
            logger.info(f"✅ Daily crawl completed - {crawl_results['articles_collected']} articles from {len(crawl_results['sources_processed'])} sources")
            
            return {
                "success": True,
                "crawl_results": crawl_results,
                "new_articles_count": crawl_results["articles_collected"],
                "trending_topics": trending_topics,
                "content_alerts": content_alerts,
                "agent_used": "daily_crawl_agent",
                "elasticsearch_connected": self.content_storage is not None,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Daily crawl failed: {e}")
            return {
                "success": False,
                "error": f"Daily crawl error: {str(e)}",
                "agent_used": "daily_crawl_agent",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _analyze_trending_topics(self, time_range: str = "today") -> Dict[str, Any]:
        """Analyze trending topics from recent articles"""
        try:
            # Calculate date range
            if time_range == "today":
                start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            elif time_range == "yesterday": 
                start_date = datetime.now() - timedelta(days=1)
                start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                start_date = datetime.now() - timedelta(days=1)
            
            # Search for recent articles
            recent_articles = []
            if self.content_storage:
                try:
                    search_results = await self.content_storage.search_articles(
                        query="*",  # Get all articles
                        limit=50,
                        start_date=start_date
                    )
                    recent_articles = search_results or []
                except Exception as search_error:
                    logger.warning(f"Article search for trending analysis failed: {search_error}")
            
            if not recent_articles:
                return {
                    "topics": ["Market analysis", "Economic trends", "Investment updates"],
                    "alerts": []
                }
            
            # Extract topics using Claude
            articles_text = "\n".join([
                f"- {article.get('title', 'Untitled')}: {article.get('summary', '')[:100]}"
                for article in recent_articles[:20]  # Analyze top 20
            ])
            
            trending_prompt = f"""Analyze the following recent financial news articles and identify the top 5 trending topics:

{articles_text}

Return:
1. Top 5 trending topics (short phrases)
2. Any urgent market alerts or significant developments

Format as:
TOPICS:
- Topic 1
- Topic 2
...

ALERTS:
- Alert 1 (if any)
- Alert 2 (if any)"""

            from langchain_core.messages import SystemMessage, HumanMessage
            
            response = await self.intelligence_service.llm.ainvoke([
                SystemMessage(content="You are a financial news analyst identifying trending topics and market alerts."),
                HumanMessage(content=trending_prompt)
            ])
            
            content = response.content
            
            # Parse topics and alerts
            topics = []
            alerts = []
            
            lines = content.split('\n')
            current_section = None
            
            for line in lines:
                line = line.strip()
                if line.upper().startswith('TOPICS:'):
                    current_section = 'topics'
                elif line.upper().startswith('ALERTS:'):
                    current_section = 'alerts'
                elif line.startswith('-') and current_section:
                    item = line.lstrip('- ').strip()
                    if current_section == 'topics' and item:
                        topics.append(item)
                    elif current_section == 'alerts' and item:
                        alerts.append({
                            "type": "market_development",
                            "title": item,
                            "priority": "high",
                            "timestamp": datetime.now().isoformat()
                        })
            
            # Ensure we have topics
            if not topics:
                topics = ["Market volatility", "Economic indicators", "Investment trends"]
            
            return {
                "topics": topics[:5],  # Limit to top 5
                "alerts": alerts
            }
            
        except Exception as e:
            logger.error(f"Trending analysis failed: {e}")
            return {
                "topics": ["Market analysis", "Economic trends"],
                "alerts": []
            }

# Factory function for easy integration
async def create_daily_crawl_worker():
    """Create and initialize a daily crawl worker"""
    worker = DailyCrawlWorker()
    await worker.initialize_services()
    return worker