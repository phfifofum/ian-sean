#!/usr/bin/env python3
"""
Image Analysis Utility
Centralized image extraction and analysis for all acquisition channels
"""

import logging
import base64
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import aiohttp

logger = logging.getLogger(__name__)

class ImageAnalyzer:
    """
    Centralized image extraction and analysis utility
    Used across RSS feeds, Metal Daily, website crawler, and direct image processing
    """
    
    def __init__(self, intelligence_service, session: Optional[aiohttp.ClientSession] = None):
        self.intelligence = intelligence_service
        self.session = session
        self._owns_session = False
        
    async def __aenter__(self):
        """Async context manager entry"""
        if not self.session:
            self.session = aiohttp.ClientSession()
            self._owns_session = True
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._owns_session and self.session:
            await self.session.close()
    
    async def extract_and_analyze_images(self, html_content: str, page_url: str, article_data: dict, max_images: int = 5) -> List[dict]:
        """
        Extract images from HTML and analyze with Claude Vision
        
        Args:
            html_content: HTML content to extract images from
            page_url: Base URL for resolving relative image URLs
            article_data: Article context for image analysis
            max_images: Maximum number of images to analyze (default: 5)
            
        Returns:
            List of analyzed images with Claude Vision insights
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find all images
            img_tags = soup.find_all('img', src=True)
            logger.info(f"Found {len(img_tags)} images in HTML content")
            
            analyzed_images = []
            
            for img in img_tags[:max_images]:  # Limit to manage API costs
                try:
                    img_src = img.get('src', '')
                    
                    # Convert relative URLs to absolute
                    if img_src.startswith('/'):
                        parsed_url = urlparse(page_url)
                        img_src = f"{parsed_url.scheme}://{parsed_url.netloc}{img_src}"
                    elif img_src.startswith('//'):
                        parsed_url = urlparse(page_url)
                        img_src = f"{parsed_url.scheme}:{img_src}"
                    elif not img_src.startswith(('http://', 'https://')):
                        img_src = urljoin(page_url, img_src)
                    
                    # Skip ads and common non-content images
                    if self._should_skip_image(img_src, img):
                        logger.debug(f"Skipping image: {img_src}")
                        continue
                    
                    # Try Claude direct URL analysis first
                    image_analysis = await self.intelligence.analyze_image_content(
                        None, img_src, article_data  # Direct URL analysis
                    )
                    
                    if image_analysis:
                        analyzed_images.append({
                            'url': img_src,
                            'alt': img.get('alt', ''),
                            'analysis': image_analysis,
                            'relevance_score': image_analysis.get('relevance_score', 5)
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
        """
        Determine if image should be skipped (ads, icons, etc.)
        
        Args:
            img_src: Image source URL
            img_tag: BeautifulSoup image tag
            
        Returns:
            True if image should be skipped
        """
        # Skip ads and tracking images
        skip_patterns = [
            'ads', 'ad.', 'advertisement', 'tracking', 'pixel', 'analytics',
            'social', 'share', 'icon', 'logo', 'avatar', 'profile'
        ]
        
        if any(pattern in img_src.lower() for pattern in skip_patterns):
            return True
        
        # Skip very small images (likely icons)
        try:
            width = img_tag.get('width')
            height = img_tag.get('height')
            if width and height:
                w, h = int(width), int(height)
                if w < 100 or h < 100:  # Skip small images
                    return True
        except (ValueError, TypeError):
            pass
        
        return False
    
    async def analyze_direct_image(self, image_url: str, context: Optional[dict] = None) -> Optional[dict]:
        """
        Analyze a direct image URL (for image-only articles)
        
        Args:
            image_url: Direct URL to image
            context: Optional context information
            
        Returns:
            Comprehensive article-like analysis of the image
        """
        try:
            # Check if URL is a direct image
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
            if not any(image_url.lower().endswith(ext) for ext in image_extensions):
                return None
            
            logger.info(f"🖼️ Analyzing direct image: {image_url}")
            
            # Create article context for the image
            image_context = context or {
                'title': f'Image: {image_url.split("/")[-1]}',
                'url': image_url,
                'source': urlparse(image_url).netloc,
                'content_type': 'image'
            }
            
            # Try Claude direct URL analysis first
            logger.debug(f"Attempting Claude direct URL analysis for {image_url}")
            image_analysis = await self.intelligence.analyze_image_content(
                None, image_url, image_context  # Direct URL analysis
            )
            
            if image_analysis:
                logger.info(f"✅ Claude direct URL analysis successful for {image_url}")
                # Create comprehensive analysis for direct image
                image_content = image_analysis.get('description', 'Direct image content')
                
                return {
                    'content': f"Image Analysis: {image_content}",
                    'title': image_context['title'],
                    'url': image_url,
                    'source': image_context['source'],
                    'summary': f"Image analysis of {image_url.split('/')[-1]}: {image_content[:200]}...",
                    'author': 'System Generated',
                    'reading_time': 1,  # Minimal reading time for images
                    'word_count': len(image_content.split()),
                    'content_quality': image_analysis.get('relevance_score', 70),
                    'topics': image_analysis.get('topics', []),
                    'people': [],  # Could extract from image analysis if available
                    'organizations': [],
                    'locations': [],
                    'sentiment': 0.0,  # Neutral for direct images
                    'bias_score': 0.0,
                    'credibility_score': 70,  # Default for direct images
                    'breaking_news': False,
                    'article_type': 'image_analysis',
                    'source_fit': 60,  # Lower for direct images
                    'images': [image_url],  # The image itself
                    'videos': [],
                    'extraction_method': 'image_direct_url',
                    'image_analysis': image_analysis,
                    'media_type': 'image',
                    'multimedia_context': {
                        'image_description': image_content,
                        'relevance_score': image_analysis.get('relevance_score', 5),
                        'contains_charts': image_analysis.get('contains_charts', False),
                        'contains_financial_data': image_analysis.get('contains_financial_data', False)
                    }
                }
            
            # Fallback to download and analyze
            logger.warning(f"Claude direct URL analysis failed, falling back to download method for {image_url}")
            if not self.session:
                async with aiohttp.ClientSession() as session:
                    return await self._download_and_analyze_image(session, image_url, context)
            else:
                return await self._download_and_analyze_image(self.session, image_url, context)
                
        except Exception as e:
            logger.error(f"Direct image analysis failed for {image_url}: {e}")
            return None
    
    async def _download_and_analyze_image(self, session: aiohttp.ClientSession, image_url: str, context: Optional[dict]) -> Optional[dict]:
        """Download and analyze image with Claude Vision"""
        try:
            async with session.get(image_url, timeout=15) as response:
                if response.status == 200 and response.content_type and response.content_type.startswith('image/'):
                    image_data = await response.read()
                    
                    # Convert to base64 for Claude
                    image_b64 = base64.b64encode(image_data).decode('utf-8')
                    
                    # Create article context for the image
                    image_context = context or {
                        'title': f'Image: {image_url.split("/")[-1]}',
                        'url': image_url,
                        'source': urlparse(image_url).netloc,
                        'content_type': 'image'
                    }
                    
                    # Analyze the image
                    image_analysis = await self.intelligence.analyze_image_content(
                        image_b64, image_url, image_context
                    )
                    
                    if image_analysis:
                        # Create comprehensive analysis for direct image
                        image_content = image_analysis.get('description', 'Direct image content')
                        
                        return {
                            'content': f"Image Analysis: {image_content}",
                            'title': image_context['title'],
                            'url': image_url,
                            'source': image_context['source'],
                            'summary': f"Image analysis of {image_url.split('/')[-1]}: {image_content[:200]}...",
                            'author': 'System Generated',
                            'reading_time': 1,  # Minimal reading time for images
                            'word_count': len(image_content.split()),
                            'content_quality': image_analysis.get('relevance_score', 70),
                            'topics': image_analysis.get('topics', []),
                            'people': [],  # Could extract from image analysis if available
                            'organizations': [],
                            'locations': [],
                            'sentiment': 0.0,  # Neutral for direct images
                            'bias_score': 0.0,
                            'credibility_score': 70,  # Default for direct images
                            'breaking_news': False,
                            'article_type': 'image_analysis',
                            'source_fit': 60,  # Lower for direct images
                            'images': [image_url],  # The image itself
                            'videos': [],
                            'extraction_method': 'image_download_fallback',
                            'image_analysis': image_analysis,
                            'media_type': 'image',
                            'multimedia_context': {
                                'image_description': image_content,
                                'relevance_score': image_analysis.get('relevance_score', 5),
                                'contains_charts': image_analysis.get('contains_charts', False),
                                'contains_financial_data': image_analysis.get('contains_financial_data', False)
                            }
                        }
                else:
                    logger.warning(f"Failed to download image: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Image download and analysis failed: {e}")
            return None
    
    def get_image_urls_from_html(self, html_content: str, base_url: str) -> List[str]:
        """
        Extract image URLs from HTML content
        
        Args:
            html_content: HTML to extract images from
            base_url: Base URL for resolving relative URLs
            
        Returns:
            List of absolute image URLs
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            img_tags = soup.find_all('img', src=True)
            
            image_urls = []
            for img in img_tags:
                img_src = img.get('src', '')
                
                # Convert relative URLs to absolute
                if img_src.startswith('/'):
                    parsed_url = urlparse(base_url)
                    img_src = f"{parsed_url.scheme}://{parsed_url.netloc}{img_src}"
                elif img_src.startswith('//'):
                    parsed_url = urlparse(base_url)
                    img_src = f"{parsed_url.scheme}:{img_src}"
                elif not img_src.startswith(('http://', 'https://')):
                    img_src = urljoin(base_url, img_src)
                
                if not self._should_skip_image(img_src, img):
                    image_urls.append(img_src)
            
            return image_urls
            
        except Exception as e:
            logger.error(f"Failed to extract image URLs: {e}")
            return []

# Convenience function for quick image analysis
async def analyze_images_from_html(intelligence_service, html_content: str, page_url: str, article_data: dict, session: Optional[aiohttp.ClientSession] = None) -> List[dict]:
    """
    Convenience function for image analysis from HTML
    """
    async with ImageAnalyzer(intelligence_service, session) as analyzer:
        return await analyzer.extract_and_analyze_images(html_content, page_url, article_data)