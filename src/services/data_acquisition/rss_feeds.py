"""
RSS Feed Processor - Automated RSS Monitoring
Handles BBC News and other RSS feed sources
"""
import asyncio
import aiohttp
import logging
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv
from utils.stealth_crawler import StealthCrawler

load_dotenv()
logger = logging.getLogger(__name__)

# Testing configuration
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
rss_limit_env = os.getenv("RSS_FEED_ARTICLE_LIMIT", "10").strip()
RSS_FEED_ARTICLE_LIMIT = int(rss_limit_env) if rss_limit_env else None

class RSSFeedProcessor:
    """
    RSS Feed Processing Service
    - Monitors RSS feeds (currently BBC News)
    - Extracts full article content
    - Applies test mode limits
    """
    
    def __init__(self, intelligence_service, content_storage):
        self.intelligence = intelligence_service
        self.storage = content_storage
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def process_source(self, source_config: dict) -> List[str]:
        """Process RSS feeds from source configuration with per-source limits"""
        
        article_ids = []
        domain = source_config['domain']
        
        logger.info(f"📡 Processing RSS source: {domain}")
        
        for i, feed_url in enumerate(source_config.get('rss_feeds', []), 1):
            try:
                logger.info(f"📡 Processing RSS feed {i}/{len(source_config.get('rss_feeds', []))}: {feed_url}")
                feed_articles = await self.process_rss_feed(feed_url, domain)
                logger.info(f"✅ Feed {i} complete: {len(feed_articles)} articles extracted")
                article_ids.extend(feed_articles)
            except Exception as e:
                logger.error(f"❌ RSS feed {i} failed for {feed_url}: {e}")
        
        # Limits already applied per feed during processing
        
        logger.info(f"✅ RSS {domain}: {len(article_ids)} articles processed")
        return article_ids
    
    async def process_rss_feed(self, feed_url: str, source_domain: str) -> List[str]:
        """Process RSS feed and extract articles using LLM"""
        
        try:
            # Fetch RSS feed
            async with self.session.get(feed_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch RSS feed {feed_url}: {response.status}")
                    return []
                
                raw_rss = await response.text()
            
            # Use Claude to parse RSS content
            feed_analysis = await self.intelligence.process_rss_content(raw_rss, feed_url)
            
            # Debug: Check what we got back
            logger.info(f"🔍 Debug: feed_analysis type: {type(feed_analysis)}")
            logger.info(f"🔍 Debug: feed_analysis content: {feed_analysis}")
            
            if feed_analysis is None:
                logger.error(f"❌ RSS processing returned None for {feed_url}")
                return []
            
            article_ids = []
            articles = feed_analysis.get('articles', [])
            
            logger.info(f"Found {len(articles)} articles in RSS feed {feed_url}")
            
            # Apply article limit if specified (independent of TEST_MODE)
            if RSS_FEED_ARTICLE_LIMIT and RSS_FEED_ARTICLE_LIMIT > 0 and len(articles) > RSS_FEED_ARTICLE_LIMIT:
                logger.info(f"LIMIT APPLIED: Limiting RSS articles from {len(articles)} to {RSS_FEED_ARTICLE_LIMIT}")
                articles = articles[:RSS_FEED_ARTICLE_LIMIT]
            elif not RSS_FEED_ARTICLE_LIMIT or RSS_FEED_ARTICLE_LIMIT <= 0:
                logger.info(f"UNLIMITED MODE: Processing all {len(articles)} RSS articles (no limit set)")
            else:
                logger.info(f"WITHIN LIMIT: Processing {len(articles)} RSS articles (limit: {RSS_FEED_ARTICLE_LIMIT})")
            
            # Simple in-memory deduplication by URL and title
            seen_urls = set()
            seen_titles = set()
            unique_articles = []
            
            for article in articles:
                url = article.get('url', '')
                title = article.get('title', '')
                
                if url in seen_urls or title in seen_titles:
                    logger.info(f"   ⏭️  Skipping duplicate: {title[:50]}...")
                    continue
                    
                seen_urls.add(url)
                seen_titles.add(title)
                unique_articles.append(article)
            
            logger.info(f"After deduplication: {len(unique_articles)} unique articles")
            
            # Process each unique article
            logger.info(f"🔄 Processing {len(unique_articles)} articles from RSS feed...")
            for i, article_data in enumerate(unique_articles, 1):
                try:
                    url = article_data.get('url', '')
                    title = article_data.get('title', 'No title')[:50]
                    logger.info(f"   📰 {i}/{len(unique_articles)}: {title}...")
                    
                    # Check if URL already exists in database to avoid reprocessing
                    if await self.storage.url_exists(url):
                        logger.info(f"   ⏭️  Skipping existing URL in database: {title}...")
                        continue
                    
                    # Extract full content from article URL
                    full_content = await self._extract_full_article(url)
                    
                    if full_content:
                        # Generate UUID with timestamp for consistent ID across all systems
                        import uuid
                        import time
                        article_uuid = f"{int(time.time())}-{str(uuid.uuid4())}"
                        
                        # Combine RSS metadata with extracted content
                        complete_article = {
                            'id': article_uuid,  # Consistent ID for both Elasticsearch and Neo4j
                            **article_data,
                            **full_content,
                            'source': source_domain,
                            'acquisition_method': 'rss',
                            'feed_url': feed_url
                        }
                        
                        # Store article
                        article_id = await self.storage.store_article(complete_article)
                        article_ids.append(article_id)
                        
                        logger.info(f"✅ Stored RSS article: {article_data.get('title', 'No title')[:50]}...")
                        
                except Exception as e:
                    logger.error(f"Failed to process RSS article {article_data.get('url', 'unknown')}: {e}")
                    continue
            
            return article_ids
            
        except Exception as e:
            logger.error(f"RSS feed processing failed for {feed_url}: {e}")
            return []
    
    async def _extract_full_article(self, url: str) -> Optional[Dict]:
        """Extract full article content using stealth crawler and intelligence service"""
        try:
            # Use stealth crawler as primary method for article extraction
            html_content = await StealthCrawler.extract_with_config(url)
            
            if html_content:
                # Use Claude for content extraction
                extraction_result = await self.intelligence.extract_article_content(
                    html_content, url
                )
                
                if len(extraction_result.get('content', '')) < 200:
                    logger.warning(f"Article too short, skipping: {url}")
                    return None
                
                return extraction_result
            else:
                logger.warning(f"Stealth crawler failed to extract content from {url}")
                return None
                    
        except Exception as e:
            logger.error(f"Failed to extract article from {url}: {e}")
            return None