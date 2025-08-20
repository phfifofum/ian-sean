# RESTful API Endpoints - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: 5 core endpoints → rapid user feedback → iterate with features
**CTO Focus**: Local FastAPI → file-based responses → Neo4j graph queries → cloud APIs
**Data Engineer Focus**: Graph RAG endpoints for intelligent news relationships
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL query interpretation and response enhancement

## Overview
Development-ready REST API starting with local endpoints and file-based responses, designed for rapid iteration and intelligent query understanding through LLM-first architecture.

## Local-First API Architecture

### Service Abstraction Pattern
```python
# Abstract interface for API data transitions
class APIDataService:
    """Abstraction: Local files → SQLite → Neo4j → cloud"""
    async def search_articles(self, query: dict) -> dict
    async def get_article(self, article_id: str) -> dict
    async def get_sources(self, filters: dict) -> List[dict]

# Local development implementation
class LocalAPIService(APIDataService):
    """File system + SQLite for local development"""
    def __init__(self, data_path: str = "./data")

# Production implementation
class GraphAPIService(APIDataService):
    """Neo4j graph + Claude for production"""
    def __init__(self, neo4j_uri: str, claude_api_key: str)
```

### LLM-Enhanced API (Claude Sonnet 4)
```python
from fastapi import FastAPI, Depends
from anthropic import Anthropic

class LLMEnhancedNewsAPI:
    """Claude Sonnet 4 for ALL query processing and response enhancement"""
    
    def __init__(self):
        self.app = FastAPI(
            title="News Intelligence API - Development",
            description="LLM-first news API with Graph RAG",
            version="0.1.0"
        )
        self.claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.data_service = LocalAPIService()
        
        self.setup_routes()
    
    async def intelligent_query_processing(self, user_query: str) -> dict:
        """Claude interprets user queries and builds search strategy"""
        prompt = f"""
        Process this news search query:
        User Query: "{user_query}"
        
        Convert to structured search parameters:
        - search_intent: what the user is looking for
        - key_terms: important search terms
        - entity_filters: people, organizations, places mentioned
        - time_range: any temporal constraints
        - source_preferences: source quality or bias preferences
        - content_type: news, opinion, analysis, breaking
        - graph_query_strategy: how to use Neo4j relationships
        
        Return JSON with search parameters and strategy.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)
        
    def setup_middleware(self):
        """Configure API middleware"""
        
        # CORS configuration
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Configure based on requirements
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["*"],
        )
        
        # Compression
        self.app.add_middleware(GZipMiddleware, minimum_size=1000)
        
        # Custom middleware
        self.app.middleware("http")(self.logging_middleware)
        self.app.middleware("http")(self.error_handling_middleware)
    
    async def logging_middleware(self, request: Request, call_next):
        """Log all API requests"""
        start_time = time.time()
        
        # Extract request info
        request_info = {
            "method": request.method,
            "url": str(request.url),
            "user_agent": request.headers.get("user-agent"),
            "api_key": request.headers.get("x-api-token", "")[:10] + "..." if request.headers.get("x-api-token") else None
        }
        
        # Process request
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        
        logger.info(f"API Request: {request_info['method']} {request_info['url']} - "
                   f"Status: {response.status_code} - Time: {process_time:.3f}s")
        
        response.headers["X-Process-Time"] = str(process_time)
        return response
```

## Main Search Endpoints

### Primary Search API
```python
@app.get("/api/v1/search", response_model=SearchResponse)
async def search_articles(
    # Query parameters
    q: str = Query(..., description="Search query with boolean operators"),
    lang: Optional[str] = Query(None, description="Language filter (ISO 639-1)"),
    countries: Optional[str] = Query(None, description="Country filter (comma-separated ISO codes)"),
    sources: Optional[str] = Query(None, description="Source domains (comma-separated)"),
    
    # Date filtering
    from_date: Optional[datetime] = Query(None, description="Start date (ISO format)"),
    to_date: Optional[datetime] = Query(None, description="End date (ISO format)"),
    published_date_precision: Optional[str] = Query(None, enum=["full", "day", "month"]),
    
    # Content filtering
    theme: Optional[str] = Query(None, description="Article theme"),
    author: Optional[str] = Query(None, description="Author name"),
    is_headline: Optional[bool] = Query(None, description="Headline articles only"),
    is_opinion: Optional[bool] = Query(None, description="Opinion articles only"),
    is_paid_content: Optional[bool] = Query(None, description="Paid content only"),
    
    # Advanced filtering
    entities: Optional[str] = Query(None, description="Named entities (JSON format)"),
    sentiment_min: Optional[float] = Query(None, ge=-1.0, le=1.0, description="Minimum sentiment"),
    sentiment_max: Optional[float] = Query(None, ge=-1.0, le=1.0, description="Maximum sentiment"),
    word_count_min: Optional[int] = Query(None, ge=0, description="Minimum word count"),
    word_count_max: Optional[int] = Query(None, description="Maximum word count"),
    
    # Search configuration
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(100, ge=1, le=1000, description="Results per page"),
    sort_by: str = Query("relevancy", enum=["relevancy", "date", "rank"]),
    search_in: Optional[str] = Query(None, enum=["title", "content", "title_content"]),
    
    # Response configuration
    include_similar_articles: bool = Query(False, description="Include similar articles"),
    include_clusters: bool = Query(False, description="Include cluster information"),
    
    # Authentication
    api_key: str = Depends(get_api_key)
) -> SearchResponse:
    """
    Main search endpoint supporting all NewsCatcher functionality
    
    Search for news articles using advanced query syntax:
    - Boolean operators: AI AND technology OR "machine learning"
    - Field-specific: title:"breaking news" content:politics
    - Proximity search: climate NEAR/5 change
    - Exclusion: technology NOT cryptocurrency
    """
    
    # Validate API key and check rate limits
    await validate_api_access(api_key, "search")
    
    # Build search parameters
    search_params = SearchParameters(
        query=q,
        language=lang,
        countries=countries.split(',') if countries else None,
        sources=sources.split(',') if sources else None,
        from_date=from_date,
        to_date=to_date,
        theme=theme,
        author=author,
        is_headline=is_headline,
        is_opinion=is_opinion,
        entities=json.loads(entities) if entities else None,
        sentiment_range=(sentiment_min, sentiment_max) if sentiment_min is not None or sentiment_max is not None else None,
        word_count_range=(word_count_min, word_count_max) if word_count_min is not None or word_count_max is not None else None,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        search_in=search_in
    )
    
    # Execute search
    try:
        search_result = await search_engine.execute_search(search_params)
        
        # Enhance results if requested
        if include_similar_articles:
            search_result = await enhance_with_similar_articles(search_result)
        
        if include_clusters:
            search_result = await enhance_with_cluster_info(search_result)
        
        # Format response
        return format_search_response(search_result, search_params)
        
    except Exception as e:
        logger.error(f"Search execution failed: {e}")
        raise HTTPException(status_code=500, detail="Search execution failed")

@app.get("/api/v1/latest_headlines", response_model=HeadlinesResponse)
async def get_latest_headlines(
    lang: str = Query("en", description="Language code"),
    countries: Optional[str] = Query(None, description="Country filter"),
    theme: Optional[str] = Query(None, description="Theme filter"),
    sources: Optional[str] = Query(None, description="Source filter"),
    page_size: int = Query(100, ge=1, le=1000),
    api_key: str = Depends(get_api_key)
) -> HeadlinesResponse:
    """
    Get latest breaking news and headlines
    
    Returns the most recent news articles marked as headlines,
    optimized for real-time news consumption.
    """
    
    await validate_api_access(api_key, "latest_headlines")
    
    # Build headlines query
    headlines_params = HeadlinesParameters(
        language=lang,
        countries=countries.split(',') if countries else None,
        theme=theme,
        sources=sources.split(',') if sources else None,
        is_headline=True,
        sort_by="date",
        page_size=page_size,
        max_age_hours=24  # Only last 24 hours
    )
    
    result = await headlines_engine.get_latest_headlines(headlines_params)
    
    return format_headlines_response(result)
```

### Specialized Search Endpoints
```python
@app.get("/api/v1/authors", response_model=AuthorSearchResponse)
async def search_by_author(
    author_name: str = Query(..., description="Author name to search"),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    sources: Optional[str] = Query(None),
    api_key: str = Depends(get_api_key)
) -> AuthorSearchResponse:
    """
    Search articles by author name
    
    Find all articles written by specific authors with fuzzy name matching
    and author disambiguation.
    """
    
    await validate_api_access(api_key, "author_search")
    
    # Search for author articles
    author_results = await author_search_engine.search_by_author(
        author_name=author_name,
        date_range=(from_date, to_date),
        sources=sources.split(',') if sources else None,
        page=page,
        page_size=page_size
    )
    
    return format_author_search_response(author_results)

@app.get("/api/v1/search_by_link", response_model=LinkSearchResponse)
async def search_by_link(
    url: str = Query(..., description="URL to search for in article content"),
    link_type: str = Query("any", enum=["external", "internal", "social", "any"]),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    api_key: str = Depends(get_api_key)
) -> LinkSearchResponse:
    """
    Find articles that mention or link to specific URLs
    
    Search for articles that contain references to specific websites,
    social media posts, or other online content.
    """
    
    await validate_api_access(api_key, "link_search")
    
    # Search for articles containing the link
    link_results = await link_search_engine.search_by_link(
        target_url=url,
        link_type=link_type,
        page=page,
        page_size=page_size
    )
    
    return format_link_search_response(link_results)

@app.get("/api/v1/search_similar", response_model=SimilaritySearchResponse)
async def search_similar_articles(
    article_id: Optional[int] = Query(None, description="Reference article ID"),
    title: Optional[str] = Query(None, description="Reference article title"),
    content: Optional[str] = Query(None, description="Reference content text"),
    threshold: float = Query(0.7, ge=0.1, le=1.0, description="Similarity threshold"),
    k: int = Query(20, ge=1, le=100, description="Number of similar articles"),
    api_key: str = Depends(get_api_key)
) -> SimilaritySearchResponse:
    """
    Find semantically similar articles
    
    Use semantic embeddings to find articles similar to a reference article
    or text query. Supports similarity threshold tuning.
    """
    
    await validate_api_access(api_key, "similarity_search")
    
    # Validate input
    if not any([article_id, title, content]):
        raise HTTPException(status_code=400, detail="Must provide article_id, title, or content")
    
    # Generate reference embedding
    if article_id:
        reference_embedding = await embedding_manager.get_article_embedding(article_id)
    else:
        reference_text = title or content
        reference_embedding = await embedding_manager.generate_query_embedding(reference_text)
    
    # Search for similar articles
    similar_articles = await similarity_search_engine.find_similar(
        reference_embedding, k=k, threshold=threshold
    )
    
    return format_similarity_response(similar_articles)
```

## Data and Analytics Endpoints

### Sources and Metadata APIs
```python
@app.get("/api/v1/sources", response_model=SourcesResponse)
async def get_sources(
    country: Optional[str] = Query(None, description="Filter by country"),
    language: Optional[str] = Query(None, description="Filter by language"),
    category: Optional[str] = Query(None, description="Filter by category"),
    rank_min: Optional[int] = Query(None, description="Minimum source rank"),
    rank_max: Optional[int] = Query(None, description="Maximum source rank"),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    api_key: str = Depends(get_api_key)
) -> SourcesResponse:
    """
    Get available news sources with filtering
    
    Retrieve comprehensive list of news sources with metadata
    including authority rankings, geographic coverage, and categories.
    """
    
    await validate_api_access(api_key, "sources")
    
    # Build source filters
    source_filters = SourceFilters(
        country=country,
        language=language,
        category=category,
        rank_range=(rank_min, rank_max) if rank_min or rank_max else None
    )
    
    # Get sources
    sources_result = await source_manager.get_sources(
        filters=source_filters,
        page=page,
        page_size=page_size
    )
    
    return format_sources_response(sources_result)

@app.get("/api/v1/aggregation", response_model=AggregationResponse) 
async def get_aggregations(
    # Base search parameters
    q: Optional[str] = Query(None, description="Search query"),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    sources: Optional[str] = Query(None),
    countries: Optional[str] = Query(None),
    lang: Optional[str] = Query(None),
    
    # Aggregation configuration
    agg_by: str = Query("theme", enum=["theme", "source", "country", "language", "author", "sentiment"]),
    agg_size: int = Query(20, ge=1, le=100, description="Number of aggregation buckets"),
    include_timeline: bool = Query(False, description="Include timeline aggregation"),
    
    api_key: str = Depends(get_api_key)
) -> AggregationResponse:
    """
    Get aggregated statistics and analytics
    
    Retrieve aggregated counts, trends, and statistics for news articles
    with flexible grouping and time-based analysis.
    """
    
    await validate_api_access(api_key, "aggregation")
    
    # Build aggregation parameters
    agg_params = AggregationParameters(
        base_query=q,
        date_range=(from_date, to_date),
        sources=sources.split(',') if sources else None,
        countries=countries.split(',') if countries else None,
        language=lang,
        aggregation_field=agg_by,
        aggregation_size=agg_size,
        include_timeline=include_timeline
    )
    
    # Execute aggregation
    agg_result = await aggregation_engine.execute_aggregation(agg_params)
    
    return format_aggregation_response(agg_result)
```

### Specialized Content Endpoints
```python
@app.get("/api/v1/breaking_news", response_model=BreakingNewsResponse)
async def get_breaking_news(
    lang: str = Query("en", description="Language code"),
    countries: Optional[str] = Query(None, description="Country filter"),
    threshold_minutes: int = Query(60, ge=5, le=1440, description="Breaking news time threshold"),
    api_key: str = Depends(get_api_key)
) -> BreakingNewsResponse:
    """
    Get breaking news stories
    
    Retrieve rapidly developing stories and breaking news based on
    article velocity, source authority, and recency.
    """
    
    await validate_api_access(api_key, "breaking_news")
    
    # Identify breaking news using multiple signals
    breaking_news = await breaking_news_detector.detect_breaking_news(
        language=lang,
        countries=countries.split(',') if countries else None,
        time_threshold_minutes=threshold_minutes,
        velocity_threshold=5,  # 5+ articles per hour
        authority_threshold=70  # High-authority sources only
    )
    
    return format_breaking_news_response(breaking_news)

@app.get("/api/v1/trending", response_model=TrendingResponse)
async def get_trending_topics(
    time_window: str = Query("24h", enum=["1h", "6h", "24h", "7d"]),
    lang: str = Query("en"),
    countries: Optional[str] = Query(None),
    trend_type: str = Query("topics", enum=["topics", "entities", "sources"]),
    limit: int = Query(20, ge=1, le=100),
    api_key: str = Depends(get_api_key)
) -> TrendingResponse:
    """
    Get trending topics, entities, or sources
    
    Identify what's trending in news based on article velocity,
    social signals, and emerging topic detection.
    """
    
    await validate_api_access(api_key, "trending")
    
    # Get trending analysis
    trending_result = await trending_analyzer.analyze_trends(
        time_window=time_window,
        language=lang,
        countries=countries.split(',') if countries else None,
        trend_type=trend_type,
        limit=limit
    )
    
    return format_trending_response(trending_result)
```

## Advanced Analysis Endpoints

### Sentiment and Entity Analysis
```python
@app.get("/api/v1/sentiment_analysis", response_model=SentimentAnalysisResponse)
async def get_sentiment_analysis(
    # Search parameters
    q: str = Query(..., description="Search query"),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    
    # Analysis parameters
    grouping: str = Query("theme", enum=["theme", "source", "country", "entity"]),
    sentiment_breakdown: bool = Query(True, description="Include sentiment distribution"),
    timeline_analysis: bool = Query(False, description="Include sentiment timeline"),
    
    api_key: str = Depends(get_api_key)
) -> SentimentAnalysisResponse:
    """
    Analyze sentiment trends and patterns
    
    Get comprehensive sentiment analysis for search results including
    temporal trends, topic-based sentiment, and source-level analysis.
    """
    
    await validate_api_access(api_key, "sentiment_analysis")
    
    # Execute sentiment analysis
    sentiment_result = await sentiment_analyzer.analyze_search_sentiment(
        query=q,
        date_range=(from_date, to_date),
        grouping_field=grouping,
        include_breakdown=sentiment_breakdown,
        include_timeline=timeline_analysis
    )
    
    return format_sentiment_analysis_response(sentiment_result)

@app.get("/api/v1/entity_analysis", response_model=EntityAnalysisResponse)
async def get_entity_analysis(
    q: str = Query(..., description="Search query"),
    entity_types: str = Query("all", description="Entity types: persons,organizations,locations,all"),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    min_mentions: int = Query(3, ge=1, description="Minimum entity mentions"),
    include_sentiment: bool = Query(False, description="Include entity sentiment"),
    include_trends: bool = Query(False, description="Include entity trends"),
    api_key: str = Depends(get_api_key)
) -> EntityAnalysisResponse:
    """
    Analyze named entities in search results
    
    Extract and analyze named entities (persons, organizations, locations)
    with mention frequencies, sentiment analysis, and trending detection.
    """
    
    await validate_api_access(api_key, "entity_analysis")
    
    # Parse entity types
    if entity_types == "all":
        requested_types = ["persons", "organizations", "locations", "misc"]
    else:
        requested_types = entity_types.split(',')
    
    # Execute entity analysis
    entity_result = await entity_analyzer.analyze_search_entities(
        query=q,
        date_range=(from_date, to_date),
        entity_types=requested_types,
        min_mentions=min_mentions,
        include_sentiment=include_sentiment,
        include_trends=include_trends
    )
    
    return format_entity_analysis_response(entity_result)
```

### Clustering and Similarity Endpoints
```python
@app.get("/api/v1/clusters", response_model=ClustersResponse)
async def get_article_clusters(
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    min_cluster_size: int = Query(3, ge=2, description="Minimum articles per cluster"),
    max_clusters: int = Query(50, ge=1, le=200, description="Maximum clusters to return"),
    theme: Optional[str] = Query(None, description="Filter clusters by theme"),
    include_evolution: bool = Query(False, description="Include story evolution analysis"),
    api_key: str = Depends(get_api_key)
) -> ClustersResponse:
    """
    Get article clusters and story groups
    
    Retrieve clusters of related articles representing developing stories,
    with optional story evolution analysis and timeline tracking.
    """
    
    await validate_api_access(api_key, "clusters")
    
    # Get article clusters
    cluster_params = ClusterParameters(
        date_range=(from_date, to_date),
        min_cluster_size=min_cluster_size,
        max_clusters=max_clusters,
        theme_filter=theme,
        include_evolution=include_evolution
    )
    
    clusters_result = await clustering_engine.get_clusters(cluster_params)
    
    return format_clusters_response(clusters_result)

@app.post("/api/v1/batch_similarity", response_model=BatchSimilarityResponse)
async def batch_similarity_search(
    request: BatchSimilarityRequest,
    api_key: str = Depends(get_api_key)
) -> BatchSimilarityResponse:
    """
    Batch similarity search for multiple queries
    
    Efficiently search for similar articles using multiple reference texts
    or article IDs in a single request.
    """
    
    await validate_api_access(api_key, "batch_similarity")
    
    # Validate batch size limits
    if len(request.queries) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 queries per batch")
    
    # Process batch similarity searches
    batch_results = []
    
    for query_item in request.queries:
        try:
            # Generate embedding for query
            if query_item.article_id:
                query_embedding = await embedding_manager.get_article_embedding(query_item.article_id)
            else:
                query_embedding = await embedding_manager.generate_query_embedding(query_item.text)
            
            # Search for similar articles
            similar_articles = await similarity_search_engine.find_similar(
                query_embedding, 
                k=query_item.k or 10,
                threshold=query_item.threshold or 0.7
            )
            
            batch_results.append(BatchSimilarityResult(
                query_id=query_item.query_id,
                similar_articles=similar_articles,
                total_found=len(similar_articles)
            ))
            
        except Exception as e:
            batch_results.append(BatchSimilarityResult(
                query_id=query_item.query_id,
                error=str(e),
                similar_articles=[]
            ))
    
    return BatchSimilarityResponse(results=batch_results)
```

## Response Formatting

### Standardized Response Models
```python
class SearchResponse(BaseModel):
    """Standard search response format"""
    
    status: str = "ok"
    total_hits: int
    page: int
    page_size: int
    total_pages: int
    articles: List[ArticleResult]
    facets: Optional[FacetResults] = None
    clusters: Optional[List[ClusterSummary]] = None
    user_input: SearchInput
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

class ArticleResult(BaseModel):
    """Individual article in search results"""
    
    id: int
    title: str
    url: str
    published_date: datetime
    author: Optional[str]
    authors: List[str] = []
    source: SourceInfo
    language: str
    country: Optional[str]
    word_count: int
    reading_time: int
    excerpt: Optional[str] = None
    content: Optional[str] = None  # Full content if requested
    summary: Optional[str] = None
    sentiment: Optional[SentimentScore] = None
    entities: Optional[EntitySummary] = None
    topics: Optional[TopicClassification] = None
    is_opinion: bool = False
    is_headline: bool = False
    cluster_id: Optional[str] = None
    similar_articles: Optional[List[SimilarArticleRef]] = None
    relevance_score: Optional[float] = None

class SourceInfo(BaseModel):
    """Source information in API responses"""
    
    id: int
    domain: str
    name: str
    country: str
    language: str
    authority_score: float
    rank: int

@app.get("/api/v1/subscription", response_model=SubscriptionResponse)
async def get_subscription_info(
    api_key: str = Depends(get_api_key)
) -> SubscriptionResponse:
    """
    Get API subscription and usage information
    
    Retrieve current usage statistics, rate limits, and subscription details
    for the authenticated API key.
    """
    
    # Get subscription details
    subscription = await subscription_manager.get_subscription_details(api_key)
    
    # Get current usage
    usage_stats = await usage_tracker.get_usage_stats(api_key)
    
    return SubscriptionResponse(
        plan=subscription.plan_name,
        monthly_quota=subscription.monthly_quota,
        monthly_usage=usage_stats.current_month_usage,
        daily_quota=subscription.daily_quota,
        daily_usage=usage_stats.today_usage,
        rate_limit_per_minute=subscription.rate_limit_per_minute,
        features=subscription.enabled_features,
        subscription_status=subscription.status,
        next_reset_date=usage_stats.next_reset_date
    )
```

### Error Handling and Validation
```python
class APIErrorHandler:
    """Centralized API error handling"""
    
    @staticmethod
    async def error_handling_middleware(request: Request, call_next):
        """Global error handling middleware"""
        
        try:
            response = await call_next(request)
            return response
            
        except ValidationError as e:
            logger.warning(f"Validation error: {e}")
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "error_type": "validation_error",
                    "message": "Invalid request parameters",
                    "details": e.errors(),
                    "request_id": str(uuid.uuid4())
                }
            )
            
        except RateLimitExceeded as e:
            logger.warning(f"Rate limit exceeded: {e}")
            return JSONResponse(
                status_code=429,
                content={
                    "status": "error",
                    "error_type": "rate_limit_exceeded",
                    "message": "API rate limit exceeded",
                    "retry_after": e.retry_after,
                    "request_id": str(uuid.uuid4())
                },
                headers={"Retry-After": str(e.retry_after)}
            )
            
        except AuthenticationError as e:
            logger.warning(f"Authentication error: {e}")
            return JSONResponse(
                status_code=401,
                content={
                    "status": "error",
                    "error_type": "authentication_error",
                    "message": "Invalid or missing API key",
                    "request_id": str(uuid.uuid4())
                }
            )
            
        except SearchTimeoutError as e:
            logger.error(f"Search timeout: {e}")
            return JSONResponse(
                status_code=504,
                content={
                    "status": "error",
                    "error_type": "search_timeout",
                    "message": "Search request timed out",
                    "suggestion": "Try narrowing your search criteria",
                    "request_id": str(uuid.uuid4())
                }
            )
            
        except Exception as e:
            logger.error(f"Unexpected API error: {e}", exc_info=True)
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "error_type": "internal_error",
                    "message": "An unexpected error occurred",
                    "request_id": str(uuid.uuid4())
                }
            )

class RequestValidator:
    """Validate API request parameters"""
    
    @staticmethod
    def validate_date_range(from_date: Optional[datetime], to_date: Optional[datetime]):
        """Validate date range parameters"""
        
        if from_date and to_date:
            if from_date > to_date:
                raise ValueError("from_date must be before to_date")
            
            # Limit date range to prevent expensive queries
            date_range = (to_date - from_date).days
            if date_range > 365:
                raise ValueError("Date range cannot exceed 365 days")
        
        # Validate date is not too far in the future
        if from_date and from_date > datetime.now() + timedelta(days=1):
            raise ValueError("from_date cannot be more than 1 day in the future")
    
    @staticmethod
    def validate_search_query(query: str):
        """Validate search query complexity"""
        
        if len(query) > 1000:
            raise ValueError("Query too long (max 1000 characters)")
        
        # Count boolean operators to prevent query explosion
        operator_count = len(re.findall(r'\b(AND|OR|NOT)\b', query, re.IGNORECASE))
        if operator_count > 50:
            raise ValueError("Too many boolean operators (max 50)")
        
        # Check for potentially expensive patterns
        if '*' in query or '?' in query:
            if len(query) < 4:
                raise ValueError("Wildcard queries must have at least 4 characters")
```

## Performance Optimization

### Response Caching and Optimization
```python
class APIResponseCache:
    """Intelligent response caching for API endpoints"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.cache_ttls = {
            'search': 300,        # 5 minutes
            'aggregation': 600,   # 10 minutes
            'sources': 3600,      # 1 hour
            'breaking_news': 60,  # 1 minute
            'trending': 300       # 5 minutes
        }
    
    async def get_cached_response(self, endpoint: str, params_hash: str) -> Optional[dict]:
        """Get cached API response"""
        
        cache_key = f"api_response:{endpoint}:{params_hash}"
        cached_data = await self.redis.get(cache_key)
        
        if cached_data:
            return json.loads(cached_data)
        return None
    
    async def cache_response(self, endpoint: str, params_hash: str, response_data: dict):
        """Cache API response with appropriate TTL"""
        
        ttl = self.cache_ttls.get(endpoint, 300)
        cache_key = f"api_response:{endpoint}:{params_hash}"
        
        # Add cache metadata
        response_data['cached_at'] = datetime.now().isoformat()
        response_data['cache_ttl'] = ttl
        
        await self.redis.setex(
            cache_key,
            ttl,
            json.dumps(response_data, default=str)
        )
    
    def generate_params_hash(self, request_params: dict) -> str:
        """Generate hash from request parameters for caching"""
        
        # Sort parameters for consistent hashing
        sorted_params = json.dumps(request_params, sort_keys=True, default=str)
        return hashlib.sha256(sorted_params.encode()).hexdigest()[:16]

class ResponseCompressor:
    """Compress API responses for faster delivery"""
    
    @staticmethod
    def compress_search_response(response: SearchResponse) -> SearchResponse:
        """Optimize search response size"""
        
        # Remove unnecessary fields for large responses
        if len(response.articles) > 100:
            for article in response.articles:
                # Remove full content for large result sets
                if hasattr(article, 'content'):
                    article.content = None
                
                # Limit similar articles
                if hasattr(article, 'similar_articles'):
                    article.similar_articles = article.similar_articles[:3]
        
        return response
```

## Webhook and Real-Time Endpoints

### Real-Time Updates
```python
@app.websocket("/api/v1/stream")
async def websocket_stream(websocket: WebSocket, 
                          api_key: str = Query(...),
                          filters: str = Query("{}", description="JSON search filters")):
    """
    Real-time article stream via WebSocket
    
    Stream new articles matching specified criteria in real-time
    as they are processed and indexed.
    """
    
    # Validate API key
    await validate_websocket_access(api_key)
    
    await websocket.accept()
    
    try:
        # Parse stream filters
        stream_filters = json.loads(filters)
        
        # Subscribe to article stream
        subscription_id = await real_time_streamer.subscribe(
            websocket, stream_filters
        )
        
        # Keep connection alive and handle messages
        while True:
            try:
                # Check for client messages (ping/filter updates)
                message = await asyncio.wait_for(
                    websocket.receive_text(), timeout=30.0
                )
                
                if message == "ping":
                    await websocket.send_text("pong")
                elif message.startswith("update_filters:"):
                    new_filters = json.loads(message[15:])
                    await real_time_streamer.update_subscription_filters(
                        subscription_id, new_filters
                    )
                
            except asyncio.TimeoutError:
                # Send keepalive ping
                await websocket.send_text("ping")
                
    except WebSocketDisconnect:
        await real_time_streamer.unsubscribe(subscription_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1000)

@app.post("/api/v1/webhooks", response_model=WebhookResponse)
async def create_webhook(
    webhook_config: WebhookConfig,
    api_key: str = Depends(get_api_key)
) -> WebhookResponse:
    """
    Create webhook for article notifications
    
    Set up webhooks to receive notifications when articles matching
    specific criteria are published.
    """
    
    await validate_api_access(api_key, "webhooks")
    
    # Validate webhook configuration
    await webhook_validator.validate_webhook_config(webhook_config)
    
    # Create webhook subscription
    webhook_id = await webhook_manager.create_webhook(
        api_key=api_key,
        config=webhook_config
    )
    
    return WebhookResponse(
        webhook_id=webhook_id,
        status="created",
        endpoint_url=webhook_config.url,
        filters=webhook_config.filters,
        created_at=datetime.now()
    )
```

## API Documentation and OpenAPI

### Comprehensive API Documentation
```python
class APIDocumentationGenerator:
    """Generate comprehensive API documentation"""
    
    def enhance_openapi_schema(self, app: FastAPI) -> dict:
        """Enhance OpenAPI schema with detailed examples"""
        
        openapi_schema = app.openapi()
        
        # Add comprehensive examples
        openapi_schema["paths"]["/api/v1/search"]["get"]["examples"] = {
            "simple_search": {
                "summary": "Simple keyword search",
                "value": {
                    "q": "artificial intelligence",
                    "lang": "en",
                    "page_size": 10
                }
            },
            "complex_boolean": {
                "summary": "Complex boolean search",
                "value": {
                    "q": '(AI OR "artificial intelligence") AND (ethics OR regulation)',
                    "from_date": "2024-01-01",
                    "theme": "technology",
                    "countries": "US,UK"
                }
            },
            "field_specific": {
                "summary": "Field-specific search",
                "value": {
                    "q": 'title:"climate change" AND content:policy',
                    "sentiment_min": 0.2,
                    "is_opinion": False
                }
            }
        }
        
        # Add rate limiting documentation
        openapi_schema["components"]["securitySchemes"] = {
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Token",
                "description": "API key for authentication"
            }
        }
        
        return openapi_schema
```

## Research Requirements

**API Design Best Practices:**
- Study REST API design patterns for search APIs
- Research GraphQL implementation for flexible querying
- Investigate API versioning strategies
- Study rate limiting algorithms and fairness

**Performance Optimization:**
- Research API response compression techniques
- Study CDN integration for API responses
- Investigate connection pooling and keep-alive optimization
- Research async request processing patterns

**Security and Authentication:**
- Study API security best practices
- Research OAuth 2.0 implementation for news APIs
- Investigate API key management and rotation
- Study request signing and verification methods

## Testing Data Requirements

Store in `data/` directory:
- `data/api_test_cases/` - Comprehensive API test scenarios
- `data/performance_benchmarks/` - API performance test data
- `data/authentication_tests/` - Auth and rate limiting test cases
- `data/response_examples/` - Expected API response formats
- `data/error_scenarios/` - Error handling test cases

### API Testing Suite
```python
class APITestingSuite:
    """Comprehensive API testing framework"""
    
    async def run_api_tests(self) -> APITestReport:
        """Run complete API test suite"""
        
        test_categories = {
            'functionality': await self.test_api_functionality(),
            'performance': await self.test_api_performance(),
            'authentication': await self.test_authentication_system(),
            'rate_limiting': await self.test_rate_limiting(),
            'error_handling': await self.test_error_handling()
        }
        
        return APITestReport(
            test_categories=test_categories,
            overall_score=self.calculate_overall_api_score(test_categories),
            recommendations=self.generate_api_recommendations(test_categories)
        )
    
    async def test_api_functionality(self) -> FunctionalityTestResult:
        """Test all API endpoints for correct functionality"""
        
        test_cases = [
            # Search endpoint tests
            {"endpoint": "/api/v1/search", "params": {"q": "technology"}},
            {"endpoint": "/api/v1/search", "params": {"q": "AI AND ethics", "theme": "technology"}},
            
            # Specialized endpoint tests
            {"endpoint": "/api/v1/latest_headlines", "params": {"lang": "en"}},
            {"endpoint": "/api/v1/authors", "params": {"author_name": "John Smith"}},
            
            # Analytics endpoints
            {"endpoint": "/api/v1/aggregation", "params": {"agg_by": "theme"}},
            {"endpoint": "/api/v1/trending", "params": {"time_window": "24h"}},
        ]
        
        results = []
        
        for test_case in test_cases:
            try:
                # Execute API call
                response = await self.make_api_request(
                    test_case["endpoint"], 
                    test_case["params"]
                )
                
                # Validate response
                validation_result = self.validate_api_response(
                    test_case["endpoint"], response
                )
                
                results.append(APITestCase(
                    endpoint=test_case["endpoint"],
                    success=validation_result.is_valid,
                    response_time=response.elapsed.total_seconds(),
                    validation_errors=validation_result.errors
                ))
                
            except Exception as e:
                results.append(APITestCase(
                    endpoint=test_case["endpoint"],
                    success=False,
                    error=str(e)
                ))
        
        return FunctionalityTestResult(
            test_cases=results,
            success_rate=sum(1 for r in results if r.success) / len(results),
            avg_response_time=np.mean([r.response_time for r in results if r.success])
        )
```

This comprehensive API system provides all the endpoints and functionality needed to match NewsCatcher's capabilities while maintaining high performance and developer-friendly interfaces.