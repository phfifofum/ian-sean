#!/usr/bin/env python3
"""
PDF Analysis Utility
Centralized PDF extraction and analysis for all acquisition channels
"""

import logging
from typing import Dict, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class PDFAnalyzer:
    """
    Centralized PDF extraction and analysis utility
    Used across RSS feeds, Metal Daily, website crawler, and direct PDF processing
    """
    
    def __init__(self, intelligence_service):
        self.intelligence = intelligence_service
    
    def is_pdf_url(self, url: str) -> bool:
        """
        Detect if URL points to a PDF document
        
        Args:
            url: URL to check
            
        Returns:
            True if URL appears to be a PDF
        """
        return url.lower().endswith('.pdf')
    
    def is_pdf_content_type(self, content_type: str) -> bool:
        """
        Check if HTTP content type indicates PDF
        
        Args:
            content_type: HTTP Content-Type header value
            
        Returns:
            True if content type is PDF
        """
        return content_type and 'application/pdf' in content_type.lower()
    
    async def analyze_pdf_url(self, pdf_url: str) -> Optional[Dict]:
        """
        Analyze PDF document from URL using Claude Vision
        
        Args:
            pdf_url: Direct URL to PDF document
            
        Returns:
            Comprehensive article-like analysis of the PDF, or None if failed
        """
        try:
            logger.info(f"📄 Analyzing PDF document: {pdf_url}")
            
            # Try Claude direct PDF URL analysis first
            logger.debug(f"Attempting Claude direct PDF analysis for {pdf_url}")
            pdf_analysis = await self.intelligence.extract_pdf_content(pdf_url)
            
            if pdf_analysis and pdf_analysis.get('content'):
                logger.info(f"✅ Claude direct PDF analysis successful for {pdf_url}")
                # Create comprehensive analysis using full ContentAnalysis schema
                return {
                    'content': pdf_analysis['content'],
                    'title': pdf_analysis.get('title', f"PDF Document from {pdf_url.split('/')[-1]}"),
                    'url': pdf_url,
                    'source': urlparse(pdf_url).netloc,
                    'author': pdf_analysis.get('author'),
                    'published_date': pdf_analysis.get('published_date'),
                    'summary': pdf_analysis.get('summary', 'PDF document analysis'),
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
                    'images': [],  # PDFs processed as text content
                    'videos': [],
                    'extraction_method': 'pdf_direct_url',
                    'llm_analysis': pdf_analysis,
                    'media_type': 'pdf',
                    'document_info': {
                        'file_type': 'PDF',
                        'source_url': pdf_url,
                        'processing_method': 'claude_vision_direct'
                    }
                }
            else:
                # Could add fallback methods here if needed:
                # - Download PDF and analyze locally
                # - Extract text with PyPDF2/pdfplumber
                # - OCR with Tesseract for scanned PDFs
                logger.warning(f"Claude direct PDF analysis failed for {pdf_url}, no fallback implemented")
                return None
                
        except Exception as e:
            logger.error(f"PDF analysis failed for {pdf_url}: {e}")
            return None
    
    async def analyze_pdf_from_response(self, url: str, content_type: str) -> Optional[Dict]:
        """
        Analyze PDF content detected from HTTP response content type
        
        Args:
            url: URL that returned PDF content
            content_type: HTTP Content-Type header
            
        Returns:
            Comprehensive PDF analysis or None if failed
        """
        if not self.is_pdf_content_type(content_type):
            return None
            
        logger.info(f"📄 Detected PDF content type, analyzing: {url}")
        return await self.analyze_pdf_url(url)
    
    def create_pdf_article_dict(self, pdf_analysis: Dict, source_url: str) -> Dict:
        """
        Create a standardized article dictionary from PDF analysis
        
        Args:
            pdf_analysis: Analysis result from intelligence service
            source_url: Original PDF URL
            
        Returns:
            Standardized article dictionary
        """
        # Generate UUID with timestamp for consistent ID
        import uuid
        import time
        article_uuid = f"{int(time.time())}-{str(uuid.uuid4())}"
        
        return {
            'id': article_uuid,
            'content': pdf_analysis['content'],
            'title': pdf_analysis.get('title', f"PDF Document from {source_url.split('/')[-1]}"),
            'url': source_url,
            'source': urlparse(source_url).netloc,
            'author': pdf_analysis.get('author'),
            'published_date': pdf_analysis.get('published_date'),
            'summary': pdf_analysis.get('summary', 'PDF document analysis'),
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
            'images': [],  # PDFs processed as text content
            'videos': [],
            'extraction_method': 'pdf_comprehensive',
            'llm_analysis': pdf_analysis,
            'media_type': 'pdf',
            'document_info': {
                'file_type': 'PDF',
                'source_url': source_url,
                'processing_method': 'claude_vision_direct'
            }
        }
    
    def get_pdf_content_summary(self, pdf_analysis: Dict) -> str:
        """
        Get a brief summary of PDF analysis for logging
        
        Args:
            pdf_analysis: PDF analysis result
            
        Returns:
            Brief summary string
        """
        if not pdf_analysis:
            return "No content extracted"
            
        title = pdf_analysis.get('title', 'Untitled PDF')[:50]
        content_length = len(pdf_analysis.get('content', ''))
        topics = len(pdf_analysis.get('topics', []))
        
        return f"{title}... ({content_length:,} chars, {topics} topics)"

# Convenience function for quick PDF analysis
async def analyze_pdf(intelligence_service, pdf_url: str) -> Optional[Dict]:
    """
    Convenience function for PDF analysis
    
    Args:
        intelligence_service: Intelligence service instance
        pdf_url: URL to PDF document
        
    Returns:
        PDF analysis result or None
    """
    analyzer = PDFAnalyzer(intelligence_service)
    return await analyzer.analyze_pdf_url(pdf_url)

# Utility function to detect PDF URLs
def detect_pdf_from_url(url: str) -> bool:
    """
    Quick utility to detect if URL points to PDF
    
    Args:
        url: URL to check
        
    Returns:
        True if URL appears to be PDF
    """
    return url.lower().endswith('.pdf')

# Utility function to detect PDF content type
def detect_pdf_from_content_type(content_type: str) -> bool:
    """
    Quick utility to detect PDF from HTTP content type
    
    Args:
        content_type: HTTP Content-Type header
        
    Returns:
        True if content type indicates PDF
    """
    return content_type and 'application/pdf' in content_type.lower()