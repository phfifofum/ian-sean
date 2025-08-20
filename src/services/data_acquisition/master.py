"""
Data Acquisition Master - Complete Content Acquisition Engine
Comprehensive LLM-powered content acquisition from RSS feeds, websites, and specialized sources
Migrated from acquisition.py with full functionality including multimedia analysis
"""
import asyncio
import aiohttp
import feedparser
import logging
import base64
import json
import os
import re
from datetime import datetime
from typing import List, Dict, Optional, Set
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from .rss_feeds import RSSFeedProcessor
from .website_crawler import WebsiteCrawlerProcessor  
from .metal_daily import MetalDailyProcessor
from .sources import DataAcquisitionSources

# Import video transcription service with error handling
try:
    from ...utils.video_transcription import video_transcription_service
except ImportError:
    # Fallback for when running tests
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
    from utils.video_transcription import video_transcription_service

# Load environment variables
load_dotenv()

# Testing configuration
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
rss_limit_env = os.getenv("RSS_FEED_ARTICLE_LIMIT", "10").strip()
RSS_FEED_ARTICLE_LIMIT = int(rss_limit_env) if rss_limit_env else None

metals_limit_env = os.getenv("METALS_DAILY_ARTICLE_LIMIT", "15").strip()
METALS_DAILY_ARTICLE_LIMIT = int(metals_limit_env) if metals_limit_env else None

website_limit_env = os.getenv("WEBSITE_MONITOR_ARTICLE_LIMIT", "8").strip()
WEBSITE_MONITOR_ARTICLE_LIMIT = int(website_limit_env) if website_limit_env else None

# Parallel processing configuration
MAX_CONCURRENT_CHANNELS = int(os.getenv("MAX_CONCURRENT_CHANNELS", "3"))  # Limit concurrent acquisition channels
MAX_CONCURRENT_ARTICLES = int(os.getenv("MAX_CONCURRENT_ARTICLES", "5"))  # Limit concurrent article processing within each channel
DB_WRITE_SEMAPHORE_SIZE = int(os.getenv("DB_WRITE_SEMAPHORE_SIZE", "3"))  # Limit concurrent database writes

# Try to import adblockparser for ad filtering
try:
    from adblockparser import AdblockRules
    ADBLOCK_AVAILABLE = True
except ImportError:
    ADBLOCK_AVAILABLE = False

# Ad filtering rules
AD_FILTER_RULES = [
    "||googleads.com^",
    "||googlesyndication.com^", 
    "||doubleclick.net^",
    "||facebook.com/tr^",
    "||ads.yahoo.com^",
    "||amazon-adsystem.com^",
    "/ads/*",
    "/advertisement/*",
    "/banner/*",
    "/popup/*",
    "*/advertising/*",
    "*advertisement*",
    "*-ad-*",
    "*_ad_*",
    "*sponsor*",
    "*promo*"
]

# Initialize ad blocker if available
if ADBLOCK_AVAILABLE:
    ad_blocker = AdblockRules(AD_FILTER_RULES)
else:
    ad_blocker = None

logger = logging.getLogger(__name__)

class DataAcquisitionMaster:
    """
    Complete LLM-powered content acquisition engine
    - RSS feed processing with intelligent content extraction
    - Website monitoring with stealth mode capabilities
    - Metal Daily redirect resolution
    - Multimedia content analysis (images/videos)
    - Ad blocking and paywall detection
    """
    
    def __init__(self, intelligence_service, content_storage):
        self.intelligence = intelligence_service
        self.storage = content_storage
        self.session = None
        
        # Initialize child processors
        self.rss_feeds = RSSFeedProcessor(intelligence_service, content_storage)
        self.website_crawler = WebsiteCrawlerProcessor(intelligence_service)
        self.metal_daily_processor = MetalDailyProcessor(intelligence_service, content_storage)
        
        # Initialize semaphores for parallel processing rate limiting
        self.channel_semaphore = asyncio.Semaphore(MAX_CONCURRENT_CHANNELS)
        self.article_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ARTICLES)
        self.db_semaphore = asyncio.Semaphore(DB_WRITE_SEMAPHORE_SIZE)
        
        # Track processed articles to avoid duplicates
        self.processed_urls: Set[str] = set()
        
        logger.info(f"🎯 DataAcquisitionMaster initialized with parallel processing (max_channels={MAX_CONCURRENT_CHANNELS}, max_articles={MAX_CONCURRENT_ARTICLES}, db_writes={DB_WRITE_SEMAPHORE_SIZE})")
    
    async def __aenter__(self):
        """Async context manager entry - configure high-performance session"""
        # Configure session to handle financial sites with large headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive'
        }
        
        connector = aiohttp.TCPConnector(
            limit=100,
            limit_per_host=30,
            enable_cleanup_closed=True
        )
        
        self.session = aiohttp.ClientSession(
            headers=headers,
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=30),
            max_line_size=16384,  # Increase header line size for financial sites
            max_field_size=16384  # Increase header field size
        )
        
        # Initialize child processors
        await self.rss_feeds.__aenter__()
        
        # Pass session to processors that need it
        if hasattr(self.website_crawler, 'set_session'):
            self.website_crawler.set_session(self.session)
        if hasattr(self.metal_daily_processor, 'set_session'):
            self.metal_daily_processor.set_session(self.session)
            
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
        await self.rss_feeds.__aexit__(exc_type, exc_val, exc_tb)
    
    async def process_source(self, source_config: dict) -> List[str]:
        """Route source to appropriate processor with enhanced processing"""
        domain = source_config.get('domain', 'unknown')
        logger.info(f"📍 Processing {domain} with enhanced content extraction...")
        
        if domain == "metalsdaily.com":
            return await self.process_metal_daily_source(source_config)
        elif source_config.get('rss_feeds'):
            return await self.process_rss_source(source_config)
        else:
            return await self.website_crawler.process_source(source_config)
    
    async def process_metal_daily_source(self, source_config: dict, max_articles: Optional[int] = None) -> List[str]:
        """Process Metal Daily with parallel processing and comprehensive multimedia analysis"""
        try:
            # Apply Metal Daily article limit if specified (independent of TEST_MODE)
            if METALS_DAILY_ARTICLE_LIMIT and METALS_DAILY_ARTICLE_LIMIT > 0:
                max_articles = METALS_DAILY_ARTICLE_LIMIT
                logger.info(f"LIMIT APPLIED: Processing Metal Daily with limit of {max_articles} articles")
            elif not METALS_DAILY_ARTICLE_LIMIT or METALS_DAILY_ARTICLE_LIMIT <= 0:
                max_articles = None
                logger.info(f"UNLIMITED MODE: Processing all available Metal Daily articles (no limit set)")
            else:
                logger.info(f"🥇 Processing Metal Daily with redirect resolution (max_articles={max_articles})")
            
            # Get Metal Daily articles using the dedicated processor
            metal_daily_articles = await self.metal_daily_processor.get_processed_articles(max_articles)
            logger.info(f"Got {len(metal_daily_articles)} articles from Metal Daily")
            
            if not metal_daily_articles:
                return []
            
            # Filter out None articles and check for duplicates
            valid_articles = []
            for article in metal_daily_articles:
                if article is None:
                    logger.warning("Skipping None article")
                    continue
                
                article_url = article.get('url', '')
                if article_url in self.processed_urls:
                    logger.debug(f"Skipping duplicate Metal Daily URL: {article_url}")
                    continue
                
                self.processed_urls.add(article_url)
                valid_articles.append(article)
            
            if not valid_articles:
                logger.info("No valid unique articles found from Metal Daily")
                return []
            
            # Create tasks for parallel processing
            metal_tasks = []
            for article in valid_articles:
                task = self._process_metal_daily_article_with_semaphore(article)
                metal_tasks.append(task)
            
            logger.info(f"🔄 Processing {len(metal_tasks)} Metal Daily articles in parallel...")
            metal_results = await asyncio.gather(*metal_tasks, return_exceptions=True)
            
            # Collect successful results
            article_ids = []
            for i, (article, result) in enumerate(zip(valid_articles, metal_results)):
                if isinstance(result, Exception):
                    logger.error(f"❌ Failed to process Metal Daily article {article.get('title', 'Unknown')[:50]}: {result}")
                elif result:
                    article_ids.append(result)
            
            logger.info(f"✅ Metal Daily: {len(article_ids)}/{len(valid_articles)} articles successfully processed")
            return article_ids
            
        except Exception as e:
            logger.error(f"Metal Daily processing failed: {e}")
            return []
    
    async def _process_metal_daily_article_with_semaphore(self, article: dict) -> Optional[str]:
        """Process a single Metal Daily article with rate limiting and database semaphore"""
        async with self.article_semaphore:
            try:
                # Add multimedia analysis to existing article data
                logger.debug(f"🔄 Processing Metal Daily article: {article.get('title', 'Unknown')[:50]}...")
                
                if 'url' in article:
                    # Fetch original HTML for media analysis
                    async with self.session.get(article['url']) as response:
                        if response.status == 200:
                            html_content = await response.text()
                            
                            # Add image analysis
                            images = await self.extract_and_analyze_images(
                                html_content, article['url'], article
                            )
                            article['image_analyses'] = images
                            article['images_found'] = len(images)
                            
                            # Add video analysis
                            videos = await self.extract_and_analyze_videos(
                                html_content, article['url'], article
                            )
                            article['video_analyses'] = videos
                            article['videos_found'] = len(videos)
                        else:
                            logger.warning(f"Failed to fetch HTML for Metal Daily article: {response.status}")
                
                # Store enhanced article with database semaphore
                async with self.db_semaphore:
                    article_id = await self.storage.store_article(article)
                
                logger.debug(f"📝 Stored Metal Daily article: {article.get('title', 'Unknown')[:50]}...")
                return article_id
                
            except Exception as e:
                logger.error(f"Failed to process Metal Daily article: {e}")
                return None
    
    async def process_rss_source(self, source_config: dict) -> List[str]:
        """Process RSS feeds with parallel execution and comprehensive content extraction"""
        domain = source_config['domain']
        rss_feeds = source_config.get('rss_feeds', [])
        
        if not rss_feeds:
            logger.info(f"No RSS feeds configured for {domain}")
            return []
        
        # Process all RSS feeds concurrently
        feed_tasks = []
        for feed_url in rss_feeds:
            task = self._process_rss_feed_with_semaphore(feed_url, domain)
            feed_tasks.append(task)
        
        logger.info(f"🔗 Processing {len(rss_feeds)} RSS feeds for {domain} in parallel...")
        feed_results = await asyncio.gather(*feed_tasks, return_exceptions=True)
        
        # Aggregate results and handle exceptions
        article_ids = []
        for i, (feed_url, result) in enumerate(zip(rss_feeds, feed_results)):
            if isinstance(result, Exception):
                logger.error(f"❌ RSS feed processing failed for {feed_url}: {result}")
            else:
                article_ids.extend(result)
                logger.info(f"✅ RSS feed {feed_url}: {len(result)} articles")
        
        # Apply RSS feed article limits if specified (independent of TEST_MODE)
        if RSS_FEED_ARTICLE_LIMIT and RSS_FEED_ARTICLE_LIMIT > 0 and len(article_ids) > RSS_FEED_ARTICLE_LIMIT:
            original_count = len(article_ids)
            article_ids = article_ids[:RSS_FEED_ARTICLE_LIMIT]
            logger.info(f"LIMIT APPLIED: Limited RSS {domain} from {original_count} to {len(article_ids)} articles")
        elif not RSS_FEED_ARTICLE_LIMIT or RSS_FEED_ARTICLE_LIMIT <= 0:
            logger.info(f"UNLIMITED MODE: Processing all {len(article_ids)} RSS articles from {domain} (no limit set)")
        else:
            logger.info(f"WITHIN LIMIT: Processing {len(article_ids)} RSS articles from {domain} (limit: {RSS_FEED_ARTICLE_LIMIT})")
        
        return article_ids
    
    async def _process_rss_feed_with_semaphore(self, feed_url: str, source_domain: str) -> List[str]:
        """Process a single RSS feed with rate limiting"""
        async with self.article_semaphore:
            return await self.process_rss_feed(feed_url, source_domain)
    
    async def process_rss_feed(self, feed_url: str, source_domain: str) -> List[str]:
        """Process RSS feed with parallel article processing and LLM-powered extraction"""
        try:
            # Fetch RSS feed
            async with self.session.get(feed_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch RSS feed {feed_url}: {response.status}")
                    return []
                
                raw_rss = await response.text()
            
            # Use Claude to parse RSS content
            feed_analysis = await self.intelligence.process_rss_content(raw_rss, feed_url)
            
            articles = feed_analysis.get('articles', [])
            logger.info(f"Found {len(articles)} articles in RSS feed {feed_url}")
            
            if not articles:
                return []
            
            # Create tasks for parallel article processing
            article_tasks = []
            for article_data in articles:
                # Skip if URL already processed (deduplication)
                article_url = article_data.get('url', '')
                if article_url in self.processed_urls:
                    logger.debug(f"Skipping duplicate URL: {article_url}")
                    continue
                
                self.processed_urls.add(article_url)
                task = self._process_rss_article_with_semaphore(article_data, source_domain, feed_url)
                article_tasks.append(task)
            
            if not article_tasks:
                logger.info(f"All articles from {feed_url} were duplicates, skipping")
                return []
            
            logger.info(f"🔄 Processing {len(article_tasks)} articles from {feed_url} in parallel...")
            article_results = await asyncio.gather(*article_tasks, return_exceptions=True)
            
            # Collect successful results
            article_ids = []
            for i, (article_data, result) in enumerate(zip(articles, article_results)):
                if isinstance(result, Exception):
                    logger.error(f"❌ Failed to process article {article_data.get('url', 'unknown')}: {result}")
                elif result:
                    article_ids.append(result)
            
            logger.info(f"✅ RSS feed {feed_url}: {len(article_ids)}/{len(articles)} articles successfully processed")
            return article_ids
            
        except Exception as e:
            logger.error(f"RSS feed processing failed for {feed_url}: {e}")
            return []
    
    async def _process_rss_article_with_semaphore(self, article_data: dict, source_domain: str, feed_url: str) -> Optional[str]:
        """Process a single RSS article with rate limiting and database semaphore"""
        async with self.article_semaphore:
            try:
                # Extract full content from article URL
                full_content = await self.extract_full_article(article_data['url'])
                
                if not full_content:
                    return None
                
                # Combine RSS metadata with extracted content
                complete_article = {
                    **article_data,
                    **full_content,
                    'source': source_domain,
                    'acquisition_method': 'rss',
                    'feed_url': feed_url
                }
                
                # Prepare content including video transcripts for LLM analysis
                content_for_analysis = complete_article.get('content', '')
                
                # Add video transcripts to content if available
                if complete_article.get('video_analyses'):
                    video_transcripts = []
                    for video in complete_article['video_analyses']:
                        if video.get('transcript') and video['transcript'].get('transcript'):
                            transcript_text = video['transcript']['transcript']
                            platform = video.get('platform', 'Unknown')
                            video_transcripts.append(f"\n\n[VIDEO TRANSCRIPT FROM {platform.upper()}]:\n{transcript_text}")
                    
                    if video_transcripts:
                        content_for_analysis = content_for_analysis + ''.join(video_transcripts)
                        logger.info(f"📹 Added {len(video_transcripts)} video transcripts to content analysis")
                
                # Analyze with Claude
                analysis = await self.intelligence.analyze_content(
                    content_for_analysis,
                    complete_article['url'],
                    source_domain
                )
                
                complete_article['llm_analysis'] = analysis
                
                # Add multimedia analysis
                if 'url' in complete_article:
                    async with self.session.get(complete_article['url']) as response:
                        if response.status == 200:
                            html_content = await response.text()
                            
                            # Extract and analyze images
                            images = await self.extract_and_analyze_images(
                                html_content, complete_article['url'], complete_article
                            )
                            complete_article['image_analyses'] = images
                            complete_article['images_found'] = len(images)
                            
                            # Extract and analyze videos
                            videos = await self.extract_and_analyze_videos(
                                html_content, complete_article['url'], complete_article
                            )
                            complete_article['video_analyses'] = videos
                            complete_article['videos_found'] = len(videos)
                
                # Store article with database semaphore to prevent concurrent write issues
                async with self.db_semaphore:
                    article_id = await self.storage.store_article(complete_article)
                
                logger.debug(f"📝 Processed RSS article: {analysis.get('title', 'Unknown')[:50]}...")
                return article_id
                
            except Exception as e:
                logger.error(f"Failed to process RSS article: {e}")
                return None
    
    async def extract_full_article(self, url: str) -> Optional[dict]:
        """Extract article content with media detection and fallback to stealth mode"""
        try:
            # Check if URL is a PDF
            if url.lower().endswith('.pdf'):
                logger.info(f"📄 Detected PDF URL, using comprehensive PDF analysis: {url}")
                pdf_analysis = await self.intelligence.extract_pdf_content(url)
                
                if pdf_analysis and pdf_analysis.get('content'):
                    # Return comprehensive PDF analysis using full ContentAnalysis schema
                    return {
                        'content': pdf_analysis['content'],
                        'title': pdf_analysis.get('title'),
                        'author': pdf_analysis.get('author'),
                        'published_date': pdf_analysis.get('published_date'),
                        'summary': pdf_analysis.get('summary'),
                        'language': pdf_analysis.get('language', 'en'),
                        'reading_time': pdf_analysis.get('reading_time', 0),
                        'word_count': pdf_analysis.get('word_count', 0),
                        'content_quality': pdf_analysis.get('content_quality', 80),
                        'article_type': pdf_analysis.get('article_type', 'document'),
                        'people': pdf_analysis.get('people', []),
                        'organizations': pdf_analysis.get('organizations', []),
                        'locations': pdf_analysis.get('locations', []),
                        'topics': pdf_analysis.get('topics', []),
                        'sentiment': pdf_analysis.get('sentiment', 0.0),
                        'bias_indicators': pdf_analysis.get('bias_indicators', []),
                        'credibility_score': pdf_analysis.get('credibility_score', 80),
                        'breaking_news': pdf_analysis.get('breaking_news', False),
                        'related_topics': pdf_analysis.get('related_topics', []),
                        'entity_connections': pdf_analysis.get('entity_connections', []),
                        'source_fit': pdf_analysis.get('source_fit', 80),
                        'extraction_method': 'pdf_comprehensive',
                        'llm_analysis': pdf_analysis
                    }
                else:
                    logger.warning(f"PDF extraction failed for {url}")
                    return None
            
            # Check if URL is a direct image
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
            if any(url.lower().endswith(ext) for ext in image_extensions):
                logger.info(f"🖼️ Detected image URL, using direct image analysis: {url}")
                
                try:
                    # Download and analyze the image
                    async with self.session.get(url) as response:
                        if response.status == 200 and response.content_type and response.content_type.startswith('image/'):
                            image_data = await response.read()
                            
                            # Convert to base64 for analysis
                            import base64
                            image_b64 = base64.b64encode(image_data).decode('utf-8')
                            
                            # Create article context for the image
                            image_context = {
                                'title': f"Image from {url.split('/')[-1]}",
                                'source': url.split('/')[2],
                                'url': url
                            }
                            
                            # Analyze the image
                            image_analysis = await self.intelligence.analyze_image_content(
                                image_b64, url, image_context
                            )
                            
                            if image_analysis:
                                # Create comprehensive analysis for direct image
                                image_content = image_analysis.get('description', 'Direct image content')
                                return {
                                    'content': f"Image Analysis: {image_content}",
                                    'title': f"Image: {url.split('/')[-1]}",
                                    'author': None,
                                    'published_date': None,
                                    'summary': f"Image analysis of {url.split('/')[-1]}: {image_content[:200]}...",
                                    'language': 'en',
                                    'reading_time': 1,  # Minimal reading time for images
                                    'word_count': len(image_content.split()),
                                    'content_quality': image_analysis.get('relevance_score', 70),
                                    'article_type': 'media',
                                    'people': [],  # Could extract from image analysis if available
                                    'organizations': [],
                                    'locations': [],
                                    'topics': ['Visual Content', 'Image Analysis'],
                                    'sentiment': 0.0,  # Neutral for direct images
                                    'bias_indicators': [],
                                    'credibility_score': 70,  # Default for direct images
                                    'breaking_news': False,
                                    'related_topics': ['Media', 'Visual Analysis'],
                                    'entity_connections': [],
                                    'source_fit': 60,  # Lower for direct images
                                    'images': [url],  # The image itself
                                    'credibility_indicators': ['Direct Media File'],
                                    'extraction_method': 'image_comprehensive',
                                    'image_analysis': image_analysis,
                                    'media_type': 'image',
                                    'llm_analysis': {
                                        'image_description': image_content,
                                        'relevance_score': image_analysis.get('relevance_score', 5),
                                        'contains_charts': image_analysis.get('contains_charts', False),
                                        'contains_financial_data': image_analysis.get('contains_financial_data', False)
                                    }
                                }
                            else:
                                logger.warning(f"Image analysis failed for {url}")
                                return None
                        else:
                            logger.warning(f"Failed to download image: {response.status}")
                            return None
                            
                except Exception as e:
                    logger.warning(f"Image processing failed for {url}: {e}")
                    return None
            
            # Regular HTML extraction
            async with self.session.get(url, timeout=15) as response:
                if response.status == 200:
                    # Check if response is actually a PDF (sometimes URLs don't end with .pdf)
                    content_type = response.headers.get('content-type', '').lower()
                    if 'application/pdf' in content_type:
                        logger.info(f"📄 Detected PDF content type, using comprehensive PDF analysis: {url}")
                        pdf_analysis = await self.intelligence.extract_pdf_content(url)
                        
                        if pdf_analysis and pdf_analysis.get('content'):
                            # Return comprehensive PDF analysis using full ContentAnalysis schema
                            return {
                                'content': pdf_analysis['content'],
                                'title': pdf_analysis.get('title'),
                                'author': pdf_analysis.get('author'),
                                'published_date': pdf_analysis.get('published_date'),
                                'summary': pdf_analysis.get('summary'),
                                'language': pdf_analysis.get('language', 'en'),
                                'reading_time': pdf_analysis.get('reading_time', 0),
                                'word_count': pdf_analysis.get('word_count', 0),
                                'content_quality': pdf_analysis.get('content_quality', 80),
                                'article_type': pdf_analysis.get('article_type', 'document'),
                                'people': pdf_analysis.get('people', []),
                                'organizations': pdf_analysis.get('organizations', []),
                                'locations': pdf_analysis.get('locations', []),
                                'topics': pdf_analysis.get('topics', []),
                                'sentiment': pdf_analysis.get('sentiment', 0.0),
                                'bias_indicators': pdf_analysis.get('bias_indicators', []),
                                'credibility_score': pdf_analysis.get('credibility_score', 80),
                                'breaking_news': pdf_analysis.get('breaking_news', False),
                                'related_topics': pdf_analysis.get('related_topics', []),
                                'entity_connections': pdf_analysis.get('entity_connections', []),
                                'source_fit': pdf_analysis.get('source_fit', 80),
                                'extraction_method': 'pdf_comprehensive',
                                'llm_analysis': pdf_analysis
                            }
                        else:
                            logger.warning(f"PDF extraction failed for {url}")
                            return None
                    
                    # Regular HTML extraction
                    html_content = await response.text()
                    
                    # Use Claude for comprehensive content extraction and analysis
                    extraction = await self.intelligence.extract_article_content(html_content, url)
                    
                    if extraction and extraction.get('content') and len(extraction['content']) > 200:
                        # Return comprehensive article analysis using full ContentAnalysis schema
                        return {
                            'content': extraction['content'],
                            'title': extraction.get('title'),
                            'author': extraction.get('author'),
                            'published_date': extraction.get('published_date'),
                            'summary': extraction.get('summary'),
                            'language': extraction.get('language', 'en'),
                            'reading_time': extraction.get('reading_time', 0),
                            'word_count': extraction.get('word_count', 0),
                            'content_quality': extraction.get('content_quality', 75),
                            'article_type': extraction.get('article_type', 'news'),
                            'people': extraction.get('people', []),
                            'organizations': extraction.get('organizations', []),
                            'locations': extraction.get('locations', []),
                            'topics': extraction.get('topics', []),
                            'sentiment': extraction.get('sentiment', 0.0),
                            'bias_indicators': extraction.get('bias_indicators', []),
                            'credibility_score': extraction.get('credibility_score', 75),
                            'breaking_news': extraction.get('breaking_news', False),
                            'related_topics': extraction.get('related_topics', []),
                            'entity_connections': extraction.get('entity_connections', []),
                            'source_fit': extraction.get('source_fit', 75),
                            'images': extraction.get('images', []),
                            'credibility_indicators': extraction.get('credibility_indicators', []),
                            'extraction_method': 'comprehensive_standard',
                            'llm_analysis': extraction
                        }
                    else:
                        logger.info(f"Standard extraction failed for {url}, trying stealth mode...")
                        return await self.extract_full_article_with_stealth(url)
                else:
                    logger.warning(f"HTTP {response.status} for {url}, trying stealth mode...")
                    return await self.extract_full_article_with_stealth(url)
        
        except Exception as e:
            logger.warning(f"Standard extraction failed for {url}: {e}, trying stealth mode...")
            return await self.extract_full_article_with_stealth(url)
    
    async def extract_full_article_with_stealth(self, url: str) -> Optional[dict]:
        """Extract article using Playwright stealth mode for anti-bot sites"""
        try:
            from playwright.async_api import async_playwright
            from playwright_stealth import Stealth
            
            async with Stealth().use_async(async_playwright()) as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-US'
                )
                
                # Pre-set consent cookies
                domain = url.split('/')[2]
                consent_cookies = [
                    {'name': 'cookieconsent_status', 'value': 'dismiss', 'domain': f'.{domain}'},
                    {'name': 'gdpr_consent', 'value': 'accepted', 'domain': f'.{domain}'},
                    {'name': 'cookie_consent', 'value': 'accept', 'domain': f'.{domain}'},
                    {'name': 'consent', 'value': 'yes', 'domain': f'.{domain}'},
                    {'name': 'euconsent-v2', 'value': 'accepted', 'domain': f'.{domain}'}
                ]
                
                # Yahoo-specific consent cookies  
                if 'yahoo.com' in domain:
                    yahoo_cookies = [
                        {'name': 'guc', 'value': '1', 'domain': '.yahoo.com'},
                        {'name': 'A1', 'value': 'd=AQABBJ7example', 'domain': '.yahoo.com'},
                        {'name': 'A3', 'value': 'd=AQABBJ7example', 'domain': '.yahoo.com'},
                        {'name': 'gpp', 'value': 'DBAA', 'domain': '.yahoo.com'},
                        {'name': 'gpp_sid', 'value': '-1', 'domain': '.yahoo.com'},
                        {'name': 'tbla_id', 'value': 'accepted', 'domain': '.yahoo.com'}
                    ]
                    consent_cookies.extend(yahoo_cookies)
                
                try:
                    await context.add_cookies(consent_cookies)
                except Exception as e:
                    logger.debug(f"Could not set cookies for {domain}: {e}")
                
                page = await context.new_page()
                
                # Navigate with timeout
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Wait for content to load
                await page.wait_for_timeout(3000)
                
                # Try to dismiss common overlays
                overlay_selectors = [
                    '[data-testid=\"close-button\"]',
                    '.close-button',
                    '.modal-close',
                    '[aria-label=\"Close\"]',
                    '.cookie-banner button',
                    '.gdpr-banner button',
                    '.consent-banner button',
                    '.newsletter-signup .close'
                ]
                
                for selector in overlay_selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.click()
                            await page.wait_for_timeout(1000)
                            break
                    except:
                        continue
                
                # Get page content
                html_content = await page.content()
                
                await browser.close()
                
                # Use Claude for comprehensive content extraction and analysis
                extraction = await self.intelligence.extract_article_content(html_content, url)
                
                if extraction and extraction.get('content'):
                    # Return comprehensive article analysis using full ContentAnalysis schema
                    return {
                        'content': extraction['content'],
                        'title': extraction.get('title'),
                        'author': extraction.get('author'),
                        'published_date': extraction.get('published_date'),
                        'summary': extraction.get('summary'),
                        'language': extraction.get('language', 'en'),
                        'reading_time': extraction.get('reading_time', 0),
                        'word_count': extraction.get('word_count', 0),
                        'content_quality': extraction.get('content_quality', 75),
                        'article_type': extraction.get('article_type', 'news'),
                        'people': extraction.get('people', []),
                        'organizations': extraction.get('organizations', []),
                        'locations': extraction.get('locations', []),
                        'topics': extraction.get('topics', []),
                        'sentiment': extraction.get('sentiment', 0.0),
                        'bias_indicators': extraction.get('bias_indicators', []),
                        'credibility_score': extraction.get('credibility_score', 75),
                        'breaking_news': extraction.get('breaking_news', False),
                        'related_topics': extraction.get('related_topics', []),
                        'entity_connections': extraction.get('entity_connections', []),
                        'source_fit': extraction.get('source_fit', 75),
                        'images': extraction.get('images', []),
                        'credibility_indicators': extraction.get('credibility_indicators', []),
                        'extraction_method': 'comprehensive_stealth',
                        'llm_analysis': extraction
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Stealth extraction failed for {url}: {e}")
            return None
    
    async def extract_and_analyze_images(self, html_content: str, page_url: str, article_data: dict) -> List[dict]:
        """Extract images from HTML and analyze with Claude Vision"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find all images
            img_tags = soup.find_all('img')
            logger.info(f"Found {len(img_tags)} img tags in HTML")
            
            if not img_tags:
                return []
            
            analyzed_images = []
            
            for img in img_tags[:5]:  # Limit to first 5 images to manage API costs
                try:
                    img_src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                    if not img_src:
                        continue
                    
                    # Convert relative URLs to absolute
                    if img_src.startswith('//'):
                        img_src = f"https:{img_src}"
                    elif img_src.startswith('/'):
                        img_src = urljoin(page_url, img_src)
                    elif not img_src.startswith('http'):
                        img_src = urljoin(page_url, img_src)
                    
                    # Skip ads and common non-content images
                    if self._should_skip_image(img_src, img):
                        logger.debug(f"Skipping image: {img_src}")
                        continue
                    
                    # Use direct URL analysis - no download needed!
                    image_analysis = await self.intelligence.analyze_image_content(
                        None, img_src, article_data  # Pass None for image_b64 since we use URL directly
                    )
                    
                    if image_analysis:
                        analyzed_images.append({
                            'url': img_src,
                            'alt_text': img.get('alt', ''),
                            'analysis': image_analysis,
                            'analysis_method': 'direct_url'
                        })
                        
                        logger.info(f"Analyzed image: {img_src[:100]}...")
                    else:
                        logger.debug(f"No analysis returned for image: {img_src}")
                            
                except Exception as e:
                    logger.warning(f"Failed to analyze image {img_src}: {e}")
                    continue
            
            logger.info(f"Successfully analyzed {len(analyzed_images)} images")
            return analyzed_images
            
        except Exception as e:
            logger.error(f"Image extraction failed: {e}")
            return []
    
    def _should_skip_image(self, img_src: str, img_tag) -> bool:
        """Determine if image should be skipped (ads, icons, etc.)"""
        if ad_blocker and ad_blocker.should_block(img_src):
            return True
            
        # Skip very small images (likely icons)
        width = img_tag.get('width')
        height = img_tag.get('height')
        if width and height:
            try:
                w, h = int(width), int(height)
                if w < 100 or h < 100:  # Skip small images
                    return True
            except (ValueError, TypeError):
                pass
        
        # Skip common ad/tracking patterns
        skip_patterns = [
            '/ads/', '/advertisement/', '/banner/', '/tracking/',
            'doubleclick', 'googleads', 'facebook.com/tr',
            'pixel.', '.gif', 'spacer.', 'blank.', '1x1',
            'logo.', 'icon.', 'favicon.'
        ]
        
        img_src_lower = img_src.lower()
        for pattern in skip_patterns:
            if pattern in img_src_lower:
                return True
        
        return False
    
    async def extract_and_analyze_videos(self, html_content: str, page_url: str, article_data: dict) -> List[dict]:
        """Extract videos from HTML and extract transcripts for text analysis"""
        try:
            logger.info(f"🔍 Video extraction called for URL: {page_url}")
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find video elements
            video_elements = []
            
            # Direct video tags
            video_tags = soup.find_all('video')
            for video in video_tags:
                src = video.get('src')
                if src:
                    video_elements.append({
                        'type': 'video_tag',
                        'src': src,
                        'element': video
                    })
                
                # Check source tags within video
                source_tags = video.find_all('source')
                for source in source_tags:
                    src = source.get('src')
                    if src:
                        video_elements.append({
                            'type': 'video_source',
                            'src': src,
                            'element': source
                        })
            
            # Iframe embeds (YouTube, Vimeo, etc.)
            iframe_tags = soup.find_all('iframe')
            for iframe in iframe_tags:
                src = iframe.get('src')
                if src and any(platform in src.lower() for platform in ['youtube', 'vimeo', 'dailymotion']):
                    video_elements.append({
                        'type': 'iframe_embed',
                        'src': src,
                        'element': iframe
                    })
            
            # Special handling for video pages (Bloomberg, etc.) - this is the key missing logic!
            video_page_patterns = ['/news/videos/', '/watch/', '/video/', '/videos/']
            logger.info(f"🔍 Checking video page patterns for URL: {page_url}")
            if any(pattern in page_url.lower() for pattern in video_page_patterns):
                logger.info(f"🎥 Detected video page URL: {page_url}")
                video_elements.append({
                    'type': 'video_page_url',
                    'src': page_url,
                    'title': article_data.get('title', ''),
                    'description': 'Video page for direct analysis'
                })
            else:
                logger.info(f"🔍 No video page pattern matched for: {page_url}")
            
            logger.info(f"Found {len(video_elements)} video elements")
            
            if not video_elements:
                return []
            
            analyzed_videos = []
            
            for video_info in video_elements[:3]:  # Limit to 3 videos to manage costs
                try:
                    video_src = video_info['src']
                    
                    # Convert relative URLs to absolute
                    if video_src.startswith('//'):
                        video_src = f"https:{video_src}"
                    elif video_src.startswith('/'):
                        video_src = urljoin(page_url, video_src)
                    elif not video_src.startswith('http'):
                        video_src = urljoin(page_url, video_src)
                    
                    # Skip ads and tracking
                    if ad_blocker and ad_blocker.should_block(video_src):
                        continue
                    
                    # For iframe embeds, analyze the embed info and extract transcript
                    if video_info['type'] == 'iframe_embed':
                        video_analysis = await self.intelligence.analyze_video_embed(
                            video_src, article_data
                        )
                        
                        # Extract transcript from video
                        transcript_data = await video_transcription_service.extract_video_transcript(
                            video_src, article_data
                        )
                        
                        if video_analysis or transcript_data:
                            video_result = {
                                'type': 'embed',
                                'url': video_src,
                                'platform': self._detect_video_platform(video_src),
                                'analysis': video_analysis
                            }
                            
                            # Add transcript data if available
                            if transcript_data:
                                video_result['transcript'] = transcript_data
                                logger.info(f"✅ Transcript extracted: {len(transcript_data.get('transcript', ''))} chars")
                            
                            analyzed_videos.append(video_result)
                    
                    # For video page URLs (Bloomberg, etc.), analyze the page directly
                    elif video_info['type'] == 'video_page_url':
                        logger.info(f"🎬 Analyzing video page: {video_src}")
                        video_analysis = await self.intelligence.analyze_video_page(
                            video_src, article_data
                        )
                        
                        # Extract transcript from video page
                        transcript_data = await video_transcription_service.extract_video_transcript(
                            video_src, article_data
                        )
                        
                        if video_analysis or transcript_data:
                            video_result = {
                                'type': 'video_page',
                                'url': video_src,
                                'title': video_info.get('title', ''),
                                'platform': self._detect_video_platform(video_src),
                                'analysis': video_analysis
                            }
                            
                            # Add transcript data if available
                            if transcript_data:
                                video_result['transcript'] = transcript_data
                                logger.info(f"✅ Video page transcript: {len(transcript_data.get('transcript', ''))} chars")
                            
                            analyzed_videos.append(video_result)
                    
                    # For direct video files, analyze if accessible
                    else:
                        try:
                            # Check if video is accessible (head request)
                            async with self.session.head(video_src, timeout=10) as response:
                                if response.status == 200 and response.content_type and 'video' in response.content_type:
                                    
                                    # For small videos, download and analyze
                                    content_length = response.headers.get('content-length')
                                    if content_length and int(content_length) < 50 * 1024 * 1024:  # 50MB limit
                                        
                                        video_analysis = await self.intelligence.analyze_video_content(
                                            video_src, article_data
                                        )
                                        
                                        # Extract transcript from direct video
                                        transcript_data = await video_transcription_service.extract_video_transcript(
                                            video_src, article_data
                                        )
                                        
                                        if video_analysis or transcript_data:
                                            video_result = {
                                                'type': 'direct',
                                                'url': video_src,
                                                'analysis': video_analysis,
                                                'content_type': response.content_type,
                                                'size_bytes': int(content_length) if content_length else None
                                            }
                                            
                                            # Add transcript data if available
                                            if transcript_data:
                                                video_result['transcript'] = transcript_data
                                                logger.info(f"✅ Direct video transcript: {len(transcript_data.get('transcript', ''))} chars")
                                            
                                            analyzed_videos.append(video_result)
                                        
                        except Exception as e:
                            logger.debug(f"Could not analyze direct video {video_src}: {e}")
                    
                except Exception as e:
                    logger.warning(f"Failed to analyze video: {e}")
                    continue
            
            logger.info(f"Successfully analyzed {len(analyzed_videos)} videos")
            return analyzed_videos
            
        except Exception as e:
            logger.error(f"Video extraction failed: {e}")
            return []
    
    def _detect_video_platform(self, video_url: str) -> str:
        """Detect video platform from URL"""
        url_lower = video_url.lower()
        
        if 'youtube' in url_lower:
            return 'YouTube'
        elif 'vimeo' in url_lower:
            return 'Vimeo'
        elif 'dailymotion' in url_lower:
            return 'Dailymotion'
        elif 'twitch' in url_lower:
            return 'Twitch'
        else:
            return 'Unknown'
    
    async def crawl_user_url(self, domain: str, hours_back: int = 24) -> List[Dict]:
        """Handle user-provided URL crawling"""
        return await self.website_crawler.crawl_domain(domain, hours_back)
    
    async def _process_direct_url_with_semaphore(self, url: str, domain: str, storage) -> Optional[str]:
        """Process a single direct URL with rate limiting and database semaphore"""
        async with self.article_semaphore:
            try:
                logger.debug(f"🔄 Processing direct URL: {url}")
                
                # Extract full content from URL
                full_content = await self.extract_full_article(url)
                
                if not full_content:
                    logger.warning(f"Could not extract content from {url}")
                    return None
                
                # Create complete article with direct URL attribution
                complete_article = {
                    **full_content,
                    'url': url,
                    'source': domain,
                    'acquisition_method': 'direct_url'
                }
                
                # Add multimedia analysis first (skip for PDFs and direct images)
                if not (url.lower().endswith('.pdf') or any(url.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg'])):
                    try:
                        async with self.session.get(url) as response:
                            if response.status == 200:
                                content_type = response.headers.get('content-type', '').lower()
                                # Only process as HTML if it's actually HTML content
                                if 'text/html' in content_type or 'application/xhtml' in content_type:
                                    html_content = await response.text()
                                    
                                    # Extract and analyze images
                                    images = await self.extract_and_analyze_images(
                                        html_content, url, complete_article
                                    )
                                    complete_article['image_analyses'] = images
                                    complete_article['images_found'] = len(images)
                                    
                                    # Extract and analyze videos
                                    videos = await self.extract_and_analyze_videos(
                                        html_content, url, complete_article
                                    )
                                    complete_article['video_analyses'] = videos
                                    complete_article['videos_found'] = len(videos)
                                else:
                                    logger.debug(f"Skipping multimedia analysis for non-HTML content: {content_type}")
                    except Exception as e:
                        logger.warning(f"Multimedia analysis failed for {url}: {e}")
                else:
                    logger.debug(f"Skipping multimedia analysis for direct media file: {url}")
                
                # Prepare content including video transcripts for LLM analysis
                content_for_analysis = complete_article.get('content', '')
                
                # Add video transcripts to content if available  
                if complete_article.get('video_analyses'):
                    video_transcripts = []
                    for video in complete_article['video_analyses']:
                        if video.get('transcript') and video['transcript'].get('transcript'):
                            transcript_text = video['transcript']['transcript']
                            platform = video.get('platform', 'Unknown')
                            video_transcripts.append(f"\n\n[VIDEO TRANSCRIPT FROM {platform.upper()}]:\n{transcript_text}")
                    
                    if video_transcripts:
                        content_for_analysis = content_for_analysis + ''.join(video_transcripts)
                        logger.info(f"📹 Added {len(video_transcripts)} video transcripts to content analysis")
                
                # Analyze with Claude including video transcripts
                analysis = await self.intelligence.analyze_content(
                    content_for_analysis,
                    url,
                    domain
                )
                
                complete_article['llm_analysis'] = analysis
                
                # Store article with database semaphore to prevent concurrent write issues
                async with self.db_semaphore:
                    article_id = await storage.store_article(complete_article)
                
                logger.debug(f"📝 Processed direct URL: {analysis.get('title', 'Unknown')[:50]}...")
                return article_id
                
            except Exception as e:
                logger.error(f"Failed to process direct URL {url}: {e}")
                return None
    
    async def process_all_sources(self) -> Dict[str, List[str]]:
        """Process all configured sources with parallel execution and comprehensive content extraction"""
        logger.info("=== Data Acquisition Master: Processing All Sources (PARALLEL MODE) ===")
        
        sources = DataAcquisitionSources.get_sources()
        
        # Clear processed URLs tracking for new run
        self.processed_urls.clear()
        
        # Create concurrent tasks for all source processing
        source_tasks = []
        for source in sources:
            task = self._process_source_with_semaphore(source)
            source_tasks.append(task)
        
        # Execute all source processing tasks concurrently
        logger.info(f"🚀 Starting parallel processing of {len(sources)} sources...")
        source_results = await asyncio.gather(*source_tasks, return_exceptions=True)
        
        # Process results and handle exceptions
        results = {}
        for i, (source, result) in enumerate(zip(sources, source_results)):
            domain = source.get('domain', 'unknown')
            
            if isinstance(result, Exception):
                logger.error(f"❌ Failed to process source {domain}: {result}")
                results[domain] = []
            else:
                results[domain] = result
                logger.info(f"✅ Completed {domain}: {len(result)} articles")
        
        total_articles = sum(len(ids) for ids in results.values() if isinstance(ids, list))
        processed_articles = len(self.processed_urls)
        
        logger.info(f"=== Data Acquisition Complete (PARALLEL): {total_articles} total articles from {len(sources)} sources ===")
        logger.info(f"📊 Unique articles processed: {processed_articles} (deduplication applied)")
        
        return results
    
    async def _process_source_with_semaphore(self, source_config: dict) -> List[str]:
        """Process a single source with semaphore-based rate limiting"""
        async with self.channel_semaphore:
            domain = source_config.get('domain', 'unknown')
            logger.info(f"🔄 [{asyncio.current_task().get_name()}] Processing source: {domain}")
            
            try:
                article_ids = await self.process_source(source_config)
                logger.info(f"🏁 [{asyncio.current_task().get_name()}] Completed {domain}: {len(article_ids)} articles")
                return article_ids
                
            except Exception as e:
                logger.error(f"❌ [{asyncio.current_task().get_name()}] Failed to process source {domain}: {e}")
                raise
    
    async def process_rss_feed(self, feed_url: str, source_domain: str) -> List[str]:
        """Process RSS feed with LLM-powered extraction - compatibility method"""
        return await self.rss_feeds.process_rss_feed(feed_url, source_domain)