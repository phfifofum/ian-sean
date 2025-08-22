#!/usr/bin/env python3
"""
Playwright Stealth Web Crawler Utility
Provides robust web content extraction with anti-bot protection
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from urllib.parse import urlparse
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

logger = logging.getLogger(__name__)

class StealthCrawler:
    """
    Playwright-based web crawler with stealth capabilities
    Handles JavaScript, cookie consent, paywalls, and anti-bot protection
    """
    
    # Common user agents for stealth mode
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0"
    ]
    
    # Common consent button selectors
    CONSENT_SELECTORS = [
        'button[id*="accept"]',
        'button[class*="accept"]',
        'button[aria-label*="accept"]',
        'button:has-text("Accept")',
        'button:has-text("Allow")',
        'button:has-text("OK")',
        'button:has-text("Agree")',
        '[data-testid*="accept"]',
        '[data-cy*="accept"]',
        '.cookie-accept',
        '.gdpr-accept',
        '#cookie-accept',
        '#gdpr-accept'
    ]
    
    # Common overlay/popup close selectors
    CLOSE_SELECTORS = [
        'button[aria-label*="close"]',
        'button[aria-label*="Close"]',
        'button:has-text("×")',
        'button:has-text("✕")',
        'button:has-text("Close")',
        '.close-button',
        '.modal-close',
        '[data-testid*="close"]',
        '[data-cy*="close"]'
    ]
    
    @classmethod
    async def extract_content(
        cls, 
        url: str, 
        timeout: int = 30000,
        wait_for_selector: Optional[str] = None,
        dismiss_overlays: bool = True,
        user_agent_index: int = 0
    ) -> Optional[str]:
        """
        Extract HTML content from a URL using Playwright stealth mode
        
        Args:
            url: URL to extract content from
            timeout: Timeout in milliseconds (default: 30s)
            wait_for_selector: Optional CSS selector to wait for before extraction
            dismiss_overlays: Whether to attempt dismissing cookie/GDPR overlays
            user_agent_index: Index of user agent to use (0-3)
            
        Returns:
            HTML content as string, or None if extraction failed
        """
        try:
            async with async_playwright() as p:
                # Launch browser with stealth settings
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        '--no-sandbox',
                        '--disable-blink-features=AutomationControlled',
                        '--disable-features=VizDisplayCompositor',
                        '--disable-web-security',
                        '--disable-features=TranslateUI',
                        '--disable-ipc-flooding-protection',
                        '--disable-renderer-backgrounding',
                        '--disable-backgrounding-occluded-windows',
                        '--disable-client-side-phishing-detection',
                        '--disable-sync',
                        '--disable-default-apps',
                        '--hide-scrollbars',
                        '--disable-extensions',
                        '--disable-plugins',
                        '--disable-images',  # Faster loading
                        '--disable-javascript-harmony-shipping',
                        '--disable-background-timer-throttling',
                        '--disable-renderer-backgrounding',
                        '--disable-backgrounding-occluded-windows',
                        '--disable-component-extensions-with-background-pages'
                    ]
                )
                
                # Create context with user agent and viewport
                user_agent = cls.USER_AGENTS[user_agent_index % len(cls.USER_AGENTS)]
                context = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    user_agent=user_agent
                )
                
                # Create new page from context
                page = await context.new_page()
                
                # Block unnecessary resources for faster loading
                await page.route("**/*.{png,jpg,jpeg,gif,webp,svg,ico,woff,woff2,ttf,eot,mp4,mp3,avi,mov,wmv}", 
                                lambda route: route.abort())
                await page.route("**/ads/**", lambda route: route.abort())
                await page.route("**/analytics/**", lambda route: route.abort())
                await page.route("**/tracking/**", lambda route: route.abort())
                
                # Navigate to URL
                logger.info(f"🚀 Stealth crawling: {url}")
                await page.goto(url, wait_until='networkidle', timeout=timeout)
                
                # Wait for specific selector if provided
                if wait_for_selector:
                    try:
                        await page.wait_for_selector(wait_for_selector, timeout=5000)
                    except PlaywrightTimeoutError:
                        logger.warning(f"Wait selector '{wait_for_selector}' not found for {url}")
                
                # Dismiss overlays and consent dialogs
                if dismiss_overlays:
                    await cls._dismiss_overlays(page)
                
                # Get final HTML content
                html_content = await page.content()
                
                await browser.close()
                
                logger.info(f"✅ Stealth extraction successful: {url} ({len(html_content)} chars)")
                return html_content
                
        except PlaywrightTimeoutError as e:
            logger.warning(f"⏱️ Stealth extraction timeout for {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Stealth extraction failed for {url}: {e}")
            return None
    
    @classmethod
    async def _dismiss_overlays(cls, page) -> None:
        """
        Attempt to dismiss cookie consent and other overlay dialogs
        """
        try:
            # Wait a moment for overlays to appear
            await asyncio.sleep(2)
            
            # Try to click consent buttons
            for selector in cls.CONSENT_SELECTORS:
                try:
                    elements = await page.query_selector_all(selector)
                    if elements:
                        logger.debug(f"Found consent element: {selector}")
                        await elements[0].click(timeout=1000)
                        await asyncio.sleep(0.5)
                        break
                except Exception:
                    continue
            
            # Try to close modal/popup overlays
            for selector in cls.CLOSE_SELECTORS:
                try:
                    elements = await page.query_selector_all(selector)
                    if elements:
                        logger.debug(f"Found close element: {selector}")
                        await elements[0].click(timeout=1000)
                        await asyncio.sleep(0.5)
                        break
                except Exception:
                    continue
                    
            # Press Escape key to dismiss modals
            try:
                await page.keyboard.press('Escape')
                await asyncio.sleep(0.5)
            except Exception:
                pass
                
        except Exception as e:
            logger.debug(f"Overlay dismissal failed (non-critical): {e}")
    
    @classmethod
    async def get_site_config(cls, url: str) -> Dict[str, Any]:
        """
        Get site-specific configuration for optimal extraction
        
        Returns:
            Dictionary with site-specific settings
        """
        domain = urlparse(url).netloc.lower()
        
        # Site-specific configurations
        configs = {
            'yahoo.com': {
                'timeout': 45000,
                'wait_for_selector': 'article, [data-module="ArticleBody"]',
                'user_agent_index': 0
            },
            'finance.yahoo.com': {
                'timeout': 45000,
                'wait_for_selector': '.caas-body, [data-module="ArticleBody"]',
                'user_agent_index': 1
            },
            'bloomberg.com': {
                'timeout': 60000,
                'wait_for_selector': '[data-module="ArticleBody"], .body-content',
                'user_agent_index': 2
            },
            'ft.com': {
                'timeout': 45000,
                'wait_for_selector': '.article__content-core',
                'user_agent_index': 3
            },
            'wsj.com': {
                'timeout': 45000,
                'wait_for_selector': '.wsj-snippet-body, [data-module="ArticleBody"]',
                'user_agent_index': 0
            }
        }
        
        # Default configuration
        default_config = {
            'timeout': 30000,
            'wait_for_selector': None,
            'user_agent_index': 0
        }
        
        # Find matching configuration
        for site_domain, config in configs.items():
            if site_domain in domain:
                return config
        
        return default_config
    
    @classmethod
    async def extract_with_config(cls, url: str) -> Optional[str]:
        """
        Extract content using site-specific configuration
        """
        config = await cls.get_site_config(url)
        
        return await cls.extract_content(
            url=url,
            timeout=config['timeout'],
            wait_for_selector=config['wait_for_selector'],
            dismiss_overlays=True,
            user_agent_index=config['user_agent_index']
        )

# Convenience function for simple usage
async def stealth_extract(url: str, timeout: int = 30000) -> Optional[str]:
    """
    Simple stealth extraction function
    """
    return await StealthCrawler.extract_with_config(url)

# Test function
async def test_stealth_crawler():
    """Test the stealth crawler with challenging URLs"""
    test_urls = [
        "https://finance.yahoo.com/news/el-erian-powell-is-walking-a-tightrope-at-jackson-hole-160027165.html",
        "https://www.bloomberg.com/news/videos/2025-08-21/gower-further-upside-in-gold-driven-by-falling-usd-video",
        "https://www.ft.com",
        "https://www.wsj.com"
    ]
    
    for url in test_urls:
        print(f"\n🧪 Testing: {url}")
        content = await stealth_extract(url)
        if content:
            print(f"✅ Success: {len(content)} characters extracted")
        else:
            print("❌ Failed to extract content")

if __name__ == "__main__":
    asyncio.run(test_stealth_crawler())