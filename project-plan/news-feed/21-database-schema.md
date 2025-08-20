# Database Schema Design

## Overview
Comprehensive database schema design for NewsCatcher-style news API supporting 1M+ articles per day with optimized indexing, partitioning strategies, multi-database architecture (PostgreSQL, Elasticsearch, Redis), and efficient data relationships.

## PostgreSQL Primary Database Schema

### Core Tables Structure
```sql
-- Sources table for managing 90,000+ news sources
CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    url VARCHAR(500) NOT NULL UNIQUE,
    domain VARCHAR(255) NOT NULL,
    rss_url VARCHAR(500),
    language VARCHAR(10),
    country VARCHAR(3),
    category VARCHAR(100),
    authority_score DECIMAL(5,4) DEFAULT 0.5000,
    trust_score DECIMAL(5,4) DEFAULT 0.5000,
    popularity_rank INTEGER,
    crawl_frequency INTEGER DEFAULT 3600, -- seconds
    last_crawled TIMESTAMP WITH TIME ZONE,
    next_crawl TIMESTAMP WITH TIME ZONE,
    active BOOLEAN DEFAULT true,
    health_status VARCHAR(20) DEFAULT 'unknown',
    consecutive_failures INTEGER DEFAULT 0,
    total_articles_collected BIGINT DEFAULT 0,
    robots_txt_allowed BOOLEAN DEFAULT true,
    rate_limit_delay INTEGER DEFAULT 1000, -- milliseconds
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for sources table
CREATE INDEX idx_sources_domain ON sources(domain);
CREATE INDEX idx_sources_active_next_crawl ON sources(active, next_crawl) WHERE active = true;
CREATE INDEX idx_sources_country_language ON sources(country, language);
CREATE INDEX idx_sources_authority_score ON sources(authority_score DESC);
CREATE INDEX idx_sources_health_status ON sources(health_status) WHERE health_status != 'healthy';

-- Articles table with partitioning by date
CREATE TABLE articles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES sources(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    link VARCHAR(1000) NOT NULL,
    clean_url VARCHAR(500),
    canonical_url VARCHAR(500), -- For deduplication
    content_hash VARCHAR(64), -- SHA-256 of content for deduplication
    minhash_signature BIGINT[], -- MinHash for near-duplicate detection
    simhash_signature BIGINT, -- SimHash for duplicate detection
    author VARCHAR(500),
    authors TEXT[], -- Array of author names
    published_date TIMESTAMP WITH TIME ZONE,
    crawled_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed_date TIMESTAMP WITH TIME ZONE,
    
    -- Content fields
    excerpt TEXT,
    content TEXT,
    word_count INTEGER,
    reading_time_minutes INTEGER,
    
    -- Metadata
    language VARCHAR(10),
    country VARCHAR(3),
    media_type VARCHAR(50), -- 'text', 'video', 'podcast', etc.
    
    -- Classification
    topic VARCHAR(100),
    category VARCHAR(100),
    theme VARCHAR(100),
    iptc_codes VARCHAR(50)[],
    iab_categories VARCHAR(100)[],
    
    -- Quality and ranking
    quality_score DECIMAL(5,4),
    authority_score DECIMAL(5,4),
    popularity_score DECIMAL(5,4),
    engagement_score DECIMAL(5,4),
    
    -- SEO and social
    meta_description TEXT,
    meta_keywords TEXT[],
    social_shares_count INTEGER DEFAULT 0,
    
    -- Processing flags
    is_duplicate BOOLEAN DEFAULT false,
    is_headline BOOLEAN DEFAULT false,
    is_opinion BOOLEAN DEFAULT false,
    is_paid_content BOOLEAN DEFAULT false,
    is_breaking BOOLEAN DEFAULT false,
    
    -- Search optimization
    search_vector tsvector, -- Full-text search
    title_vector tsvector,  -- Title-only search
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (published_date);

-- Create monthly partitions for articles (example for 2023-2024)
CREATE TABLE articles_2023_01 PARTITION OF articles 
    FOR VALUES FROM ('2023-01-01') TO ('2023-02-01');
CREATE TABLE articles_2023_02 PARTITION OF articles 
    FOR VALUES FROM ('2023-02-01') TO ('2023-03-01');
-- ... continue for all months

-- Indexes for articles table
CREATE INDEX idx_articles_source_published ON articles(source_id, published_date DESC);
CREATE INDEX idx_articles_published_date ON articles(published_date DESC);
CREATE INDEX idx_articles_content_hash ON articles(content_hash);
CREATE INDEX idx_articles_canonical_url ON articles(canonical_url);
CREATE INDEX idx_articles_language_country ON articles(language, country);
CREATE INDEX idx_articles_topic_category ON articles(topic, category);
CREATE INDEX idx_articles_is_breaking ON articles(is_breaking) WHERE is_breaking = true;
CREATE INDEX idx_articles_search_vector ON articles USING gin(search_vector);
CREATE INDEX idx_articles_title_vector ON articles USING gin(title_vector);
CREATE INDEX idx_articles_quality_score ON articles(quality_score DESC);

-- Unique constraint for deduplication
CREATE UNIQUE INDEX idx_articles_unique_content ON articles(content_hash, source_id) 
    WHERE is_duplicate = false;
```

### Advanced Data Relationships
```sql
-- Named entities table
CREATE TABLE entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(500) NOT NULL,
    entity_type VARCHAR(50) NOT NULL, -- 'PERSON', 'ORG', 'LOCATION', 'MISC'
    canonical_name VARCHAR(500), -- Resolved/disambiguated name
    description TEXT,
    confidence_score DECIMAL(5,4),
    knowledge_graph_id VARCHAR(100), -- External KB ID (Wikidata, DBpedia)
    aliases TEXT[], -- Alternative names
    metadata JSONB, -- Additional entity data
    first_seen TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_seen TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    mention_count BIGINT DEFAULT 1,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_entities_type_name ON entities(entity_type, name);
CREATE INDEX idx_entities_canonical ON entities(canonical_name);
CREATE INDEX idx_entities_mention_count ON entities(mention_count DESC);
CREATE INDEX idx_entities_last_seen ON entities(last_seen DESC);

-- Article-entity relationships
CREATE TABLE article_entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    entity_id UUID REFERENCES entities(id) ON DELETE CASCADE,
    mention_count INTEGER DEFAULT 1,
    salience_score DECIMAL(5,4), -- How prominent in the article
    sentiment_about_entity DECIMAL(5,4), -- Sentiment toward this entity
    positions INTEGER[], -- Character positions in text
    context_snippets TEXT[], -- Text snippets mentioning entity
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_article_entities_unique ON article_entities(article_id, entity_id);
CREATE INDEX idx_article_entities_salience ON article_entities(salience_score DESC);
CREATE INDEX idx_article_entities_sentiment ON article_entities(sentiment_about_entity);

-- Article clusters table
CREATE TABLE article_clusters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_hash VARCHAR(64) UNIQUE, -- Hash of cluster centroid
    representative_article_id UUID REFERENCES articles(id),
    title VARCHAR(500), -- Auto-generated cluster title
    description TEXT, -- Auto-generated cluster description
    
    -- Cluster metadata
    article_count INTEGER DEFAULT 0,
    coherence_score DECIMAL(5,4),
    diversity_score DECIMAL(5,4),
    authority_score DECIMAL(5,4), -- Based on source authority
    
    -- Temporal information
    first_article_date TIMESTAMP WITH TIME ZONE,
    last_article_date TIMESTAMP WITH TIME ZONE,
    cluster_lifespan_hours INTEGER,
    
    -- Geographic and language info
    primary_language VARCHAR(10),
    primary_country VARCHAR(3),
    geographic_scope VARCHAR(20), -- 'local', 'national', 'international'
    
    -- Topics and themes
    dominant_topics TEXT[],
    themes JSONB,
    sentiment_distribution JSONB, -- {positive: 0.4, negative: 0.2, neutral: 0.4}
    
    -- Clustering algorithm info
    algorithm_used VARCHAR(50),
    clustering_parameters JSONB,
    
    -- Status
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'merged', 'split', 'archived'
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_clusters_representative_article ON article_clusters(representative_article_id);
CREATE INDEX idx_clusters_article_count ON article_clusters(article_count DESC);
CREATE INDEX idx_clusters_coherence_score ON article_clusters(coherence_score DESC);
CREATE INDEX idx_clusters_last_article_date ON article_clusters(last_article_date DESC);
CREATE INDEX idx_clusters_status ON article_clusters(status);
CREATE INDEX idx_clusters_themes ON article_clusters USING gin(themes);

-- Article-cluster relationships
CREATE TABLE article_cluster_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    cluster_id UUID REFERENCES article_clusters(id) ON DELETE CASCADE,
    similarity_score DECIMAL(5,4), -- Similarity to cluster centroid
    assignment_confidence DECIMAL(5,4),
    assignment_algorithm VARCHAR(50),
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_article_cluster_unique ON article_cluster_assignments(article_id, cluster_id);
CREATE INDEX idx_article_cluster_similarity ON article_cluster_assignments(similarity_score DESC);

-- Sentiment analysis results
CREATE TABLE sentiment_analysis (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    
    -- Title sentiment
    title_sentiment VARCHAR(20),
    title_sentiment_score DECIMAL(6,5),
    title_sentiment_confidence DECIMAL(5,4),
    
    -- Content sentiment
    content_sentiment VARCHAR(20),
    content_sentiment_score DECIMAL(6,5),
    content_sentiment_confidence DECIMAL(5,4),
    
    -- Overall sentiment (weighted combination)
    overall_sentiment VARCHAR(20),
    overall_sentiment_score DECIMAL(6,5),
    
    -- Analysis metadata
    model_used VARCHAR(100),
    model_version VARCHAR(50),
    processing_time_ms INTEGER,
    language_detected VARCHAR(10),
    
    analyzed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_sentiment_article ON sentiment_analysis(article_id);
CREATE INDEX idx_sentiment_overall_score ON sentiment_analysis(overall_sentiment_score);
CREATE INDEX idx_sentiment_title_score ON sentiment_analysis(title_sentiment_score);
CREATE INDEX idx_sentiment_content_score ON sentiment_analysis(content_sentiment_score);
```

### Performance and Analytics Tables
```sql
-- Search queries tracking
CREATE TABLE search_queries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID, -- If authenticated
    session_id VARCHAR(100),
    query_text TEXT NOT NULL,
    query_hash VARCHAR(64), -- Hash for duplicate query detection
    
    -- Search parameters
    filters JSONB,
    sort_by VARCHAR(50),
    page_number INTEGER,
    page_size INTEGER,
    
    -- Results metadata
    total_results INTEGER,
    results_returned INTEGER,
    response_time_ms INTEGER,
    
    -- Geographic and user info
    user_ip INET,
    user_country VARCHAR(3),
    user_agent TEXT,
    
    -- API info
    api_key_id UUID,
    rate_limit_consumed INTEGER,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create monthly partitions for search queries
CREATE TABLE search_queries_2023_01 PARTITION OF search_queries 
    FOR VALUES FROM ('2023-01-01') TO ('2023-02-01');

CREATE INDEX idx_search_queries_user_id ON search_queries(user_id) WHERE user_id IS NOT NULL;
CREATE INDEX idx_search_queries_query_hash ON search_queries(query_hash);
CREATE INDEX idx_search_queries_response_time ON search_queries(response_time_ms);
CREATE INDEX idx_search_queries_api_key ON search_queries(api_key_id);

-- User saved searches and alerts
CREATE TABLE user_searches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(200) NOT NULL,
    query_parameters JSONB NOT NULL,
    
    -- Alert settings
    alert_enabled BOOLEAN DEFAULT false,
    alert_frequency VARCHAR(20) DEFAULT 'realtime', -- 'realtime', 'hourly', 'daily'
    alert_threshold INTEGER DEFAULT 1, -- Minimum new articles to trigger alert
    webhook_url VARCHAR(500),
    
    -- Statistics
    total_matches BIGINT DEFAULT 0,
    last_match_date TIMESTAMP WITH TIME ZONE,
    last_alert_sent TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_searches_user_id ON user_searches(user_id);
CREATE INDEX idx_user_searches_alert_enabled ON user_searches(alert_enabled) WHERE alert_enabled = true;
CREATE INDEX idx_user_searches_last_match ON user_searches(last_match_date DESC);

-- API usage tracking
CREATE TABLE api_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    api_key_id UUID NOT NULL,
    user_id UUID,
    endpoint VARCHAR(100) NOT NULL,
    
    -- Request details
    request_count INTEGER DEFAULT 1,
    total_response_time_ms BIGINT DEFAULT 0,
    avg_response_time_ms INTEGER,
    
    -- Error tracking
    error_count INTEGER DEFAULT 0,
    last_error_message TEXT,
    last_error_code INTEGER,
    
    -- Time bucket (hourly aggregation)
    time_bucket TIMESTAMP WITH TIME ZONE NOT NULL,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (time_bucket);

-- Create monthly partitions for API usage
CREATE TABLE api_usage_2023_01 PARTITION OF api_usage 
    FOR VALUES FROM ('2023-01-01') TO ('2023-02-01');

CREATE INDEX idx_api_usage_api_key_time ON api_usage(api_key_id, time_bucket);
CREATE INDEX idx_api_usage_endpoint_time ON api_usage(endpoint, time_bucket);

-- Duplicate detection results
CREATE TABLE duplicate_detection (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    duplicate_of_id UUID REFERENCES articles(id) ON DELETE SET NULL,
    similarity_score DECIMAL(5,4) NOT NULL,
    detection_method VARCHAR(50) NOT NULL, -- 'minhash', 'simhash', 'semantic'
    algorithm_version VARCHAR(20),
    
    -- Deduplication metadata
    content_similarity DECIMAL(5,4),
    title_similarity DECIMAL(5,4),
    url_similarity DECIMAL(5,4),
    temporal_distance_hours INTEGER,
    
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_duplicate_detection_article ON duplicate_detection(article_id);
CREATE INDEX idx_duplicate_detection_duplicate_of ON duplicate_detection(duplicate_of_id);
CREATE INDEX idx_duplicate_detection_similarity ON duplicate_detection(similarity_score DESC);
CREATE INDEX idx_duplicate_detection_method ON duplicate_detection(detection_method);

-- Content classification results
CREATE TABLE content_classifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    
    -- IPTC classification
    iptc_subject_codes VARCHAR(50)[],
    iptc_media_topics VARCHAR(100)[],
    iptc_confidence_scores DECIMAL(5,4)[],
    
    -- IAB classification  
    iab_tier1_category VARCHAR(100),
    iab_tier2_category VARCHAR(100),
    iab_confidence_score DECIMAL(5,4),
    
    -- Custom theme classification
    primary_theme VARCHAR(100),
    secondary_themes VARCHAR(100)[],
    theme_confidence_scores DECIMAL(5,4)[],
    
    -- Model information
    classifier_model VARCHAR(100),
    model_version VARCHAR(50),
    classification_time_ms INTEGER,
    
    classified_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_classifications_article ON content_classifications(article_id);
CREATE INDEX idx_classifications_iptc ON content_classifications USING gin(iptc_subject_codes);
CREATE INDEX idx_classifications_iab ON content_classifications(iab_tier1_category, iab_tier2_category);
CREATE INDEX idx_classifications_theme ON content_classifications(primary_theme);

-- Vector embeddings table
CREATE TABLE article_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
    
    -- Embedding vectors (1024-dimensional)
    title_embedding VECTOR(1024),
    content_embedding VECTOR(1024),
    combined_embedding VECTOR(1024),
    
    -- Embedding metadata
    model_name VARCHAR(100) NOT NULL,
    model_version VARCHAR(50),
    embedding_dimension INTEGER NOT NULL,
    
    -- Processing info
    text_processed_length INTEGER,
    processing_time_ms INTEGER,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_embeddings_article ON article_embeddings(article_id);
-- Vector similarity indexes (requires pgvector extension)
CREATE INDEX idx_embeddings_combined_cosine ON article_embeddings 
    USING hnsw (combined_embedding vector_cosine_ops);
CREATE INDEX idx_embeddings_title_cosine ON article_embeddings 
    USING hnsw (title_embedding vector_cosine_ops);
```

### User Management and API Keys
```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255), -- For local authentication
    
    -- Profile information
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    organization VARCHAR(200),
    job_title VARCHAR(100),
    
    -- Account status
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    is_premium BOOLEAN DEFAULT false,
    
    -- Preferences
    default_language VARCHAR(10) DEFAULT 'en',
    timezone VARCHAR(50) DEFAULT 'UTC',
    preferences JSONB,
    
    -- Usage limits
    daily_request_limit INTEGER DEFAULT 1000,
    monthly_request_limit INTEGER DEFAULT 30000,
    
    -- Security
    last_login TIMESTAMP WITH TIME ZONE,
    login_count INTEGER DEFAULT 0,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_is_active ON users(is_active) WHERE is_active = true;
CREATE INDEX idx_users_last_login ON users(last_login DESC);

-- API keys table
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) NOT NULL UNIQUE, -- SHA-256 of actual key
    key_prefix VARCHAR(20) NOT NULL, -- First few chars for identification
    name VARCHAR(100), -- User-defined name
    
    -- Permissions and limits
    permissions JSONB DEFAULT '{"search": true, "sources": true, "webhooks": true}',
    rate_limit_per_second INTEGER DEFAULT 10,
    rate_limit_burst INTEGER DEFAULT 50,
    daily_request_limit INTEGER,
    monthly_request_limit INTEGER,
    
    -- Usage tracking
    total_requests BIGINT DEFAULT 0,
    last_used TIMESTAMP WITH TIME ZONE,
    
    -- Key lifecycle
    expires_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT true,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revoked_reason TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_api_keys_user_id ON api_keys(user_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_active ON api_keys(is_active) WHERE is_active = true;
CREATE INDEX idx_api_keys_expires ON api_keys(expires_at) WHERE expires_at IS NOT NULL;

-- Webhook endpoints table
CREATE TABLE webhook_endpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    url VARCHAR(500) NOT NULL,
    secret_hash VARCHAR(255) NOT NULL, -- Hashed webhook secret
    
    -- Configuration
    active BOOLEAN DEFAULT true,
    event_types VARCHAR(50)[] NOT NULL,
    filters JSONB DEFAULT '{}',
    custom_headers JSONB DEFAULT '{}',
    timeout_seconds INTEGER DEFAULT 30,
    
    -- Retry configuration
    max_retry_attempts INTEGER DEFAULT 3,
    retry_backoff_multiplier DECIMAL(3,2) DEFAULT 2.0,
    retry_max_delay_seconds INTEGER DEFAULT 300,
    
    -- Statistics
    total_deliveries BIGINT DEFAULT 0,
    successful_deliveries BIGINT DEFAULT 0,
    failed_deliveries BIGINT DEFAULT 0,
    last_success_at TIMESTAMP WITH TIME ZONE,
    last_failure_at TIMESTAMP WITH TIME ZONE,
    consecutive_failures INTEGER DEFAULT 0,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_webhooks_user_id ON webhook_endpoints(user_id);
CREATE INDEX idx_webhooks_active ON webhook_endpoints(active) WHERE active = true;
CREATE INDEX idx_webhooks_event_types ON webhook_endpoints USING gin(event_types);
CREATE INDEX idx_webhooks_last_success ON webhook_endpoints(last_success_at DESC);

-- Webhook delivery logs
CREATE TABLE webhook_deliveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    webhook_id UUID REFERENCES webhook_endpoints(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    
    -- Delivery details
    payload_size_bytes INTEGER,
    response_status_code INTEGER,
    response_time_ms INTEGER,
    retry_attempt INTEGER DEFAULT 0,
    
    -- Success/failure tracking
    success BOOLEAN NOT NULL,
    error_message TEXT,
    error_type VARCHAR(50),
    
    -- Request/response data (for debugging)
    request_headers JSONB,
    response_headers JSONB,
    
    delivered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (delivered_at);

-- Create monthly partitions for webhook deliveries
CREATE TABLE webhook_deliveries_2023_01 PARTITION OF webhook_deliveries 
    FOR VALUES FROM ('2023-01-01') TO ('2023-02-01');

CREATE INDEX idx_webhook_deliveries_webhook_id ON webhook_deliveries(webhook_id, delivered_at DESC);
CREATE INDEX idx_webhook_deliveries_success ON webhook_deliveries(success);
CREATE INDEX idx_webhook_deliveries_event_type ON webhook_deliveries(event_type);
CREATE INDEX idx_webhook_deliveries_response_time ON webhook_deliveries(response_time_ms);
```

## Redis Cache Schema

### Cache Key Patterns
```redis
# Article caching (TTL: 1 hour)
article:{article_id} -> JSON serialized article data
article:url:{url_hash} -> article_id (for URL-based lookups)

# Search result caching (TTL: 5 minutes)
search:{query_hash}:{filters_hash}:{page} -> JSON serialized search response
search:trending:{time_window} -> JSON array of trending topics

# Source health caching (TTL: 15 minutes)
source:health:{source_id} -> JSON health status
source:next_crawl -> sorted set of (source_id, next_crawl_timestamp)

# Rate limiting (TTL: based on window)
ratelimit:api_key:{api_key_hash}:{window} -> request count
ratelimit:ip:{ip_hash}:{window} -> request count

# Session and authentication (TTL: varies)
session:{session_id} -> JSON user session data
auth:token:{token_hash} -> user_id

# Analytics caching (TTL: 1 hour)
analytics:trending:{time_range} -> JSON trending analysis
analytics:sentiment:{query_hash}:{time_range} -> JSON sentiment analysis
analytics:sources:{time_range} -> JSON source performance data

# Cluster caching (TTL: 30 minutes)  
cluster:{cluster_id} -> JSON cluster data
cluster:articles:{cluster_id} -> JSON array of article IDs
cluster:similar:{cluster_id} -> JSON array of similar cluster IDs

# Webhook status (TTL: 5 minutes)
webhook:status:{webhook_id} -> JSON webhook health status
webhook:queue:pending -> list of pending webhook delivery IDs
```

### Redis Configuration
```redis
# Redis configuration for news API
maxmemory 4gb
maxmemory-policy allkeys-lru

# Persistence configuration
save 900 1    # Save if at least 1 key changed in 900 seconds
save 300 10   # Save if at least 10 keys changed in 300 seconds  
save 60 10000 # Save if at least 10000 keys changed in 60 seconds

# Performance tuning
tcp-keepalive 300
timeout 0
tcp-backlog 511
databases 16

# Memory optimization
hash-max-ziplist-entries 512
hash-max-ziplist-value 64
list-max-ziplist-size -2
set-max-intset-entries 512
zset-max-ziplist-entries 128
zset-max-ziplist-value 64
```

## Elasticsearch Mappings

### Articles Index Mapping
```json
{
  "settings": {
    "number_of_shards": 12,
    "number_of_replicas": 2,
    "index": {
      "max_result_window": 50000,
      "refresh_interval": "30s",
      "codec": "best_compression"
    },
    "analysis": {
      "analyzer": {
        "news_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": [
            "lowercase",
            "stop",
            "porter_stem",
            "news_synonyms"
          ]
        },
        "exact_analyzer": {
          "type": "custom", 
          "tokenizer": "keyword",
          "filter": ["lowercase"]
        }
      },
      "filter": {
        "news_synonyms": {
          "type": "synonym",
          "synonyms": [
            "USA,United States,America",
            "UK,United Kingdom,Britain",
            "CEO,chief executive officer",
            "AI,artificial intelligence"
          ]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "id": {"type": "keyword"},
      "source_id": {"type": "keyword"},
      "title": {
        "type": "text",
        "analyzer": "news_analyzer",
        "fields": {
          "exact": {"type": "text", "analyzer": "exact_analyzer"},
          "raw": {"type": "keyword"}
        }
      },
      "link": {"type": "keyword"},
      "clean_url": {"type": "keyword"},
      "canonical_url": {"type": "keyword"},
      "content_hash": {"type": "keyword"},
      "author": {
        "type": "text",
        "analyzer": "news_analyzer",
        "fields": {"raw": {"type": "keyword"}}
      },
      "authors": {"type": "keyword"},
      "published_date": {"type": "date"},
      "crawled_date": {"type": "date"},
      "processed_date": {"type": "date"},
      "excerpt": {
        "type": "text",
        "analyzer": "news_analyzer"
      },
      "content": {
        "type": "text",
        "analyzer": "news_analyzer",
        "term_vector": "with_positions_offsets"
      },
      "word_count": {"type": "integer"},
      "language": {"type": "keyword"},
      "country": {"type": "keyword"},
      "topic": {"type": "keyword"},
      "category": {"type": "keyword"},
      "theme": {"type": "keyword"},
      "iptc_codes": {"type": "keyword"},
      "iab_categories": {"type": "keyword"},
      "quality_score": {"type": "float"},
      "authority_score": {"type": "float"},
      "popularity_score": {"type": "float"},
      "is_duplicate": {"type": "boolean"},
      "is_headline": {"type": "boolean"},
      "is_opinion": {"type": "boolean"},
      "is_breaking": {"type": "boolean"},
      "sentiment": {
        "properties": {
          "title_sentiment": {"type": "keyword"},
          "title_sentiment_score": {"type": "float"},
          "content_sentiment": {"type": "keyword"},
          "content_sentiment_score": {"type": "float"},
          "overall_sentiment": {"type": "keyword"},
          "overall_sentiment_score": {"type": "float"}
        }
      },
      "entities": {
        "type": "nested",
        "properties": {
          "name": {"type": "keyword"},
          "type": {"type": "keyword"},
          "canonical_name": {"type": "keyword"},
          "salience_score": {"type": "float"},
          "sentiment_score": {"type": "float"},
          "positions": {"type": "integer"}
        }
      },
      "cluster_id": {"type": "keyword"},
      "embeddings": {
        "properties": {
          "title_vector": {
            "type": "dense_vector",
            "dims": 1024,
            "index": true,
            "similarity": "cosine"
          },
          "content_vector": {
            "type": "dense_vector", 
            "dims": 1024,
            "index": true,
            "similarity": "cosine"
          }
        }
      },
      "source": {
        "properties": {
          "name": {"type": "keyword"},
          "domain": {"type": "keyword"},
          "authority_score": {"type": "float"},
          "trust_score": {"type": "float"}
        }
      },
      "geo": {
        "properties": {
          "coordinates": {"type": "geo_point"},
          "country_code": {"type": "keyword"},
          "region": {"type": "keyword"},
          "city": {"type": "keyword"}
        }
      }
    }
  }
}
```

### Sources Index Mapping
```json
{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 1
  },
  "mappings": {
    "properties": {
      "id": {"type": "keyword"},
      "name": {
        "type": "text",
        "analyzer": "news_analyzer",
        "fields": {"raw": {"type": "keyword"}}
      },
      "url": {"type": "keyword"},
      "domain": {"type": "keyword"},
      "rss_url": {"type": "keyword"},
      "language": {"type": "keyword"},
      "country": {"type": "keyword"},
      "category": {"type": "keyword"},
      "authority_score": {"type": "float"},
      "trust_score": {"type": "float"},
      "popularity_rank": {"type": "integer"},
      "crawl_frequency": {"type": "integer"},
      "last_crawled": {"type": "date"},
      "next_crawl": {"type": "date"},
      "active": {"type": "boolean"},
      "health_status": {"type": "keyword"},
      "total_articles_collected": {"type": "long"},
      "avg_article_quality": {"type": "float"},
      "created_at": {"type": "date"},
      "updated_at": {"type": "date"}
    }
  }
}
```

## Database Optimization Strategies

### Partitioning Strategy
```sql
-- Automatic partition creation function
CREATE OR REPLACE FUNCTION create_monthly_partition(table_name TEXT, start_date DATE)
RETURNS VOID AS $$
DECLARE
    partition_name TEXT;
    end_date DATE;
BEGIN
    end_date := start_date + INTERVAL '1 month';
    partition_name := table_name || '_' || to_char(start_date, 'YYYY_MM');
    
    EXECUTE format('CREATE TABLE IF NOT EXISTS %I PARTITION OF %I 
                    FOR VALUES FROM (%L) TO (%L)',
                   partition_name, table_name, start_date, end_date);
    
    -- Create indexes on partition
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_%s_published_date 
                    ON %I (published_date DESC)',
                   partition_name, partition_name);
END;
$$ LANGUAGE plpgsql;

-- Scheduled partition maintenance
CREATE OR REPLACE FUNCTION maintain_partitions()
RETURNS VOID AS $$
DECLARE
    current_month DATE;
    future_month DATE;
BEGIN
    current_month := date_trunc('month', CURRENT_DATE);
    future_month := current_month + INTERVAL '2 months';
    
    -- Create partitions for next 2 months
    PERFORM create_monthly_partition('articles', current_month + INTERVAL '1 month');
    PERFORM create_monthly_partition('articles', future_month);
    PERFORM create_monthly_partition('search_queries', current_month + INTERVAL '1 month');
    PERFORM create_monthly_partition('search_queries', future_month);
    PERFORM create_monthly_partition('api_usage', current_month + INTERVAL '1 month');
    PERFORM create_monthly_partition('api_usage', future_month);
    PERFORM create_monthly_partition('webhook_deliveries', current_month + INTERVAL '1 month');
    PERFORM create_monthly_partition('webhook_deliveries', future_month);
    
    -- Drop old partitions (older than 1 year)
    PERFORM drop_old_partitions(current_month - INTERVAL '1 year');
END;
$$ LANGUAGE plpgsql;

-- Schedule monthly partition maintenance
SELECT cron.schedule('partition-maintenance', '0 0 1 * *', 'SELECT maintain_partitions();');
```

### Database Performance Views
```sql
-- View for article search optimization
CREATE MATERIALIZED VIEW mv_article_search_stats AS
SELECT 
    date_trunc('hour', published_date) as hour_bucket,
    language,
    country,
    topic,
    COUNT(*) as article_count,
    AVG(quality_score) as avg_quality,
    AVG(authority_score) as avg_authority,
    COUNT(*) FILTER (WHERE is_breaking = true) as breaking_count,
    COUNT(*) FILTER (WHERE is_headline = true) as headline_count
FROM articles 
WHERE published_date >= NOW() - INTERVAL '7 days'
GROUP BY hour_bucket, language, country, topic;

CREATE UNIQUE INDEX idx_mv_article_search_stats ON mv_article_search_stats 
    (hour_bucket, language, country, topic);

-- Refresh every hour
CREATE OR REPLACE FUNCTION refresh_article_search_stats()
RETURNS VOID AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_article_search_stats;
END;
$$ LANGUAGE plpgsql;

SELECT cron.schedule('refresh-search-stats', '0 * * * *', 'SELECT refresh_article_search_stats();');

-- View for source performance tracking
CREATE MATERIALIZED VIEW mv_source_performance AS
SELECT 
    s.id,
    s.name,
    s.domain,
    s.authority_score,
    COUNT(a.id) as articles_last_24h,
    AVG(a.quality_score) as avg_article_quality,
    COUNT(a.id) FILTER (WHERE a.is_breaking = true) as breaking_articles,
    MAX(a.published_date) as latest_article_date,
    AVG(EXTRACT(EPOCH FROM (a.crawled_date - a.published_date))/60) as avg_crawl_delay_minutes
FROM sources s
LEFT JOIN articles a ON s.id = a.source_id 
    AND a.published_date >= NOW() - INTERVAL '24 hours'
GROUP BY s.id, s.name, s.domain, s.authority_score;

CREATE UNIQUE INDEX idx_mv_source_performance ON mv_source_performance(id);
```

## Research Requirements

**Database Architecture:**
- Study time-series database optimization for news data
- Research columnar storage benefits for analytics queries
- Investigate graph database integration for entity relationships
- Study database sharding strategies for global news distribution

**Vector Database Integration:**
- Research pgvector vs specialized vector databases (Pinecone, Weaviate)
- Study vector indexing algorithms (HNSW, IVF, LSH)
- Investigate hybrid search combining full-text and vector search
- Research vector database scaling and replication

**Performance Optimization:**
- Study database connection pooling strategies
- Research query optimization for time-series news data
- Investigate materialized view maintenance strategies
- Study database monitoring and alerting best practices

**Data Governance:**
- Research data retention policies for news archives
- Study GDPR compliance for user data and search logs
- Investigate data anonymization techniques
- Research audit logging and compliance reporting

## Testing Data Requirements

Store in `data/` directory:
- `data/database_schemas/` - Schema migration files and test databases
- `data/sample_datasets/` - Representative data for testing different scenarios
- `data/performance_tests/` - Database performance testing queries and data
- `data/migration_tests/` - Schema migration testing scenarios

### Database Testing Framework
```python
import pytest
import asyncpg
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

class TestDatabaseSchema:
    """Comprehensive database schema testing"""
    
    @pytest.fixture
    async def db_connection(self):
        """Create test database connection"""
        conn = await asyncpg.connect(
            host='localhost',
            database='newscatcher_test',
            user='test_user',
            password='test_password'
        )
        yield conn
        await conn.close()
    
    @pytest.mark.asyncio
    async def test_article_insertion_performance(self, db_connection):
        """Test article insertion performance"""
        
        # Prepare test data
        test_articles = []
        for i in range(1000):
            test_articles.append({
                'title': f'Test Article {i}',
                'link': f'https://example.com/article-{i}',
                'content_hash': f'hash_{i}',
                'published_date': 'NOW()',
                'language': 'en',
                'country': 'US'
            })
        
        # Time bulk insertion
        start_time = time.time()
        
        await db_connection.executemany('''
            INSERT INTO articles (title, link, content_hash, published_date, language, country)
            VALUES ($1, $2, $3, $4, $5, $6)
        ''', [(a['title'], a['link'], a['content_hash'], a['published_date'], a['language'], a['country']) 
              for a in test_articles])
        
        insertion_time = time.time() - start_time
        
        # Should insert 1000 articles in under 5 seconds
        assert insertion_time < 5.0
        
        # Verify insertion
        count = await db_connection.fetchval('SELECT COUNT(*) FROM articles WHERE title LIKE $1', 'Test Article%')
        assert count == 1000
    
    @pytest.mark.asyncio
    async def test_search_query_performance(self, db_connection):
        """Test search query performance"""
        
        # Test complex search query
        start_time = time.time()
        
        results = await db_connection.fetch('''
            SELECT a.id, a.title, a.published_date, s.name as source_name
            FROM articles a
            JOIN sources s ON a.source_id = s.id
            WHERE a.published_date >= NOW() - INTERVAL '7 days'
              AND a.language = 'en'
              AND a.country = 'US'
              AND a.quality_score > 0.7
              AND a.search_vector @@ plainto_tsquery('artificial intelligence')
            ORDER BY a.published_date DESC, a.authority_score DESC
            LIMIT 100
        ''')
        
        query_time = time.time() - start_time
        
        # Should complete complex query in under 1 second
        assert query_time < 1.0
        assert len(results) <= 100
    
    @pytest.mark.asyncio
    async def test_duplicate_detection_constraints(self, db_connection):
        """Test duplicate detection database constraints"""
        
        # Insert original article
        article_id = await db_connection.fetchval('''
            INSERT INTO articles (title, link, content_hash, is_duplicate)
            VALUES ($1, $2, $3, $4)
            RETURNING id
        ''', 'Original Article', 'https://example.com/original', 'hash123', False)
        
        # Try to insert duplicate with same content_hash (should fail)
        with pytest.raises(asyncpg.UniqueViolationError):
            await db_connection.execute('''
                INSERT INTO articles (title, link, content_hash, is_duplicate)
                VALUES ($1, $2, $3, $4)
            ''', 'Duplicate Article', 'https://example.com/duplicate', 'hash123', False)
        
        # Should succeed if marked as duplicate
        duplicate_id = await db_connection.fetchval('''
            INSERT INTO articles (title, link, content_hash, is_duplicate)
            VALUES ($1, $2, $3, $4)
            RETURNING id
        ''', 'Duplicate Article', 'https://example.com/duplicate', 'hash123', True)
        
        assert duplicate_id is not None
    
    @pytest.mark.asyncio
    async def test_partition_creation(self, db_connection):
        """Test automatic partition creation"""
        
        # Test that partition exists for current month
        current_month = datetime.now().strftime('%Y_%m')
        partition_name = f'articles_{current_month}'
        
        partition_exists = await db_connection.fetchval('''
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = $1
            )
        ''', partition_name)
        
        assert partition_exists
        
        # Test insertion into partition
        await db_connection.execute('''
            INSERT INTO articles (title, link, content_hash, published_date)
            VALUES ($1, $2, $3, NOW())
        ''', 'Partition Test Article', 'https://example.com/partition-test', 'partition_hash')
        
        # Verify article was inserted into correct partition
        partition_count = await db_connection.fetchval(f'''
            SELECT COUNT(*) FROM {partition_name} 
            WHERE title = $1
        ''', 'Partition Test Article')
        
        assert partition_count == 1
    
    @pytest.mark.asyncio
    async def test_vector_similarity_search(self, db_connection):
        """Test vector similarity search functionality"""
        
        # Insert articles with mock embeddings
        test_embedding = [0.1] * 1024  # Mock 1024-dimensional embedding
        
        article_id = await db_connection.fetchval('''
            INSERT INTO articles (title, link, content_hash)
            VALUES ($1, $2, $3)
            RETURNING id
        ''', 'Vector Test Article', 'https://example.com/vector-test', 'vector_hash')
        
        await db_connection.execute('''
            INSERT INTO article_embeddings (article_id, combined_embedding, model_name, embedding_dimension)
            VALUES ($1, $2, $3, $4)
        ''', article_id, test_embedding, 'test-model', 1024)
        
        # Test similarity search
        similar_articles = await db_connection.fetch('''
            SELECT a.id, a.title, 
                   1 - (ae.combined_embedding <=> $1::vector) as similarity
            FROM articles a
            JOIN article_embeddings ae ON a.id = ae.article_id
            WHERE 1 - (ae.combined_embedding <=> $1::vector) > 0.8
            ORDER BY similarity DESC
            LIMIT 10
        ''', test_embedding)
        
        assert len(similar_articles) >= 1
        assert similar_articles[0]['similarity'] >= 0.8
```

This comprehensive database schema provides the foundation for a scalable, high-performance news API with optimized data structures, efficient indexing, and robust data relationships.