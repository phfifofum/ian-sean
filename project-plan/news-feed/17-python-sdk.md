# Python SDK - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: 3 core SDK methods → rapid developer adoption → iterate with feedback
**CTO Focus**: Local SDK → file-based testing → cloud API integration paths
**Data Engineer Focus**: Graph RAG queries through SDK with Neo4j relationships
**AI/ML Engineer Focus**: Claude Sonnet 4 enhanced SDK with intelligent query building

## Overview
Development-ready Python SDK starting with local API integration, designed for rapid iteration and intelligent query enhancement through LLM-first architecture.

## Local-First SDK Architecture

### SDK Abstraction Pattern
```python
from abc import ABC, abstractmethod

class NewsAPIClient(ABC):
    """Abstraction: Local API → Cloud API → Enterprise API"""
    @abstractmethod
    async def search(self, query: str) -> dict: pass
    @abstractmethod
    async def get_article(self, article_id: str) -> dict: pass
    @abstractmethod
    async def get_sources(self, filters: dict) -> List[dict]: pass

# Local development client
class LocalNewsClient(NewsAPIClient):
    """Connect to local development API"""
    def __init__(self, base_url: str = "http://localhost:8000")

# Production client
class CloudNewsClient(NewsAPIClient):
    """Connect to production cloud API"""
    def __init__(self, api_key: str, base_url: str)
```

### LLM-Enhanced SDK (Claude Sonnet 4)
```python
from anthropic import Anthropic
import aiohttp

class LLMEnhancedNewsSDK:
    """Claude Sonnet 4 enhanced SDK with intelligent query building"""
    
    def __init__(self, api_key: str = None, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.api_key = api_key
        self.claude_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    async def intelligent_search(self, natural_query: str) -> dict:
        """Natural language search with Claude query enhancement"""
        
        # Claude converts natural language to structured query
        query_analysis = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{
                "role": "user", 
                "content": f"""
                Convert this natural language news search to structured parameters:
                User Query: "{natural_query}"
                
                Extract search parameters:
                - keywords: main search terms
                - entities: people, organizations, places mentioned
                - time_range: any time constraints (last hour, today, this week)
                - sentiment_filter: positive, negative, neutral preferences
                - source_types: mainstream, blog, government preferences
                - topic_categories: politics, tech, sports, business, etc.
                - urgency: breaking news, regular news, analysis
                
                Return JSON with structured search parameters.
                """
            }],
            max_tokens=1000
        )
        
        search_params = json.loads(query_analysis.content[0].text)
        
        # Execute search with enhanced parameters
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/search",
                params=search_params,
                headers=self._get_headers()
            ) as response:
                results = await response.json()
        
        # Claude enhances search results
        enhanced_results = await self.enhance_search_results(results, natural_query)
        
        return enhanced_results
    
    async def enhance_search_results(self, raw_results: dict, original_query: str) -> dict:
        """Claude enhances search results with intelligent insights"""
        
        prompt = f"""
        Enhance these news search results for the user:
        Original Query: "{original_query}"
        Results: {json.dumps(raw_results, indent=2)}
        
        Provide intelligent enhancements:
        - result_summary: 2-sentence summary of what was found
        - key_insights: 3 main insights from the articles
        - related_topics: suggestions for related searches
        - source_diversity: analysis of source variety in results
        - temporal_patterns: time-based patterns in the results
        - content_quality: overall quality assessment of results
        - follow_up_suggestions: what users might want to search next
        
        Return enhanced results with intelligence.
        """
        
        response = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{"role": "user", "content": prompt}]
        )
        
        enhancement = json.loads(response.content[0].text)
        
        return {
            **raw_results,
            "intelligence": enhancement,
            "enhanced_by": "claude-sonnet-4"
        }
    
    async def graph_relationship_search(self, article_id: str) -> dict:
        """Search using graph relationships"""
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/articles/{article_id}/related",
                headers=self._get_headers()
            ) as response:
                relationships = await response.json()
        
        return relationships
    
    def _get_headers(self) -> dict:
        """Get request headers"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
```

### Local Development SDK
```python
class LocalDevelopmentSDK:
    """SDK optimized for local development and testing"""
    
    def __init__(self, data_path: str = "./data"):
        self.data_path = Path(data_path)
        self.claude_client = Anthropic()
        
    async def search_local_articles(self, query: str) -> dict:
        """Search local article files"""
        
        # Load local articles
        articles = []
        article_files = self.data_path.glob("articles/*.json")
        
        for file_path in article_files:
            with open(file_path) as f:
                article = json.load(f)
                articles.append(article)
        
        # Claude performs intelligent matching
        matching_articles = await self.claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            messages=[{
                "role": "user",
                "content": f"""
                Find articles matching this query: "{query}"
                
                Articles: {json.dumps(articles[:20], indent=2)}
                
                Return matching articles with relevance scores.
                """
            }]
        )
        
        return json.loads(matching_articles.content[0].text)
            connector=connector,
            timeout=timeout,
            headers={
                'Authorization': f'Bearer {self.api_key}',
                'User-Agent': f'NewsCatcher-Python-SDK/1.0.0',
                'Content-Type': 'application/json'
            }
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.async_session:
            await self.async_session.close()

    # Synchronous API methods
    def search(self, query: str, **kwargs) -> SearchResponse:
        """Search for articles synchronously"""
        return self._make_request('GET', '/search', params={'q': query, **kwargs})
    
    def get_latest_headlines(self, **kwargs) -> HeadlinesResponse:
        """Get latest headlines synchronously"""
        return self._make_request('GET', '/latest_headlines', params=kwargs)
    
    def get_sources(self, **kwargs) -> SourcesResponse:
        """Get available news sources synchronously"""
        return self._make_request('GET', '/sources', params=kwargs)
    
    # Asynchronous API methods
    async def search_async(self, query: str, **kwargs) -> SearchResponse:
        """Search for articles asynchronously"""
        return await self._make_async_request('GET', '/search', params={'q': query, **kwargs})
    
    async def get_latest_headlines_async(self, **kwargs) -> HeadlinesResponse:
        """Get latest headlines asynchronously"""
        return await self._make_async_request('GET', '/latest_headlines', params=kwargs)
    
    async def stream_articles(self, query: str, **kwargs) -> AsyncGenerator[Article, None]:
        """Stream articles matching query in real-time"""
        
        # Establish WebSocket connection
        ws_url = f"{self.base_url.replace('http', 'ws')}/stream"
        
        async with self.async_session.ws_connect(ws_url) as ws:
            # Send subscription message
            subscription = {
                'action': 'subscribe',
                'query': query,
                'filters': kwargs
            }
            
            await ws.send_json(subscription)
            
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    data = msg.json()
                    if data.get('type') == 'article':
                        yield Article.from_dict(data['article'])
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    raise NewsCatcherAPIError(f"WebSocket error: {msg.data}")
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Make synchronous HTTP request with retries"""
        
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.max_retries + 1):
            try:
                # Apply rate limiting
                self.rate_limiter.wait_if_needed()
                
                response = self.session.request(method, url, timeout=self.timeout, **kwargs)
                
                # Handle HTTP errors
                if response.status_code == 429:  # Rate limit
                    retry_after = int(response.headers.get('Retry-After', 60))
                    if attempt < self.max_retries:
                        time.sleep(retry_after)
                        continue
                    else:
                        raise RateLimitError("Rate limit exceeded", retry_after=retry_after)
                
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                if attempt == self.max_retries:
                    raise NewsCatcherAPIError(f"Request failed after {self.max_retries + 1} attempts: {e}")
                
                # Exponential backoff
                wait_time = (2 ** attempt) + (random.random() * 0.1)
                time.sleep(wait_time)
    
    async def _make_async_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Make asynchronous HTTP request with retries"""
        
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.max_retries + 1):
            try:
                # Apply rate limiting
                await self.rate_limiter.wait_if_needed_async()
                
                async with self.async_session.request(method, url, **kwargs) as response:
                    # Handle HTTP errors
                    if response.status == 429:  # Rate limit
                        retry_after = int(response.headers.get('Retry-After', 60))
                        if attempt < self.max_retries:
                            await asyncio.sleep(retry_after)
                            continue
                        else:
                            raise RateLimitError("Rate limit exceeded", retry_after=retry_after)
                    
                    response.raise_for_status()
                    return await response.json()
                    
            except aiohttp.ClientError as e:
                if attempt == self.max_retries:
                    raise NewsCatcherAPIError(f"Request failed after {self.max_retries + 1} attempts: {e}")
                
                # Exponential backoff
                wait_time = (2 ** attempt) + (random.random() * 0.1)
                await asyncio.sleep(wait_time)
```

### Advanced Search Interface
```python
class NewsSearchBuilder:
    """Fluent interface for building complex search queries"""
    
    def __init__(self, client: NewsCatcherClient):
        self.client = client
        self.query_params = {}
        
    def query(self, search_term: str) -> 'NewsSearchBuilder':
        """Set the main search query"""
        self.query_params['q'] = search_term
        return self
        
    def in_title(self, title_query: str) -> 'NewsSearchBuilder':
        """Search in article titles only"""
        self.query_params['search_in'] = 'title'
        if 'q' in self.query_params:
            self.query_params['q'] += f' title:({title_query})'
        else:
            self.query_params['q'] = f'title:({title_query})'
        return self
        
    def from_sources(self, sources: Union[str, List[str]]) -> 'NewsSearchBuilder':
        """Filter by specific news sources"""
        if isinstance(sources, list):
            sources = ','.join(sources)
        self.query_params['sources'] = sources
        return self
        
    def exclude_sources(self, sources: Union[str, List[str]]) -> 'NewsSearchBuilder':
        """Exclude specific news sources"""
        if isinstance(sources, list):
            sources = ','.join(sources)
        self.query_params['not_sources'] = sources
        return self
        
    def in_language(self, language: str) -> 'NewsSearchBuilder':
        """Filter by language"""
        self.query_params['lang'] = language
        return self
        
    def in_countries(self, countries: Union[str, List[str]]) -> 'NewsSearchBuilder':
        """Filter by countries"""
        if isinstance(countries, list):
            countries = ','.join(countries)
        self.query_params['countries'] = countries
        return self
        
    def from_date(self, date: Union[str, datetime]) -> 'NewsSearchBuilder':
        """Set start date for search"""
        if isinstance(date, datetime):
            date = date.strftime('%Y/%m/%d')
        self.query_params['from'] = date
        return self
        
    def to_date(self, date: Union[str, datetime]) -> 'NewsSearchBuilder':
        """Set end date for search"""
        if isinstance(date, datetime):
            date = date.strftime('%Y/%m/%d')
        self.query_params['to'] = date
        return self
        
    def last_days(self, days: int) -> 'NewsSearchBuilder':
        """Search articles from last N days"""
        from_date = (datetime.now() - timedelta(days=days)).strftime('%Y/%m/%d')
        self.query_params['from'] = from_date
        return self
        
    def sort_by(self, sort_field: str, order: str = 'desc') -> 'NewsSearchBuilder':
        """Sort results by field"""
        self.query_params['sort_by'] = sort_field
        if order == 'asc':
            self.query_params['sort_by'] = f"-{sort_field}"
        return self
        
    def page_size(self, size: int) -> 'NewsSearchBuilder':
        """Set page size for results"""
        self.query_params['page_size'] = min(size, 100)  # API limit
        return self
        
    def sentiment(self, sentiment: str) -> 'NewsSearchBuilder':
        """Filter by sentiment (positive, negative, neutral)"""
        self.query_params['sentiment'] = sentiment
        return self
        
    def with_duplicates(self, include: bool = True) -> 'NewsSearchBuilder':
        """Include or exclude duplicate articles"""
        self.query_params['include_duplicate'] = include
        return self
        
    def execute(self) -> SearchResponse:
        """Execute the search synchronously"""
        return self.client.search(**self.query_params)
        
    async def execute_async(self) -> SearchResponse:
        """Execute the search asynchronously"""
        return await self.client.search_async(**self.query_params)
        
    def stream(self) -> AsyncGenerator[Article, None]:
        """Execute as streaming search"""
        return self.client.stream_articles(**self.query_params)

# Usage examples:
# Basic search
# client = NewsCatcherClient(api_key="your_key")
# results = client.search().query("artificial intelligence").in_language("en").last_days(7).execute()

# Complex search
# results = (client.search()
#           .query("climate change")
#           .from_sources(["bbc.com", "reuters.com"])
#           .in_countries(["US", "GB"])
#           .sentiment("negative")
#           .sort_by("relevancy")
#           .page_size(50)
#           .execute())
```

### Data Models and Response Objects
```python
@dataclass
class Article:
    """Article data model"""
    
    title: str
    link: str
    published_date: Optional[datetime]
    author: Optional[str]
    clean_url: Optional[str]
    excerpt: Optional[str]
    summary: Optional[str]
    rights: Optional[str]
    rank: Optional[int]
    topic: Optional[str]
    country: Optional[str]
    language: Optional[str]
    authors: Optional[List[str]]
    media: Optional[str]
    is_opinion: Optional[bool]
    twitter_account: Optional[str]
    score: Optional[float]
    _id: Optional[str]
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Article':
        """Create Article from API response dictionary"""
        
        # Parse published date
        published_date = None
        if data.get('published_date'):
            try:
                published_date = datetime.fromisoformat(data['published_date'].replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                pass
        
        return cls(
            title=data.get('title', ''),
            link=data.get('link', ''),
            published_date=published_date,
            author=data.get('author'),
            clean_url=data.get('clean_url'),
            excerpt=data.get('excerpt'),
            summary=data.get('summary'),
            rights=data.get('rights'),
            rank=data.get('rank'),
            topic=data.get('topic'),
            country=data.get('country'),
            language=data.get('language'),
            authors=data.get('authors'),
            media=data.get('media'),
            is_opinion=data.get('is_opinion'),
            twitter_account=data.get('twitter_account'),
            score=data.get('score'),
            _id=data.get('_id')
        )
    
    def to_dict(self) -> Dict:
        """Convert Article to dictionary"""
        result = {}
        for field, value in self.__dict__.items():
            if value is not None:
                if isinstance(value, datetime):
                    result[field] = value.isoformat()
                else:
                    result[field] = value
        return result

@dataclass
class SearchResponse:
    """Search API response model"""
    
    status: str
    total_hits: int
    page: int
    total_pages: int
    page_size: int
    articles: List[Article]
    user_input: Dict
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'SearchResponse':
        """Create SearchResponse from API response"""
        
        articles = [Article.from_dict(article_data) for article_data in data.get('articles', [])]
        
        return cls(
            status=data.get('status', 'ok'),
            total_hits=data.get('total_hits', 0),
            page=data.get('page', 1),
            total_pages=data.get('total_pages', 1),
            page_size=data.get('page_size', 100),
            articles=articles,
            user_input=data.get('user_input', {})
        )

@dataclass
class Source:
    """News source data model"""
    
    id: str
    name: str
    url: str
    topic: Optional[str]
    language: Optional[str]
    country: Optional[str]
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Source':
        return cls(
            id=data.get('id', ''),
            name=data.get('name', ''),
            url=data.get('url', ''),
            topic=data.get('topic'),
            language=data.get('language'),
            country=data.get('country')
        )

class NewsCatcherAsyncClient:
    """Async-first client for high-performance applications"""
    
    def __init__(self, api_key: str, **kwargs):
        self.api_key = api_key
        self.base_url = kwargs.get('base_url', 'https://api.newscatcher.com/v2')
        self.timeout = kwargs.get('timeout', 30)
        self.max_retries = kwargs.get('max_retries', 3)
        self.session: Optional[aiohttp.ClientSession] = None
        self.rate_limiter = AsyncRateLimiter()
        
    async def __aenter__(self):
        connector = aiohttp.TCPConnector(
            limit=100,
            limit_per_host=20,
            keepalive_timeout=30,
            enable_cleanup_closed=True
        )
        
        timeout = aiohttp.ClientTimeout(
            total=self.timeout,
            connect=10,
            sock_read=self.timeout
        )
        
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'Authorization': f'Bearer {self.api_key}',
                'User-Agent': 'NewsCatcher-Python-SDK/1.0.0',
                'Content-Type': 'application/json'
            }
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def search(self, query: str, **kwargs) -> SearchResponse:
        """Async search with comprehensive parameters"""
        params = {'q': query, **kwargs}
        response_data = await self._make_request('GET', '/search', params=params)
        return SearchResponse.from_dict(response_data)
    
    async def bulk_search(self, queries: List[str], **kwargs) -> List[SearchResponse]:
        """Execute multiple searches concurrently"""
        
        tasks = []
        for query in queries:
            task = asyncio.create_task(self.search(query, **kwargs))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and log them
        valid_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"Query '{queries[i]}' failed: {result}")
            else:
                valid_results.append(result)
        
        return valid_results
```

### Advanced Features Implementation
```python
class NewsAnalytics:
    """Advanced analytics and insights from search results"""
    
    def __init__(self, client: NewsCatcherClient):
        self.client = client
        
    async def get_trending_topics(self, time_period: str = "24h") -> TrendingTopicsResponse:
        """Get trending topics for specified time period"""
        
        endpoint = f"/analytics/trending_topics"
        params = {'time_period': time_period}
        
        response_data = await self.client._make_async_request('GET', endpoint, params=params)
        return TrendingTopicsResponse.from_dict(response_data)
    
    async def get_sentiment_analysis(self, query: str, **kwargs) -> SentimentAnalysisResponse:
        """Get sentiment analysis for search results"""
        
        # Get search results
        search_results = await self.client.search_async(query, **kwargs)
        
        # Analyze sentiment distribution
        sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
        sentiment_scores = []
        
        for article in search_results.articles:
            if hasattr(article, 'sentiment'):
                sentiment_counts[article.sentiment] += 1
                if hasattr(article, 'sentiment_score'):
                    sentiment_scores.append(article.sentiment_score)
        
        return SentimentAnalysisResponse(
            query=query,
            total_articles=len(search_results.articles),
            sentiment_distribution=sentiment_counts,
            average_sentiment_score=sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0,
            sentiment_timeline=await self._build_sentiment_timeline(search_results.articles)
        )
    
    async def get_source_coverage(self, query: str, **kwargs) -> SourceCoverageResponse:
        """Analyze source coverage for a topic"""
        
        search_results = await self.client.search_async(query, page_size=100, **kwargs)
        
        source_counts = {}
        for article in search_results.articles:
            source = article.clean_url or article.link
            if source:
                domain = self._extract_domain(source)
                source_counts[domain] = source_counts.get(domain, 0) + 1
        
        return SourceCoverageResponse(
            query=query,
            total_sources=len(source_counts),
            source_distribution=source_counts,
            top_sources=sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        )

class NewsCache:
    """Intelligent caching for API responses"""
    
    def __init__(self, cache_backend: str = "memory", ttl: int = 300):
        self.cache_backend = cache_backend
        self.ttl = ttl
        self.cache = {}
        
        if cache_backend == "redis":
            import redis
            self.redis_client = redis.Redis(decode_responses=True)
    
    def _generate_cache_key(self, method: str, endpoint: str, params: Dict) -> str:
        """Generate cache key from request parameters"""
        sorted_params = sorted(params.items())
        params_str = '&'.join([f"{k}={v}" for k, v in sorted_params])
        return f"newscatcher:{method}:{endpoint}:{hash(params_str)}"
    
    async def get_cached_response(self, cache_key: str) -> Optional[Dict]:
        """Get cached response if available and not expired"""
        
        if self.cache_backend == "memory":
            cached_data = self.cache.get(cache_key)
            if cached_data and time.time() - cached_data['timestamp'] < self.ttl:
                return cached_data['data']
        
        elif self.cache_backend == "redis":
            cached_json = self.redis_client.get(cache_key)
            if cached_json:
                return json.loads(cached_json)
        
        return None
    
    async def cache_response(self, cache_key: str, response_data: Dict):
        """Cache API response"""
        
        if self.cache_backend == "memory":
            self.cache[cache_key] = {
                'data': response_data,
                'timestamp': time.time()
            }
        
        elif self.cache_backend == "redis":
            self.redis_client.setex(
                cache_key, 
                self.ttl, 
                json.dumps(response_data, default=str)
            )
```

### Rate Limiting and Error Handling
```python
class RateLimiter:
    """Handle API rate limiting with token bucket algorithm"""
    
    def __init__(self, requests_per_second: int = 10, burst_size: int = 50):
        self.requests_per_second = requests_per_second
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_update = time.time()
        self.lock = threading.Lock()
    
    def wait_if_needed(self):
        """Wait if rate limit would be exceeded (synchronous)"""
        with self.lock:
            now = time.time()
            
            # Add tokens based on time elapsed
            time_passed = now - self.last_update
            tokens_to_add = time_passed * self.requests_per_second
            self.tokens = min(self.burst_size, self.tokens + tokens_to_add)
            self.last_update = now
            
            if self.tokens < 1:
                # Need to wait
                wait_time = (1 - self.tokens) / self.requests_per_second
                time.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1

class AsyncRateLimiter:
    """Async version of rate limiter"""
    
    def __init__(self, requests_per_second: int = 10, burst_size: int = 50):
        self.requests_per_second = requests_per_second
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_update = time.time()
        self.lock = asyncio.Lock()
    
    async def wait_if_needed_async(self):
        """Wait if rate limit would be exceeded (asynchronous)"""
        async with self.lock:
            now = time.time()
            
            # Add tokens based on time elapsed
            time_passed = now - self.last_update
            tokens_to_add = time_passed * self.requests_per_second
            self.tokens = min(self.burst_size, self.tokens + tokens_to_add)
            self.last_update = now
            
            if self.tokens < 1:
                # Need to wait
                wait_time = (1 - self.tokens) / self.requests_per_second
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1

# Custom Exception Classes
class NewsCatcherSDKError(Exception):
    """Base exception for NewsCatcher SDK"""
    pass

class NewsCatcherAPIError(NewsCatcherSDKError):
    """API request failed"""
    
    def __init__(self, message: str, status_code: Optional[int] = None, response_data: Optional[Dict] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data

class RateLimitError(NewsCatcherSDKError):
    """Rate limit exceeded"""
    
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after

class AuthenticationError(NewsCatcherSDKError):
    """Authentication failed"""
    pass

class ValidationError(NewsCatcherSDKError):
    """Request validation failed"""
    pass
```

## Research Requirements

**SDK Design Patterns:**
- Study best practices for Python API client design
- Research async/await patterns for HTTP clients
- Investigate connection pooling optimization strategies
- Study error handling patterns in production SDKs

**Rate Limiting Strategies:**
- Research token bucket vs sliding window algorithms
- Study distributed rate limiting patterns
- Investigate adaptive rate limiting based on API responses
- Research backoff strategies for different error types

**Performance Optimization:**
- Study connection reuse and keep-alive strategies
- Research HTTP/2 support in Python clients
- Investigate request batching and multiplexing
- Study caching strategies for API responses

**Developer Experience:**
- Research fluent interface design patterns
- Study IDE integration and auto-completion support
- Investigate debugging and logging best practices
- Research SDK testing strategies

## Usage Examples and Documentation

### Basic Usage Examples
```python
# Simple synchronous usage
with NewsCatcherClient(api_key="your_api_key") as client:
    results = client.search("python programming")
    for article in results.articles:
        print(f"{article.title} - {article.published_date}")

# Asynchronous usage for better performance
async def main():
    async with NewsCatcherAsyncClient(api_key="your_api_key") as client:
        # Single search
        results = await client.search("machine learning")
        
        # Concurrent searches
        queries = ["AI", "blockchain", "quantum computing"]
        all_results = await client.bulk_search(queries)
        
        # Streaming real-time articles
        async for article in client.stream_articles("breaking news"):
            print(f"New article: {article.title}")

# Advanced search with fluent interface
async def advanced_search_example():
    async with NewsCatcherAsyncClient(api_key="your_api_key") as client:
        search_builder = NewsSearchBuilder(client)
        
        results = await (search_builder
            .query("climate change")
            .from_sources(["reuters.com", "bbc.com"])
            .in_language("en")
            .sentiment("negative")
            .last_days(30)
            .sort_by("relevancy")
            .page_size(50)
            .execute_async())

# Analytics and insights
async def analytics_example():
    async with NewsCatcherAsyncClient(api_key="your_api_key") as client:
        analytics = NewsAnalytics(client)
        
        # Get trending topics
        trending = await analytics.get_trending_topics("7d")
        
        # Sentiment analysis
        sentiment = await analytics.get_sentiment_analysis("electric vehicles")
        
        # Source coverage
        coverage = await analytics.get_source_coverage("cryptocurrency")
```

### Pagination and Batch Processing
```python
class NewsPaginator:
    """Handle pagination automatically"""
    
    def __init__(self, client: NewsCatcherClient):
        self.client = client
    
    async def get_all_results(self, query: str, max_articles: int = 1000, **kwargs) -> List[Article]:
        """Get all results across multiple pages"""
        
        all_articles = []
        page = 1
        page_size = min(100, max_articles)  # API maximum per page
        
        while len(all_articles) < max_articles:
            try:
                results = await self.client.search_async(
                    query, 
                    page=page, 
                    page_size=page_size,
                    **kwargs
                )
                
                if not results.articles:
                    break  # No more results
                
                all_articles.extend(results.articles)
                
                # Check if we've reached the last page
                if page >= results.total_pages:
                    break
                
                page += 1
                
                # Respect rate limits
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error fetching page {page}: {e}")
                break
        
        return all_articles[:max_articles]
    
    async def batch_process_articles(self, query: str, processor_func, **kwargs) -> List:
        """Process articles in batches to avoid memory issues"""
        
        results = []
        page = 1
        
        while True:
            try:
                search_results = await self.client.search_async(
                    query, 
                    page=page, 
                    page_size=100,
                    **kwargs
                )
                
                if not search_results.articles:
                    break
                
                # Process this batch
                batch_results = await processor_func(search_results.articles)
                results.extend(batch_results)
                
                if page >= search_results.total_pages:
                    break
                
                page += 1
                await asyncio.sleep(0.1)  # Rate limiting
                
            except Exception as e:
                self.logger.error(f"Error processing batch {page}: {e}")
                break
        
        return results
```

## Testing Data Requirements

Store in `data/` directory:
- `data/sdk_tests/` - API response mocks and test cases
- `data/integration_tests/` - Full integration test scenarios
- `data/performance_tests/` - Load testing data and benchmarks
- `data/error_scenarios/` - Error response mocks and edge cases

### SDK Testing Framework
```python
import pytest
import pytest_asyncio
from unittest.mock import Mock, patch, AsyncMock

class TestNewsCatcherSDK:
    """Comprehensive SDK test suite"""
    
    @pytest.fixture
    def mock_api_response(self):
        """Mock API response for testing"""
        return {
            'status': 'ok',
            'total_hits': 100,
            'page': 1,
            'total_pages': 10,
            'page_size': 10,
            'articles': [
                {
                    'title': 'Test Article',
                    'link': 'https://example.com/article',
                    'published_date': '2023-01-01T10:00:00Z',
                    'author': 'Test Author',
                    'excerpt': 'Test excerpt',
                    'language': 'en',
                    'country': 'US'
                }
            ],
            'user_input': {'q': 'test query'}
        }
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return NewsCatcherClient(api_key="test_key", base_url="https://test-api.com")
    
    def test_search_response_parsing(self, mock_api_response):
        """Test that API responses are correctly parsed"""
        response = SearchResponse.from_dict(mock_api_response)
        
        assert response.status == 'ok'
        assert response.total_hits == 100
        assert len(response.articles) == 1
        assert response.articles[0].title == 'Test Article'
    
    @pytest.mark.asyncio
    async def test_async_search(self, client, mock_api_response):
        """Test async search functionality"""
        
        with patch.object(client, '_make_async_request', return_value=mock_api_response):
            async with client:
                results = await client.search_async("test query")
                assert len(results.articles) == 1
                assert results.articles[0].title == 'Test Article'
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, client):
        """Test rate limiting behavior"""
        
        rate_limiter = AsyncRateLimiter(requests_per_second=2, burst_size=5)
        
        start_time = time.time()
        
        # Make requests that should trigger rate limiting
        for _ in range(7):  # More than burst size
            await rate_limiter.wait_if_needed_async()
        
        elapsed = time.time() - start_time
        # Should take at least 1 second due to rate limiting
        assert elapsed >= 1.0
    
    @pytest.mark.asyncio
    async def test_bulk_search(self, client, mock_api_response):
        """Test concurrent bulk search functionality"""
        
        queries = ["query1", "query2", "query3"]
        
        with patch.object(client, '_make_async_request', return_value=mock_api_response):
            async with client:
                results = await client.bulk_search(queries)
                
                assert len(results) == 3
                for result in results:
                    assert isinstance(result, SearchResponse)
    
    def test_fluent_interface(self, client):
        """Test search builder fluent interface"""
        
        builder = NewsSearchBuilder(client)
        
        # Test method chaining
        search = (builder
                 .query("test")
                 .in_language("en")
                 .from_sources(["bbc.com"])
                 .last_days(7)
                 .sentiment("positive"))
        
        expected_params = {
            'q': 'test',
            'lang': 'en',
            'sources': 'bbc.com',
            'sentiment': 'positive'
        }
        
        # Check that parameters are correctly set
        for key, value in expected_params.items():
            assert search.query_params[key] == value
    
    @pytest.mark.asyncio
    async def test_error_handling(self, client):
        """Test error handling and retries"""
        
        # Mock API error response
        with patch.object(client, '_make_async_request', side_effect=aiohttp.ClientError("Network error")):
            async with client:
                with pytest.raises(NewsCatcherAPIError):
                    await client.search_async("test")
    
    @pytest.mark.asyncio
    async def test_streaming(self, client):
        """Test real-time article streaming"""
        
        # Mock WebSocket messages
        mock_messages = [
            {'type': 'article', 'article': {'title': 'Stream Article 1', 'link': 'https://example.com/1'}},
            {'type': 'article', 'article': {'title': 'Stream Article 2', 'link': 'https://example.com/2'}}
        ]
        
        with patch('aiohttp.ClientSession.ws_connect') as mock_ws:
            mock_ws.return_value.__aenter__.return_value.__aiter__.return_value = [
                Mock(type=aiohttp.WSMsgType.TEXT, json=Mock(return_value=msg)) 
                for msg in mock_messages
            ]
            
            async with client:
                articles = []
                async for article in client.stream_articles("test query"):
                    articles.append(article)
                    if len(articles) >= 2:
                        break
                
                assert len(articles) == 2
                assert articles[0].title == 'Stream Article 1'
```

## Performance Considerations

### Connection Pooling
- Use aiohttp connector with appropriate limits (100 total, 20 per host)
- Implement connection keep-alive for reduced latency
- Configure proper timeout values for different request types

### Memory Management
- Implement streaming for large result sets
- Use generators for pagination to avoid loading all results into memory
- Clear cache periodically to prevent memory leaks

### Error Recovery
- Exponential backoff with jitter for retries
- Circuit breaker pattern for persistent API failures
- Graceful degradation when certain features are unavailable

This Python SDK provides a comprehensive, production-ready interface to the NewsCatcher API with advanced features for developers building news-related applications.