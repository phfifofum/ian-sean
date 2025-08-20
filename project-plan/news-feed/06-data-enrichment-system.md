# Data Enrichment System

## Overview
Comprehensive data enrichment pipeline that adds source ranking, geographic inference, topic categorization, and link analysis to create rich, searchable article metadata.

## Core Enrichment Components

### Source Authority and Credibility Scoring
```python
class SourceAuthorityScorer:
    """Calculate and maintain source credibility rankings"""
    
    def __init__(self):
        self.domain_rankers = [
            AlexaRankingService(),
            MozAuthorityService(),
            SimilarWebService(),
            NewsGuardService()
        ]
        self.custom_factors = CustomAuthorityFactors()
    
    async def calculate_source_authority(self, source: NewsSource) -> AuthorityScore:
        """Calculate comprehensive authority score for news source"""
        
        scores = {}
        
        # External authority metrics
        for ranker in self.domain_rankers:
            try:
                score = await ranker.get_authority_score(source.domain)
                scores[ranker.name] = score
            except Exception as e:
                logger.warning(f"Authority scoring failed for {ranker.name}: {e}")
        
        # Custom factors
        custom_score = await self.custom_factors.calculate_score(source)
        scores['custom'] = custom_score
        
        # Weighted combination
        weights = {
            'alexa': 0.25,
            'moz': 0.20,
            'similarweb': 0.15,
            'newsguard': 0.25,
            'custom': 0.15
        }
        
        weighted_score = sum(
            scores.get(metric, 0) * weight 
            for metric, weight in weights.items()
        )
        
        return AuthorityScore(
            overall_score=weighted_score,
            component_scores=scores,
            last_updated=datetime.now(),
            ranking_tier=self.determine_ranking_tier(weighted_score)
        )
    
    def determine_ranking_tier(self, score: float) -> str:
        """Categorize source into ranking tiers"""
        if score >= 90:
            return "tier_1_premium"
        elif score >= 75:
            return "tier_2_major"
        elif score >= 60:
            return "tier_3_regional"
        elif score >= 40:
            return "tier_4_local"
        else:
            return "tier_5_emerging"
```

### Geographic Location Inference
```python
class GeographicProcessor:
    """Infer geographic focus and coverage from article content"""
    
    def __init__(self):
        self.geonames_db = GeoNamesDatabase()
        self.country_detector = CountryDetector()
        self.city_detector = CityDetector()
        self.location_ranker = LocationRanker()
    
    async def extract_geographic_info(self, article: ProcessedArticle) -> GeographicInfo:
        """Extract geographic information from article content"""
        
        # Combine title and content for analysis
        full_text = f"{article.title} {article.text}"
        
        # Extract named locations
        locations = await self.extract_named_locations(full_text)
        
        # Resolve and validate locations
        resolved_locations = []
        for location in locations:
            resolved = await self.resolve_location(location)
            if resolved:
                resolved_locations.append(resolved)
        
        # Determine primary geographic focus
        primary_locations = self.rank_locations_by_relevance(
            resolved_locations, full_text
        )
        
        # Infer countries and regions
        countries = self.extract_countries(resolved_locations)
        regions = self.extract_regions(resolved_locations)
        
        return GeographicInfo(
            primary_country=countries[0] if countries else None,
            all_countries=countries,
            primary_city=primary_locations[0].city if primary_locations else None,
            all_locations=resolved_locations,
            regions=regions,
            geographic_scope=self.determine_geographic_scope(resolved_locations)
        )
    
    async def extract_named_locations(self, text: str) -> List[str]:
        """Extract potential location names from text"""
        
        # Use spaCy NER for location extraction
        import spacy
        nlp = spacy.load("en_core_web_sm")
        doc = nlp(text)
        
        locations = []
        for ent in doc.ents:
            if ent.label_ in ["GPE", "LOC"]:  # Geopolitical entities, locations
                locations.append(ent.text)
        
        # Additional pattern-based extraction
        location_patterns = [
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z]{2})\b',  # City, STATE
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:city|City)\b',  # City names
            r'\b(?:in|from|at)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b'  # Contextual locations
        ]
        
        for pattern in location_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    locations.extend([m for m in match if m])
                else:
                    locations.append(match)
        
        return list(set(locations))  # Remove duplicates
    
    async def resolve_location(self, location_name: str) -> Optional[ResolvedLocation]:
        """Resolve location name to structured geographic data"""
        
        # Query GeoNames database
        candidates = await self.geonames_db.search(location_name)
        
        if not candidates:
            return None
        
        # Select best candidate based on population, importance
        best_candidate = max(candidates, key=lambda x: x.population or 0)
        
        return ResolvedLocation(
            name=best_candidate.name,
            country=best_candidate.country_code,
            country_name=best_candidate.country_name,
            admin_level_1=best_candidate.admin1_code,
            latitude=best_candidate.latitude,
            longitude=best_candidate.longitude,
            population=best_candidate.population,
            feature_class=best_candidate.feature_class,
            confidence=self.calculate_location_confidence(location_name, best_candidate)
        )
```

### Topic Categorization Engine
```python
class TopicCategorizer:
    """Multi-taxonomy topic classification system"""
    
    def __init__(self):
        self.theme_classifier = ThemeClassifier()
        self.iptc_classifier = IPTCClassifier()
        self.iab_classifier = IABClassifier()
        self.custom_classifier = CustomTopicClassifier()
    
    async def categorize_article(self, article: ProcessedArticle) -> TopicClassification:
        """Apply multiple taxonomy classifications"""
        
        # Prepare text for classification
        classification_text = self.prepare_classification_text(article)
        
        # Apply all classifiers
        results = await asyncio.gather(
            self.theme_classifier.classify(classification_text),
            self.iptc_classifier.classify(classification_text),
            self.iab_classifier.classify(classification_text),
            self.custom_classifier.classify(classification_text),
            return_exceptions=True
        )
        
        theme_result, iptc_result, iab_result, custom_result = results
        
        return TopicClassification(
            theme=theme_result if not isinstance(theme_result, Exception) else None,
            iptc_categories=iptc_result if not isinstance(iptc_result, Exception) else [],
            iab_categories=iab_result if not isinstance(iab_result, Exception) else [],
            custom_topics=custom_result if not isinstance(custom_result, Exception) else [],
            classification_confidence=self.calculate_overall_confidence(results)
        )
    
    def prepare_classification_text(self, article: ProcessedArticle) -> str:
        """Prepare optimal text for topic classification"""
        
        # Title gets higher weight
        text = article.title * 3  # Repeat title 3 times for emphasis
        
        # Add first 1000 words of content
        if article.text:
            content_words = article.text.split()[:1000]
            text += " " + " ".join(content_words)
        
        # Add summary if available
        if hasattr(article, 'summary') and article.summary:
            text += f" {article.summary}"
        
        return text

class ThemeClassifier:
    """16-category theme classification matching NewsCatcher"""
    
    THEMES = [
        "business", "entertainment", "environment", "food", "general",
        "health", "politics", "science", "sports", "technology",
        "top", "world", "nation", "breaking-news", "regional", "opinion"
    ]
    
    def __init__(self):
        # Load pre-trained classifier or train custom model
        self.model = self.load_theme_model()
        self.vectorizer = TfidfVectorizer(
            max_features=10000,
            stop_words='english',
            ngram_range=(1, 2)
        )
    
    async def classify(self, text: str) -> ThemeResult:
        """Classify article into one of 16 themes"""
        
        # Preprocess text
        processed_text = self.preprocess_for_classification(text)
        
        # Vectorize
        text_vector = self.vectorizer.transform([processed_text])
        
        # Get predictions with probabilities
        probabilities = self.model.predict_proba(text_vector)[0]
        predicted_class = self.model.classes_[np.argmax(probabilities)]
        confidence = np.max(probabilities)
        
        # Get top 3 predictions for context
        top_3_indices = np.argsort(probabilities)[-3:][::-1]
        top_3_predictions = [
            (self.model.classes_[i], probabilities[i]) 
            for i in top_3_indices
        ]
        
        return ThemeResult(
            primary_theme=predicted_class,
            confidence=float(confidence),
            all_scores=dict(zip(self.model.classes_, probabilities)),
            top_3_predictions=top_3_predictions
        )
    
    def preprocess_for_classification(self, text: str) -> str:
        """Preprocess text for theme classification"""
        
        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)
        
        # Remove email addresses
        text = re.sub(r'\S+@\S+', '', text)
        
        # Normalize whitespace
        text = ' '.join(text.split())
        
        # Convert to lowercase
        text = text.lower()
        
        return text
```

### Link and Reference Analysis
```python
class LinkAnalysisEngine:
    """Extract and analyze links and references in articles"""
    
    async def analyze_article_links(self, article: ProcessedArticle) -> LinkAnalysis:
        """Comprehensive link analysis for article"""
        
        # Extract all URLs from content
        urls = self.extract_urls(article.text)
        
        # Classify link types
        classified_links = []
        for url in urls:
            link_info = await self.classify_link(url, article.url)
            classified_links.append(link_info)
        
        # Analyze outbound link patterns
        domains = [urlparse(link.url).netloc for link in classified_links]
        domain_counts = Counter(domains)
        
        # Extract social media mentions
        social_mentions = self.extract_social_mentions(article.text)
        
        # Extract referenced articles/sources
        cited_sources = await self.extract_cited_sources(article.text)
        
        return LinkAnalysis(
            total_links=len(classified_links),
            external_links=[l for l in classified_links if l.link_type == 'external'],
            internal_links=[l for l in classified_links if l.link_type == 'internal'],
            social_links=[l for l in classified_links if l.link_type == 'social'],
            most_linked_domains=domain_counts.most_common(10),
            social_mentions=social_mentions,
            cited_sources=cited_sources,
            link_density=len(classified_links) / len(article.text.split()) if article.text else 0
        )
    
    def extract_urls(self, text: str) -> List[str]:
        """Extract all URLs from article text"""
        
        url_pattern = r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?'
        urls = re.findall(url_pattern, text)
        
        # Clean and validate URLs
        valid_urls = []
        for url in urls:
            try:
                parsed = urlparse(url)
                if parsed.netloc and parsed.scheme in ['http', 'https']:
                    valid_urls.append(url)
            except:
                continue
        
        return valid_urls
    
    async def classify_link(self, url: str, base_url: str) -> LinkInfo:
        """Classify link type and extract metadata"""
        
        parsed_url = urlparse(url)
        base_domain = urlparse(base_url).netloc
        
        # Determine link type
        if parsed_url.netloc == base_domain:
            link_type = "internal"
        elif parsed_url.netloc in SOCIAL_MEDIA_DOMAINS:
            link_type = "social"
        else:
            link_type = "external"
        
        # Extract additional metadata
        try:
            # Get basic metadata from URL
            async with aiohttp.ClientSession() as session:
                async with session.head(url, timeout=5) as response:
                    return LinkInfo(
                        url=url,
                        link_type=link_type,
                        domain=parsed_url.netloc,
                        status_code=response.status,
                        content_type=response.headers.get('content-type', ''),
                        is_accessible=response.status == 200
                    )
        except:
            return LinkInfo(
                url=url,
                link_type=link_type,
                domain=parsed_url.netloc,
                is_accessible=False
            )

# Social media domains for classification
SOCIAL_MEDIA_DOMAINS = {
    'twitter.com', 'x.com', 'facebook.com', 'instagram.com',
    'linkedin.com', 'youtube.com', 'tiktok.com', 'reddit.com',
    'pinterest.com', 'snapchat.com', 'whatsapp.com'
}
```

## Advanced Topic Classification

### IPTC Media Topics Implementation
```python
class IPTCClassifier:
    """IPTC Media Topics taxonomy classifier (1,200+ categories)"""
    
    def __init__(self):
        self.iptc_taxonomy = self.load_iptc_taxonomy()
        self.classifier_model = self.load_iptc_model()
    
    async def classify(self, text: str) -> List[IPTCCategory]:
        """Classify text into IPTC Media Topics"""
        
        # Preprocess text
        processed_text = self.preprocess_text(text)
        
        # Generate embeddings
        text_embedding = await self.generate_text_embedding(processed_text)
        
        # Find similar categories using pre-computed category embeddings
        similar_categories = await self.find_similar_categories(text_embedding)
        
        # Apply threshold and confidence scoring
        classified_categories = []
        for category, similarity in similar_categories:
            if similarity >= 0.6:  # Confidence threshold
                classified_categories.append(IPTCCategory(
                    code=category.code,
                    name=category.name,
                    hierarchy_path=category.hierarchy_path,
                    confidence=float(similarity)
                ))
        
        return classified_categories
    
    def load_iptc_taxonomy(self) -> Dict[str, IPTCTaxonomyNode]:
        """Load IPTC Media Topics taxonomy"""
        
        # IPTC taxonomy structure (simplified example)
        taxonomy = {
            "01000000": IPTCTaxonomyNode(
                code="01000000",
                name="arts, culture and entertainment",
                parent=None,
                children=["01001000", "01002000", "01003000"]
            ),
            "01001000": IPTCTaxonomyNode(
                code="01001000", 
                name="archaeology",
                parent="01000000",
                hierarchy_path=["arts, culture and entertainment", "archaeology"]
            ),
            # ... Load complete taxonomy from IPTC standard
        }
        
        return taxonomy
    
    async def find_similar_categories(self, text_embedding: np.ndarray) -> List[Tuple[IPTCTaxonomyNode, float]]:
        """Find IPTC categories similar to text embedding"""
        
        # Load pre-computed category embeddings
        category_embeddings = await self.load_category_embeddings()
        
        # Calculate cosine similarity
        similarities = cosine_similarity(
            text_embedding.reshape(1, -1),
            category_embeddings
        )[0]
        
        # Get top matching categories
        top_indices = np.argsort(similarities)[-20:][::-1]  # Top 20
        
        matches = []
        for idx in top_indices:
            category = self.get_category_by_index(idx)
            similarity = similarities[idx]
            matches.append((category, similarity))
        
        return matches
```

### IAB Content Taxonomy
```python
class IABClassifier:
    """IAB Content Taxonomy classifier for advertising targeting"""
    
    IAB_CATEGORIES = {
        "Arts & Entertainment": ["Movies", "Music", "Television", "Theater"],
        "Automotive": ["Auto Parts", "Auto Repair", "Buying/Selling Cars"],
        "Business": ["Advertising", "Agriculture", "Biotech/Biomedical"],
        "Careers": ["Career Planning", "College", "Financial Aid"],
        "Education": ["7-12 Education", "Adult Education", "Art History"],
        "Family & Parenting": ["Adoption", "Babies & Toddlers", "Daycare/Pre School"],
        "Health & Fitness": ["A.D.D.", "AIDS/HIV", "Allergies"],
        "Food & Drink": ["American Cuisine", "Barbecues & Grilling", "Cajun/Creole"],
        "Hobbies & Interests": ["Art/Technology", "Arts & Crafts", "Beadwork"],
        "Home & Garden": ["Appliances", "Entertaining", "Environmental Safety"],
        "Law, Gov't & Politics": ["Commentary", "Government", "Legal Issues"],
        "News": ["International News", "National News", "Local News"],
        "Personal Finance": ["Beginning Investing", "Credit/Debt & Loans"],
        "Society": ["Dating", "Divorce Support", "Gay Life"],
        "Science": ["Astrology", "Biology", "Botany"],
        "Pets": ["Aquariums", "Birds", "Cats"],
        "Sports": ["Auto Racing", "Baseball", "Bicycling"],
        "Style & Fashion": ["Beauty", "Body Art", "Fashion"],
        "Technology & Computing": ["3-D Graphics", "Animation", "Antivirus Software"],
        "Travel": ["Adventure Travel", "Africa", "Air Travel"],
        "Real Estate": ["Apartments", "Architects", "Buying/Selling Homes"]
    }
    
    async def classify(self, text: str) -> List[IABCategory]:
        """Classify text into IAB categories"""
        
        # Use keyword-based classification with machine learning enhancement
        keyword_scores = await self.calculate_keyword_scores(text)
        ml_scores = await self.calculate_ml_scores(text)
        
        # Combine scores
        combined_scores = self.combine_classification_scores(keyword_scores, ml_scores)
        
        # Apply thresholds and return results
        categories = []
        for category, score in combined_scores.items():
            if score >= 0.3:  # Confidence threshold
                categories.append(IABCategory(
                    category=category,
                    subcategories=self.get_relevant_subcategories(category, text),
                    confidence=score
                ))
        
        return sorted(categories, key=lambda x: x.confidence, reverse=True)[:5]  # Top 5
```

## Content Enhancement Features

### Summary Generation
```python
class ContentSummarizer:
    """Generate article summaries and abstracts"""
    
    def __init__(self):
        self.extractive_summarizer = ExtractiveSummarizer()
        self.abstractive_summarizer = AbstractiveSummarizer()
    
    async def generate_summary(self, article: ProcessedArticle, 
                             summary_type: str = "extractive") -> ArticleSummary:
        """Generate article summary using specified method"""
        
        if summary_type == "extractive":
            summary = await self.extractive_summarizer.summarize(
                article.text, max_sentences=3
            )
        elif summary_type == "abstractive":
            summary = await self.abstractive_summarizer.summarize(
                article.text, max_length=200
            )
        else:
            # Hybrid approach
            extractive = await self.extractive_summarizer.summarize(article.text)
            abstractive = await self.abstractive_summarizer.summarize(article.text)
            summary = self.combine_summaries(extractive, abstractive)
        
        return ArticleSummary(
            text=summary,
            method=summary_type,
            word_count=len(summary.split()),
            compression_ratio=len(summary.split()) / len(article.text.split()),
            generated_at=datetime.now()
        )

class ExtractiveSummarizer:
    """Extract key sentences as summary"""
    
    async def summarize(self, text: str, max_sentences: int = 3) -> str:
        """Extract most important sentences"""
        
        sentences = sent_tokenize(text)
        if len(sentences) <= max_sentences:
            return text
        
        # Calculate sentence importance scores
        sentence_scores = []
        for i, sentence in enumerate(sentences):
            score = self.calculate_sentence_importance(sentence, text, i)
            sentence_scores.append((score, sentence))
        
        # Select top sentences
        top_sentences = sorted(sentence_scores, reverse=True)[:max_sentences]
        
        # Maintain original order
        selected_sentences = []
        for sentence in sentences:
            if any(sentence == sent[1] for sent in top_sentences):
                selected_sentences.append(sentence)
        
        return ' '.join(selected_sentences)
    
    def calculate_sentence_importance(self, sentence: str, full_text: str, position: int) -> float:
        """Calculate importance score for sentence"""
        
        score = 0.0
        
        # Position weight (earlier sentences often more important)
        total_sentences = len(sent_tokenize(full_text))
        position_weight = 1.0 - (position / total_sentences)
        score += position_weight * 0.3
        
        # Length weight (prefer medium-length sentences)
        word_count = len(sentence.split())
        if 10 <= word_count <= 30:
            score += 0.2
        
        # Keyword density
        important_words = self.extract_important_words(full_text)
        sentence_words = set(sentence.lower().split())
        keyword_overlap = len(sentence_words & important_words) / len(sentence_words)
        score += keyword_overlap * 0.5
        
        return score
```

### Journalist and Author Analysis
```python
class AuthorAnalyzer:
    """Analyze and enrich author information"""
    
    async def enrich_author_info(self, authors: List[str], source_domain: str) -> List[AuthorInfo]:
        """Enrich author information with additional metadata"""
        
        enriched_authors = []
        
        for author_name in authors:
            # Search for existing author in database
            existing_author = await self.find_existing_author(author_name, source_domain)
            
            if existing_author:
                author_info = existing_author
            else:
                # Create new author profile
                author_info = await self.create_author_profile(author_name, source_domain)
            
            # Update author statistics
            await self.update_author_stats(author_info.id)
            
            enriched_authors.append(author_info)
        
        return enriched_authors
    
    async def create_author_profile(self, name: str, source_domain: str) -> AuthorInfo:
        """Create comprehensive author profile"""
        
        # Extract author metadata
        name_parts = self.parse_author_name(name)
        
        # Search for social media profiles
        social_profiles = await self.find_social_profiles(name, source_domain)
        
        # Calculate author specialization
        specializations = await self.infer_specializations(name, source_domain)
        
        return AuthorInfo(
            full_name=name,
            first_name=name_parts.get('first'),
            last_name=name_parts.get('last'),
            source_domain=source_domain,
            social_profiles=social_profiles,
            specializations=specializations,
            article_count=0,  # Will be updated
            first_article_date=datetime.now(),
            last_article_date=datetime.now()
        )
    
    async def infer_specializations(self, author_name: str, source_domain: str) -> List[str]:
        """Infer author specializations from their articles"""
        
        # Get recent articles by this author
        recent_articles = await db.fetch("""
            SELECT title, content, theme 
            FROM articles 
            WHERE LOWER(author) = LOWER(%s) 
            AND source_id IN (SELECT id FROM sources WHERE domain = %s)
            ORDER BY published_date DESC 
            LIMIT 50
        """, author_name, source_domain)
        
        if not recent_articles:
            return []
        
        # Analyze topic distribution
        topic_counts = Counter()
        for article in recent_articles:
            if article['theme']:
                topic_counts[article['theme']] += 1
        
        # Extract specializations
        total_articles = len(recent_articles)
        specializations = []
        
        for topic, count in topic_counts.most_common():
            if count / total_articles >= 0.3:  # 30% threshold
                specializations.append(topic)
        
        return specializations[:3]  # Top 3 specializations
```

## Geographic Intelligence

### Advanced Location Resolution
```python
class AdvancedGeoProcessor:
    """Advanced geographic processing with context awareness"""
    
    async def extract_geographic_context(self, article: ProcessedArticle) -> GeographicContext:
        """Extract comprehensive geographic context"""
        
        # Extract explicit locations
        explicit_locations = await self.extract_explicit_locations(article)
        
        # Infer implicit geographic focus
        implicit_context = await self.infer_implicit_geography(article)
        
        # Analyze location importance and ranking
        ranked_locations = self.rank_locations_by_importance(
            explicit_locations, article.text
        )
        
        # Determine geographic scope
        scope = self.determine_geographic_scope(ranked_locations)
        
        return GeographicContext(
            primary_location=ranked_locations[0] if ranked_locations else None,
            all_locations=ranked_locations,
            implicit_geography=implicit_context,
            geographic_scope=scope,
            location_confidence=self.calculate_location_confidence(ranked_locations, article)
        )
    
    async def infer_implicit_geography(self, article: ProcessedArticle) -> ImplicitGeography:
        """Infer geography from source, language, and content patterns"""
        
        # Source-based inference
        source_location = await self.get_source_geographic_bias(article.source_id)
        
        # Language-based inference
        language_regions = self.get_language_regions(article.language)
        
        # Content pattern analysis
        currency_mentions = self.extract_currency_mentions(article.text)
        time_zone_indicators = self.extract_timezone_indicators(article.text)
        cultural_references = self.extract_cultural_references(article.text)
        
        return ImplicitGeography(
            source_bias=source_location,
            language_regions=language_regions,
            currency_regions=self.currencies_to_regions(currency_mentions),
            timezone_regions=self.timezones_to_regions(time_zone_indicators),
            cultural_indicators=cultural_references
        )
    
    def extract_currency_mentions(self, text: str) -> List[str]:
        """Extract currency symbols and names from text"""
        
        currency_patterns = {
            r'\$[\d,]+(?:\.\d{2})?': 'USD',
            r'€[\d,]+(?:\.\d{2})?': 'EUR',
            r'£[\d,]+(?:\.\d{2})?': 'GBP',
            r'¥[\d,]+': 'JPY',
            r'₹[\d,]+': 'INR',
            r'\b\d+\s*dollars?\b': 'USD',
            r'\b\d+\s*euros?\b': 'EUR',
            r'\b\d+\s*pounds?\b': 'GBP'
        }
        
        found_currencies = []
        for pattern, currency in currency_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                found_currencies.append(currency)
        
        return list(set(found_currencies))
```

## Real-Time Enrichment Pipeline

### Streaming Enrichment Processor
```python
class StreamingEnrichmentProcessor:
    """Process article enrichment in real-time streams"""
    
    def __init__(self):
        self.enrichment_queue = asyncio.Queue(maxsize=1000)
        self.batch_processor = BatchEnrichmentProcessor()
        self.workers = []
    
    async def start_enrichment_workers(self, num_workers: int = 10):
        """Start background workers for enrichment processing"""
        
        for i in range(num_workers):
            worker = asyncio.create_task(self.enrichment_worker(f"worker_{i}"))
            self.workers.append(worker)
        
        logger.info(f"Started {num_workers} enrichment workers")
    
    async def enrichment_worker(self, worker_id: str):
        """Background worker for processing enrichment queue"""
        
        while True:
            try:
                # Get batch of articles from queue
                batch = []
                while len(batch) < 20:  # Process in batches of 20
                    try:
                        article = await asyncio.wait_for(
                            self.enrichment_queue.get(), timeout=5.0
                        )
                        batch.append(article)
                    except asyncio.TimeoutError:
                        break  # Process current batch
                
                if batch:
                    # Process batch
                    enriched_articles = await self.batch_processor.enrich_batch(batch)
                    
                    # Store enriched data
                    await self.store_enriched_batch(enriched_articles)
                    
                    logger.info(f"{worker_id} processed batch of {len(batch)} articles")
            
            except Exception as e:
                logger.error(f"Enrichment worker {worker_id} error: {e}")
                await asyncio.sleep(1)  # Brief pause before retrying
    
    async def enqueue_article(self, article: ProcessedArticle):
        """Add article to enrichment queue"""
        try:
            await asyncio.wait_for(
                self.enrichment_queue.put(article), timeout=1.0
            )
        except asyncio.TimeoutError:
            logger.warning("Enrichment queue full, dropping article")
```

## Research Requirements

**Authority Scoring Systems:**
- Study domain authority calculation methodologies
- Research news source credibility assessment frameworks
- Investigate social signals for source ranking
- Study academic research on news source reliability

**Geographic Intelligence:**
- Research named entity recognition for geographic entities
- Study gazetteer databases and location resolution
- Investigate geographic bias detection in news content
- Research multi-language location extraction

**Topic Classification:**
- Study IPTC Media Topics taxonomy implementation
- Research hierarchical text classification approaches
- Investigate zero-shot classification for new topics
- Study multi-label classification optimization

**Link Analysis:**
- Research web graph analysis for news articles
- Study citation network analysis in journalism
- Investigate link spam detection
- Research social media mention extraction

## Performance Optimization

### Batch Enrichment Processing
```python
class BatchEnrichmentOptimizer:
    """Optimize enrichment processing for high throughput"""
    
    async def optimize_batch_processing(self, articles: List[ProcessedArticle]) -> List[EnrichedArticle]:
        """Optimized batch processing with parallel execution"""
        
        # Group articles by language for model efficiency
        language_groups = defaultdict(list)
        for article in articles:
            language_groups[article.language].append(article)
        
        enriched_articles = []
        
        # Process each language group in parallel
        language_tasks = []
        for language, lang_articles in language_groups.items():
            task = asyncio.create_task(
                self.process_language_batch(language, lang_articles)
            )
            language_tasks.append(task)
        
        # Wait for all language groups to complete
        language_results = await asyncio.gather(*language_tasks)
        
        # Flatten results
        for result_batch in language_results:
            enriched_articles.extend(result_batch)
        
        return enriched_articles
    
    async def process_language_batch(self, language: str, 
                                   articles: List[ProcessedArticle]) -> List[EnrichedArticle]:
        """Process batch of articles in same language"""
        
        # Load language-specific models
        models = await self.load_language_models(language)
        
        # Batch process all enrichment steps
        enrichment_tasks = [
            self.batch_topic_classification(articles, models),
            self.batch_geographic_extraction(articles, models),
            self.batch_link_analysis(articles),
            self.batch_author_analysis(articles)
        ]
        
        topic_results, geo_results, link_results, author_results = await asyncio.gather(*enrichment_tasks)
        
        # Combine results
        enriched = []
        for i, article in enumerate(articles):
            enriched_article = EnrichedArticle(
                **article.dict(),
                topics=topic_results[i],
                geographic_info=geo_results[i],
                link_analysis=link_results[i],
                author_info=author_results[i],
                enrichment_timestamp=datetime.now()
            )
            enriched.append(enriched_article)
        
        return enriched
```

## Testing and Validation

Store test data in `data/` directory:
- `data/enrichment_tests/` - Articles with known enrichment results
- `data/geographic_samples/` - Multi-location article examples
- `data/topic_classification/` - Pre-labeled articles for validation
- `data/authority_benchmarks/` - Source authority test cases
- `data/link_analysis_samples/` - Articles with various link patterns

### Quality Assurance Framework
```python
class EnrichmentQualityAssurance:
    """Validate enrichment quality and accuracy"""
    
    async def validate_enrichment_quality(self, enriched_article: EnrichedArticle) -> QualityReport:
        """Comprehensive quality validation"""
        
        issues = []
        confidence_score = 100.0
        
        # Validate topic classification
        if not enriched_article.topics or not enriched_article.topics.theme:
            issues.append("Missing theme classification")
            confidence_score -= 20
        
        # Validate geographic information
        if enriched_article.geographic_info.primary_location:
            geo_confidence = enriched_article.geographic_info.location_confidence
            if geo_confidence < 0.7:
                issues.append(f"Low geographic confidence: {geo_confidence:.2f}")
                confidence_score -= 10
        
        # Validate author information
        if enriched_article.author_info:
            for author in enriched_article.author_info:
                if not self.validate_author_name(author.full_name):
                    issues.append(f"Invalid author name: {author.full_name}")
                    confidence_score -= 5
        
        return QualityReport(
            overall_confidence=max(confidence_score, 0),
            validation_issues=issues,
            is_acceptable=confidence_score >= 70
        )
```

This enrichment system provides comprehensive metadata enhancement while maintaining high-performance processing capabilities for real-time news ingestion.