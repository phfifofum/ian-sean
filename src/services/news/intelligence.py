"""
LLM-First Intelligence Service using Claude Sonnet 4 with Structured Output
Replaces ALL traditional NLP libraries as specified in project plans
"""
import json
import logging
import os
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from ..base import NewsIntelligenceService
from utils.llm_models import get_claude_4_opus

logger = logging.getLogger(__name__)

# Pydantic models for structured output

class KYCComplianceResponse(BaseModel):
    """Schema for KYC/AML compliance responses synthesized from search results"""
    # Primary response
    primary_answer: str = Field(description="Main answer to the compliance question, comprehensive and professional")
    regulatory_basis: str = Field(description="Legal/regulatory basis for the answer (e.g., 'UK Money Laundering Regulations 2017')")
    confidence_score: float = Field(description="Confidence in the answer quality (0.0-1.0)")
    
    # Source analysis
    elasticsearch_summary: str = Field(description="Summary of findings from Elasticsearch direct matches")
    graph_relationships_summary: str = Field(description="Summary of insights from Neo4j graph relationships")
    
    # Practical guidance  
    key_requirements: List[str] = Field(description="Bulleted list of key compliance requirements")
    practical_steps: List[str] = Field(description="Actionable steps for implementation")
    applicable_thresholds: Dict[str, str] = Field(description="Relevant monetary/risk thresholds mentioned")
    
    # References integration
    most_relevant_sources: List[str] = Field(description="Top 3-5 most relevant source documents titles")
    supporting_policies: List[str] = Field(description="Internal policies that support this guidance")

class ComprehensiveArticleAnalysis(BaseModel):
    """Single unified schema for all article analysis including multimedia"""
    # Core content
    title: str = Field(description="Main article title")
    content: str = Field(description="Clean, readable article text")
    summary: str = Field(description="2-sentence summary")
    author: Optional[str] = Field(description="Author name(s)")
    published_date: Optional[str] = Field(description="Publication date (ISO format)")
    language: str = Field(description="Detected language code")
    
    # Content metrics
    reading_time: int = Field(description="Estimated reading time in minutes")
    word_count: int = Field(description="Total word count")
    content_quality: int = Field(description="Quality score 1-100")
    article_type: str = Field(description="news, opinion, analysis, breaking, etc.")
    
    # Entity extraction (consolidated from multiple schemas)
    people: List[str] = Field(description="Important people mentioned")
    organizations: List[str] = Field(description="Companies, institutions mentioned")
    locations: List[str] = Field(description="Geographic locations mentioned")
    key_entities: List[str] = Field(description="All important entities (people + orgs + locations combined)")
    
    # Topic analysis
    topics: List[str] = Field(description="Main topics and themes")
    related_topics: List[str] = Field(description="Topics this article relates to")
    
    # Analysis metrics
    sentiment: float = Field(description="Overall sentiment (-1 to 1)")
    bias_indicators: List[str] = Field(description="Political or ideological bias signals")
    credibility_score: int = Field(description="Content credibility 1-100")
    credibility_indicators: List[str] = Field(description="Factors that support credibility assessment")
    breaking_news: bool = Field(description="Is this breaking/developing news")
    
    # Relationships
    entity_connections: List[str] = Field(description="Key entities and their relationships")
    source_fit: int = Field(description="How well this fits the source's typical content 1-100")
    
    # Multimedia content
    images: List[str] = Field(default=[], description="Image URLs with descriptions")
    video_transcript: Optional[str] = Field(description="Transcript text from embedded videos", default=None)

class QueryInterpretation(BaseModel):
    """Search query interpretation schema"""
    search_intent: str = Field(description="What the user is looking for")
    key_terms: List[str] = Field(description="Important search terms")
    entity_filters: List[str] = Field(description="People, organizations, places mentioned")
    time_range: Optional[str] = Field(description="Any temporal constraints")
    source_preferences: List[str] = Field(description="Source quality or bias preferences")
    content_type: str = Field(description="news, opinion, analysis, breaking")
    graph_query_strategy: str = Field(description="How to use Neo4j relationships")

class RelationshipAnalysis(BaseModel):
    """Article relationship analysis schema"""
    relationships: List[Dict] = Field(description="List of relationship objects with source_article_id, target_article_id, relationship_type, confidence, reasoning")

class SourceAnalysis(BaseModel):
    """News source analysis schema"""
    name: str = Field(description="Publication name")
    category: str = Field(description="News category (Politics, Tech, Sports, etc.)")
    language: str = Field(description="Primary language")
    country: str = Field(description="Country/region")
    authority_score: int = Field(description="Rate credibility 1-100")
    topics: List[str] = Field(description="5 main topics this source covers")
    publisher_type: str = Field(description="mainstream_media, blog, government, etc.")
    bias_assessment: str = Field(description="Political leaning and factual reliability")
    relationships: List[str] = Field(description="Similar sources this might relate to")
    content_patterns: str = Field(description="What type of content does this source publish")

class FeedAnalysis(BaseModel):
    """RSS feed analysis schema"""
    articles: List[Dict] = Field(description="Array of articles with title, url, summary, published_date, author, guid")
    feed_metadata: Dict = Field(description="Feed metadata with title, description, last_updated, language")
    quality_assessment: int = Field(description="Rate feed quality 1-10")
    content_patterns: str = Field(description="What type of content does this source publish")


class LocalIntelligenceService(NewsIntelligenceService):
    """Claude Sonnet 4 with structured output for local development"""
    
    def __init__(self, anthropic_api_key: str = None):
        if anthropic_api_key is None:
            anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
        
        self.llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            api_key=anthropic_api_key,
            max_tokens=8000  # Increased for comprehensive unified analysis
        )
    
    async def analyze_article_comprehensive(self, content: str, url: str = "", source: str = "", images: List[str] = None, video_transcript: str = "") -> dict:
        """Single unified method for complete article analysis including multimedia"""
        
        structured_llm = self.llm.with_structured_output(ComprehensiveArticleAnalysis)
        
        # Prepare multimedia context
        image_context = ""
        if images:
            image_context = f"\n\nImages found: {len(images)} images"
            
        video_context = ""
        if video_transcript:
            video_context = f"\n\nVideo transcript: {video_transcript[:1000]}"
        
        prompt = f"""
        Analyze this news article completely with all multimedia content:
        URL: {url}
        Source: {source}
        Content: {content[:10000]}
        {image_context}
        {video_context}
        
        Provide comprehensive analysis including:
        - Clean content extraction and 2-sentence summary
        - All entity extraction (people, organizations, locations)
        - Combine all entities into key_entities field
        - Complete topic analysis
        - Sentiment and credibility assessment
        - Quality indicators and bias detection
        - Image and video context integration
        
        Return structured analysis for direct Elasticsearch storage.
        """
        
        try:
            analysis = await structured_llm.ainvoke(prompt)
            analysis_dict = analysis.dict()
            
            # Ensure key_entities combines all entity types
            people = analysis_dict.get('people', [])
            organizations = analysis_dict.get('organizations', [])
            locations = analysis_dict.get('locations', [])
            
            # Deduplicate and combine all entities
            all_entities = list(set(people + organizations + locations))
            analysis_dict['key_entities'] = all_entities
            
            # Add provided multimedia data
            if images:
                analysis_dict['images'] = images
            if video_transcript:
                analysis_dict['video_transcript'] = video_transcript
            
            logger.info(f"Comprehensive analysis completed for {source}: {analysis.title}")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Comprehensive article analysis failed: {e}")
            # Return minimal fallback analysis
            return {
                "title": "Analysis Failed",
                "content": content[:1000],
                "summary": "Content analysis failed",
                "sentiment": 0.0,
                "topics": [],
                "people": [],
                "organizations": [],
                "locations": [],
                "key_entities": [],
                "credibility_score": 50,
                "content_quality": 50,
                "article_type": "unknown",
                "language": "en",
                "reading_time": 5,
                "word_count": len(content.split()),
                "breaking_news": False,
                "bias_indicators": [],
                "credibility_indicators": [],
                "related_topics": [],
                "entity_connections": [],
                "source_fit": 50,
                "images": images or [],
                "video_transcript": video_transcript or ""
            }
    
    async def analyze_content(self, content: str, url: str = "", source: str = "") -> dict:
        """Backwards compatible wrapper for existing code"""
        return await self.analyze_article_comprehensive(content, url, source)
    
    async def interpret_query(self, user_query: str) -> dict:
        """Interpret user query for search and analysis purposes"""
        try:
            # Use the existing query parser
            from utils.query_parser import parse_news_query
            search_params = await parse_news_query(user_query, "comprehensive")
            
            return {
                "success": True,
                "interpreted_query": search_params.get("q", user_query),
                "search_parameters": {
                    "query": search_params.get("q", user_query),
                    "days_back": search_params.get("days_back"),
                    "hours_back": search_params.get("hours_back"),
                    "sentiment_filter": search_params.get("sentiment_filter"),
                    "source_filter": search_params.get("source_filter"),
                    "topics_filter": search_params.get("topics_filter"),
                    "search_mode": search_params.get("search_mode", "term"),
                    "sort_by": search_params.get("sort_by", "relevance"),
                    "limit": search_params.get("limit", 20)
                },
                "original_query": user_query
            }
        except Exception as e:
            logger.error(f"Query interpretation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "interpreted_query": user_query,
                "search_parameters": {
                    "query": user_query,
                    "search_mode": "term",
                    "sort_by": "relevance", 
                    "limit": 20
                },
                "original_query": user_query
            }
    
    
    async def build_relationships(self, articles: List[dict]) -> dict:
        """Build graph relationships using LLM analysis"""
        
        if not articles:
            return {"relationships": []}
        
        structured_llm = self.llm.with_structured_output(RelationshipAnalysis)
        
        # Limit articles for token management
        sample_articles = articles[:10]
        
        prompt = f"""
        Build duplicate clusters and relationships from these articles:
        {json.dumps([{
            'id': a.get('id', ''),
            'title': a.get('title', ''),
            'content': a.get('content', '')[:1000],
            'source': a.get('source', ''),
            'published_date': a.get('published_date', '')
        } for a in sample_articles], indent=2)}
        
        Create intelligent clusters and relationships:
        - exact_duplicates: identical or near-identical content
        - story_clusters: same story from different sources
        - update_chains: original story → updates → follow-ups
        - topic_clusters: different stories on same topic
        
        For each relationship include source_article_id, target_article_id, relationship_type, confidence (0-100), and reasoning.
        """
        
        try:
            relationships = await structured_llm.ainvoke(prompt)
            logger.info(f"Built relationships for {len(sample_articles)} articles")
            return relationships.dict()
            
        except Exception as e:
            logger.error(f"Relationship building failed: {e}")
            return {"relationships": [], "error": str(e)}
    
    async def generate_kyc_response(
        self, 
        user_query: str, 
        elasticsearch_results: List[dict], 
        graph_results: List[dict]
    ) -> dict:
        """Generate intelligent KYC/AML compliance response from search results using Claude Sonnet 4"""
        
        structured_llm = self.llm.with_structured_output(KYCComplianceResponse)
        
        # Prepare search results for LLM consumption with match reasoning
        es_context = []
        for result in elasticsearch_results[:5]:  # Top 5 results
            es_context.append({
                "title": result.get("title", ""),
                "content": result.get("content", "")[:1000],  # First 1000 chars
                "document_type": result.get("document_type", ""),
                "category": result.get("category", ""),
                "score": result.get("score", 0.0),
                "match_reason": result.get("match_reason", f"Direct match for query terms in document content"),
                "why_returned": f"This document was returned because it directly contains the search terms '{user_query}' in its content"
            })
        
        graph_context = []
        for result in graph_results[:3]:  # Top 3 relationships
            graph_context.append({
                "relationship_type": result.get("relationship_type", ""),
                "source_regulation": result.get("source_regulation", ""),
                "policy_connection": result.get("policy_connection", ""),
                "connected_topics": result.get("connected_topics", []),
                "related_procedures": result.get("related_procedures", []),
                "match_reason": result.get("match_reason", result.get("connection_reason", "")),
                "why_returned": f"This relationship was discovered because it connects to topics related to '{user_query}' through knowledge graph analysis, not direct text matching"
            })
        
        prompt = f"""
        You are a KYC/AML compliance expert writing for front-line staff. Generate a practical, staff-friendly response to this compliance question:
        
        **User Question:** "{user_query}"
        
        **Elasticsearch Direct Results (documents that directly match the query terms):**
        {json.dumps(es_context, indent=2)}
        
        **Neo4j Graph Relationships (conceptually related documents discovered through knowledge graph connections):**
        {json.dumps(graph_context, indent=2)}
        
        CRITICAL: Structure your primary_answer in this exact order for staff:

        ## STAFF GUIDE: [Query Topic]
        
        ### Why This Matters
        Explain the real-world consequences of getting this wrong (fines, legal issues, business impact).
        
        ### When You Must Act
        Clear trigger scenarios with specific examples (e.g., "When a customer wants to buy £15,000 of gold...")
        
        ### What You Need to Do - Step by Step
        Actionable checklists staff can follow:
        1. [Specific action with what documents/forms to use]
        2. [Who to get approval from with contact details if available]
        3. [What systems to check - be specific about tools like "Onfido", "World-Check" etc.]
        
        ### Warning Signs to Watch For
        Red flags that require immediate escalation to compliance team.
        
        ### Who to Call When
        Clear escalation path: Operations Manager → Compliance Manager → Head of Compliance
        
        ### Quick Reference
        Key thresholds, timelines, and contact information in bullet format.
        
        ---
        
        ## TECHNICAL IMPLEMENTATION NOTES (For Management)
        
        ### Regulatory Basis
        [Legal framework and regulatory requirements]
        
        ### Database Search Results
        [Technical explanation of what was found in Elasticsearch and why]
        
        ### System Integration Details  
        [Graph relationships and technical implementation notes]
        
        IMPORTANT: Use simple language for the staff section. Save technical terms for the management section.
        - Replace "customer due diligence" → "customer checks"
        - Replace "beneficial owners" → "the real people who own the company"
        - Replace "enhanced due diligence" → "extra checks for high-risk customers"
        - Include specific approval levels, thresholds, and procedures from the database content
        - Reference actual systems mentioned in documents (Onfido, World-Check, etc.)
        
        CRITICAL: Return structured JSON with the following exact format:
        - primary_answer: Staff-friendly response structured as above (string)
        - regulatory_basis: Legal basis like "UK Money Laundering Regulations 2017" (string)
        - confidence_score: 0.0 to 1.0 (number)
        - elasticsearch_summary: Technical details about direct matches for management (string)
        - graph_relationships_summary: Technical details about relationships for management (string)
        - key_requirements: Array of practical requirements in simple language (each as separate string)
        - practical_steps: Array of actionable steps staff can follow (each as separate string)
        - applicable_thresholds: Object with specific thresholds from database (e.g. {{"standard_risk_limit": "£50,000", "enhanced_risk_limit": "£250,000"}})
        - most_relevant_sources: Array of document titles (each as separate string)
        - supporting_policies: Array of internal policies mentioned (each as separate string)
        """
        
        try:
            response = await structured_llm.ainvoke(prompt)
            logger.info(f"Generated KYC response for query: {user_query}")
            return response.dict()
            
        except Exception as e:
            logger.error(f"KYC response generation failed: {e}")
            return {
                "primary_answer": f"Unable to generate detailed response for '{user_query}'. Please consult compliance documentation.",
                "regulatory_basis": "Unknown",
                "confidence_score": 0.1,
                "elasticsearch_summary": "Processing error",
                "graph_relationships_summary": "Processing error",
                "key_requirements": [],
                "practical_steps": [],
                "applicable_thresholds": {},
                "most_relevant_sources": [],
                "supporting_policies": [],
                "error": str(e)
            }
    
    async def analyze_source(self, domain: str, sample_content: str) -> dict:
        """Analyze news source characteristics"""
        
        structured_llm = self.llm.with_structured_output(SourceAnalysis)
        
        prompt = f"""
        Analyze this news source for our Graph RAG system:
        Domain: {domain}
        Sample Content: {sample_content[:5000]}
        
        Provide comprehensive source analysis for content categorization and authority scoring.
        """
        
        try:
            analysis = await structured_llm.ainvoke(prompt)
            logger.info(f"Analyzed source {domain}: {analysis.name}")
            return analysis.dict()
            
        except Exception as e:
            logger.error(f"Source analysis failed for {domain}: {e}")
            return {
                "name": domain,
                "category": "Unknown",
                "authority_score": 50,
                "error": str(e)
            }
    
    async def process_rss_content(self, raw_rss: str, feed_url: str) -> dict:
        """Replace feedparser with LLM understanding"""
        
        structured_llm = self.llm.with_structured_output(FeedAnalysis)
        
        prompt = f"""
        Parse this RSS/Atom feed content and extract articles:
        Feed URL: {feed_url}
        RSS Content: {raw_rss[:15000]}
        
        Extract all articles and feed metadata with quality assessment.
        """
        
        try:
            feed_analysis = await structured_llm.ainvoke(prompt)
            logger.info(f"Processed RSS feed {feed_url}: {len(feed_analysis.articles)} articles")
            return feed_analysis.dict()
            
        except Exception as e:
            logger.error(f"RSS processing failed for {feed_url}: {e}")
            return {
                "articles": [],
                "feed_metadata": {"title": "Processing Failed"},
                "error": str(e)
            }
    
    async def extract_article_content(self, raw_html: str, url: str) -> dict:
        """Replace newspaper3k/trafilatura with LLM extraction using content cleaner and pagination"""
        
        # Use content cleaner for optimal HTML preprocessing
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from utils.content_cleaner import ContentCleaner
        
        logger.info(f"Original HTML length: {len(raw_html)} chars")
        cleaned_html = ContentCleaner.clean_html_for_extraction(raw_html, url)
        logger.info(f"Cleaned HTML length: {len(cleaned_html)} chars")
        
        structured_llm = self.llm.with_structured_output(ComprehensiveArticleAnalysis)
        
        prompt = f"""
        Extract article content from this cleaned webpage:
        URL: {url}
        HTML: {cleaned_html[:15000]}
        
        Extract clean, readable content with all metadata and analysis.
        Focus on the main article content which has been pre-cleaned to remove ads, navigation, and noise.
        """
        
        try:
            extraction = await structured_llm.ainvoke(prompt)
            logger.info(f"Extracted content from {url}: {extraction.title}")
            return extraction.dict()
            
        except Exception as e:
            logger.error(f"Content extraction failed for {url}: {e}")
            return {
                "title": "Extraction Failed",
                "content": raw_html[:1000],
                "error": str(e)
            }
    
    async def extract_pdf_content(self, pdf_url: str) -> dict:
        """Extract content from PDF URL directly using Claude with full ContentAnalysis schema"""
        
        try:
            # Use structured LLM for comprehensive PDF analysis
            structured_llm = self.llm.with_structured_output(ContentAnalysis)
            
            prompt = f"""
            Analyze this PDF document completely using the same comprehensive analysis as news articles:
            URL: {pdf_url}
            
            Extract and analyze ALL content including:
            - Title and main content
            - Author and publication date if available
            - Complete summary (2 sentences)
            - All people, organizations, and locations mentioned
            - Topics and themes covered
            - Sentiment analysis of the content
            - Quality and credibility assessment
            - Article type (report, analysis, research, etc.)
            - Breaking news classification
            - Entity connections and relationships
            - Source fit analysis
            
            Treat this PDF as you would any news article for complete analysis.
            Focus on financial and business content relevant to precious metals, commodities, or market analysis.
            """
            
            import anthropic
            import os
            anthropic_client = anthropic.AsyncAnthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
            
            # First get raw content from PDF
            raw_response = await anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=3000,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Extract the full text content from this PDF: {pdf_url}"},
                        {
                            "type": "document",
                            "source": {
                                "type": "url",
                                "url": pdf_url
                            }
                        }
                    ]
                }]
            )
            
            raw_content = raw_response.content[0].text
            
            # Now analyze with structured output using the extracted content
            analysis = await structured_llm.ainvoke(f"""
            {prompt}
            
            PDF Content: {raw_content[:10000]}
            """)
            
            logger.info(f"Analyzed PDF content from {pdf_url}: {analysis.title}")
            return analysis.dict()
            
        except Exception as e:
            logger.error(f"PDF extraction failed for {pdf_url}: {e}")
            # Return minimal fallback analysis using ContentAnalysis schema
            return {
                "title": f"PDF Document from {pdf_url.split('/')[-1]}",
                "content": f"Failed to extract PDF content: {str(e)}",
                "summary": "PDF content extraction failed",
                "author": None,
                "published_date": None,
                "language": "en",
                "reading_time": 0,
                "word_count": 0,
                "content_quality": 50,
                "article_type": "document",
                "people": [],
                "organizations": [],
                "locations": [],
                "topics": ["PDF Document"],
                "sentiment": 0.0,
                "bias_indicators": [],
                "credibility_score": 50,
                "breaking_news": False,
                "related_topics": [],
                "entity_connections": [],
                "source_fit": 50,
                "error": str(e)
            }
    
    async def analyze_image_content(self, image_b64: Optional[str], image_url: str, article_context: dict) -> Optional[dict]:
        """Analyze image content using Claude Vision"""
        try:
            prompt = f"""
            Analyze this image in the context of a financial/business news article.
            
            Article context:
            - Title: {article_context.get('title', 'Unknown')}
            - Source: {article_context.get('source', 'Unknown')}
            - URL: {image_url}
            
            Please provide:
            1. What does this image show?
            2. How does it relate to the article content?
            3. Any charts, graphs, or financial data visible?
            4. Key people, logos, or brands shown?
            5. Overall relevance to financial/business news (1-10)
            
            Keep analysis concise but informative.
            """
            
            import anthropic
            import os
            anthropic_client = anthropic.AsyncAnthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
            
            # Use Claude's direct URL image analysis - much more efficient!
            response = await anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image",
                            "source": {
                                "type": "url",
                                "url": image_url
                            }
                        }
                    ]
                }]
            )
            
            analysis_text = response.content[0].text
            
            return {
                "description": analysis_text,
                "relevance_score": self._extract_relevance_score(analysis_text),
                "contains_charts": "chart" in analysis_text.lower() or "graph" in analysis_text.lower(),
                "contains_financial_data": any(term in analysis_text.lower() for term in ["price", "chart", "graph", "data", "financial"]),
                "analysis_length": len(analysis_text)
            }
            
        except Exception as e:
            logger.warning(f"Image analysis failed for {image_url}: {e}")
            return None
    
    async def analyze_video_comprehensive(self, video_url: str, article_context: dict) -> Optional[dict]:
        """Comprehensive video analysis - handles all video types with transcript extraction"""
        try:
            logger.info(f"🎥 Comprehensive video analysis: {video_url}")
            
            # Detect video platform and type
            platform = self._detect_video_platform(video_url)
            video_id = self._extract_video_id(video_url, platform) if platform != "direct" else None
            
            # Determine video type
            video_type = "direct_video" if platform == "direct" else \
                        "video_embed" if "embed" in video_url or "iframe" in video_url else \
                        "video_page"
            
            # Comprehensive Claude analysis with transcript extraction
            prompt = f"""
            Analyze this video comprehensively and extract any available information.
            
            Video details:
            - URL: {video_url}
            - Platform: {platform}
            - Type: {video_type}
            - Video ID: {video_id or 'N/A'}
            - Related article: {article_context.get('title', 'Unknown')}
            - Article source: {article_context.get('source', 'Unknown')}
            
            Please provide a comprehensive analysis including:
            1. Full transcript of spoken content (if accessible)
            2. Video title and description (if available)
            3. Key topics and themes discussed
            4. Names of speakers, participants, or organizations mentioned
            5. Main financial/business points covered
            6. Charts, graphs, or visual data shown
            7. Video duration and quality assessment
            8. Relevance to the article content (1-10 scale)
            9. Summary of key takeaways
            
            If transcript or specific details cannot be extracted, explain what information is available and why certain data isn't accessible.
            """
            
            response = await self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                temperature=0.1,
                messages=[{
                    "role": "user", 
                    "content": prompt
                }]
            )
            
            analysis_text = response.content[0].text
            
            # Create comprehensive result
            return {
                "type": video_type,
                "platform": platform,
                "video_id": video_id,
                "url": video_url,
                "analysis": analysis_text,
                "transcript": analysis_text,  # Full analysis includes transcript
                "extraction_method": "claude_comprehensive_video",
                "source": "claude_video_analysis",
                "confidence": "high" if any(keyword in analysis_text.lower() for keyword in ["transcript", "spoke", "said", "discussion"]) else "medium",
                "article_context": article_context.get('title', 'Unknown'),
                "relevance_score": 7 if video_type == "video_embed" else 6 if video_type == "video_page" else 5
            }
            
        except Exception as e:
            logger.warning(f"Comprehensive video analysis failed for {video_url}: {e}")
            # Fallback response
            return {
                "type": "video_analysis_failed",
                "platform": self._detect_video_platform(video_url),
                "url": video_url,
                "analysis": f"Video analysis unavailable for {video_url}",
                "transcript": f"Transcript not available: {str(e)}",
                "extraction_method": "fallback_error",
                "source": "unavailable",
                "confidence": "none",
                "error": str(e),
                "relevance_score": 3
            }
    
    def _extract_relevance_score(self, analysis_text: str) -> int:
        """Extract relevance score from analysis text"""
        try:
            # Look for relevance score patterns
            import re
            score_match = re.search(r'relevance.*?(\d+)', analysis_text.lower())
            if score_match:
                return int(score_match.group(1))
            
            # Default scoring based on content
            if any(term in analysis_text.lower() for term in ["chart", "graph", "financial", "data"]):
                return 8
            elif any(term in analysis_text.lower() for term in ["relevant", "related", "shows"]):
                return 6
            else:
                return 4
                
        except:
            return 5  # Default moderate relevance
    
    def _detect_video_platform(self, video_url: str) -> str:
        """Detect video platform from URL"""
        url_lower = video_url.lower()
        
        if 'youtube' in url_lower or 'youtu.be' in url_lower:
            return 'YouTube'
        elif 'vimeo' in url_lower:
            return 'Vimeo'
        elif 'dailymotion' in url_lower:
            return 'Dailymotion'
        elif 'twitch' in url_lower:
            return 'Twitch'
        elif any(pattern in url_lower for pattern in ['/news/videos/', '/video/', '/videos/', '/watch/']):
            # Extract domain name for news platforms
            from urllib.parse import urlparse
            domain = urlparse(video_url).netloc
            return domain.replace('www.', '').title()
        else:
            return 'Video Platform'
    
    def _extract_video_id(self, video_url: str, platform: str) -> Optional[str]:
        """Extract video ID from URL"""
        try:
            import re
            
            if platform == 'YouTube':
                # Handle both youtube.com and youtu.be formats
                patterns = [
                    r'youtube\.com/watch\?v=([^&]+)',
                    r'youtu\.be/([^?]+)',
                    r'youtube\.com/embed/([^?]+)'
                ]
                for pattern in patterns:
                    match = re.search(pattern, video_url)
                    if match:
                        return match.group(1)
            
            elif platform == 'Vimeo':
                match = re.search(r'vimeo\.com/(\d+)', video_url)
                if match:
                    return match.group(1)
            
            return None
            
        except Exception:
            return None