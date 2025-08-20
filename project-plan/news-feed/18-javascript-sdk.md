# JavaScript/Node.js SDK for NewsCatcher API

## Overview
Modern JavaScript/TypeScript SDK supporting both Node.js and browser environments with Promise-based and async/await patterns, automatic TypeScript definitions, comprehensive error handling, and built-in request optimization.

## SDK Architecture

### Core Client Implementation
```typescript
import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import WebSocket from 'ws'; // Node.js only
import { EventEmitter } from 'events';

export interface NewsCatcherConfig {
  apiKey: string;
  baseURL?: string;
  timeout?: number;
  maxRetries?: number;
  rateLimit?: {
    requestsPerSecond: number;
    burstSize: number;
  };
  cache?: {
    enabled: boolean;
    ttl?: number;
    maxSize?: number;
  };
}

export class NewsCatcherClient extends EventEmitter {
  private apiKey: string;
  private client: AxiosInstance;
  private rateLimiter: RateLimiter;
  private cache: ResponseCache;
  private maxRetries: number;

  constructor(config: NewsCatcherConfig) {
    super();
    
    this.apiKey = config.apiKey;
    this.maxRetries = config.maxRetries || 3;
    
    // Initialize HTTP client
    this.client = axios.create({
      baseURL: config.baseURL || 'https://api.newscatcher.com/v2',
      timeout: config.timeout || 30000,
      headers: {
        'Authorization': `Bearer ${config.apiKey}`,
        'User-Agent': 'NewsCatcher-JS-SDK/1.0.0',
        'Content-Type': 'application/json'
      }
    });

    // Initialize rate limiter
    this.rateLimiter = new RateLimiter(
      config.rateLimit?.requestsPerSecond || 10,
      config.rateLimit?.burstSize || 50
    );

    // Initialize cache
    this.cache = new ResponseCache({
      enabled: config.cache?.enabled || true,
      ttl: config.cache?.ttl || 300000, // 5 minutes
      maxSize: config.cache?.maxSize || 1000
    });

    // Setup response interceptors
    this.setupInterceptors();
  }

  private setupInterceptors(): void {
    // Request interceptor for rate limiting
    this.client.interceptors.request.use(
      async (config) => {
        await this.rateLimiter.waitIfNeeded();
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => {
        this.emit('response', { status: response.status, url: response.config.url });
        return response;
      },
      async (error) => {
        return this.handleRequestError(error);
      }
    );
  }

  /**
   * Search for articles with comprehensive filtering options
   */
  async search(params: SearchParams): Promise<SearchResponse> {
    const cacheKey = this.generateCacheKey('search', params);
    
    // Check cache first
    const cachedResponse = this.cache.get(cacheKey);
    if (cachedResponse) {
      return cachedResponse;
    }

    const response = await this.makeRequest<SearchResponse>('GET', '/search', { params });
    
    // Cache successful response
    this.cache.set(cacheKey, response);
    
    return response;
  }

  /**
   * Get latest headlines
   */
  async getLatestHeadlines(params?: HeadlinesParams): Promise<HeadlinesResponse> {
    return this.makeRequest<HeadlinesResponse>('GET', '/latest_headlines', { params });
  }

  /**
   * Get available news sources
   */
  async getSources(params?: SourcesParams): Promise<SourcesResponse> {
    return this.makeRequest<SourcesResponse>('GET', '/sources', { params });
  }

  /**
   * Get article by ID
   */
  async getArticle(articleId: string): Promise<Article> {
    return this.makeRequest<Article>('GET', `/articles/${articleId}`);
  }

  /**
   * Get analytics for trending topics
   */
  async getTrendingTopics(timePeriod: string = '24h'): Promise<TrendingTopicsResponse> {
    return this.makeRequest<TrendingTopicsResponse>('GET', '/analytics/trending_topics', {
      params: { time_period: timePeriod }
    });
  }

  /**
   * Execute multiple searches concurrently
   */
  async bulkSearch(queries: string[], baseParams?: Partial<SearchParams>): Promise<SearchResponse[]> {
    const searchPromises = queries.map(query =>
      this.search({ q: query, ...baseParams })
    );

    const results = await Promise.allSettled(searchPromises);
    
    return results
      .filter((result): result is PromiseFulfilledResult<SearchResponse> => 
        result.status === 'fulfilled')
      .map(result => result.value);
  }

  /**
   * Stream articles in real-time
   */
  createArticleStream(params: StreamParams): ArticleStream {
    return new ArticleStream(this.apiKey, params);
  }

  private async makeRequest<T>(
    method: string, 
    url: string, 
    config?: AxiosRequestConfig
  ): Promise<T> {
    let lastError: Error;

    for (let attempt = 0; attempt <= this.maxRetries; attempt++) {
      try {
        const response: AxiosResponse<T> = await this.client.request({
          method,
          url,
          ...config
        });

        return response.data;

      } catch (error: any) {
        lastError = error;

        // Don't retry certain errors
        if (error.response?.status === 401 || error.response?.status === 403) {
          throw new AuthenticationError('Invalid API key or insufficient permissions');
        }

        if (error.response?.status === 400) {
          throw new ValidationError(`Invalid request parameters: ${error.response.data?.message || error.message}`);
        }

        // Rate limit handling
        if (error.response?.status === 429) {
          const retryAfter = parseInt(error.response.headers['retry-after'] || '60');
          
          if (attempt < this.maxRetries) {
            await this.sleep(retryAfter * 1000);
            continue;
          } else {
            throw new RateLimitError('Rate limit exceeded', retryAfter);
          }
        }

        // Retry on server errors and network issues
        if (attempt < this.maxRetries && this.isRetryableError(error)) {
          const backoffTime = Math.min(1000 * Math.pow(2, attempt), 10000);
          await this.sleep(backoffTime + Math.random() * 1000);
          continue;
        }
      }
    }

    throw new NewsCatcherAPIError(`Request failed after ${this.maxRetries + 1} attempts: ${lastError.message}`);
  }

  private isRetryableError(error: any): boolean {
    return (
      !error.response || // Network error
      error.response.status >= 500 || // Server error
      error.response.status === 408 || // Timeout
      error.code === 'ECONNRESET' ||
      error.code === 'ENOTFOUND'
    );
  }

  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  private generateCacheKey(endpoint: string, params: any): string {
    const paramString = JSON.stringify(params, Object.keys(params).sort());
    return `${endpoint}:${this.hashString(paramString)}`;
  }

  private hashString(str: string): string {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
      const char = str.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash; // Convert to 32-bit integer
    }
    return hash.toString();
  }
}
```

### TypeScript Definitions
```typescript
// Core interfaces and types
export interface Article {
  title: string;
  link: string;
  published_date?: string;
  author?: string;
  clean_url?: string;
  excerpt?: string;
  summary?: string;
  rights?: string;
  rank?: number;
  topic?: string;
  country?: string;
  language?: string;
  authors?: string[];
  media?: string;
  is_opinion?: boolean;
  twitter_account?: string;
  score?: number;
  _id?: string;
  sentiment?: 'positive' | 'negative' | 'neutral';
  sentiment_score?: number;
  entities?: EntityExtractionResult;
  cluster_id?: string;
}

export interface SearchParams {
  q: string; // Required search query
  search_in?: 'title' | 'content' | 'title_content';
  sources?: string | string[];
  not_sources?: string | string[];
  lang?: string | string[];
  not_lang?: string | string[];
  countries?: string | string[];
  not_countries?: string | string[];
  from?: string; // Date in YYYY/MM/DD format
  to?: string; // Date in YYYY/MM/DD format
  published_date_precision?: 'full' | 'timezone unknown' | 'date';
  sort_by?: 'relevancy' | 'date' | 'rank';
  ranked_only?: boolean;
  from_rank?: number;
  to_rank?: number;
  is_headline?: boolean;
  is_opinion?: boolean;
  paid_content?: boolean;
  parent_url?: string | string[];
  all_links?: string | string[];
  all_domain_links?: string | string[];
  word_count_min?: number;
  word_count_max?: number;
  page?: number;
  page_size?: number;
  include_nlp_data?: boolean;
  has_nlp?: boolean;
  theme?: string;
  not_theme?: string;
  ner_name?: string;
  title_sentiment_min?: number;
  title_sentiment_max?: number;
  content_sentiment_min?: number;
  content_sentiment_max?: number;
}

export interface SearchResponse {
  status: string;
  total_hits: number;
  page: number;
  total_pages: number;
  page_size: number;
  articles: Article[];
  user_input: SearchParams;
}

export interface HeadlinesParams {
  when?: string;
  by_parse_date?: boolean;
  sort_by?: 'relevancy' | 'date' | 'rank';
  lang?: string | string[];
  not_lang?: string | string[];
  countries?: string | string[];
  not_countries?: string | string[];
  sources?: string | string[];
  not_sources?: string | string[];
  topic?: string;
  page?: number;
  page_size?: number;
}

export interface Source {
  id: string;
  name: string;
  url: string;
  topic?: string;
  language?: string;
  country?: string;
}

export interface SourcesParams {
  lang?: string | string[];
  countries?: string | string[];
  predefined_sources?: string;
  include_additional_info?: boolean;
  from_rank?: number;
  to_rank?: number;
  source_name?: string;
  source_url?: string;
}

export interface SourcesResponse {
  status: string;
  sources: Source[];
}

export interface TrendingTopicsResponse {
  status: string;
  trends: TrendingTopic[];
  time_period: string;
  generated_at: string;
}

export interface TrendingTopic {
  topic: string;
  articles_count: number;
  growth_rate: number;
  sentiment_distribution: {
    positive: number;
    negative: number;
    neutral: number;
  };
}

// Error types
export class NewsCatcherSDKError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'NewsCatcherSDKError';
  }
}

export class NewsCatcherAPIError extends NewsCatcherSDKError {
  constructor(
    message: string,
    public statusCode?: number,
    public responseData?: any
  ) {
    super(message);
    this.name = 'NewsCatcherAPIError';
  }
}

export class RateLimitError extends NewsCatcherSDKError {
  constructor(
    message: string,
    public retryAfter?: number
  ) {
    super(message);
    this.name = 'RateLimitError';
  }
}

export class AuthenticationError extends NewsCatcherSDKError {
  constructor(message: string) {
    super(message);
    this.name = 'AuthenticationError';
  }
}

export class ValidationError extends NewsCatcherSDKError {
  constructor(message: string) {
    super(message);
    this.name = 'ValidationError';
  }
}
```

### Advanced Search Builder
```typescript
export class SearchBuilder {
  private params: Partial<SearchParams> = {};

  constructor(private client: NewsCatcherClient) {}

  /**
   * Set the main search query
   */
  query(searchTerm: string): SearchBuilder {
    this.params.q = searchTerm;
    return this;
  }

  /**
   * Search only in article titles
   */
  inTitle(titleQuery: string): SearchBuilder {
    this.params.search_in = 'title';
    this.params.q = `title:(${titleQuery})`;
    return this;
  }

  /**
   * Search only in article content
   */
  inContent(contentQuery: string): SearchBuilder {
    this.params.search_in = 'content';
    this.params.q = `content:(${contentQuery})`;
    return this;
  }

  /**
   * Filter by specific news sources
   */
  fromSources(sources: string | string[]): SearchBuilder {
    this.params.sources = Array.isArray(sources) ? sources.join(',') : sources;
    return this;
  }

  /**
   * Exclude specific news sources
   */
  excludeSources(sources: string | string[]): SearchBuilder {
    this.params.not_sources = Array.isArray(sources) ? sources.join(',') : sources;
    return this;
  }

  /**
   * Filter by language
   */
  inLanguage(language: string | string[]): SearchBuilder {
    this.params.lang = Array.isArray(language) ? language.join(',') : language;
    return this;
  }

  /**
   * Filter by countries
   */
  fromCountries(countries: string | string[]): SearchBuilder {
    this.params.countries = Array.isArray(countries) ? countries.join(',') : countries;
    return this;
  }

  /**
   * Set date range for search
   */
  dateRange(from: Date | string, to?: Date | string): SearchBuilder {
    this.params.from = this.formatDate(from);
    if (to) {
      this.params.to = this.formatDate(to);
    }
    return this;
  }

  /**
   * Search articles from last N days
   */
  lastDays(days: number): SearchBuilder {
    const fromDate = new Date();
    fromDate.setDate(fromDate.getDate() - days);
    this.params.from = this.formatDate(fromDate);
    return this;
  }

  /**
   * Sort results by field
   */
  sortBy(field: 'relevancy' | 'date' | 'rank', order: 'asc' | 'desc' = 'desc'): SearchBuilder {
    this.params.sort_by = order === 'desc' ? field : `-${field}`;
    return this;
  }

  /**
   * Set page size
   */
  pageSize(size: number): SearchBuilder {
    this.params.page_size = Math.min(size, 100); // API limit
    return this;
  }

  /**
   * Set page number
   */
  page(pageNum: number): SearchBuilder {
    this.params.page = pageNum;
    return this;
  }

  /**
   * Filter by sentiment
   */
  sentiment(sentiment: 'positive' | 'negative' | 'neutral'): SearchBuilder {
    this.params.content_sentiment_min = sentiment === 'positive' ? 0.1 : sentiment === 'negative' ? -1.0 : -0.1;
    this.params.content_sentiment_max = sentiment === 'positive' ? 1.0 : sentiment === 'negative' ? -0.1 : 0.1;
    return this;
  }

  /**
   * Include NLP data in response
   */
  includeNLPData(include: boolean = true): SearchBuilder {
    this.params.include_nlp_data = include;
    return this;
  }

  /**
   * Execute the search
   */
  async execute(): Promise<SearchResponse> {
    if (!this.params.q) {
      throw new ValidationError('Search query is required');
    }

    return this.client.search(this.params as SearchParams);
  }

  /**
   * Execute search and get all results across pages
   */
  async executeAll(maxArticles: number = 1000): Promise<Article[]> {
    const allArticles: Article[] = [];
    let currentPage = 1;
    const pageSize = Math.min(100, maxArticles);

    while (allArticles.length < maxArticles) {
      const searchParams = {
        ...this.params,
        page: currentPage,
        page_size: pageSize
      } as SearchParams;

      const results = await this.client.search(searchParams);
      
      if (!results.articles.length) {
        break; // No more results
      }

      allArticles.push(...results.articles);

      if (currentPage >= results.total_pages || allArticles.length >= maxArticles) {
        break;
      }

      currentPage++;
      
      // Small delay to respect rate limits
      await this.sleep(100);
    }

    return allArticles.slice(0, maxArticles);
  }

  private formatDate(date: Date | string): string {
    if (typeof date === 'string') {
      return date;
    }
    return date.toISOString().split('T')[0].replace(/-/g, '/');
  }

  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}
```

### Real-Time Streaming
```typescript
export interface StreamParams {
  q: string;
  sources?: string;
  countries?: string;
  lang?: string;
  sentiment?: string;
}

export class ArticleStream extends EventEmitter {
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;

  constructor(
    private apiKey: string,
    private params: StreamParams
  ) {
    super();
  }

  /**
   * Start streaming articles
   */
  start(): void {
    this.connect();
  }

  /**
   * Stop streaming articles
   */
  stop(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  private connect(): void {
    const wsUrl = `wss://api.newscatcher.com/v2/stream`;
    
    this.ws = new WebSocket(wsUrl, {
      headers: {
        'Authorization': `Bearer ${this.apiKey}`
      }
    });

    this.ws.on('open', () => {
      this.emit('connected');
      this.reconnectAttempts = 0;
      
      // Send subscription message
      this.ws!.send(JSON.stringify({
        action: 'subscribe',
        ...this.params
      }));
    });

    this.ws.on('message', (data: string) => {
      try {
        const message = JSON.parse(data);
        
        if (message.type === 'article') {
          this.emit('article', message.article);
        } else if (message.type === 'error') {
          this.emit('error', new Error(message.message));
        }
      } catch (error) {
        this.emit('error', new Error(`Failed to parse message: ${error}`));
      }
    });

    this.ws.on('close', (code: number) => {
      this.emit('disconnected', code);
      
      // Attempt reconnection if not intentionally closed
      if (code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
        setTimeout(() => {
          this.reconnectAttempts++;
          this.emit('reconnecting', this.reconnectAttempts);
          this.connect();
        }, this.reconnectDelay * Math.pow(2, this.reconnectAttempts));
      }
    });

    this.ws.on('error', (error: Error) => {
      this.emit('error', error);
    });
  }
}
```

### Rate Limiting Implementation
```typescript
class RateLimiter {
  private tokens: number;
  private lastRefill: number;
  private readonly tokensPerSecond: number;
  private readonly bucketSize: number;

  constructor(requestsPerSecond: number = 10, burstSize: number = 50) {
    this.tokensPerSecond = requestsPerSecond;
    this.bucketSize = burstSize;
    this.tokens = burstSize;
    this.lastRefill = Date.now();
  }

  async waitIfNeeded(): Promise<void> {
    const now = Date.now();
    const timePassed = (now - this.lastRefill) / 1000;
    
    // Add tokens based on time passed
    this.tokens = Math.min(
      this.bucketSize,
      this.tokens + (timePassed * this.tokensPerSecond)
    );
    this.lastRefill = now;

    if (this.tokens < 1) {
      // Calculate wait time
      const waitTime = ((1 - this.tokens) / this.tokensPerSecond) * 1000;
      await this.sleep(waitTime);
      this.tokens = 0;
    } else {
      this.tokens -= 1;
    }
  }

  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

class ResponseCache {
  private cache: Map<string, CacheEntry> = new Map();
  private readonly ttl: number;
  private readonly maxSize: number;
  private readonly enabled: boolean;

  constructor(config: { enabled: boolean; ttl: number; maxSize: number }) {
    this.enabled = config.enabled;
    this.ttl = config.ttl;
    this.maxSize = config.maxSize;
    
    // Clean expired entries every 5 minutes
    setInterval(() => this.cleanExpiredEntries(), 5 * 60 * 1000);
  }

  get<T>(key: string): T | null {
    if (!this.enabled) return null;

    const entry = this.cache.get(key);
    if (!entry) return null;

    if (Date.now() - entry.timestamp > this.ttl) {
      this.cache.delete(key);
      return null;
    }

    return entry.data as T;
  }

  set<T>(key: string, data: T): void {
    if (!this.enabled) return;

    // Remove oldest entries if cache is full
    if (this.cache.size >= this.maxSize) {
      const firstKey = this.cache.keys().next().value;
      this.cache.delete(firstKey);
    }

    this.cache.set(key, {
      data,
      timestamp: Date.now()
    });
  }

  private cleanExpiredEntries(): void {
    const now = Date.now();
    for (const [key, entry] of this.cache.entries()) {
      if (now - entry.timestamp > this.ttl) {
        this.cache.delete(key);
      }
    }
  }
}

interface CacheEntry {
  data: any;
  timestamp: number;
}
```

### Browser-Compatible Version
```typescript
// Browser-specific implementation using fetch API
export class NewsCatcherBrowserClient {
  private apiKey: string;
  private baseURL: string;
  private timeout: number;
  private rateLimiter: BrowserRateLimiter;

  constructor(config: NewsCatcherConfig) {
    this.apiKey = config.apiKey;
    this.baseURL = config.baseURL || 'https://api.newscatcher.com/v2';
    this.timeout = config.timeout || 30000;
    this.rateLimiter = new BrowserRateLimiter();
  }

  async search(params: SearchParams): Promise<SearchResponse> {
    const url = new URL(`${this.baseURL}/search`);
    
    // Add query parameters
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        url.searchParams.append(key, String(value));
      }
    });

    return this.makeRequest(url.toString());
  }

  async getLatestHeadlines(params?: HeadlinesParams): Promise<HeadlinesResponse> {
    const url = new URL(`${this.baseURL}/latest_headlines`);
    
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          url.searchParams.append(key, String(value));
        }
      });
    }

    return this.makeRequest(url.toString());
  }

  private async makeRequest<T>(url: string): Promise<T> {
    await this.rateLimiter.waitIfNeeded();

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.timeout);

    try {
      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${this.apiKey}`,
          'Content-Type': 'application/json',
          'User-Agent': 'NewsCatcher-Browser-SDK/1.0.0'
        },
        signal: controller.signal
      });

      clearTimeout(timeoutId);

      if (response.status === 429) {
        const retryAfter = parseInt(response.headers.get('Retry-After') || '60');
        throw new RateLimitError('Rate limit exceeded', retryAfter);
      }

      if (response.status === 401 || response.status === 403) {
        throw new AuthenticationError('Invalid API key or insufficient permissions');
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new NewsCatcherAPIError(
          `API request failed: ${response.statusText}`,
          response.status,
          errorData
        );
      }

      return await response.json();

    } catch (error) {
      clearTimeout(timeoutId);
      
      if (error.name === 'AbortError') {
        throw new NewsCatcherAPIError('Request timeout');
      }
      
      throw error;
    }
  }
}

// Browser-compatible rate limiter
class BrowserRateLimiter {
  private tokens: number;
  private lastRefill: number;
  private readonly tokensPerSecond: number;
  private readonly bucketSize: number;

  constructor(requestsPerSecond: number = 10, burstSize: number = 50) {
    this.tokensPerSecond = requestsPerSecond;
    this.bucketSize = burstSize;
    this.tokens = burstSize;
    this.lastRefill = performance.now();
  }

  async waitIfNeeded(): Promise<void> {
    const now = performance.now();
    const timePassed = (now - this.lastRefill) / 1000;
    
    this.tokens = Math.min(
      this.bucketSize,
      this.tokens + (timePassed * this.tokensPerSecond)
    );
    this.lastRefill = now;

    if (this.tokens < 1) {
      const waitTime = ((1 - this.tokens) / this.tokensPerSecond) * 1000;
      await new Promise(resolve => setTimeout(resolve, waitTime));
      this.tokens = 0;
    } else {
      this.tokens -= 1;
    }
  }
}
```

### Advanced Analytics Module
```typescript
export class NewsAnalytics {
  constructor(private client: NewsCatcherClient) {}

  /**
   * Get comprehensive analytics for a search query
   */
  async analyzeQuery(query: string, options?: AnalyticsOptions): Promise<QueryAnalytics> {
    const timeRange = options?.timeRange || '7d';
    const includeEntities = options?.includeEntities || true;
    const includeSentiment = options?.includeSentiment || true;

    // Get search results with NLP data
    const searchResults = await this.client.search({
      q: query,
      include_nlp_data: true,
      page_size: 100,
      from: this.getDateFromRange(timeRange)
    });

    const analytics: QueryAnalytics = {
      query,
      totalArticles: searchResults.total_hits,
      timeRange,
      sourceDistribution: {},
      languageDistribution: {},
      countryDistribution: {},
      sentimentAnalysis: null,
      entityAnalysis: null,
      temporalTrends: [],
      topSources: []
    };

    // Analyze source distribution
    searchResults.articles.forEach(article => {
      const domain = this.extractDomain(article.clean_url || article.link);
      analytics.sourceDistribution[domain] = (analytics.sourceDistribution[domain] || 0) + 1;
    });

    // Analyze language distribution
    searchResults.articles.forEach(article => {
      if (article.language) {
        analytics.languageDistribution[article.language] = 
          (analytics.languageDistribution[article.language] || 0) + 1;
      }
    });

    // Analyze country distribution
    searchResults.articles.forEach(article => {
      if (article.country) {
        analytics.countryDistribution[article.country] = 
          (analytics.countryDistribution[article.country] || 0) + 1;
      }
    });

    // Sentiment analysis
    if (includeSentiment) {
      analytics.sentimentAnalysis = this.analyzeSentiment(searchResults.articles);
    }

    // Entity analysis
    if (includeEntities) {
      analytics.entityAnalysis = this.analyzeEntities(searchResults.articles);
    }

    // Get top sources
    analytics.topSources = Object.entries(analytics.sourceDistribution)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 10)
      .map(([source, count]) => ({ source, count }));

    return analytics;
  }

  /**
   * Track trending topics over time
   */
  async getTrendingAnalysis(topics: string[], timeRange: string = '7d'): Promise<TrendingAnalysis> {
    const trends: TopicTrend[] = [];

    for (const topic of topics) {
      const dailyData = await this.getDailyTrendData(topic, timeRange);
      trends.push({
        topic,
        dailyVolume: dailyData,
        totalMentions: dailyData.reduce((sum, day) => sum + day.count, 0),
        averageSentiment: this.calculateAverageSentiment(dailyData),
        growthRate: this.calculateGrowthRate(dailyData)
      });
    }

    return {
      timeRange,
      topics: trends,
      mostTrending: trends.sort((a, b) => b.growthRate - a.growthRate)[0],
      overallSentiment: this.calculateOverallSentiment(trends)
    };
  }

  private async getDailyTrendData(topic: string, timeRange: string): Promise<DailyTrendData[]> {
    const days = this.parseDaysFromRange(timeRange);
    const dailyData: DailyTrendData[] = [];

    for (let i = days - 1; i >= 0; i--) {
      const date = new Date();
      date.setDate(date.getDate() - i);
      const fromDate = this.formatDate(date);
      
      const toDate = new Date(date);
      toDate.setDate(toDate.getDate() + 1);
      const toDateStr = this.formatDate(toDate);

      try {
        const results = await this.client.search({
          q: topic,
          from: fromDate,
          to: toDateStr,
          page_size: 100,
          include_nlp_data: true
        });

        const avgSentiment = this.calculateDaySentiment(results.articles);

        dailyData.push({
          date: fromDate,
          count: results.total_hits,
          averageSentiment: avgSentiment
        });

      } catch (error) {
        console.error(`Error fetching data for ${fromDate}:`, error);
        dailyData.push({
          date: fromDate,
          count: 0,
          averageSentiment: 0
        });
      }

      // Rate limiting delay
      await new Promise(resolve => setTimeout(resolve, 200));
    }

    return dailyData;
  }

  private analyzeSentiment(articles: Article[]): SentimentAnalysis {
    const sentimentCounts = { positive: 0, negative: 0, neutral: 0 };
    const sentimentScores: number[] = [];

    articles.forEach(article => {
      if (article.sentiment) {
        sentimentCounts[article.sentiment]++;
      }
      if (article.sentiment_score !== undefined) {
        sentimentScores.push(article.sentiment_score);
      }
    });

    return {
      distribution: sentimentCounts,
      averageScore: sentimentScores.length > 0 
        ? sentimentScores.reduce((a, b) => a + b, 0) / sentimentScores.length 
        : 0,
      totalAnalyzed: Object.values(sentimentCounts).reduce((a, b) => a + b, 0)
    };
  }

  private analyzeEntities(articles: Article[]): EntityAnalysis {
    const personCounts: Record<string, number> = {};
    const organizationCounts: Record<string, number> = {};
    const locationCounts: Record<string, number> = {};

    articles.forEach(article => {
      if (article.entities) {
        // Count person mentions
        article.entities.persons?.forEach(person => {
          personCounts[person] = (personCounts[person] || 0) + 1;
        });

        // Count organization mentions
        article.entities.organizations?.forEach(org => {
          organizationCounts[org] = (organizationCounts[org] || 0) + 1;
        });

        // Count location mentions
        article.entities.locations?.forEach(location => {
          locationCounts[location] = (locationCounts[location] || 0) + 1;
        });
      }
    });

    return {
      topPersons: this.getTopEntities(personCounts, 10),
      topOrganizations: this.getTopEntities(organizationCounts, 10),
      topLocations: this.getTopEntities(locationCounts, 10),
      totalUniquePersons: Object.keys(personCounts).length,
      totalUniqueOrganizations: Object.keys(organizationCounts).length,
      totalUniqueLocations: Object.keys(locationCounts).length
    };
  }

  private getTopEntities(counts: Record<string, number>, limit: number): EntityMention[] {
    return Object.entries(counts)
      .sort(([,a], [,b]) => b - a)
      .slice(0, limit)
      .map(([entity, count]) => ({ entity, count }));
  }
}
```

## Research Requirements

**Modern JavaScript Patterns:**
- Study async/await best practices in SDK design
- Research Promise-based API patterns and error handling
- Investigate modern bundling strategies (Webpack, Rollup, esbuild)
- Study tree-shaking optimization for browser bundles

**TypeScript Integration:**
- Research advanced TypeScript patterns for API clients
- Study generic type constraints for search parameters
- Investigate declaration file generation and distribution
- Research conditional types for different client configurations

**Browser Compatibility:**
- Study CORS handling in browser environments
- Research WebSocket polyfills for older browsers
- Investigate service worker integration for offline support
- Study Progressive Web App integration patterns

**Performance Optimization:**
- Research HTTP/2 connection multiplexing in browsers
- Study request deduplication strategies
- Investigate intelligent caching with Cache API
- Research background sync for mobile applications

## Package Configuration

### package.json
```json
{
  "name": "@newscatcher/sdk",
  "version": "1.0.0",
  "description": "Official JavaScript/TypeScript SDK for NewsCatcher API",
  "main": "dist/index.js",
  "types": "dist/index.d.ts",
  "browser": "dist/browser.js",
  "module": "dist/index.esm.js",
  "scripts": {
    "build": "rollup -c",
    "build:types": "tsc --declaration --emitDeclarationOnly --outDir dist",
    "test": "jest",
    "test:coverage": "jest --coverage",
    "lint": "eslint src/**/*.ts",
    "prepublishOnly": "npm run build && npm run build:types"
  },
  "keywords": ["news", "api", "newscatcher", "journalism", "media"],
  "repository": {
    "type": "git",
    "url": "https://github.com/newscatcher/newscatcher-js-sdk"
  },
  "dependencies": {
    "axios": "^1.6.0",
    "ws": "^8.14.0"
  },
  "devDependencies": {
    "@types/node": "^20.0.0",
    "@types/ws": "^8.5.0",
    "@typescript-eslint/eslint-plugin": "^6.0.0",
    "@typescript-eslint/parser": "^6.0.0",
    "eslint": "^8.0.0",
    "jest": "^29.0.0",
    "rollup": "^4.0.0",
    "typescript": "^5.0.0"
  },
  "engines": {
    "node": ">=16.0.0"
  }
}
```

### Testing Data Requirements

Store in `data/` directory:
- `data/js_sdk_tests/` - Mock API responses and test fixtures
- `data/integration_tests/` - Full integration test scenarios
- `data/browser_tests/` - Browser-specific test cases
- `data/performance_benchmarks/` - Performance testing data

### Comprehensive Test Suite
```typescript
import { NewsCatcherClient, SearchBuilder, NewsAnalytics } from '../src/index';
import { NewsCatcherAPIError, RateLimitError, ValidationError } from '../src/errors';

describe('NewsCatcher SDK', () => {
  let client: NewsCatcherClient;
  
  beforeEach(() => {
    client = new NewsCatcherClient({
      apiKey: 'test_api_key',
      baseURL: 'https://test-api.newscatcher.com'
    });
  });

  describe('Search functionality', () => {
    test('should perform basic search', async () => {
      // Mock successful API response
      const mockResponse = {
        status: 'ok',
        total_hits: 50,
        page: 1,
        total_pages: 5,
        page_size: 10,
        articles: [
          {
            title: 'Test Article',
            link: 'https://example.com/article',
            published_date: '2023-01-01T10:00:00Z'
          }
        ]
      };

      jest.spyOn(client, 'search').mockResolvedValue(mockResponse);

      const results = await client.search({ q: 'test query' });
      
      expect(results.status).toBe('ok');
      expect(results.total_hits).toBe(50);
      expect(results.articles).toHaveLength(1);
      expect(results.articles[0].title).toBe('Test Article');
    });

    test('should handle search builder fluent interface', async () => {
      const searchBuilder = new SearchBuilder(client);
      
      const mockExecute = jest.fn().mockResolvedValue({
        status: 'ok',
        articles: []
      });
      
      jest.spyOn(searchBuilder, 'execute').mockImplementation(mockExecute);

      await searchBuilder
        .query('artificial intelligence')
        .inLanguage('en')
        .fromSources(['bbc.com', 'reuters.com'])
        .lastDays(7)
        .sentiment('positive')
        .pageSize(50)
        .execute();

      expect(mockExecute).toHaveBeenCalled();
    });

    test('should handle pagination correctly', async () => {
      const mockResponses = [
        { articles: [{ title: 'Article 1' }, { title: 'Article 2' }], total_pages: 2 },
        { articles: [{ title: 'Article 3' }, { title: 'Article 4' }], total_pages: 2 }
      ];

      let callCount = 0;
      jest.spyOn(client, 'search').mockImplementation(async () => {
        return mockResponses[callCount++];
      });

      const searchBuilder = new SearchBuilder(client);
      const allArticles = await searchBuilder.query('test').executeAll(4);

      expect(allArticles).toHaveLength(4);
      expect(allArticles[0].title).toBe('Article 1');
      expect(allArticles[3].title).toBe('Article 4');
    });
  });

  describe('Error handling', () => {
    test('should handle rate limit errors', async () => {
      const rateLimitError = new RateLimitError('Rate limit exceeded', 60);
      jest.spyOn(client, 'search').mockRejectedValue(rateLimitError);

      await expect(client.search({ q: 'test' }))
        .rejects
        .toThrow(RateLimitError);
    });

    test('should handle authentication errors', async () => {
      const authError = new AuthenticationError('Invalid API key');
      jest.spyOn(client, 'search').mockRejectedValue(authError);

      await expect(client.search({ q: 'test' }))
        .rejects
        .toThrow(AuthenticationError);
    });

    test('should validate required parameters', async () => {
      const searchBuilder = new SearchBuilder(client);

      await expect(searchBuilder.execute())
        .rejects
        .toThrow(ValidationError);
    });
  });

  describe('Analytics functionality', () => {
    test('should analyze query sentiment', async () => {
      const mockArticles = [
        { sentiment: 'positive', sentiment_score: 0.8 },
        { sentiment: 'negative', sentiment_score: -0.6 },
        { sentiment: 'neutral', sentiment_score: 0.1 }
      ];

      jest.spyOn(client, 'search').mockResolvedValue({
        articles: mockArticles,
        total_hits: 3
      });

      const analytics = new NewsAnalytics(client);
      const queryAnalytics = await analytics.analyzeQuery('test query');

      expect(queryAnalytics.sentimentAnalysis).toBeDefined();
      expect(queryAnalytics.sentimentAnalysis.distribution.positive).toBe(1);
      expect(queryAnalytics.sentimentAnalysis.distribution.negative).toBe(1);
      expect(queryAnalytics.sentimentAnalysis.distribution.neutral).toBe(1);
    });
  });

  describe('Rate limiting', () => {
    test('should respect rate limits', async () => {
      const rateLimiter = new RateLimiter(2, 5); // 2 requests per second, burst of 5
      
      const startTime = Date.now();
      
      // Make 7 requests (more than burst size)
      for (let i = 0; i < 7; i++) {
        await rateLimiter.waitIfNeeded();
      }
      
      const elapsed = Date.now() - startTime;
      
      // Should take at least 1 second due to rate limiting
      expect(elapsed).toBeGreaterThanOrEqual(1000);
    });
  });
});
```

## Browser Integration Guide

### CDN Usage
```html
<!DOCTYPE html>
<html>
<head>
    <title>NewsCatcher Browser Example</title>
</head>
<body>
    <div id="articles"></div>
    
    <script src="https://cdn.jsdelivr.net/npm/@newscatcher/sdk@1.0.0/dist/browser.min.js"></script>
    <script>
        const client = new NewsCatcher.BrowserClient({
            apiKey: 'your_api_key_here'
        });

        async function loadArticles() {
            try {
                const results = await client.search({
                    q: 'javascript',
                    lang: 'en',
                    page_size: 10
                });

                const articlesDiv = document.getElementById('articles');
                articlesDiv.innerHTML = results.articles
                    .map(article => `
                        <div class="article">
                            <h3><a href="${article.link}" target="_blank">${article.title}</a></h3>
                            <p><strong>Source:</strong> ${article.clean_url}</p>
                            <p><strong>Published:</strong> ${article.published_date}</p>
                            <p>${article.excerpt}</p>
                        </div>
                    `)
                    .join('');

            } catch (error) {
                console.error('Error loading articles:', error);
                document.getElementById('articles').innerHTML = 
                    `<p>Error loading articles: ${error.message}</p>`;
            }
        }

        // Load articles when page loads
        window.addEventListener('load', loadArticles);
    </script>
</body>
</html>
```

### React Integration Example
```typescript
import React, { useState, useEffect, useCallback } from 'react';
import { NewsCatcherClient, Article, SearchParams } from '@newscatcher/sdk';

interface UseNewsSearchResult {
  articles: Article[];
  loading: boolean;
  error: string | null;
  totalHits: number;
  search: (params: SearchParams) => Promise<void>;
  loadMore: () => Promise<void>;
  hasMore: boolean;
}

export function useNewsSearch(apiKey: string): UseNewsSearchResult {
  const [client] = useState(() => new NewsCatcherClient({ apiKey }));
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [totalHits, setTotalHits] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [lastParams, setLastParams] = useState<SearchParams | null>(null);
  const [hasMore, setHasMore] = useState(false);

  const search = useCallback(async (params: SearchParams) => {
    setLoading(true);
    setError(null);
    setArticles([]);
    setCurrentPage(1);
    setLastParams(params);

    try {
      const results = await client.search(params);
      setArticles(results.articles);
      setTotalHits(results.total_hits);
      setHasMore(results.page < results.total_pages);
    } catch (err: any) {
      setError(err.message || 'An error occurred while searching');
    } finally {
      setLoading(false);
    }
  }, [client]);

  const loadMore = useCallback(async () => {
    if (!lastParams || !hasMore || loading) return;

    setLoading(true);
    setError(null);

    try {
      const nextPage = currentPage + 1;
      const results = await client.search({
        ...lastParams,
        page: nextPage
      });

      setArticles(prev => [...prev, ...results.articles]);
      setCurrentPage(nextPage);
      setHasMore(nextPage < results.total_pages);
    } catch (err: any) {
      setError(err.message || 'An error occurred while loading more articles');
    } finally {
      setLoading(false);
    }
  }, [client, lastParams, currentPage, hasMore, loading]);

  return {
    articles,
    loading,
    error,
    totalHits,
    search,
    loadMore,
    hasMore
  };
}

// Example React component
export const NewsSearchComponent: React.FC<{ apiKey: string }> = ({ apiKey }) => {
  const { articles, loading, error, totalHits, search, loadMore, hasMore } = useNewsSearch(apiKey);
  const [query, setQuery] = useState('');

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      await search({ q: query.trim() });
    }
  };

  return (
    <div className="news-search">
      <form onSubmit={handleSearch} className="search-form">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search for news..."
          className="search-input"
        />
        <button type="submit" disabled={loading} className="search-button">
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {totalHits > 0 && (
        <div className="results-info">
          Found {totalHits.toLocaleString()} articles
        </div>
      )}

      <div className="articles">
        {articles.map((article, index) => (
          <div key={`${article._id || article.link}-${index}`} className="article">
            <h3>
              <a href={article.link} target="_blank" rel="noopener noreferrer">
                {article.title}
              </a>
            </h3>
            <div className="article-meta">
              <span>{article.clean_url}</span>
              {article.published_date && (
                <span> • {new Date(article.published_date).toLocaleDateString()}</span>
              )}
              {article.author && <span> • {article.author}</span>}
            </div>
            {article.excerpt && <p className="excerpt">{article.excerpt}</p>}
          </div>
        ))}
      </div>

      {hasMore && (
        <button 
          onClick={loadMore} 
          disabled={loading}
          className="load-more-button"
        >
          {loading ? 'Loading...' : 'Load More'}
        </button>
      )}
    </div>
  );
};
```

This JavaScript SDK provides comprehensive access to the NewsCatcher API with modern JavaScript patterns, TypeScript support, and optimization for both Node.js and browser environments.