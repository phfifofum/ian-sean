"""
Website Crawler Processor - Complete NewsCatcher-style Website Monitoring
Migrated from website_monitor.py with full functionality including:
- Sitemap crawling and recent content discovery
- Homepage and archive page scanning
- JavaScript redirect resolution (Metal Daily pattern)
- Paywall detection and content quality validation
- Comprehensive article candidate evaluation
"""
import asyncio
import logging
import xml.etree.ElementTree as ET
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
import aiohttp
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from utils.stealth_crawler import StealthCrawler
from utils.image_analyzer import ImageAnalyzer
from utils.pdf_analyzer import PDFAnalyzer

# Testing configuration
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
_limit_str = os.getenv("WEBSITE_MONITOR_ARTICLE_LIMIT", "8").strip()
WEBSITE_MONITOR_ARTICLE_LIMIT = int(_limit_str) if _limit_str else 0

logger = logging.getLogger(__name__)

class ArticleCandidate(BaseModel):
    """Potential article found during website monitoring"""
    url: str = Field(description="Article URL")
    title: Optional[str] = Field(description="Article title if found")
    published_date: Optional[str] = Field(description="Publication date")
    is_paywall: bool = Field(description="Whether content is behind paywall")
    content_preview: str = Field(description="First few sentences of content")
    confidence_score: float = Field(description="Confidence this is a news article (0-1)")

class WebsiteCrawlerProcessor:
    """
    Complete NewsCatcher-style website monitoring and crawling processor
    - Monitors sitemaps, recent content, and public articles
    - Handles user-provided URLs with dynamic crawling
    - JavaScript redirect resolution for aggregator sites
    - Comprehensive paywall detection and content validation
    """
    
    def __init__(self, intelligence_service):
        self.intelligence_service = intelligence_service
        self.session = None
        
    def set_session(self, session: aiohttp.ClientSession):
        """Accept session from master controller"""
        self.session = session
        
    async def __aenter__(self):
        """Async context manager entry - create session if not provided"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session and not hasattr(self.session, '_external'):
            await self.session.close()
    
    async def process_source(self, source_config: dict) -> List[str]:
        """Process website source using dynamic crawling"""
        domain = source_config.get('domain', 'unknown')
        logger.info(f"🌐 Processing website crawler for {domain}")
        
        # For website crawler, we discover recent articles from the domain
        articles = await self.discover_recent_articles(domain, hours_back=24)
        
        # Limits already applied during discovery phase
        
        article_ids = []
        logger.info(f"🔄 Processing {len(articles)} discovered articles...")
        for i, candidate in enumerate(articles, 1):
            try:
                logger.info(f"   📰 {i}/{len(articles)}: {candidate.url.split('/')[-1][:50]}...")
                article = await self.extract_and_analyze_article(candidate)
                if article:
                    # Would need storage service to actually store
                    # For now just return URLs as article IDs
                    article_ids.append(candidate.url)
            except Exception as e:
                logger.error(f"Failed to process article candidate {candidate.url}: {e}")
        
        return article_ids
    
    async def discover_recent_articles(self, domain: str, hours_back: int = 24) -> List[ArticleCandidate]:
        """
        Discover recent articles from a news website using multiple strategies
        Similar to NewsCatcher's website monitoring approach
        """
        logger.info(f"🔍 Discovering recent articles from {domain} (last {hours_back}h)")
        
        candidates = []
        
        # Strategy 1: Sitemap crawling
        logger.info(f"   📂 Strategy 1: Crawling sitemaps...")
        sitemap_candidates = await self._crawl_sitemap(domain, hours_back)
        logger.info(f"      Found {len(sitemap_candidates)} candidates from sitemaps")
        candidates.extend(sitemap_candidates)
        
        # Strategy 2: Homepage article links
        logger.info(f"   🏠 Strategy 2: Scanning homepage...")
        homepage_candidates = await self._scan_homepage_links(domain)
        logger.info(f"      Found {len(homepage_candidates)} candidates from homepage")
        candidates.extend(homepage_candidates)
        
        # Strategy 3: Archive page scanning
        logger.info(f"   📰 Strategy 3: Scanning archive pages...")
        archive_candidates = await self._scan_archive_pages(domain)
        logger.info(f"      Found {len(archive_candidates)} candidates from archives")
        candidates.extend(archive_candidates)
        
        # Deduplicate by URL
        seen_urls = set()
        unique_candidates = []
        for candidate in candidates:
            if candidate.url not in seen_urls:
                seen_urls.add(candidate.url)
                unique_candidates.append(candidate)
        
        # Apply article limit if specified (independent of TEST_MODE)
        if WEBSITE_MONITOR_ARTICLE_LIMIT and WEBSITE_MONITOR_ARTICLE_LIMIT > 0 and len(unique_candidates) > WEBSITE_MONITOR_ARTICLE_LIMIT:
            logger.info(f"LIMIT APPLIED: Limiting website discovery from {len(unique_candidates)} to {WEBSITE_MONITOR_ARTICLE_LIMIT} articles")
            unique_candidates = unique_candidates[:WEBSITE_MONITOR_ARTICLE_LIMIT]
        elif not WEBSITE_MONITOR_ARTICLE_LIMIT or WEBSITE_MONITOR_ARTICLE_LIMIT <= 0:
            logger.info(f"UNLIMITED MODE: Processing all {len(unique_candidates)} discovered articles (no limit set)")
        else:
            logger.info(f"WITHIN LIMIT: Processing {len(unique_candidates)} articles (limit: {WEBSITE_MONITOR_ARTICLE_LIMIT})")
        
        logger.info(f"Found {len(unique_candidates)} unique article candidates from {domain}")
        return unique_candidates
    
    async def _crawl_sitemap(self, domain: str, hours_back: int) -> List[ArticleCandidate]:
        """Crawl sitemap.xml for recent articles"""
        sitemap_urls = [
            f"https://{domain}/sitemap.xml",
            f"https://{domain}/sitemap_index.xml",
            f"https://{domain}/news-sitemap.xml",
            f"https://{domain}/sitemaps/sitemap.xml"
        ]
        
        candidates = []
        cutoff_date = datetime.now() - timedelta(hours=hours_back)
        
        for sitemap_url in sitemap_urls:
            try:
                async with self.session.get(sitemap_url, timeout=10) as response:
                    if response.status == 200:
                        sitemap_content = await response.text()
                        
                        # Parse sitemap XML
                        try:
                            root = ET.fromstring(sitemap_content)
                            
                            # Handle both sitemap index and URL sets
                            for url_elem in root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}url'):
                                loc = url_elem.find('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')
                                lastmod = url_elem.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod')
                                
                                if loc is not None:
                                    url = loc.text
                                    
                                    # Check if this looks like an article URL
                                    if self._is_likely_article_url(url):
                                        # Check recency if lastmod available
                                        is_recent = True
                                        if lastmod is not None:
                                            try:
                                                mod_date = datetime.fromisoformat(lastmod.text.replace('Z', '+00:00'))
                                                is_recent = mod_date >= cutoff_date
                                            except:
                                                pass
                                        
                                        if is_recent:
                                            candidates.append(ArticleCandidate(
                                                url=url,
                                                published_date=lastmod.text if lastmod is not None else None,
                                                is_paywall=False,  # Will detect later
                                                content_preview="",
                                                confidence_score=0.7  # From sitemap
                                            ))
                        
                        except ET.ParseError:
                            logger.warning(f"Failed to parse sitemap XML from {sitemap_url}")
                        
                        # Found working sitemap, don't try others
                        if candidates:
                            logger.info(f"Found {len(candidates)} articles from sitemap {sitemap_url}")
                            break
                            
            except Exception as e:
                logger.debug(f"Sitemap not accessible: {sitemap_url} - {e}")
                continue
        
        return candidates
    
    async def _scan_homepage_links(self, domain: str) -> List[ArticleCandidate]:
        """Scan homepage for article links using stealth crawler"""
        try:
            # Use stealth crawler for homepage scanning to bypass protection
            html_content = await StealthCrawler.extract_with_config(f"https://{domain}")
            
            if html_content:
                soup = BeautifulSoup(html_content, 'html.parser')
                
                candidates = []
                
                # Look for article links
                article_selectors = [
                    'a[href*="/article/"]',
                    'a[href*="/news/"]', 
                    'a[href*="/story/"]',
                    'a[href*="/post/"]',
                    'article a',
                    '.article-link',
                    '.news-link'
                ]
                
                for selector in article_selectors:
                    links = soup.select(selector)
                    for link in links[:20]:  # Limit to prevent overload
                        href = link.get('href')
                        if href:
                            # Convert relative URLs to absolute
                            full_url = urljoin(f"https://{domain}", href)
                            
                            if self._is_likely_article_url(full_url):
                                candidates.append(ArticleCandidate(
                                    url=full_url,
                                    title=link.get_text(strip=True)[:200] or None,
                                    published_date=None,
                                    is_paywall=False,
                                    content_preview="",
                                    confidence_score=0.6  # From homepage
                                ))
                
                logger.info(f"Found {len(candidates)} article candidates from {domain} homepage")
                return candidates[:10]  # Limit results
            else:
                logger.warning(f"Failed to extract homepage content for {domain}")
                    
        except Exception as e:
            logger.warning(f"Failed to scan homepage for {domain}: {e}")
        
        return []
    
    async def _scan_archive_pages(self, domain: str) -> List[ArticleCandidate]:
        """Scan common archive/latest pages for articles using stealth crawler"""
        archive_paths = [
            "/latest",
            "/recent", 
            "/archive",
            "/news",
            "/today"
        ]
        
        candidates = []
        
        for path in archive_paths:
            try:
                # Use stealth crawler for archive pages to bypass protection
                html_content = await StealthCrawler.extract_with_config(f"https://{domain}{path}")
                
                if html_content:
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Find article links
                    links = soup.find_all('a', href=True)
                    for link in links[:15]:  # Limit per archive page
                        href = link['href']
                        full_url = urljoin(f"https://{domain}", href)
                        
                        if self._is_likely_article_url(full_url):
                            candidates.append(ArticleCandidate(
                                url=full_url,
                                title=link.get_text(strip=True)[:200] or None,
                                published_date=None,
                                is_paywall=False,
                                content_preview="",
                                confidence_score=0.5  # From archive page
                            ))
                    
                    # Don't check all archive paths if we found content
                    if candidates:
                        logger.info(f"Found {len(candidates)} candidates from {domain}{path}")
                        break
                else:
                    logger.debug(f"Failed to extract content from archive page: {domain}{path}")
                        
            except Exception as e:
                logger.debug(f"Archive page not accessible: {domain}{path} - {e}")
                continue
        
        return candidates
    
    def _is_likely_article_url(self, url: str) -> bool:
        """Determine if URL is likely a news article"""
        url_lower = url.lower()
        
        # Positive indicators
        article_indicators = [
            '/article/', '/news/', '/story/', '/post/', '/blog/',
            '/2024/', '/2025/',  # Year in URL often indicates articles
            '.pdf'  # PDFs are now supported content
        ]
        
        # Negative indicators  
        exclude_patterns = [
            '/tag/', '/category/', '/author/', '/search/',
            '/login', '/register', '/subscribe', '/contact',
            # Removed image/media exclusions - we can now analyze images and PDFs
            '/rss', '/feed', '/sitemap'
        ]
        
        # Check positive indicators
        has_article_indicator = any(indicator in url_lower for indicator in article_indicators)
        
        # Check negative indicators
        has_exclude_pattern = any(pattern in url_lower for pattern in exclude_patterns)
        
        return has_article_indicator and not has_exclude_pattern
    
    async def extract_and_analyze_article(self, candidate: ArticleCandidate) -> Optional[Dict]:
        """
        Extract and analyze article using stealth crawler and LLM
        Implements NewsCatcher-style content extraction with paywall detection
        """
        try:
            # Check if URL already exists to avoid expensive LLM processing
            if hasattr(self, 'content_storage') and await self.content_storage.url_exists(candidate.url):
                logger.info(f"⏭️  Skipping duplicate URL: {candidate.title[:50]}...")
                return None
            
            # Check if URL is a PDF and handle with PDF analyzer
            pdf_analyzer = PDFAnalyzer(self.intelligence_service)
            if pdf_analyzer.is_pdf_url(candidate.url):
                pdf_result = await pdf_analyzer.analyze_pdf_url(candidate.url)
                if pdf_result:
                    # Add website crawler specific metadata
                    pdf_result['extraction_method'] = 'website_monitoring_pdf'
                    pdf_result['discovery_method'] = 'website_crawler'
                    return pdf_result
                else:
                    logger.warning(f"PDF analysis failed for {candidate.url}")
                    return None
                
            # Use stealth crawler for content extraction
            html_content = await StealthCrawler.extract_with_config(candidate.url)
            
            if html_content:
                # Use Claude for content extraction (LLM-first approach)
                extraction_result = await self.intelligence_service.extract_article_content(
                    html_content, candidate.url
                )
                
                # Detect paywall content
                paywall_detected = self._detect_paywall_content(html_content, extraction_result)
                
                if paywall_detected:
                    logger.info(f"Paywall detected for {candidate.url} - skipping")
                    return None
                
                # Extract and analyze images
                images = []
                try:
                    async with ImageAnalyzer(self.intelligence_service, getattr(self, 'session', None)) as analyzer:
                        images = await analyzer.extract_and_analyze_images(html_content, candidate.url, extraction_result)
                except Exception as e:
                    logger.warning(f"Image analysis failed for {candidate.url}: {e}")
                
                # Generate UUID with timestamp for consistent ID across all systems
                import uuid
                import time
                article_uuid = f"{int(time.time())}-{str(uuid.uuid4())}"
                
                # Create full article dict
                article = {
                    "id": article_uuid,  # Consistent ID for both Elasticsearch and Neo4j
                    "title": extraction_result.get("title", candidate.title),
                    "content": extraction_result.get("content", ""),
                    "url": candidate.url,
                    "source": urlparse(candidate.url).netloc,
                    "author": extraction_result.get("author"),
                    "published_date": extraction_result.get("published_date") or candidate.published_date,
                    "extraction_method": "website_monitoring",
                    "llm_analysis": extraction_result,
                    "paywall_status": "free_access",
                    "image_analyses": images,
                    "images_found": len(images)
                }
                
                # Validate content quality
                if len(article["content"]) < 200:
                    logger.info(f"Article too short, skipping: {candidate.url}")
                    return None
                
                logger.info(f"Successfully extracted article: {article['title'][:50]}...")
                return article
            else:
                logger.warning(f"Stealth crawler failed to extract content from {candidate.url}")
                return None
                    
        except Exception as e:
            logger.error(f"Failed to extract article from {candidate.url}: {e}")
        
        return None
    
    def _detect_paywall_content(self, html_content: str, extraction_result: Dict) -> bool:
        """
        Detect if content is behind a paywall
        Using both HTML analysis and content quality indicators
        """
        html_lower = html_content.lower()
        
        # Common paywall indicators in HTML
        paywall_indicators = [
            'paywall', 'subscribe', 'premium', 'subscriber only',
            'login to continue', 'register to read', 'subscription required',
            'free trial', 'become a member', 'upgrade to continue'
        ]
        
        # Check HTML for paywall indicators
        html_paywall_detected = any(indicator in html_lower for indicator in paywall_indicators)
        
        # Check content quality - paywalls often have truncated content
        content = extraction_result.get("content", "")
        content_too_short = len(content) < 300  # Very short content might be truncated
        
        # Check for common paywall content patterns
        content_lower = content.lower()
        content_paywall_detected = any(indicator in content_lower for indicator in paywall_indicators)
        
        # Combined detection
        paywall_detected = html_paywall_detected or content_paywall_detected or (
            content_too_short and "..." in content
        )
        
        if paywall_detected:
            logger.debug(f"Paywall detected - HTML: {html_paywall_detected}, Content: {content_paywall_detected}, Short: {content_too_short}")
        
        return paywall_detected
    
    async def monitor_website_changes(self, domain: str, hours_back: int = 24) -> List[Dict]:
        """
        Monitor a website for new articles since last check
        Implements NewsCatcher-style continuous monitoring
        """
        logger.info(f"Monitoring {domain} for changes in last {hours_back} hours")
        
        # Discover article candidates
        candidates = await self.discover_recent_articles(domain, hours_back)
        
        # Apply test mode limits
        if TEST_MODE:
            original_count = len(candidates)
            candidates = candidates[:WEBSITE_MONITOR_ARTICLE_LIMIT]
            logger.info(f"TEST MODE: Limited website monitoring candidates from {original_count} to {len(candidates)}")
        
        # Extract and analyze each candidate
        articles = []
        for candidate in candidates:
            article = await self.extract_and_analyze_article(candidate)
            if article:
                articles.append(article)
                
                # Rate limiting - don't overwhelm the website
                await asyncio.sleep(2)
        
        logger.info(f"Successfully extracted {len(articles)} new articles from {domain}")
        return articles
    
    async def resolve_redirect_url(self, redirect_url: str, max_hops: int = 5) -> Optional[str]:
        """
        Resolve redirect URL to find the original source
        Handles both HTTP redirects and JavaScript redirects (Metal Daily pattern)
        """
        try:
            current_url = redirect_url
            
            for hop in range(max_hops):
                async with self.session.get(current_url, allow_redirects=False, timeout=10) as response:
                    if response.status in [301, 302, 303, 307, 308]:
                        # Found HTTP redirect
                        location = response.headers.get('Location')
                        if location:
                            # Handle relative redirects
                            if location.startswith('/'):
                                parsed = urlparse(current_url)
                                location = f"{parsed.scheme}://{parsed.netloc}{location}"
                            
                            logger.debug(f"HTTP redirect hop {hop + 1}: {current_url} -> {location}")
                            current_url = location
                            
                            # Check if we've reached a final destination (not an aggregator)
                            destination_domain = urlparse(location).netloc
                            source_domain = urlparse(redirect_url).netloc
                            
                            if destination_domain != source_domain:
                                logger.info(f"Resolved HTTP redirect: {redirect_url} -> {current_url}")
                                return current_url
                        else:
                            break
                    elif response.status == 200:
                        # Check for JavaScript redirects in the HTML
                        html_content = await response.text()
                        soup = BeautifulSoup(html_content, 'html.parser')
                        
                        # Look for JavaScript redirect patterns
                        js_redirect = self._extract_javascript_redirect(html_content, soup)
                        if js_redirect and js_redirect != current_url:
                            destination_domain = urlparse(js_redirect).netloc
                            source_domain = urlparse(redirect_url).netloc
                            
                            if destination_domain != source_domain:
                                logger.info(f"Resolved JS redirect: {redirect_url} -> {js_redirect}")
                                return js_redirect
                            else:
                                # Continue following the redirect chain
                                current_url = js_redirect
                                continue
                        
                        # No more redirects found
                        return current_url if current_url != redirect_url else None
                    else:
                        # Error status
                        logger.warning(f"Error resolving redirect {current_url}: {response.status}")
                        break
            
            logger.warning(f"Max redirect hops reached for {redirect_url}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to resolve redirect {redirect_url}: {e}")
            return None
    
    def _extract_javascript_redirect(self, html_content: str, soup: BeautifulSoup) -> Optional[str]:
        """Extract JavaScript redirect URL from HTML content"""
        
        # Pattern 1: Metal Daily bounceLink pattern
        bounce_link = soup.select_one('.bounceLink')
        if bounce_link and bounce_link.get('href'):
            return bounce_link.get('href')
        
        # Pattern 2: setTimeout redirect patterns
        script_tags = soup.find_all('script')
        for script in script_tags:
            if script.string:
                script_content = script.string
                
                # Look for window.location patterns
                if 'window.location' in script_content:
                    import re
                    # Extract URLs from window.location assignments
                    patterns = [
                        r'window\.location\s*=\s*["\']([^"\']+)["\']',
                        r'window\.location\.href\s*=\s*["\']([^"\']+)["\']',
                        r'location\.href\s*=\s*["\']([^"\']+)["\']'
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, script_content)
                        if match:
                            return match.group(1)
                
                # Look for el.attr("href") pattern (Metal Daily specific)
                if 'el.attr("href")' in script_content or "el.attr('href')" in script_content:
                    # The href is from .bounceLink element
                    bounce_link = soup.select_one('.bounceLink')
                    if bounce_link and bounce_link.get('href'):
                        return bounce_link.get('href')
        
        # Pattern 3: Meta refresh tag
        meta_refresh = soup.find('meta', attrs={'http-equiv': 'refresh'})
        if meta_refresh and meta_refresh.get('content'):
            content = meta_refresh.get('content')
            if 'url=' in content.lower():
                url_part = content.lower().split('url=')[1]
                return url_part.strip()
        
        return None

    async def discover_metal_daily_articles(self) -> List[ArticleCandidate]:
        """
        Specialized discovery for Metal Daily precious metals news
        Finds /link/ redirect URLs and resolves them to original sources
        """
        domain = "metalsdaily.com"
        logger.info(f"Discovering Metal Daily articles with redirect resolution")
        
        candidates = []
        
        try:
            # Use stealth crawler for Metal Daily homepage to bypass any protection
            html_content = await StealthCrawler.extract_with_config(f"https://www.{domain}")
            
            if html_content:
                soup = BeautifulSoup(html_content, 'html.parser')
                
                # Find Metal Daily /link/ URLs
                link_pattern_selectors = [
                    'a[href*="/link/"]',
                    'a[href*="metalsdaily.com/link/"]'
                ]
                
                redirect_urls = []
                for selector in link_pattern_selectors:
                    links = soup.select(selector)
                    for link in links[:20]:  # Limit to prevent overload
                        href = link.get('href')
                        if href and '/link/' in href:
                            # Convert to absolute URL
                            full_url = urljoin(f"https://www.{domain}", href)
                            redirect_urls.append({
                                'redirect_url': full_url,
                                'title': link.get_text(strip=True)[:200],
                                'link_element': link
                            })
                
                logger.info(f"Found {len(redirect_urls)} Metal Daily redirect links")
                
                # Resolve redirects to find original sources
                for redirect_info in redirect_urls:
                    try:
                        original_url = await self.resolve_redirect_url(redirect_info['redirect_url'])
                        
                        if original_url:
                            # Create candidate from original source
                            original_domain = urlparse(original_url).netloc
                            
                            candidates.append(ArticleCandidate(
                                url=original_url,
                                title=redirect_info['title'],
                                published_date=None,
                                is_paywall=False,
                                content_preview="",
                                confidence_score=0.9  # High confidence for Metal Daily curated content
                            ))
                            
                            logger.info(f"Resolved: {redirect_info['redirect_url']} -> {original_url} ({original_domain})")
                        
                        # Rate limiting
                        await asyncio.sleep(1)
                        
                    except Exception as e:
                        logger.warning(f"Failed to resolve redirect {redirect_info['redirect_url']}: {e}")
                
        except Exception as e:
            logger.error(f"Failed to discover Metal Daily articles: {e}")
        
        logger.info(f"Discovered {len(candidates)} articles from Metal Daily original sources")
        return candidates

    async def batch_monitor_sources(self, source_domains: List[str]) -> Dict[str, List[Dict]]:
        """
        Monitor multiple news sources for new content
        Implements parallel monitoring similar to NewsCatcher's distributed crawling
        """
        logger.info(f"Batch monitoring {len(source_domains)} sources")
        
        results = {}
        
        # Process sources in parallel with rate limiting
        semaphore = asyncio.Semaphore(3)  # Max 3 concurrent website scans
        
        async def monitor_single_source(domain: str):
            async with semaphore:
                try:
                    articles = await self.monitor_website_changes(domain)
                    results[domain] = articles
                except Exception as e:
                    logger.error(f"Failed to monitor {domain}: {e}")
                    results[domain] = []
        
        # Execute parallel monitoring
        tasks = [monitor_single_source(domain) for domain in source_domains]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        total_articles = sum(len(articles) for articles in results.values())
        logger.info(f"Batch monitoring complete: {total_articles} total articles from {len(source_domains)} sources")
        
        return results
    
    async def crawl_domain(self, domain: str, hours_back: int = 24) -> List[Dict]:
        """Handle user-provided domain crawling - alias for compatibility"""
        return await self.monitor_website_changes(domain, hours_back)