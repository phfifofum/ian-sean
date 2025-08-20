# Content Processing Pipeline - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: Process 50 articles → validate quality → iterate quickly
**CTO Focus**: Local processing → file-based pipeline → cloud transition paths
**Data Engineer Focus**: LLM-powered content graph relationships with Neo4j
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL content processing - no traditional NLP

## Overview
Development-ready content processing starting with local file operations, designed for rapid iteration and intelligent content understanding through LLM-first architecture.

## LLM-First Processing Architecture

### Content Processing Pipeline (Claude Sonnet 4)
```
Raw Content → Claude Analysis → Graph Relationships → Local Storage → Neo4j Graph
```

### LLM Content Intelligence Engine
```python
from anthropic import Anthropic

class LLMContentProcessor:
    """Claude Sonnet 4 for ALL content processing - NO traditional NLP"""
    
    def __init__(self):
        self.claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    async def comprehensive_content_analysis(self, raw_content: str, url: str) -> dict:
        """Single LLM call for complete content processing"""
        prompt = f"""
        Process this news article content completely:
        URL: {url}
        Raw Content: {raw_content[:10000]}  # Manage token limits
        
        Perform ALL content processing tasks:
        
        1. Content Extraction:
        - title: Main article title
        - content: Clean, readable article text
        - summary: 2-sentence summary
        - author: Author name(s)
        - published_date: Publication date (ISO format)
        
        2. Metadata Enrichment:
        - language: Detected language code
        - reading_time: Estimated reading time in minutes
        - word_count: Total word count
        - content_quality: Quality score 1-100
        - article_type: news, opinion, analysis, breaking, etc.
        
        3. Entity Extraction:
        - people: Important people mentioned
        - organizations: Companies, institutions mentioned
        - locations: Geographic locations mentioned
        - topics: Main topics and themes
        
        4. Content Analysis:
        - sentiment: Overall sentiment (-1 to 1)
        - bias_indicators: Political or ideological bias signals
        - credibility_score: Content credibility 1-100
        - breaking_news: Is this breaking/developing news
        
        5. Graph Relationships:
        - related_topics: Topics this article relates to
        - entity_connections: Key entities and their relationships
        - source_fit: How well this fits the source's typical content
        
        Return comprehensive JSON with all analysis.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=4000
        )
        return json.loads(response.content[0].text)
    
    async def content_quality_validation(self, article: dict) -> dict:
        """LLM validates content quality and completeness"""
        prompt = f"""
        Validate this processed article for quality:
        Title: {article['title']}
        Content: {article['content'][:2000]}
        Author: {article.get('author', 'Unknown')}
        
        Quality validation checks:
        - content_completeness: Is the full article captured (1-10)
        - title_accuracy: Does title match content (1-10)
        - metadata_quality: Are author, date, etc. accurate (1-10)
        - language_consistency: Is language detection correct (1-10)
        - content_coherence: Does content read naturally (1-10)
        - news_relevance: Is this legitimate news content (1-10)
        
        Issues found:
        - missing_elements: What's missing or incorrect
        - quality_concerns: Specific quality issues
        - recommendations: How to improve processing
        
        Return JSON with validation results and pass/fail decision.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
```

### Local-First Processing Workflow
```python
class LocalContentPipeline:
    """Local file-based processing for development"""
    
    def __init__(self):
        self.storage_path = Path("./data/processed_articles")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.llm_processor = LLMContentProcessor()
    
    async def process_article_locally(self, raw_content: str, url: str) -> str:
        """Process single article and store locally"""
        
        # LLM does complete processing
        analysis = await self.llm_processor.comprehensive_content_analysis(raw_content, url)
        
        # Validate quality
        validation = await self.llm_processor.content_quality_validation(analysis)
        
        if validation['pass']:
            # Store processed article
            article_id = f"article_{hash(url)}"
            file_path = self.storage_path / f"{article_id}.json"
            
            processed_article = {
                "id": article_id,
                "url": url,
                "raw_content": raw_content[:5000],  # Keep sample
                "analysis": analysis,
                "validation": validation,
                "processed_at": datetime.now().isoformat()
            }
            
            async with aiofiles.open(file_path, 'w') as f:
                await f.write(json.dumps(processed_article, indent=2))
            
            return article_id
        else:
            # Log quality issues
            print(f"Quality validation failed for {url}: {validation['issues_found']}")
            return None
```
            LanguageValidator(),
            QualityValidator()
        ]
    
    async def process_article(self, raw_article: RawArticle) -> ProcessedArticle:
        """Complete article processing pipeline"""
        
        # Step 1: Extract content
        content = await self.extract_content(raw_article.url)
        
        # Step 2: Enrich metadata
        enriched = await self.enrich_metadata(content, raw_article)
        
        # Step 3: Validate quality
        if not await self.validate_content(enriched):
            raise ContentValidationError("Article failed quality checks")
        
        # Step 4: Generate derivatives
        processed = await self.generate_derivatives(enriched)
        
        return processed
```

### Advanced Content Extraction
```python
class MultiExtractorEngine:
    """Use multiple extractors with fallback logic"""
    
    async def extract_with_fallback(self, url: str, html_content: str) -> ArticleContent:
        """Extract content using multiple methods"""
        
        results = []
        
        # Method 1: newspaper3k
        try:
            article = newspaper.Article(url)
            article.set_html(html_content)
            article.parse()
            
            if len(article.text) > 100:
                results.append(ArticleContent(
                    title=article.title,
                    text=article.text,
                    authors=article.authors,
                    publish_date=article.publish_date,
                    top_image=article.top_image,
                    images=list(article.images),
                    meta_description=article.meta_description,
                    meta_keywords=article.meta_keywords,
                    extraction_method="newspaper3k"
                ))
        except Exception as e:
            logger.warning(f"newspaper3k extraction failed: {e}")
        
        # Method 2: trafilatura
        try:
            text = trafilatura.extract(
                html_content,
                include_comments=False,
                include_tables=True,
                include_images=True
            )
            metadata = trafilatura.extract_metadata(html_content)
            
            if text and len(text) > 100:
                results.append(ArticleContent(
                    title=metadata.title if metadata else "",
                    text=text,
                    authors=[metadata.author] if metadata and metadata.author else [],
                    publish_date=metadata.date if metadata else None,
                    extraction_method="trafilatura"
                ))
        except Exception as e:
            logger.warning(f"trafilatura extraction failed: {e}")
        
        # Method 3: Custom BeautifulSoup
        try:
            content = await self.custom_bs4_extraction(html_content)
            if content and len(content.text) > 100:
                results.append(content)
        except Exception as e:
            logger.warning(f"BeautifulSoup extraction failed: {e}")
        
        # Select best result
        return self.select_best_extraction(results)
    
    def select_best_extraction(self, results: List[ArticleContent]) -> ArticleContent:
        """Select the best extraction result based on quality metrics"""
        
        if not results:
            raise ContentExtractionError("All extraction methods failed")
        
        # Score each result
        scored_results = []
        for result in results:
            score = self.calculate_extraction_score(result)
            scored_results.append((score, result))
        
        # Return highest scoring result
        return max(scored_results, key=lambda x: x[0])[1]
    
    def calculate_extraction_score(self, content: ArticleContent) -> float:
        """Calculate quality score for extracted content"""
        score = 0.0
        
        # Text length (longer is generally better)
        score += min(len(content.text) / 1000, 10)
        
        # Has title
        if content.title and len(content.title) > 10:
            score += 5
        
        # Has author
        if content.authors:
            score += 3
        
        # Has publish date
        if content.publish_date:
            score += 3
        
        # Has images
        if content.images:
            score += 2
        
        # Text quality (sentences, paragraphs)
        sentences = content.text.count('.')
        paragraphs = content.text.count('\n\n')
        if sentences > 5:
            score += 2
        if paragraphs > 2:
            score += 1
        
        return score
```

## Metadata Enrichment

### Author and Journalist Identification
```python
class AuthorProcessor:
    """Extract and standardize author information"""
    
    def __init__(self):
        self.author_patterns = [
            r'By\s+(.+?)(?:\s*\||\s*,|\s*\n|$)',
            r'Author:\s*(.+?)(?:\s*\||\s*,|\s*\n|$)',
            r'Written by\s+(.+?)(?:\s*\||\s*,|\s*\n|$)',
            r'Reporter:\s*(.+?)(?:\s*\||\s*,|\s*\n|$)'
        ]
    
    async def extract_authors(self, content: str, metadata: dict) -> List[str]:
        """Extract author names from content and metadata"""
        authors = set()
        
        # From metadata
        if metadata.get('author'):
            authors.add(self.clean_author_name(metadata['author']))
        
        # From content patterns
        for pattern in self.author_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                clean_name = self.clean_author_name(match.strip())
                if self.validate_author_name(clean_name):
                    authors.add(clean_name)
        
        return list(authors)
    
    def clean_author_name(self, raw_name: str) -> str:
        """Clean and standardize author name"""
        # Remove common prefixes/suffixes
        name = re.sub(r'^(by|author:|written by)\s*', '', raw_name, flags=re.IGNORECASE)
        name = re.sub(r'\s*(editor|reporter|correspondent)$', '', name, flags=re.IGNORECASE)
        
        # Remove email addresses and social handles
        name = re.sub(r'\S+@\S+', '', name)
        name = re.sub(r'@\w+', '', name)
        
        # Standardize spacing
        name = ' '.join(name.split())
        
        return name.title()
    
    def validate_author_name(self, name: str) -> bool:
        """Validate that extracted name looks like a real author"""
        if len(name) < 2 or len(name) > 100:
            return False
        
        # Should contain at least one letter
        if not re.search(r'[a-zA-Z]', name):
            return False
        
        # Shouldn't be mostly numbers or special characters
        if len(re.sub(r'[^a-zA-Z\s]', '', name)) < len(name) * 0.5:
            return False
        
        return True
```

### Date Processing and Normalization
```python
class DateProcessor:
    """Handle various date formats and timezones"""
    
    def __init__(self):
        self.parsers = [
            self.parse_iso_format,
            self.parse_rfc_format,
            self.parse_natural_language,
            self.parse_custom_formats
        ]
    
    async def parse_publish_date(self, date_str: str, source_timezone: str = None) -> ParsedDate:
        """Parse publication date with confidence scoring"""
        
        if not date_str:
            return None
        
        # Try each parser
        for parser in self.parsers:
            try:
                result = await parser(date_str, source_timezone)
                if result:
                    return result
            except Exception as e:
                logger.debug(f"Date parser {parser.__name__} failed: {e}")
        
        # If all parsers fail
        logger.warning(f"Failed to parse date: {date_str}")
        return None
    
    async def parse_iso_format(self, date_str: str, timezone: str) -> ParsedDate:
        """Parse ISO 8601 format dates"""
        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return ParsedDate(
                datetime=dt,
                precision='second',
                confidence=0.95,
                timezone=dt.tzinfo.tzname(None) if dt.tzinfo else 'UTC'
            )
        except ValueError:
            return None
    
    async def parse_natural_language(self, date_str: str, timezone: str) -> ParsedDate:
        """Parse natural language dates like '2 hours ago'"""
        try:
            dt = dateparser.parse(
                date_str,
                settings={
                    'TIMEZONE': timezone or 'UTC',
                    'RETURN_AS_TIMEZONE_AWARE': True,
                    'PREFER_DATES_FROM': 'past'
                }
            )
            
            if dt:
                # Determine precision based on input
                precision = self.determine_date_precision(date_str)
                return ParsedDate(
                    datetime=dt,
                    precision=precision,
                    confidence=0.8,
                    timezone=dt.tzinfo.tzname(None)
                )
        except Exception:
            return None
```

### Content Quality Assessment
```python
class ContentQualityValidator:
    """Assess and validate article content quality"""
    
    def __init__(self):
        self.min_word_count = 50
        self.max_word_count = 50000
        self.min_sentences = 3
        
    async def validate_content(self, article: ArticleContent) -> ValidationResult:
        """Comprehensive content validation"""
        
        issues = []
        score = 100.0
        
        # Text length validation
        word_count = len(article.text.split())
        if word_count < self.min_word_count:
            issues.append(f"Content too short: {word_count} words")
            score -= 30
        elif word_count > self.max_word_count:
            issues.append(f"Content too long: {word_count} words")
            score -= 10
        
        # Sentence structure
        sentences = self.count_sentences(article.text)
        if sentences < self.min_sentences:
            issues.append(f"Too few sentences: {sentences}")
            score -= 20
        
        # Language consistency
        detected_lang = detect(article.text)
        if hasattr(article, 'expected_language'):
            if detected_lang != article.expected_language:
                issues.append(f"Language mismatch: {detected_lang} vs {article.expected_language}")
                score -= 15
        
        # Content structure
        if not self.has_paragraph_structure(article.text):
            issues.append("Poor paragraph structure")
            score -= 10
        
        # Title relevance
        title_relevance = self.calculate_title_relevance(article.title, article.text)
        if title_relevance < 0.3:
            issues.append(f"Title not relevant to content: {title_relevance:.2f}")
            score -= 15
        
        # Spam detection
        spam_indicators = self.detect_spam_patterns(article.text)
        if spam_indicators:
            issues.extend(spam_indicators)
            score -= len(spam_indicators) * 10
        
        return ValidationResult(
            is_valid=score >= 60,
            quality_score=max(score, 0),
            issues=issues
        )
    
    def detect_spam_patterns(self, text: str) -> List[str]:
        """Detect common spam patterns in article content"""
        issues = []
        
        # Excessive capitalization
        caps_ratio = sum(1 for c in text if c.isupper()) / len(text)
        if caps_ratio > 0.3:
            issues.append("Excessive capitalization")
        
        # Repetitive content
        words = text.lower().split()
        word_freq = Counter(words)
        most_common_ratio = word_freq.most_common(1)[0][1] / len(words)
        if most_common_ratio > 0.1:
            issues.append("Repetitive content detected")
        
        # URL spam
        url_count = len(re.findall(r'https?://\S+', text))
        if url_count > 10:
            issues.append(f"Too many URLs: {url_count}")
        
        return issues
```

### Language Detection and Processing
```python
class LanguageProcessor:
    """Advanced language detection and text processing"""
    
    def __init__(self):
        self.fasttext_model = fasttext.load_model('lid.176.bin')
        self.confidence_threshold = 0.8
    
    async def detect_language(self, text: str) -> LanguageResult:
        """Multi-method language detection with confidence scoring"""
        
        # Method 1: langdetect (Google's approach)
        try:
            langdetect_result = detect(text)
            langdetect_probs = detect_langs(text)
            langdetect_confidence = max([prob.prob for prob in langdetect_probs])
        except:
            langdetect_result = None
            langdetect_confidence = 0
        
        # Method 2: FastText
        try:
            fasttext_predictions = self.fasttext_model.predict(text, k=3)
            fasttext_result = fasttext_predictions[0][0].replace('__label__', '')
            fasttext_confidence = fasttext_predictions[1][0]
        except:
            fasttext_result = None
            fasttext_confidence = 0
        
        # Combine results
        if langdetect_confidence > fasttext_confidence:
            return LanguageResult(
                language=langdetect_result,
                confidence=langdetect_confidence,
                method="langdetect"
            )
        else:
            return LanguageResult(
                language=fasttext_result,
                confidence=fasttext_confidence,
                method="fasttext"
            )
    
    async def validate_language_consistency(self, title: str, content: str) -> bool:
        """Check if title and content are in same language"""
        
        title_lang = await self.detect_language(title)
        content_lang = await self.detect_language(content[:1000])  # First 1000 chars
        
        return (title_lang.language == content_lang.language and 
                title_lang.confidence > 0.7 and 
                content_lang.confidence > 0.7)
```

## Advanced Metadata Extraction

### Image and Media Processing
```python
class MediaProcessor:
    """Extract and validate images and media from articles"""
    
    async def process_article_media(self, article_content: str, article_url: str) -> MediaInfo:
        """Extract and validate all media from article"""
        
        # Extract image URLs
        img_urls = self.extract_image_urls(article_content)
        
        # Validate and classify images
        validated_images = []
        for img_url in img_urls:
            try:
                img_info = await self.validate_image(img_url, article_url)
                if img_info:
                    validated_images.append(img_info)
            except Exception as e:
                logger.debug(f"Image validation failed for {img_url}: {e}")
        
        # Select best representative image
        top_image = self.select_top_image(validated_images)
        
        # Extract video/audio URLs
        media_urls = self.extract_media_urls(article_content)
        
        return MediaInfo(
            top_image=top_image,
            all_images=validated_images,
            media_urls=media_urls,
            image_count=len(validated_images),
            has_video=any('video' in url for url in media_urls)
        )
    
    async def validate_image(self, img_url: str, base_url: str) -> Optional[ImageInfo]:
        """Validate image URL and extract metadata"""
        
        # Resolve relative URLs
        full_url = urljoin(base_url, img_url)
        
        # Check if image is accessible
        try:
            async with aiohttp.ClientSession() as session:
                async with session.head(full_url, timeout=5) as response:
                    if response.status != 200:
                        return None
                    
                    content_type = response.headers.get('content-type', '')
                    content_length = int(response.headers.get('content-length', 0))
                    
                    # Validate content type
                    if not content_type.startswith('image/'):
                        return None
                    
                    # Skip tiny images (likely icons/ads)
                    if content_length < 1024:  # 1KB minimum
                        return None
                    
                    return ImageInfo(
                        url=full_url,
                        content_type=content_type,
                        size_bytes=content_length,
                        is_valid=True
                    )
        except Exception:
            return None
```

### Content Metrics Calculation
```python
class ContentMetricsCalculator:
    """Calculate reading time, complexity, and other metrics"""
    
    def calculate_reading_time(self, text: str, wpm: int = 200) -> int:
        """Calculate reading time in minutes"""
        word_count = len(text.split())
        return max(1, round(word_count / wpm))
    
    def calculate_content_metrics(self, text: str) -> ContentMetrics:
        """Calculate comprehensive content metrics"""
        
        words = text.split()
        sentences = text.split('.')
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        
        return ContentMetrics(
            word_count=len(words),
            sentence_count=len(sentences),
            paragraph_count=len(paragraphs),
            character_count=len(text),
            reading_time=self.calculate_reading_time(text),
            avg_words_per_sentence=len(words) / max(len(sentences), 1),
            avg_sentence_length=len(text) / max(len(sentences), 1),
            flesch_reading_ease=textstat.flesch_reading_ease(text),
            flesch_kincaid_grade=textstat.flesch_kincaid_grade(text)
        )
```

## Deduplication System

### Content-Based Deduplication
```python
class DeduplicationEngine:
    """Advanced deduplication using multiple strategies"""
    
    def __init__(self):
        self.url_normalizer = URLNormalizer()
        self.content_hasher = ContentHasher()
        self.similarity_calculator = SimilarityCalculator()
    
    async def check_duplicate(self, article: ProcessedArticle) -> DuplicationResult:
        """Multi-level duplicate detection"""
        
        # Level 1: Exact URL match (after normalization)
        normalized_url = self.url_normalizer.normalize(article.url)
        url_duplicate = await self.check_url_duplicate(normalized_url)
        if url_duplicate:
            return DuplicationResult(
                is_duplicate=True,
                duplicate_type="exact_url",
                original_article_id=url_duplicate.id,
                confidence=1.0
            )
        
        # Level 2: Content hash matching
        content_hash = self.content_hasher.hash(article.title + article.text)
        hash_duplicate = await self.check_content_hash(content_hash)
        if hash_duplicate:
            return DuplicationResult(
                is_duplicate=True,
                duplicate_type="content_hash",
                original_article_id=hash_duplicate.id,
                confidence=0.95
            )
        
        # Level 3: Semantic similarity
        similar_articles = await self.find_similar_articles(article)
        if similar_articles:
            best_match = max(similar_articles, key=lambda x: x.similarity_score)
            if best_match.similarity_score > 0.85:
                return DuplicationResult(
                    is_duplicate=True,
                    duplicate_type="semantic_similarity",
                    original_article_id=best_match.article_id,
                    confidence=best_match.similarity_score
                )
        
        return DuplicationResult(is_duplicate=False)
    
    async def find_similar_articles(self, article: ProcessedArticle) -> List[SimilarityMatch]:
        """Find semantically similar articles in recent timeframe"""
        
        # Search for articles with similar titles in last 7 days
        cutoff_date = datetime.now() - timedelta(days=7)
        
        # Use Elasticsearch for initial candidate selection
        candidates = await self.es.search(
            index="news_articles",
            body={
                "query": {
                    "bool": {
                        "must": [
                            {"range": {"published_date": {"gte": cutoff_date}}},
                            {"more_like_this": {
                                "fields": ["title", "content"],
                                "like": article.title + " " + article.text[:1000],
                                "min_term_freq": 2,
                                "max_query_terms": 50
                            }}
                        ]
                    }
                },
                "size": 20
            }
        )
        
        # Calculate detailed similarity scores
        similar_articles = []
        for hit in candidates['hits']['hits']:
            similarity = self.similarity_calculator.calculate_similarity(
                article, hit['_source']
            )
            if similarity > 0.7:
                similar_articles.append(SimilarityMatch(
                    article_id=hit['_id'],
                    similarity_score=similarity,
                    match_type="semantic"
                ))
        
        return similar_articles
```

## Error Handling and Recovery

### Processing Error Management
```python
class ProcessingErrorHandler:
    """Handle various content processing errors"""
    
    async def handle_processing_error(self, error: Exception, article_url: str):
        """Centralized error handling for content processing"""
        
        error_info = {
            "url": article_url,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "timestamp": datetime.now(),
            "retry_count": getattr(error, 'retry_count', 0)
        }
        
        if isinstance(error, ContentExtractionError):
            if error_info["retry_count"] < 3:
                # Retry with different extractor
                await self.schedule_retry(article_url, error_info["retry_count"] + 1)
            else:
                # Mark as failed extraction
                await self.mark_extraction_failed(article_url, error_info)
        
        elif isinstance(error, LanguageDetectionError):
            # Use default language based on source
            await self.apply_default_language(article_url)
        
        elif isinstance(error, NetworkTimeoutError):
            # Exponential backoff retry
            delay = 2 ** error_info["retry_count"]
            await asyncio.sleep(delay)
            await self.schedule_retry(article_url, error_info["retry_count"] + 1)
        
        # Log error for monitoring
        await self.log_processing_error(error_info)
```

## Research Requirements

**Content Extraction Optimization:**
- Study readability algorithms (Mozilla Readability, Mercury Parser)
- Research anti-bot detection techniques and countermeasures
- Investigate content extraction for different CMS platforms (WordPress, Drupal, etc.)
- Study structured data extraction (JSON-LD, microdata, RDFa)

**Text Processing Best Practices:**
- Research language detection accuracy improvement techniques
- Study text normalization for international content
- Investigate author name standardization across cultures
- Research date parsing for international formats

**Quality Assessment:**
- Study content quality scoring algorithms
- Research spam detection in news content
- Investigate readability scoring for news articles
- Study duplicate detection at scale

## Performance Optimization

### Batch Processing
```python
async def batch_process_articles(article_batch: List[RawArticle]) -> List[ProcessedArticle]:
    """Process multiple articles in optimized batches"""
    
    # Group by domain for rate limiting
    domain_groups = defaultdict(list)
    for article in article_batch:
        domain = urlparse(article.url).netloc
        domain_groups[domain].append(article)
    
    # Process each domain group with appropriate delays
    processed_articles = []
    
    for domain, articles in domain_groups.items():
        # Apply domain-specific rate limiting
        domain_delay = await self.get_domain_delay(domain)
        
        for i, article in enumerate(articles):
            if i > 0:  # Skip delay for first article
                await asyncio.sleep(domain_delay)
            
            try:
                processed = await self.process_single_article(article)
                processed_articles.append(processed)
            except Exception as e:
                logger.error(f"Failed to process {article.url}: {e}")
    
    return processed_articles
```

## Testing Strategy

Store test data in `data/` directory:
- `data/sample_articles/` - HTML samples from various news sites
- `data/extraction_tests/` - Known good extractions for validation
- `data/language_samples/` - Multi-language content samples
- `data/duplicate_examples/` - Example duplicate article sets
- `data/quality_benchmarks/` - Content quality test cases