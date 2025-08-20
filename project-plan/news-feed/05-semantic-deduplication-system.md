# Semantic Deduplication System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: Identify duplicates in 50 articles → rapid validation → iterate
**CTO Focus**: Local similarity → file-based dedup → graph-based production
**Data Engineer Focus**: Graph relationships for duplicate clusters in Neo4j
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL similarity analysis - no MinHash/LSH

## Overview
Development-ready deduplication system using Claude Sonnet 4 for intelligent content similarity analysis, starting with local processing and evolving to graph-based duplicate detection.

## LLM-First Deduplication Architecture

### Deduplication Pipeline (Claude Sonnet 4)
```
Article Content → Claude Similarity Analysis → Duplicate Clusters → Graph Relationships
```

### LLM Semantic Deduplication Engine
```python
from anthropic import Anthropic

class LLMDeduplicationEngine:
    """Claude Sonnet 4 for ALL similarity detection - NO traditional algorithms"""
    
    def __init__(self):
        self.claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    async def analyze_content_similarity(self, target_article: dict, candidate_articles: List[dict]) -> dict:
        """LLM-powered semantic similarity analysis"""
        prompt = f"""
        Analyze content similarity for deduplication:
        
        Target Article:
        Title: {target_article['title']}
        Content: {target_article['content'][:3000]}
        Source: {target_article['source']}
        Published: {target_article['published_date']}
        
        Candidate Articles for Comparison:
        {json.dumps([{
            'title': a['title'], 
            'content': a['content'][:1000],
            'source': a['source'],
            'published_date': a['published_date']
        } for a in candidate_articles], indent=2)}
        
        For each candidate, analyze:
        1. Content Similarity:
        - semantic_similarity: content meaning similarity (0-100)
        - title_similarity: title similarity (0-100)
        - factual_overlap: shared facts and information (0-100)
        
        2. Duplicate Classification:
        - is_duplicate: true/false
        - duplicate_type: exact, near_duplicate, same_story, related
        - confidence: confidence in duplicate classification (0-100)
        
        3. Authority Decision:
        - preferred_version: which article is better quality
        - authority_reasoning: why one is preferred over another
        - source_credibility: relative source authority
        
        4. Relationship Type:
        - relationship: duplicate, update, follow_up, related
        - cluster_recommendation: should these be grouped together
        
        Return JSON with similarity analysis for each candidate.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=3000
        )
        return json.loads(response.content[0].text)
    
    async def build_duplicate_clusters(self, articles: List[dict]) -> dict:
        """LLM builds intelligent duplicate clusters"""
        prompt = f"""
        Build duplicate clusters from these articles:
        {json.dumps([{
            'id': a['id'],
            'title': a['title'],
            'content': a['content'][:1000],
            'source': a['source'],
            'published_date': a['published_date']
        } for a in articles], indent=2)}
        
        Create intelligent clusters:
        - exact_duplicates: identical or near-identical content
        - story_clusters: same story from different sources
        - update_chains: original story → updates → follow-ups
        - topic_clusters: different stories on same topic
        
        For each cluster:
        - cluster_id: unique identifier
        - cluster_type: duplicate, story, update_chain, topic
        - primary_article: best quality article in cluster
        - authority_ranking: rank articles by quality/authority
        - relationship_graph: how articles connect to each other
        
        Return JSON with cluster analysis and recommendations.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=4000
        )
        return json.loads(response.content[0].text)
        shingles = set()
        
        for i in range(len(words) - 2):
            shingle = ' '.join(words[i:i+3])
            shingles.add(shingle)
        
        return shingles
    
    async def create_minhash(self, article: ProcessedArticle) -> MinHash:
        """Create MinHash signature for article"""
        
        # Combine title and content for hashing
        combined_text = f"{article.title} {article.text}"
        shingles = self.preprocess_text(combined_text)
        
        # Create MinHash
        minhash = MinHash(num_perm=self.num_perm)
        for shingle in shingles:
            minhash.update(shingle.encode('utf8'))
        
        return minhash
    
    async def find_duplicates(self, article: ProcessedArticle) -> List[DuplicateMatch]:
        """Find potential duplicates using LSH"""
        
        # Create MinHash for new article
        article_hash = await self.create_minhash(article)
        
        # Query LSH for similar articles
        similar_keys = self.lsh.query(article_hash)
        
        duplicates = []
        for key in similar_keys:
            stored_hash = self.article_hashes[key]
            similarity = article_hash.jaccard(stored_hash)
            
            if similarity >= self.threshold:
                duplicates.append(DuplicateMatch(
                    article_id=key,
                    similarity_score=similarity,
                    method="minhash"
                ))
        
        return duplicates
    
    async def add_to_index(self, article_id: int, minhash: MinHash):
        """Add article hash to LSH index"""
        self.lsh.insert(article_id, minhash)
        self.article_hashes[article_id] = minhash
```

### Semantic Similarity Detection
```python
class SemanticDeduplicator:
    """Transformer-based semantic similarity detection"""
    
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.similarity_threshold = 0.85
        self.vector_store = FAISSVectorStore()
    
    async def generate_embedding(self, article: ProcessedArticle) -> np.ndarray:
        """Generate semantic embedding for article"""
        
        # Combine title and first paragraph for embedding
        text_for_embedding = article.title
        if article.text:
            # Take first 500 words for embedding
            first_words = ' '.join(article.text.split()[:500])
            text_for_embedding += f" {first_words}"
        
        # Generate embedding
        embedding = self.model.encode([text_for_embedding])
        return embedding[0]
    
    async def find_semantic_duplicates(self, article: ProcessedArticle) -> List[SemanticMatch]:
        """Find semantically similar articles"""
        
        # Generate embedding for new article
        query_embedding = await self.generate_embedding(article)
        
        # Search vector store for similar articles (last 7 days only)
        cutoff_date = datetime.now() - timedelta(days=7)
        
        # Query FAISS index
        similarities, indices = self.vector_store.search(
            query_embedding.reshape(1, -1),
            k=50  # Top 50 similar articles
        )
        
        matches = []
        for similarity, idx in zip(similarities[0], indices[0]):
            if similarity >= self.similarity_threshold:
                stored_article = await self.vector_store.get_article_by_index(idx)
                
                # Check if within date range
                if stored_article.published_date >= cutoff_date:
                    matches.append(SemanticMatch(
                        article_id=stored_article.id,
                        similarity_score=float(similarity),
                        method="semantic_embedding"
                    ))
        
        return matches
    
    async def add_to_vector_store(self, article: ProcessedArticle, embedding: np.ndarray):
        """Add article embedding to vector store"""
        
        await self.vector_store.add_vector(
            vector=embedding,
            article_id=article.id,
            metadata={
                "published_date": article.published_date.isoformat(),
                "source_id": article.source_id,
                "title": article.title[:100]  # Truncated for storage
            }
        )
```

### Authority-Based Canonical Selection
```python
class AuthorityScorer:
    """Determine canonical article when duplicates are found"""
    
    def __init__(self):
        self.source_rankings = {}  # Loaded from database
    
    async def select_canonical_article(self, duplicate_group: List[ProcessedArticle]) -> ProcessedArticle:
        """Select the canonical article from duplicate group"""
        
        scored_articles = []
        
        for article in duplicate_group:
            score = await self.calculate_authority_score(article)
            scored_articles.append((score, article))
        
        # Return highest scoring article
        return max(scored_articles, key=lambda x: x[0])[1]
    
    async def calculate_authority_score(self, article: ProcessedArticle) -> float:
        """Calculate authority score for article selection"""
        
        score = 0.0
        
        # Source authority (50% weight)
        source_rank = await self.get_source_rank(article.source_id)
        source_score = max(0, 100 - source_rank) / 100
        score += source_score * 0.5
        
        # Content completeness (20% weight)
        completeness = self.calculate_content_completeness(article)
        score += completeness * 0.2
        
        # Publication timing (15% weight) - earlier is better for breaking news
        timing_score = self.calculate_timing_score(article.published_date)
        score += timing_score * 0.15
        
        # Content quality (15% weight)
        quality_score = self.calculate_content_quality(article)
        score += quality_score * 0.15
        
        return score
    
    def calculate_content_completeness(self, article: ProcessedArticle) -> float:
        """Score content completeness"""
        score = 0.0
        
        # Has full content
        if article.text and len(article.text) > 200:
            score += 0.4
        
        # Has author information
        if article.authors:
            score += 0.2
        
        # Has images
        if article.images:
            score += 0.2
        
        # Has metadata
        if article.meta_description:
            score += 0.1
        
        # Has proper date
        if article.published_date:
            score += 0.1
        
        return score
```

## SimHash Implementation

### Fast Near-Duplicate Detection
```python
class SimHashDeduplicator:
    """SimHash for fast near-duplicate detection"""
    
    def __init__(self, distance_threshold: int = 3):
        self.distance_threshold = distance_threshold
        self.simhash_index = {}  # In production, use persistent storage
    
    def extract_features(self, text: str) -> List[str]:
        """Extract features for SimHash calculation"""
        
        # Clean text
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        features = []
        
        # 1-grams
        features.extend(words)
        
        # 2-grams
        for i in range(len(words) - 1):
            features.append(f"{words[i]}_{words[i+1]}")
        
        # 3-grams for longer texts
        if len(words) > 100:
            for i in range(len(words) - 2):
                features.append(f"{words[i]}_{words[i+1]}_{words[i+2]}")
        
        return features
    
    def calculate_simhash(self, article: ProcessedArticle) -> int:
        """Calculate SimHash for article"""
        
        # Combine title and content
        combined_text = f"{article.title} {article.text}"
        features = self.extract_features(combined_text)
        
        # Calculate SimHash
        simhash_obj = Simhash(features)
        return simhash_obj.value
    
    async def find_near_duplicates(self, article: ProcessedArticle) -> List[DuplicateMatch]:
        """Find near-duplicates using SimHash distance"""
        
        article_simhash = self.calculate_simhash(article)
        duplicates = []
        
        # Check against recent articles (last 7 days)
        cutoff_date = datetime.now() - timedelta(days=7)
        
        for stored_id, stored_hash in self.simhash_index.items():
            # Calculate Hamming distance
            distance = bin(article_simhash ^ stored_hash).count('1')
            
            if distance <= self.distance_threshold:
                # Verify it's within time window
                stored_article = await self.get_article_metadata(stored_id)
                if stored_article.published_date >= cutoff_date:
                    similarity = 1.0 - (distance / 64.0)  # 64-bit hash
                    duplicates.append(DuplicateMatch(
                        article_id=stored_id,
                        similarity_score=similarity,
                        method="simhash",
                        distance=distance
                    ))
        
        return duplicates
```

## Parent-Child Relationship Management

### Duplicate Relationship Tracking
```python
class DuplicateRelationshipManager:
    """Manage parent-child relationships between duplicate articles"""
    
    async def establish_relationships(self, duplicate_group: List[ProcessedArticle]):
        """Establish parent-child relationships in duplicate group"""
        
        # Select canonical (parent) article
        parent_article = await self.authority_scorer.select_canonical_article(duplicate_group)
        
        # Mark others as children
        for article in duplicate_group:
            if article.id != parent_article.id:
                await self.create_parent_child_relationship(
                    parent_id=parent_article.id,
                    child_id=article.id,
                    relationship_type="duplicate",
                    similarity_score=await self.calculate_similarity(parent_article, article)
                )
        
        # Update cluster assignment
        cluster_id = f"cluster_{parent_article.id}_{int(time.time())}"
        await self.assign_cluster(duplicate_group, cluster_id)
    
    async def create_parent_child_relationship(self, parent_id: int, child_id: int, 
                                            relationship_type: str, similarity_score: float):
        """Store parent-child relationship in database"""
        
        await db.execute("""
            INSERT INTO article_relationships 
            (parent_article_id, child_article_id, relationship_type, similarity_score, created_at)
            VALUES (%s, %s, %s, %s, NOW())
            ON CONFLICT (parent_article_id, child_article_id) 
            DO UPDATE SET 
                similarity_score = EXCLUDED.similarity_score,
                updated_at = NOW()
        """, parent_id, child_id, relationship_type, similarity_score)
        
        # Update child article to reference parent
        await db.execute("""
            UPDATE articles 
            SET parent_article_id = %s, 
                cluster_id = (SELECT cluster_id FROM articles WHERE id = %s)
            WHERE id = %s
        """, parent_id, parent_id, child_id)
```

### Real-Time Deduplication Pipeline
```python
class RealTimeDeduplicator:
    """Process new articles for duplicates in real-time"""
    
    def __init__(self):
        self.minhash_dedup = MinHashDeduplicator()
        self.semantic_dedup = SemanticDeduplicator()
        self.simhash_dedup = SimHashDeduplicator()
        self.relationship_manager = DuplicateRelationshipManager()
    
    async def process_new_article(self, article: ProcessedArticle) -> DeduplicationResult:
        """Complete deduplication workflow for new article"""
        
        logger.info(f"Starting deduplication for article {article.id}")
        
        # Level 1: Fast SimHash check
        simhash_duplicates = await self.simhash_dedup.find_near_duplicates(article)
        
        if simhash_duplicates:
            logger.info(f"Found {len(simhash_duplicates)} SimHash duplicates")
            
            # Verify with semantic similarity
            semantic_duplicates = await self.semantic_dedup.find_semantic_duplicates(article)
            
            # Find intersection of both methods
            confirmed_duplicates = self.intersect_duplicate_lists(
                simhash_duplicates, semantic_duplicates
            )
            
            if confirmed_duplicates:
                # Establish relationships
                all_articles = [article] + await self.fetch_articles(
                    [d.article_id for d in confirmed_duplicates]
                )
                
                await self.relationship_manager.establish_relationships(all_articles)
                
                return DeduplicationResult(
                    is_duplicate=True,
                    canonical_article_id=await self.get_canonical_id(all_articles),
                    duplicate_count=len(confirmed_duplicates),
                    similarity_scores=[d.similarity_score for d in confirmed_duplicates]
                )
        
        # Level 2: MinHash check for higher precision
        minhash_duplicates = await self.minhash_dedup.find_duplicates(article)
        
        if minhash_duplicates:
            # High confidence duplicates found
            await self.handle_high_confidence_duplicates(article, minhash_duplicates)
            
            return DeduplicationResult(
                is_duplicate=True,
                canonical_article_id=minhash_duplicates[0].article_id,
                duplicate_count=len(minhash_duplicates),
                method="minhash"
            )
        
        # No duplicates found - add to indexes
        await self.add_to_dedup_indexes(article)
        
        return DeduplicationResult(is_duplicate=False)
    
    async def add_to_dedup_indexes(self, article: ProcessedArticle):
        """Add article to all deduplication indexes"""
        
        # Add to MinHash LSH
        minhash = await self.minhash_dedup.create_minhash(article)
        await self.minhash_dedup.add_to_index(article.id, minhash)
        
        # Add to SimHash index
        simhash = self.simhash_dedup.calculate_simhash(article)
        self.simhash_dedup.simhash_index[article.id] = simhash
        
        # Add to semantic vector store
        embedding = await self.semantic_dedup.generate_embedding(article)
        await self.semantic_dedup.add_to_vector_store(article, embedding)
```

## Advanced Similarity Metrics

### Multi-Modal Similarity Calculation
```python
class SimilarityCalculator:
    """Calculate comprehensive similarity between articles"""
    
    async def calculate_comprehensive_similarity(self, article1: ProcessedArticle, 
                                               article2: ProcessedArticle) -> SimilarityScore:
        """Calculate multi-dimensional similarity score"""
        
        # Title similarity (30% weight)
        title_sim = self.calculate_text_similarity(article1.title, article2.title)
        
        # Content similarity (40% weight)
        content_sim = self.calculate_text_similarity(
            article1.text[:2000],  # First 2000 chars
            article2.text[:2000]
        )
        
        # Temporal similarity (10% weight)
        time_diff = abs((article1.published_date - article2.published_date).total_seconds())
        temporal_sim = max(0, 1 - (time_diff / 86400))  # 1 day = 0 similarity
        
        # Author similarity (10% weight)
        author_sim = self.calculate_author_similarity(article1.authors, article2.authors)
        
        # Source similarity (10% weight)
        source_sim = 1.0 if article1.source_id == article2.source_id else 0.0
        
        # Weighted combination
        overall_similarity = (
            title_sim * 0.3 +
            content_sim * 0.4 +
            temporal_sim * 0.1 +
            author_sim * 0.1 +
            source_sim * 0.1
        )
        
        return SimilarityScore(
            overall=overall_similarity,
            title=title_sim,
            content=content_sim,
            temporal=temporal_sim,
            author=author_sim,
            source=source_sim
        )
    
    def calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using multiple metrics"""
        
        # Jaccard similarity on words
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        jaccard = len(words1 & words2) / len(words1 | words2) if words1 | words2 else 0
        
        # Cosine similarity on TF-IDF vectors
        vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        try:
            tfidf_matrix = vectorizer.fit_transform([text1, text2])
            cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        except:
            cosine_sim = 0
        
        # Fuzzy string matching
        fuzzy_ratio = fuzz.ratio(text1, text2) / 100.0
        
        # Weighted combination
        return (jaccard * 0.4 + cosine_sim * 0.4 + fuzzy_ratio * 0.2)
```

## Sliding Window Management

### Time-Based Index Management
```python
class SlidingWindowManager:
    """Manage 7-day sliding window for deduplication"""
    
    def __init__(self):
        self.window_size_days = 7
        self.cleanup_interval = 3600  # 1 hour
    
    async def cleanup_expired_entries(self):
        """Remove entries older than sliding window"""
        
        cutoff_date = datetime.now() - timedelta(days=self.window_size_days)
        
        # Clean MinHash LSH index
        expired_articles = await db.fetch("""
            SELECT id FROM articles 
            WHERE published_date < %s 
            AND id IN (SELECT UNNEST(array_agg(id)) FROM minhash_index)
        """, cutoff_date)
        
        for article_id in expired_articles:
            if article_id in self.minhash_dedup.article_hashes:
                self.minhash_dedup.lsh.remove(article_id)
                del self.minhash_dedup.article_hashes[article_id]
        
        # Clean SimHash index
        for article_id in list(self.simhash_dedup.simhash_index.keys()):
            article_date = await self.get_article_date(article_id)
            if article_date < cutoff_date:
                del self.simhash_dedup.simhash_index[article_id]
        
        # Clean vector store
        await self.semantic_dedup.vector_store.remove_old_vectors(cutoff_date)
        
        logger.info(f"Cleaned deduplication indexes for articles before {cutoff_date}")
    
    async def schedule_cleanup_task(self):
        """Schedule periodic cleanup of sliding window"""
        while True:
            try:
                await self.cleanup_expired_entries()
                await asyncio.sleep(self.cleanup_interval)
            except Exception as e:
                logger.error(f"Cleanup task failed: {e}")
                await asyncio.sleep(300)  # Retry in 5 minutes
```

## Performance Optimization

### Batch Deduplication Processing
```python
class BatchDeduplicationProcessor:
    """Process multiple articles efficiently in batches"""
    
    async def batch_deduplicate(self, articles: List[ProcessedArticle]) -> List[DeduplicationResult]:
        """Process batch of articles for duplicates"""
        
        results = []
        
        # Generate all embeddings in batch
        embeddings = await self.generate_batch_embeddings(articles)
        
        # Create all MinHashes in batch
        minhashes = await self.generate_batch_minhashes(articles)
        
        # Process each article
        for i, article in enumerate(articles):
            try:
                # Use pre-computed embeddings and hashes
                result = await self.deduplicate_with_precomputed(
                    article, embeddings[i], minhashes[i]
                )
                results.append(result)
                
                # Add to indexes if not duplicate
                if not result.is_duplicate:
                    await self.add_to_indexes_batch(article, embeddings[i], minhashes[i])
                    
            except Exception as e:
                logger.error(f"Batch deduplication failed for article {article.id}: {e}")
                results.append(DeduplicationResult(
                    is_duplicate=False,
                    error=str(e)
                ))
        
        return results
    
    async def generate_batch_embeddings(self, articles: List[ProcessedArticle]) -> List[np.ndarray]:
        """Generate embeddings for batch of articles"""
        
        texts = []
        for article in articles:
            text = article.title
            if article.text:
                text += f" {' '.join(article.text.split()[:500])}"
            texts.append(text)
        
        # Batch encode all texts
        embeddings = self.semantic_dedup.model.encode(texts)
        return embeddings
```

## Monitoring and Analytics

### Deduplication Metrics
```python
async def collect_deduplication_metrics() -> DeduplicationMetrics:
    """Collect metrics on deduplication performance"""
    
    # Duplicate detection rates
    total_articles = await db.scalar("SELECT COUNT(*) FROM articles WHERE created_at >= NOW() - INTERVAL '24 hours'")
    duplicate_articles = await db.scalar("SELECT COUNT(*) FROM articles WHERE parent_article_id IS NOT NULL AND created_at >= NOW() - INTERVAL '24 hours'")
    
    # Similarity distribution
    similarity_distribution = await db.fetch("""
        SELECT 
            CASE 
                WHEN similarity_score >= 0.95 THEN 'very_high'
                WHEN similarity_score >= 0.85 THEN 'high'
                WHEN similarity_score >= 0.75 THEN 'medium'
                ELSE 'low'
            END as similarity_range,
            COUNT(*) as count
        FROM article_relationships 
        WHERE created_at >= NOW() - INTERVAL '24 hours'
        GROUP BY similarity_range
    """)
    
    # Performance metrics
    avg_processing_time = await get_avg_dedup_processing_time()
    
    return DeduplicationMetrics(
        total_articles_processed=total_articles,
        duplicates_found=duplicate_articles,
        duplicate_rate=duplicate_articles / total_articles if total_articles > 0 else 0,
        similarity_distribution=dict(similarity_distribution),
        avg_processing_time_ms=avg_processing_time
    )
```

## Research Requirements

**Duplicate Detection Algorithms:**
- Study locality-sensitive hashing (LSH) optimization techniques
- Research neural duplicate detection models
- Investigate cross-lingual duplicate detection methods
- Study real-time duplicate detection at scale

**Similarity Metrics:**
- Research semantic similarity beyond embeddings
- Study domain-specific similarity measures for news
- Investigate temporal decay in similarity scoring
- Research multi-modal similarity (text + images)

**Performance Optimization:**
- Study distributed deduplication algorithms
- Research memory-efficient similarity search
- Investigate streaming deduplication approaches
- Study approximation algorithms for large-scale similarity

## Testing and Validation

### Test Data Requirements
Store in `data/` directory:
- `data/duplicate_sets/` - Known duplicate article groups
- `data/near_duplicates/` - Articles with varying similarity levels
- `data/edge_cases/` - Challenging deduplication scenarios
- `data/performance_benchmarks/` - Large datasets for performance testing

### Validation Metrics
```python
class DeduplicationValidator:
    """Validate deduplication algorithm performance"""
    
    async def run_validation_suite(self) -> ValidationReport:
        """Run comprehensive validation tests"""
        
        # Load test data
        test_cases = await self.load_test_cases()
        
        results = {
            "precision": 0,
            "recall": 0,
            "f1_score": 0,
            "processing_time": 0
        }
        
        true_positives = 0
        false_positives = 0
        false_negatives = 0
        
        start_time = time.time()
        
        for test_case in test_cases:
            predicted = await self.real_time_dedup.process_new_article(test_case.article)
            actual = test_case.expected_result
            
            if predicted.is_duplicate and actual.is_duplicate:
                true_positives += 1
            elif predicted.is_duplicate and not actual.is_duplicate:
                false_positives += 1
            elif not predicted.is_duplicate and actual.is_duplicate:
                false_negatives += 1
        
        # Calculate metrics
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        processing_time = (time.time() - start_time) / len(test_cases)
        
        return ValidationReport(
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            avg_processing_time_ms=processing_time * 1000,
            test_cases_count=len(test_cases)
        )
```

## Configuration and Tuning

### Deduplication Settings
```python
class DeduplicationConfig:
    """Configuration for deduplication algorithms"""
    
    # MinHash settings
    MINHASH_NUM_PERM = 128
    MINHASH_THRESHOLD = 0.85
    
    # SimHash settings
    SIMHASH_DISTANCE_THRESHOLD = 3
    
    # Semantic similarity settings
    SEMANTIC_THRESHOLD = 0.85
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"
    
    # Sliding window settings
    WINDOW_SIZE_DAYS = 7
    CLEANUP_INTERVAL_SECONDS = 3600
    
    # Performance settings
    BATCH_SIZE = 100
    MAX_CONCURRENT_PROCESSING = 50
    
    # Quality thresholds
    MIN_CONTENT_LENGTH = 100
    MAX_CONTENT_LENGTH = 100000
    MIN_TITLE_LENGTH = 10
```

This deduplication system provides enterprise-grade accuracy while maintaining real-time processing capabilities for high-volume news ingestion.