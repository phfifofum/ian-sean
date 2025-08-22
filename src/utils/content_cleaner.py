"""
Content Cleaning Utilities
Centralized HTML preprocessing for all ingestion channels
"""
import re
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class ContentCleaner:
    """
    Centralized content cleaning for all news sources
    Handles site-specific quirks and optimizes content for LLM extraction
    """
    
    # Consistent content length limit for cost management
    CONTENT_LIMIT = 15000
    
    @staticmethod
    def _truncate_with_logging(content: str, url: str, source_method: str = "generic") -> str:
        """
        Truncate content to limit with logging when cap is hit
        
        Args:
            content: Content to potentially truncate
            url: Source URL for logging
            source_method: Cleaning method used for logging
            
        Returns:
            Truncated content
        """
        if len(content) > ContentCleaner.CONTENT_LIMIT:
            logger.info(f"🔗 CONTENT TRUNCATED: {url} - {source_method} method - {len(content):,} chars → {ContentCleaner.CONTENT_LIMIT:,} chars (hit {ContentCleaner.CONTENT_LIMIT/1000}K cap)")
            return content[:ContentCleaner.CONTENT_LIMIT]
        else:
            logger.debug(f"Content within limit: {url} - {len(content):,} chars")
            return content
    
    @staticmethod
    def clean_html_for_extraction(html_content: str, url: str) -> str:
        """
        Clean HTML content for optimal LLM extraction
        
        Args:
            html_content: Raw HTML from webpage
            url: Source URL for site-specific handling
            
        Returns:
            Cleaned HTML optimized for Claude extraction
        """
        # Debug log the input size
        if len(html_content) >= ContentCleaner.CONTENT_LIMIT:
            logger.info(f"⚠️ ContentCleaner received pre-truncated content: {url} - {len(html_content):,} chars (already at/above {ContentCleaner.CONTENT_LIMIT:,} limit)")
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Site-specific cleaning rules
            if 'cmegroup.com' in url:
                return ContentCleaner._clean_cme_group(soup, url)
            elif 'reuters.com' in url:
                return ContentCleaner._clean_reuters(soup, url)
            elif 'bbc.com' in url:
                return ContentCleaner._clean_bbc(soup, url)
            elif 'techcrunch.com' in url:
                return ContentCleaner._clean_techcrunch(soup, url)
            elif 'metalsdaily.com' in url:
                return ContentCleaner._clean_metals_daily(soup, url)
            else:
                return ContentCleaner._clean_generic(soup, url)
                
        except Exception as e:
            logger.warning(f"Content cleaning failed for {url}: {e}")
            # Fallback to basic cleaning
            return ContentCleaner._truncate_with_logging(html_content, url, "fallback")
    
    @staticmethod
    def _clean_cme_group(soup: BeautifulSoup, url: str = "") -> str:
        """Clean CME Group newsletter content"""
        # CME Group has main content in <main> with rich financial data
        main_content = soup.find('main')
        
        if main_content:
            # Remove navigation, ads, scripts
            for element in main_content(["script", "style", "noscript", "nav", "footer", "header", "aside", ".ad", ".advertisement"]):
                element.decompose()
            
            # CME Group specific: Keep charts and data tables
            # Don't remove figure, table, or chart elements
            
            return ContentCleaner._truncate_with_logging(str(main_content), url, "cme_group")
        
        return ContentCleaner._clean_generic(soup, url)
    
    @staticmethod 
    def _clean_reuters(soup: BeautifulSoup, url: str = "") -> str:
        """Clean Reuters article content"""
        # Reuters articles typically in data-module="ArticleBody"
        article_body = soup.find('div', {'data-module': 'ArticleBody'})
        
        if article_body:
            ContentCleaner._remove_noise_elements(article_body)
            return ContentCleaner._truncate_with_logging(str(article_body), url, "reuters")
            
        # Fallback to article tag
        article = soup.find('article')
        if article:
            ContentCleaner._remove_noise_elements(article)
            return ContentCleaner._truncate_with_logging(str(article), url, "reuters")
            
        return ContentCleaner._clean_generic(soup, url)
    
    @staticmethod
    def _clean_bbc(soup: BeautifulSoup, url: str = "") -> str:
        """Clean BBC article content"""
        # BBC articles typically in data-component="article-body"
        article_body = soup.find('div', {'data-component': 'article-body'})
        
        if article_body:
            ContentCleaner._remove_noise_elements(article_body)
            return ContentCleaner._truncate_with_logging(str(article_body), url, "bbc")
            
        # Alternative BBC structure
        main_content = soup.find('main')
        if main_content:
            ContentCleaner._remove_noise_elements(main_content)
            return ContentCleaner._truncate_with_logging(str(main_content), url, "bbc")
            
        return ContentCleaner._clean_generic(soup, url)
    
    @staticmethod
    def _clean_techcrunch(soup: BeautifulSoup, url: str = "") -> str:
        """Clean TechCrunch article content"""
        # TechCrunch articles in .article-content or .entry-content
        content_selectors = ['.article-content', '.entry-content', 'article']
        
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                ContentCleaner._remove_noise_elements(content)
                return ContentCleaner._truncate_with_logging(str(content), url, "techcrunch")
                
        return ContentCleaner._clean_generic(soup, url)
    
    @staticmethod
    def _clean_metals_daily(soup: BeautifulSoup, url: str = "") -> str:
        """Clean MetalsDaily content (usually redirect pages)"""
        # Look for main content area
        main_content = soup.find('main') or soup.find('.main-content')
        
        if main_content:
            ContentCleaner._remove_noise_elements(main_content)
            return ContentCleaner._truncate_with_logging(str(main_content), url, "metals_daily")
            
        return ContentCleaner._clean_generic(soup, url)
    
    @staticmethod
    def _clean_generic(soup: BeautifulSoup, url: str = "") -> str:
        """Generic content cleaning for unknown sites"""
        # Try common content selectors in order of preference
        content_selectors = [
            'main',
            'article', 
            '.content',
            '.main-content',
            '.article-content',
            '.post-content',
            '#content',
            '.entry-content'
        ]
        
        for selector in content_selectors:
            if selector.startswith('.') or selector.startswith('#'):
                content = soup.select_one(selector)
            else:
                content = soup.find(selector)
                
            if content:
                ContentCleaner._remove_noise_elements(content)
                return ContentCleaner._truncate_with_logging(str(content), url, "generic")
        
        # Final fallback - use body with aggressive cleaning
        body = soup.find('body')
        if body:
            ContentCleaner._remove_noise_elements(body)
            return ContentCleaner._truncate_with_logging(str(body), url, "generic_body")
            
        return ContentCleaner._truncate_with_logging(str(soup), url, "generic_full")
    
    @staticmethod
    def _remove_noise_elements(content_element):
        """Remove common noise elements from content"""
        noise_selectors = [
            "script", "style", "noscript",
            "nav", "footer", "header", "aside",
            ".ad", ".advertisement", ".ads",
            ".social-share", ".comments", ".related-articles",
            ".newsletter-signup", ".subscription-prompt",
            ".cookie-notice", ".gdpr-notice",
            "[class*='ad-']", "[id*='ad-']",
            ".paywall", ".premium-content-notice"
        ]
        
        for selector in noise_selectors:
            for element in content_element.select(selector):
                element.decompose()
    
    @staticmethod
    def get_content_length_threshold(domain: str) -> int:
        """Get appropriate content length threshold based on source type"""
        
        # Financial sources often have concise but valuable content
        financial_indicators = [
            'finance', 'financial', 'gold', 'metal', 'cme', 
            'investment', 'trading', 'bloomberg', 'reuters',
            'wsj', 'ft.com', 'marketwatch', 'investing.com'
        ]
        
        if any(indicator in domain.lower() for indicator in financial_indicators):
            return 100  # Lower threshold for financial content
            
        return 200  # Standard threshold for general news
    
    @staticmethod
    def extract_chart_descriptions(soup: BeautifulSoup) -> list:
        """Extract chart and graph descriptions for financial content"""
        chart_info = []
        
        # Look for common chart containers
        chart_selectors = [
            'figure', '.chart', '.graph', '.visualization',
            '[class*="chart"]', '[class*="graph"]',
            'img[alt*="chart"]', 'img[alt*="graph"]'
        ]
        
        for selector in chart_selectors:
            elements = soup.select(selector)
            for element in elements:
                # Get caption or alt text
                caption = element.find('figcaption')
                alt_text = element.get('alt', '') if element.name == 'img' else ''
                
                if caption:
                    chart_info.append(caption.get_text(strip=True))
                elif alt_text:
                    chart_info.append(alt_text)
                    
        return chart_info