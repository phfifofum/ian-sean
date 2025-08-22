"""
Metal Daily Processor - Complete Precious Metals News Aggregation
Migrated from original metal_daily.py with full JavaScript redirect resolution
Handles Metal Daily's specialized /link/ redirect pattern with comprehensive processing
"""
import asyncio
import logging
import re
import os
import time
import uuid
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from datetime import datetime, timedelta
import aiohttp
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from utils.content_cleaner import ContentCleaner

logger = logging.getLogger(__name__)

# Testing configuration
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
metals_limit_env = os.getenv("METALS_DAILY_ARTICLE_LIMIT", "15").strip()
METALS_DAILY_ARTICLE_LIMIT = int(metals_limit_env) if metals_limit_env else None

class MetalDailyArticle(BaseModel):
    """Article discovered from Metal Daily with original source resolution"""
    metal_daily_url: str = Field(description="Original Metal Daily redirect URL")
    original_source_url: str = Field(description="Resolved original publisher URL")
    title: str = Field(description="Article title from Metal Daily")
    original_domain: str = Field(description="Original publisher domain")
    confidence_score: float = Field(description="Confidence in redirect resolution")

class MetalDailyProcessor:
    """
    Complete Metal Daily Processing Service
    - JavaScript redirect resolution from Metal Daily /link/ URLs
    - Discovers original sources (Reuters, Bloomberg, Yahoo Finance, etc.)
    - Applies test mode limits and comprehensive content extraction
    - Handles pagination and date filtering for recent content
    """
    
    def __init__(self, intelligence_service, content_storage):
        self.intelligence = intelligence_service
        self.storage = content_storage
        self.session = None
        self.base_domain = "metalsdaily.com"
    
    def set_session(self, session: aiohttp.ClientSession):
        """Accept session from master controller"""
        self.session = session
    
    async def __aenter__(self):
        """Async context manager entry - create session if not provided"""
        if not self.session:
            # Add browser-like headers to avoid blocking by financial sites
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            self.session = aiohttp.ClientSession(headers=headers)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session and not hasattr(self.session, '_external'):
            await self.session.close()
    
    async def process_source(self, source_config: dict, max_articles: Optional[int] = None) -> List[str]:
        """Process Metal Daily using comprehensive redirect resolution"""
        
        try:
            # Apply Metal Daily specific limit in test mode
            if TEST_MODE:
                max_articles = METALS_DAILY_ARTICLE_LIMIT
                logger.info(f"TEST MODE: Processing Metal Daily with limit of {max_articles} articles")
            else:
                logger.info(f"🥇 Processing Metal Daily with redirect resolution (max_articles={max_articles})")
            
            # Get articles from Metal Daily service
            logger.info("🔗 Starting Metal Daily redirect discovery...")
            metal_daily_articles = await self.get_latest_precious_metals_news(max_articles)
            logger.info(f"✅ Metal Daily discovery complete: {len(metal_daily_articles)} articles resolved")
            
            article_ids = []
            for i, article in enumerate(metal_daily_articles, 1):
                try:
                    # Skip None articles
                    if article is None:
                        logger.warning(f"Skipping None article at position {i}")
                        continue
                        
                    logger.info(f"Processing Metal Daily article {i}/{len(metal_daily_articles)}: {article.get('title', 'Unknown')[:50]}...")
                    
                    # Store enhanced article
                    article_id = await self.storage.store_article(article)
                    article_ids.append(article_id)
                    
                    logger.info(f"✅ Completed Metal Daily article {i}: {article.get('title', 'Unknown')[:50]}...")
                    
                except Exception as e:
                    logger.error(f"Failed to process Metal Daily article: {e}")
                    continue
            
            logger.info(f"✅ Metal Daily: {len(article_ids)} articles processed")
            return article_ids
            
        except Exception as e:
            logger.error(f"Metal Daily processing failed: {e}")
            return []
    
    async def discover_redirect_links(self, max_articles: Optional[int] = None) -> List[MetalDailyArticle]:
        """
        Discover Metal Daily /link/ redirect URLs and resolve to original sources
        Implements comprehensive pagination and date filtering
        """
        logger.info("Discovering Metal Daily redirect links with pagination")
        
        articles = []
        
        try:
            # Use POST pagination to get articles from Gold News section
            news_url = f"https://www.{self.base_domain}/news/gold-news/"
            logger.info(f"Fetching Metal Daily Gold News with POST pagination")
            
            redirect_candidates = []
            # Dynamic cutoff: 7 days back from today for better coverage
            cutoff_time = datetime.now() - timedelta(days=7)
            logger.info(f"🗓️ Metal Daily date filter: Looking for articles from {cutoff_time.strftime('%Y-%m-%d')} onwards")
            
            # Get page 1 first
            async with self.session.get(news_url, timeout=15) as response:
                if response.status == 200:
                    html_content = await response.text()
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Process page 1 articles - should find 30 articles in container
                    page1_container = soup.select_one('div.newsTable')
                    if page1_container:
                        page1_links = page1_container.select('a[href*="/link/"]')
                        logger.info(f"Page 1: Found {len(page1_links)} articles")
                        
                        for link in page1_links:
                            href = link.get('href')
                            if href and '/link/' in href:
                                full_url = urljoin(f"https://www.{self.base_domain}", href)
                                link_text = link.get_text(strip=True)
                                
                                # Extract date from link text - format is "Title...DD-MM-YY"
                                article_time = None
                                title = link_text
                                
                                # Look for date pattern at end of link text (DD-MM-YY)
                                date_match = re.search(r'(\d{2}-\d{2}-\d{2})$', link_text)
                                if date_match:
                                    date_str = date_match.group(1)
                                    try:
                                        # Parse DD-MM-YY format (assuming 20XX for YY)
                                        day, month, year = date_str.split('-')
                                        year = int('20' + year)  # Convert YY to 20YY
                                        article_time = datetime(year, int(month), int(day))
                                        
                                        # Remove date from title
                                        title = link_text[:date_match.start()].strip()
                                        
                                        logger.debug(f"Parsed date {date_str} -> {article_time} for: {title[:50]}...")
                                        
                                    except Exception as e:
                                        logger.debug(f"Failed to parse date {date_str}: {e}")
                                
                                # Only include articles with valid dates within time range
                                if article_time:
                                    logger.info(f"📅 Found article date: {article_time.strftime('%Y-%m-%d')} vs cutoff {cutoff_time.strftime('%Y-%m-%d')}")
                                    if article_time >= cutoff_time:
                                        redirect_candidates.append({
                                            'redirect_url': full_url,
                                            'title': title[:200],  # Truncate long titles
                                            'article_time': article_time.isoformat(),
                                            'date_extracted': date_match.group(1)
                                        })
                                        logger.info(f"✅ Including article from {date_match.group(1)}: {title[:50]}...")
                                    else:
                                        logger.info(f"❌ Skipping old article from {date_match.group(1)}: {title[:50]}...")
                                else:
                                    logger.info(f"❌ Skipping undated article: {title[:50]}...")
                    
                    logger.info(f"Found {len(redirect_candidates)} Metal Daily redirect links (after date filtering)")
                    
                    # Log filtering stats
                    total_found = len(soup.select('a[href*="/link/"]'))
                    filtered_out = total_found - len(redirect_candidates)
                    logger.info(f"Date filtering: {total_found} total -> {len(redirect_candidates)} within time range (filtered out {filtered_out})")
            
            # Get page 2 articles using POST pagination
            logger.info("Fetching page 2 articles via POST...")
            post_headers = {
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                'X-Requested-With': 'XMLHttpRequest'
            }
            
            page2_data = {
                'pn': '2',    # page number  
                'zn': '14',   # zone number
                'ps': '30',   # page size
                'st': ''      # state
            }
            
            async with self.session.post(f"https://www.{self.base_domain}/__dta/_nt.ashx", 
                                       data=page2_data, headers=post_headers, timeout=15) as response:
                if response.status == 200:
                    page2_html = await response.text()
                    page2_soup = BeautifulSoup(page2_html, 'html.parser')
                    
                    page2_links = page2_soup.select('a[href*="/link/"]')
                    logger.info(f"Page 2: Found {len(page2_links)} articles")
                    
                    for link in page2_links:
                        href = link.get('href')
                        if href and '/link/' in href:
                            full_url = urljoin(f"https://www.{self.base_domain}", href)
                            link_text = link.get_text(strip=True)
                            
                            # Extract date from link text
                            date_match = re.search(r'(\d{2}-\d{2}-\d{2})$', link_text)
                            if date_match:
                                date_str = date_match.group(1)
                                try:
                                    day, month, year = date_str.split('-')
                                    year = int('20' + year)
                                    article_time = datetime(year, int(month), int(day))
                                    
                                    if article_time >= cutoff_time:
                                        title = link_text[:date_match.start()].strip()
                                        redirect_candidates.append({
                                            'redirect_url': full_url,
                                            'title': title[:200],
                                            'article_time': article_time.isoformat(),
                                            'date_extracted': date_match.group(1)
                                        })
                                        logger.debug(f"✅ Page 2: Including article from {date_match.group(1)}: {title[:50]}...")
                                except Exception as e:
                                    logger.debug(f"Failed to parse page 2 date {date_str}: {e}")
                else:
                    logger.warning(f"Failed to fetch page 2: {response.status}")
            
            logger.info(f"Total articles after pagination: {len(redirect_candidates)} (from pages 1+2)")
            
            # Resolve each redirect to original source
            # For testing, process all available links if no limit specified
            limit = max_articles if max_articles is not None else len(redirect_candidates)
            logger.info(f"Processing {limit} out of {len(redirect_candidates)} redirect links")
            for candidate in redirect_candidates[:limit]:
                try:
                    original_url = await self._resolve_javascript_redirect(candidate['redirect_url'])
                    
                    if original_url:
                        original_domain = urlparse(original_url).netloc
                        
                        # Only include if it resolves to external source
                        if original_domain != self.base_domain and original_domain != f"www.{self.base_domain}":
                            articles.append(MetalDailyArticle(
                                metal_daily_url=candidate['redirect_url'],
                                original_source_url=original_url,
                                title=candidate['title'],
                                original_domain=original_domain,
                                confidence_score=0.95
                            ))
                            
                            logger.info(f"Resolved: {candidate['redirect_url']} -> {original_url}")
                    
                    # Rate limiting to be respectful
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.warning(f"Failed to resolve {candidate['redirect_url']}: {e}")
                
        except Exception as e:
            logger.error(f"Failed to discover Metal Daily links: {e}")
        
        logger.info(f"Successfully resolved {len(articles)} Metal Daily articles to original sources")
        return articles
    
    async def _resolve_javascript_redirect(self, redirect_url: str) -> Optional[str]:
        """
        Resolve Metal Daily JavaScript redirect to original source URL
        Handles the .bounceLink pattern used by Metal Daily
        """
        try:
            async with self.session.get(redirect_url, timeout=10) as response:
                if response.status == 200:
                    html_content = await response.text()
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Metal Daily specific: Look for .bounceLink element
                    bounce_link = soup.select_one('.bounceLink')
                    if bounce_link and bounce_link.get('href'):
                        original_url = bounce_link.get('href')
                        logger.debug(f"Found bounceLink: {original_url}")
                        return original_url
                    
                    # Fallback: Parse JavaScript for redirect patterns
                    script_tags = soup.find_all('script')
                    for script in script_tags:
                        if script.string and 'window.location' in script.string:
                            # Extract URLs from JavaScript
                            url_patterns = [
                                r'window\.location\s*=\s*["\']([^"\']+)["\']',
                                r'location\.href\s*=\s*["\']([^"\']+)["\']'
                            ]
                            
                            for pattern in url_patterns:
                                match = re.search(pattern, script.string)
                                if match:
                                    return match.group(1)
                    
                    # Final fallback: Look for any external URLs in the page
                    external_links = soup.find_all('a', href=True)
                    for link in external_links:
                        href = link.get('href')
                        if href and href.startswith('http') and self.base_domain not in href:
                            return href
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to resolve JavaScript redirect {redirect_url}: {e}")
            return None
    
    async def extract_original_articles(self, metal_daily_articles: List[MetalDailyArticle], max_successful: int = None) -> List[Dict]:
        """
        Extract article content from original publisher sources
        Uses centralized content cleaner and comprehensive analysis
        """
        logger.info(f"Extracting content from {len(metal_daily_articles)} original sources")
        
        # Simple in-memory deduplication by URL and title
        seen_urls = set()
        seen_titles = set()
        unique_articles = []
        
        for article in metal_daily_articles:
            url = article.original_source_url
            title = article.title
            
            if url in seen_urls or title in seen_titles:
                logger.info(f"⏭️  Skipping duplicate: {title[:50]}... from {article.original_domain}")
                continue
                
            seen_urls.add(url)
            seen_titles.add(title)
            unique_articles.append(article)
        
        logger.info(f"After deduplication: {len(unique_articles)} unique Metal Daily articles")
        
        extracted_articles = []
        failed_articles = []  # Track failed extractions for database storage
        successful_count = 0
        
        for md_article in unique_articles:
            # Stop if we've reached the maximum successful extractions
            if max_successful and successful_count >= max_successful:
                logger.info(f"✅ Reached target of {max_successful} successful extractions, stopping")
                break
            try:
                # Check if URL already exists in database to avoid reprocessing
                if hasattr(self, 'storage') and await self.storage.url_exists(md_article.original_source_url):
                    logger.info(f"⏭️  Skipping existing URL in database: {md_article.title[:50]}... from {md_article.original_domain}")
                    continue
                
                extraction = None
                
                # Use stealth crawler as the primary method
                from utils.stealth_crawler import StealthCrawler
                
                html_content = await StealthCrawler.extract_with_config(md_article.original_source_url)
                
                if html_content:
                    # Use centralized content cleaner
                    clean_html = ContentCleaner.clean_html_for_extraction(
                        html_content, md_article.original_source_url
                    )
                    
                    # Use Claude to extract article content
                    extraction = await self.intelligence.extract_article_content(
                        clean_html, md_article.original_source_url
                    )
                else:
                    logger.warning(f"Stealth crawler failed for {md_article.original_source_url}")
                
                if extraction:
                    # Generate UUID with timestamp for consistent ID across all systems
                    import uuid
                    import time
                    article_uuid = f"{int(time.time())}-{str(uuid.uuid4())}"
                    
                    # Create complete article with Metal Daily attribution
                    article = {
                        "id": article_uuid,  # Consistent ID for both Elasticsearch and Neo4j
                        "title": extraction.get("title", md_article.title),
                        "content": extraction.get("content", ""),
                        "url": md_article.original_source_url,
                        "source": md_article.original_domain,
                        "author": extraction.get("author"),
                        "published_date": extraction.get("published_date"),
                        "extraction_method": "metal_daily_stealth_crawler",
                        "metal_daily_url": md_article.metal_daily_url,
                        "llm_analysis": extraction,
                        "aggregator_attribution": {
                            "aggregator": "Metal Daily",
                            "aggregator_url": md_article.metal_daily_url,
                            "original_publisher": md_article.original_domain
                        }
                    }
                    
                    # Use centralized content length threshold
                    min_length = ContentCleaner.get_content_length_threshold(md_article.original_domain)
                    content_length = len(article["content"])
                    logger.info(f"Content validation: {md_article.original_domain} - {content_length} chars (min: {min_length})")
                    
                    if content_length > min_length:
                        extracted_articles.append(article)
                        successful_count += 1
                        logger.info(f"✅ Extracted ({successful_count}): {article['title'][:50]}... from {md_article.original_domain}")
                    else:
                        # Create failed article entry for database storage
                        failed_article = {
                            "id": article["id"],
                            "title": f"Content Too Short - {article.get('title', md_article.title)[:100]}",
                            "content": f"Article content too short for processing: {content_length} chars < {min_length} minimum",
                            "url": md_article.original_source_url,
                            "source": md_article.original_domain,
                            "extraction_status": "failed",
                            "failure_reason": f"content_too_short_{content_length}_chars",
                            "quality_score": 10,  # Low quality marker
                            "extraction_method": "metal_daily_failed",
                            "metal_daily_url": md_article.metal_daily_url
                        }
                        failed_articles.append(failed_article)
                        logger.info(f"❌ Article too short ({content_length} < {min_length}): {md_article.original_source_url}")
                else:
                    # Extraction failed (no content)
                    failed_article = {
                        "id": f"{int(time.time())}-{str(uuid.uuid4())}",
                        "title": f"Extraction Failed - {md_article.title[:100]}",
                        "content": "Failed to extract article content from original source",
                        "url": md_article.original_source_url,
                        "source": md_article.original_domain,
                        "extraction_status": "failed", 
                        "failure_reason": "content_extraction_failed",
                        "quality_score": 5,  # Very low quality marker
                        "extraction_method": "metal_daily_failed",
                        "metal_daily_url": md_article.metal_daily_url
                    }
                    failed_articles.append(failed_article)
                    logger.info(f"❌ No content extracted from: {md_article.original_source_url}")
                
                # Rate limiting
                await asyncio.sleep(2)
                
            except Exception as e:
                # Create failed article entry for exceptions
                failed_article = {
                    "id": f"{int(time.time())}-{str(uuid.uuid4())}",
                    "title": f"Processing Error - {md_article.title[:100]}",
                    "content": f"Error during article processing: {type(e).__name__}: {str(e)}",
                    "url": md_article.original_source_url,
                    "source": md_article.original_domain,
                    "extraction_status": "failed",
                    "failure_reason": f"processing_error_{type(e).__name__}",
                    "quality_score": 0,  # Zero quality for errors
                    "extraction_method": "metal_daily_failed",
                    "metal_daily_url": md_article.metal_daily_url
                }
                failed_articles.append(failed_article)
                logger.warning(f"Failed to extract from {md_article.original_source_url}: {type(e).__name__}: {e}")
        
        # Combine successful and failed articles for database storage
        all_articles = extracted_articles + failed_articles
        
        logger.info(f"Processing complete: {len(extracted_articles)} successful, {len(failed_articles)} failed")
        logger.info(f"Total articles for database storage: {len(all_articles)}")
        
        return all_articles
    
    async def get_latest_precious_metals_news(self, max_articles: int = 10) -> List[Dict]:
        """
        Complete Metal Daily processing: discover redirects + extract from original sources
        """
        logger.info("=== Metal Daily Precious Metals News Processing ===")
        
        # Step 1: Discover Metal Daily redirect links
        logger.info(f"🔍 Step 1: Discovering redirect links (max: {max_articles})...")
        metal_daily_articles = await self.discover_redirect_links(max_articles)
        
        if not metal_daily_articles:
            logger.warning("❌ No Metal Daily redirects found")
            return []
        
        logger.info(f"✅ Step 1 complete: Found {len(metal_daily_articles)} redirect links")
        
        # Step 2: Extract content from original sources (limit successful extractions, not attempts)
        logger.info(f"🔗 Step 2: Extracting content (target: {max_articles} successful)...")
        extracted_articles = await self.extract_original_articles(metal_daily_articles, max_successful=max_articles)
        
        logger.info(f"Metal Daily processing complete: {len(extracted_articles)} articles from original sources")
        return extracted_articles
    
    async def get_processed_articles(self, max_articles: Optional[int] = None) -> List[Dict]:
        """Get fully processed Metal Daily articles - alias for compatibility"""
        return await self.get_latest_precious_metals_news(max_articles or 10)
    
    async def get_source_distribution(self) -> Dict[str, int]:
        """
        Analyze which original sources Metal Daily aggregates from
        """
        metal_daily_articles = await self.discover_redirect_links()
        
        source_count = {}
        for article in metal_daily_articles:
            domain = article.original_domain
            source_count[domain] = source_count.get(domain, 0) + 1
        
        return dict(sorted(source_count.items(), key=lambda x: x[1], reverse=True))