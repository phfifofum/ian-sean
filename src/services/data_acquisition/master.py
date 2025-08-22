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
from utils.image_analyzer import ImageAnalyzer
from utils.pdf_analyzer import PDFAnalyzer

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
            # Check if URL is a PDF and use centralized analyzer
            pdf_analyzer = PDFAnalyzer(self.intelligence)
            if pdf_analyzer.is_pdf_url(url):
                return await pdf_analyzer.analyze_pdf_url(url)
            
            # Check if URL is a direct image and use centralized analyzer
            async with ImageAnalyzer(self.intelligence, self.session) as analyzer:
                direct_image_result = await analyzer.analyze_direct_image(url)
                if direct_image_result:
                    return direct_image_result
            
            # Regular HTML extraction
            async with self.session.get(url, timeout=15) as response:
                if response.status == 200:
                    # Check if response is actually a PDF (sometimes URLs don't end with .pdf)
                    content_type = response.headers.get('content-type', '').lower()
                    pdf_result = await pdf_analyzer.analyze_pdf_from_response(url, content_type)
                    if pdf_result:
                        return pdf_result
                    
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
        """Extract article using Playwright stealth crawler for anti-bot sites"""
        try:
            from utils.stealth_crawler import StealthCrawler
            
            # Use our centralized stealth crawler
            html_content = await StealthCrawler.extract_with_config(url)
            
            if html_content:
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
                        'extraction_method': 'centralized_stealth_crawler',
                        'llm_analysis': extraction
                    }
            
            return None
                
        except Exception as e:
            logger.error(f"Stealth extraction failed for {url}: {e}")
            return None
    
    async def extract_and_analyze_images(self, html_content: str, page_url: str, article_data: dict) -> List[dict]:
        """Extract images from HTML and analyze with Claude Vision using centralized analyzer"""
        try:
            # Use centralized image analyzer
            async with ImageAnalyzer(self.intelligence, self.session) as analyzer:
                return await analyzer.extract_and_analyze_images(html_content, page_url, article_data)
        except Exception as e:
            logger.error(f"Image extraction failed: {e}")
            return []
    
    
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
                pdf_analyzer = PDFAnalyzer(self.intelligence)
                is_pdf = pdf_analyzer.is_pdf_url(url)
                is_image = any(url.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg'])
                
                if not (is_pdf or is_image):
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