# Elasticsearch Integration

## Overview
High-performance Elasticsearch cluster optimized for news search with sub-300ms response times, supporting complex queries, aggregations, and real-time indexing of millions of articles.

## Elasticsearch Architecture

### Cluster Configuration
```yaml
# elasticsearch.yml
cluster.name: "news-search-cluster"
node.name: "news-node-1"
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch

# Memory settings
bootstrap.memory_lock: true
indices.memory.index_buffer_size: 30%

# Network settings
network.host: 0.0.0.0
http.port: 9200
transport.port: 9300

# Discovery settings
discovery.seed_hosts: ["es-node-1", "es-node-2", "es-node-3"]
cluster.initial_master_nodes: ["news-node-1", "news-node-2", "news-node-3"]

# Performance optimizations
indices.queries.cache.size: 20%
indices.fielddata.cache.size: 30%
thread_pool.search.queue_size: 10000
```

### Index Template for News Articles
```json
{
  "index_patterns": ["news_articles_*"],
  "template": {
    "settings": {
      "number_of_shards": 5,
      "number_of_replicas": 1,
      "refresh_interval": "1s",
      "index.max_result_window": 50000,
      "analysis": {
        "analyzer": {
          "news_text_analyzer": {
            "type": "custom",
            "tokenizer": "standard",
            "char_filter": ["html_strip"],
            "filter": [
              "lowercase",
              "stop",
              "porter_stem",
              "news_synonyms",
              "remove_duplicates"
            ]
          },
          "news_search_analyzer": {
            "type": "custom", 
            "tokenizer": "keyword",
            "filter": ["lowercase", "trim"]
          },
          "autocomplete_analyzer": {
            "type": "custom",
            "tokenizer": "standard",
            "filter": [
              "lowercase",
              "edge_ngram_filter"
            ]
          }
        },
        "filter": {
          "news_synonyms": {
            "type": "synonym",
            "synonyms_path": "analysis/news_synonyms.txt"
          },
          "edge_ngram_filter": {
            "type": "edge_ngram",
            "min_gram": 2,
            "max_gram": 20
          }
        }
      }
    },
    "mappings": {
      "dynamic": "strict",
      "properties": {
        "id": { "type": "long" },
        "url": { 
          "type": "keyword",
          "index": false
        },
        "title": {
          "type": "text",
          "analyzer": "news_text_analyzer",
          "search_analyzer": "news_search_analyzer",
          "fields": {
            "keyword": { "type": "keyword" },
            "autocomplete": {
              "type": "text",
              "analyzer": "autocomplete_analyzer"
            }
          }
        },
        "content": {
          "type": "text",
          "analyzer": "news_text_analyzer",
          "search_analyzer": "news_search_analyzer"
        },
        "summary": {
          "type": "text",
          "analyzer": "news_text_analyzer"
        },
        "published_date": { 
          "type": "date",
          "format": "strict_date_optional_time||epoch_millis"
        },
        "source": {
          "properties": {
            "id": { "type": "integer" },
            "domain": { "type": "keyword" },
            "name": { 
              "type": "text",
              "fields": { "keyword": { "type": "keyword" } }
            },
            "country": { "type": "keyword" },
            "language": { "type": "keyword" },
            "rank": { "type": "integer" },
            "authority_score": { "type": "float" }
          }
        },
        "author": { 
          "type": "keyword",
          "fields": {
            "text": { "type": "text" }
          }
        },
        "authors": { "type": "keyword" },
        "language": { "type": "keyword" },
        "country": { "type": "keyword" },
        "word_count": { "type": "integer" },
        "reading_time": { "type": "integer" },
        "is_headline": { "type": "boolean" },
        "is_opinion": { "type": "boolean" },
        "is_paid_content": { "type": "boolean" },
        "cluster_id": { "type": "keyword" },
        "entities": {
          "properties": {
            "persons": { "type": "keyword" },
            "organizations": { "type": "keyword" },
            "locations": { "type": "keyword" },
            "misc": { "type": "keyword" }
          }
        },
        "sentiment": {
          "properties": {
            "title": { "type": "float" },
            "content": { "type": "float" }
          }
        },
        "topics": {
          "properties": {
            "theme": { "type": "keyword" },
            "iptc_codes": { "type": "keyword" },
            "iab_categories": { "type": "keyword" },
            "custom_tags": { "type": "keyword" }
          }
        },
        "geographic": {
          "properties": {
            "countries": { "type": "keyword" },
            "cities": { "type": "keyword" },
            "regions": { "type": "keyword" },
            "coordinates": { "type": "geo_point" }
          }
        },
        "links": {
          "properties": {
            "external_count": { "type": "integer" },
            "internal_count": { "type": "integer" },
            "social_count": { "type": "integer" },
            "domains": { "type": "keyword" }
          }
        },
        "embedding": {
          "type": "dense_vector",
          "dims": 1024,
          "index": true,
          "similarity": "cosine"
        },
        "indexed_at": { "type": "date" }
      }
    }
  }
}
```

## Advanced Query Implementation

### Boolean Query Parser
```python
class NewsQueryParser:
    """Parse and execute complex news search queries"""
    
    def __init__(self, es_client):
        self.es = es_client
        self.query_builder = QueryBuilder()
        
    async def parse_and_execute(self, query_string: str, filters: dict = None) -> SearchResult:
        """Parse query string and execute Elasticsearch search"""
        
        # Parse boolean query
        parsed_query = self.parse_boolean_query(query_string)
        
        # Build Elasticsearch query
        es_query = self.query_builder.build_query(parsed_query, filters)
        
        # Execute search
        response = await self.es.search(
            index="news_articles_*",
            body=es_query,
            timeout="5s"
        )
        
        return self.format_search_response(response)
    
    def parse_boolean_query(self, query_string: str) -> ParsedQuery:
        """Parse boolean query with operators"""
        
        # Tokenize query preserving operators and quotes
        tokens = self.tokenize_query(query_string)
        
        # Build query tree
        query_tree = self.build_query_tree(tokens)
        
        return ParsedQuery(
            original_query=query_string,
            parsed_tree=query_tree,
            terms=self.extract_terms(query_tree)
        )
    
    def tokenize_query(self, query: str) -> List[Token]:
        """Tokenize query string preserving structure"""
        
        # Handle quoted phrases
        phrase_pattern = r'"([^"]*)"'
        phrases = re.findall(phrase_pattern, query)
        query_with_placeholders = query
        
        for i, phrase in enumerate(phrases):
            placeholder = f"__PHRASE_{i}__"
            query_with_placeholders = query_with_placeholders.replace(f'"{phrase}"', placeholder)
        
        # Split on operators and whitespace
        tokens = []
        current_token = ""
        
        i = 0
        while i < len(query_with_placeholders):
            char = query_with_placeholders[i]
            
            if char in '()':
                if current_token.strip():
                    tokens.append(Token('TERM', current_token.strip()))
                    current_token = ""
                tokens.append(Token('PAREN', char))
            
            elif query_with_placeholders[i:i+3] == 'AND':
                if current_token.strip():
                    tokens.append(Token('TERM', current_token.strip()))
                    current_token = ""
                tokens.append(Token('AND', 'AND'))
                i += 2  # Skip next 2 characters
            
            elif query_with_placeholders[i:i+2] == 'OR':
                if current_token.strip():
                    tokens.append(Token('TERM', current_token.strip()))
                    current_token = ""
                tokens.append(Token('OR', 'OR'))
                i += 1  # Skip next character
            
            elif query_with_placeholders[i:i+3] == 'NOT':
                if current_token.strip():
                    tokens.append(Token('TERM', current_token.strip()))
                    current_token = ""
                tokens.append(Token('NOT', 'NOT'))
                i += 2  # Skip next 2 characters
            
            elif char == ' ':
                if current_token.strip():
                    tokens.append(Token('TERM', current_token.strip()))
                    current_token = ""
            
            else:
                current_token += char
            
            i += 1
        
        # Add final token
        if current_token.strip():
            tokens.append(Token('TERM', current_token.strip()))
        
        # Replace phrase placeholders
        for token in tokens:
            if token.type == 'TERM' and '__PHRASE_' in token.value:
                phrase_index = int(token.value.split('_')[2])
                token.value = phrases[phrase_index]
                token.type = 'PHRASE'
        
        return tokens
```

### NEAR Proximity Search Implementation
```python
class ProximitySearchEngine:
    """Implement NEAR proximity search functionality"""
    
    async def build_proximity_query(self, term1: str, term2: str, distance: int = 5) -> dict:
        """Build Elasticsearch query for proximity search"""
        
        return {
            "span_near": {
                "clauses": [
                    {"span_term": {"content": term1}},
                    {"span_term": {"content": term2}}
                ],
                "slop": distance,
                "in_order": False
            }
        }
    
    async def parse_near_query(self, query: str) -> dict:
        """Parse NEAR query syntax: 'term1 NEAR/5 term2'"""
        
        near_pattern = r'(\w+)\s+NEAR/(\d+)\s+(\w+)'
        match = re.search(near_pattern, query)
        
        if match:
            term1, distance, term2 = match.groups()
            return await self.build_proximity_query(term1, term2, int(distance))
        
        # Default proximity search
        near_simple = r'(\w+)\s+NEAR\s+(\w+)'
        match = re.search(near_simple, query)
        
        if match:
            term1, term2 = match.groups()
            return await self.build_proximity_query(term1, term2)
        
        return None
```

### Advanced Filtering System
```python
class AdvancedFilterEngine:
    """Handle complex filtering and faceted search"""
    
    async def build_filter_query(self, filters: SearchFilters) -> dict:
        """Build comprehensive Elasticsearch filter query"""
        
        must_filters = []
        must_not_filters = []
        should_filters = []
        
        # Date range filtering
        if filters.from_date or filters.to_date:
            date_range = {}
            if filters.from_date:
                date_range["gte"] = filters.from_date.isoformat()
            if filters.to_date:
                date_range["lte"] = filters.to_date.isoformat()
            
            must_filters.append({
                "range": {"published_date": date_range}
            })
        
        # Source filtering
        if filters.sources:
            if len(filters.sources) == 1:
                must_filters.append({
                    "term": {"source.domain": filters.sources[0]}
                })
            else:
                must_filters.append({
                    "terms": {"source.domain": filters.sources}
                })
        
        # Language filtering
        if filters.language:
            must_filters.append({
                "term": {"language": filters.language}
            })
        
        # Country filtering
        if filters.country:
            if isinstance(filters.country, list):
                must_filters.append({
                    "terms": {"country": filters.country}
                })
            else:
                must_filters.append({
                    "term": {"country": filters.country}
                })
        
        # Author filtering
        if filters.author:
            must_filters.append({
                "term": {"author": filters.author}
            })
        
        # Topic/Theme filtering
        if filters.theme:
            must_filters.append({
                "term": {"topics.theme": filters.theme}
            })
        
        # Entity filtering
        if filters.entities:
            entity_filters = []
            for entity_type, entity_values in filters.entities.items():
                for value in entity_values:
                    entity_filters.append({
                        "term": {f"entities.{entity_type}": value}
                    })
            
            if entity_filters:
                should_filters.extend(entity_filters)
        
        # Sentiment filtering
        if filters.sentiment_range:
            sentiment_filter = {
                "range": {
                    "sentiment.content": {
                        "gte": filters.sentiment_range.min,
                        "lte": filters.sentiment_range.max
                    }
                }
            }
            must_filters.append(sentiment_filter)
        
        # Content type filtering
        if filters.content_types:
            content_type_filters = []
            for content_type in filters.content_types:
                if content_type == "headline":
                    content_type_filters.append({"term": {"is_headline": True}})
                elif content_type == "opinion":
                    content_type_filters.append({"term": {"is_opinion": True}})
                elif content_type == "paid":
                    content_type_filters.append({"term": {"is_paid_content": True}})
            
            if content_type_filters:
                should_filters.extend(content_type_filters)
        
        # Exclusion filters
        if filters.exclude_sources:
            must_not_filters.append({
                "terms": {"source.domain": filters.exclude_sources}
            })
        
        return {
            "bool": {
                "must": must_filters,
                "must_not": must_not_filters,
                "should": should_filters,
                "minimum_should_match": 1 if should_filters else 0
            }
        }
```

### Query Builder with Field-Specific Search
```python
class QueryBuilder:
    """Build optimized Elasticsearch queries"""
    
    async def build_comprehensive_query(self, search_params: SearchParams) -> dict:
        """Build complete search query with all features"""
        
        # Base query structure
        query = {
            "query": {
                "bool": {
                    "must": [],
                    "should": [],
                    "filter": [],
                    "must_not": []
                }
            },
            "highlight": self.build_highlight_config(),
            "aggregations": self.build_aggregations(),
            "sort": self.build_sort_config(search_params.sort_by),
            "from": search_params.offset,
            "size": min(search_params.size, 1000),  # Max 1000 results
            "track_total_hits": True
        }
        
        # Build main search query
        if search_params.q:
            main_query = await self.build_main_search_query(search_params.q)
            query["query"]["bool"]["must"].append(main_query)
        
        # Add field-specific searches
        if search_params.title_search:
            title_query = {
                "match": {
                    "title": {
                        "query": search_params.title_search,
                        "boost": 2.0
                    }
                }
            }
            query["query"]["bool"]["should"].append(title_query)
        
        if search_params.content_search:
            content_query = {
                "match": {
                    "content": {
                        "query": search_params.content_search,
                        "boost": 1.0
                    }
                }
            }
            query["query"]["bool"]["should"].append(content_query)
        
        # Add filters
        if search_params.filters:
            filter_query = await self.filter_engine.build_filter_query(search_params.filters)
            query["query"]["bool"]["filter"].append(filter_query)
        
        return query
    
    async def build_main_search_query(self, query_text: str) -> dict:
        """Build main search query with boosting"""
        
        return {
            "multi_match": {
                "query": query_text,
                "fields": [
                    "title^3",           # Title boost
                    "content^1",         # Content baseline
                    "summary^2",         # Summary boost
                    "author^1.5"         # Author moderate boost
                ],
                "type": "best_fields",
                "tie_breaker": 0.3,
                "minimum_should_match": "75%"
            }
        }
    
    def build_highlight_config(self) -> dict:
        """Configure result highlighting"""
        
        return {
            "fields": {
                "title": {
                    "number_of_fragments": 1,
                    "fragment_size": 150
                },
                "content": {
                    "number_of_fragments": 3,
                    "fragment_size": 150,
                    "pre_tags": ["<mark>"],
                    "post_tags": ["</mark>"]
                }
            },
            "max_analyzed_offset": 1000000
        }
    
    def build_aggregations(self) -> dict:
        """Build aggregations for faceted search"""
        
        return {
            "sources": {
                "terms": {
                    "field": "source.domain",
                    "size": 100
                }
            },
            "countries": {
                "terms": {
                    "field": "country",
                    "size": 50
                }
            },
            "languages": {
                "terms": {
                    "field": "language",
                    "size": 20
                }
            },
            "themes": {
                "terms": {
                    "field": "topics.theme",
                    "size": 20
                }
            },
            "date_histogram": {
                "date_histogram": {
                    "field": "published_date",
                    "calendar_interval": "day",
                    "min_doc_count": 1
                }
            },
            "sentiment_ranges": {
                "range": {
                    "field": "sentiment.content",
                    "ranges": [
                        {"key": "very_negative", "to": -0.6},
                        {"key": "negative", "from": -0.6, "to": -0.2},
                        {"key": "neutral", "from": -0.2, "to": 0.2},
                        {"key": "positive", "from": 0.2, "to": 0.6},
                        {"key": "very_positive", "from": 0.6}
                    ]
                }
            }
        }
```

## Real-Time Indexing

### Bulk Indexing Pipeline
```python
class BulkIndexingManager:
    """Manage high-throughput article indexing"""
    
    def __init__(self, es_client):
        self.es = es_client
        self.indexing_queue = asyncio.Queue(maxsize=10000)
        self.batch_size = 500
        self.max_wait_time = 10  # seconds
        
    async def start_indexing_workers(self, num_workers: int = 5):
        """Start background workers for bulk indexing"""
        
        self.workers = []
        for i in range(num_workers):
            worker = asyncio.create_task(self.indexing_worker(f"indexer_{i}"))
            self.workers.append(worker)
        
        logger.info(f"Started {num_workers} indexing workers")
    
    async def indexing_worker(self, worker_id: str):
        """Background worker for bulk indexing"""
        
        while True:
            try:
                batch = []
                batch_start_time = time.time()
                
                # Collect batch
                while (len(batch) < self.batch_size and 
                       (time.time() - batch_start_time) < self.max_wait_time):
                    try:
                        article = await asyncio.wait_for(
                            self.indexing_queue.get(), timeout=1.0
                        )
                        batch.append(article)
                    except asyncio.TimeoutError:
                        break
                
                if batch:
                    # Execute bulk index
                    success_count = await self.bulk_index_articles(batch)
                    logger.info(f"{worker_id} indexed {success_count}/{len(batch)} articles")
                
            except Exception as e:
                logger.error(f"Indexing worker {worker_id} error: {e}")
                await asyncio.sleep(1)
    
    async def bulk_index_articles(self, articles: List[EnrichedArticle]) -> int:
        """Perform bulk indexing operation"""
        
        # Prepare bulk operations
        operations = []
        for article in articles:
            doc = self.prepare_document(article)
            
            operation = {
                "_index": self.get_index_name(article.published_date),
                "_id": article.id,
                "_source": doc
            }
            operations.append({"index": operation})
        
        # Execute bulk request
        try:
            response = await self.es.bulk(operations=operations)
            
            # Count successful operations
            success_count = 0
            for item in response["items"]:
                if "index" in item and item["index"].get("status") in [200, 201]:
                    success_count += 1
                else:
                    logger.warning(f"Index operation failed: {item}")
            
            return success_count
            
        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")
            return 0
    
    def get_index_name(self, published_date: datetime) -> str:
        """Generate time-based index name"""
        return f"news_articles_{published_date.year}_{published_date.month:02d}"
    
    def prepare_document(self, article: EnrichedArticle) -> dict:
        """Prepare article document for Elasticsearch"""
        
        return {
            "id": article.id,
            "url": article.url,
            "title": article.title,
            "content": article.text[:100000],  # Limit content size
            "summary": article.summary,
            "published_date": article.published_date.isoformat(),
            "source": {
                "id": article.source_id,
                "domain": article.source_domain,
                "name": article.source_name,
                "country": article.country,
                "language": article.language,
                "rank": article.source_rank,
                "authority_score": article.authority_score
            },
            "author": article.author,
            "authors": article.authors,
            "language": article.language,
            "country": article.country,
            "word_count": article.word_count,
            "reading_time": article.reading_time,
            "is_headline": article.is_headline,
            "is_opinion": article.is_opinion,
            "cluster_id": article.cluster_id,
            "entities": {
                "persons": article.entities.persons if article.entities else [],
                "organizations": article.entities.organizations if article.entities else [],
                "locations": article.entities.locations if article.entities else [],
                "misc": article.entities.misc if article.entities else []
            },
            "sentiment": {
                "title": article.sentiment.title if article.sentiment else None,
                "content": article.sentiment.content if article.sentiment else None
            },
            "topics": {
                "theme": article.topics.theme if article.topics else None,
                "iptc_codes": article.topics.iptc_codes if article.topics else [],
                "iab_categories": article.topics.iab_categories if article.topics else []
            },
            "geographic": {
                "countries": article.geographic.countries if article.geographic else [],
                "cities": article.geographic.cities if article.geographic else [],
                "regions": article.geographic.regions if article.geographic else []
            },
            "embedding": article.embedding.tolist() if hasattr(article, 'embedding') else None,
            "indexed_at": datetime.now().isoformat()
        }
```

## Search Performance Optimization

### Query Optimization Engine
```python
class QueryOptimizer:
    """Optimize Elasticsearch queries for performance"""
    
    async def optimize_query(self, original_query: dict, search_context: SearchContext) -> dict:
        """Apply performance optimizations to query"""
        
        optimized = copy.deepcopy(original_query)
        
        # Apply index routing for date-based sharding
        if search_context.date_range:
            optimized["routing"] = self.calculate_routing(search_context.date_range)
        
        # Optimize aggregations
        if "aggregations" in optimized:
            optimized["aggregations"] = self.optimize_aggregations(
                optimized["aggregations"], search_context
            )
        
        # Add request cache for repeated queries
        optimized["request_cache"] = True
        
        # Optimize sort for performance
        if "sort" in optimized:
            optimized["sort"] = self.optimize_sort(optimized["sort"])
        
        # Add preference for consistent shard routing
        optimized["preference"] = f"_local"
        
        return optimized
    
    def optimize_aggregations(self, aggs: dict, context: SearchContext) -> dict:
        """Optimize aggregation performance"""
        
        optimized_aggs = {}
        
        for agg_name, agg_config in aggs.items():
            # Reduce aggregation size for better performance
            if "terms" in agg_config:
                agg_config["terms"]["size"] = min(
                    agg_config["terms"].get("size", 10), 100
                )
                # Add execution hint for better performance
                agg_config["terms"]["execution_hint"] = "map"
            
            # Add sampling for large datasets
            if context.estimated_result_count > 100000:
                optimized_aggs[agg_name] = {
                    "sampler": {
                        "shard_size": 1000
                    },
                    "aggregations": {
                        agg_name: agg_config
                    }
                }
            else:
                optimized_aggs[agg_name] = agg_config
        
        return optimized_aggs
```

### Index Lifecycle Management
```python
class IndexLifecycleManager:
    """Manage index lifecycle and performance"""
    
    async def create_monthly_index(self, year: int, month: int):
        """Create new monthly index with optimized settings"""
        
        index_name = f"news_articles_{year}_{month:02d}"
        
        # Hot phase settings (current month)
        if year == datetime.now().year and month == datetime.now().month:
            settings = {
                "number_of_shards": 5,
                "number_of_replicas": 1,
                "refresh_interval": "1s",
                "index.routing.allocation.require.box_type": "hot"
            }
        # Warm phase settings (last 3 months)
        elif (datetime.now() - datetime(year, month, 1)).days <= 90:
            settings = {
                "number_of_shards": 3,
                "number_of_replicas": 1,
                "refresh_interval": "30s",
                "index.routing.allocation.require.box_type": "warm"
            }
        # Cold phase settings (older than 3 months)
        else:
            settings = {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "refresh_interval": "300s",
                "index.routing.allocation.require.box_type": "cold"
            }
        
        await self.es.indices.create(
            index=index_name,
            body={
                "settings": settings,
                "mappings": self.get_news_mapping()
            }
        )
    
    async def optimize_old_indices(self):
        """Optimize indices based on age"""
        
        # Get all news indices
        indices = await self.es.cat.indices(index="news_articles_*", format="json")
        
        for index_info in indices:
            index_name = index_info["index"]
            
            # Parse date from index name
            index_date = self.parse_index_date(index_name)
            age_days = (datetime.now() - index_date).days
            
            # Apply lifecycle policies
            if age_days > 7:
                # Force merge for read optimization
                await self.es.indices.forcemerge(
                    index=index_name,
                    max_num_segments=1
                )
            
            if age_days > 30:
                # Shrink index to reduce resource usage
                await self.shrink_index(index_name)
            
            if age_days > 365:
                # Move to cold storage
                await self.move_to_cold_storage(index_name)
```

## Search Result Processing

### Response Formatter
```python
class SearchResponseFormatter:
    """Format Elasticsearch responses for API consumption"""
    
    async def format_search_response(self, es_response: dict, 
                                   include_content: bool = True) -> FormattedSearchResult:
        """Format Elasticsearch response into API format"""
        
        # Extract basic metadata
        total_hits = es_response["hits"]["total"]["value"]
        max_score = es_response["hits"]["max_score"]
        took_ms = es_response["took"]
        
        # Process articles
        articles = []
        for hit in es_response["hits"]["hits"]:
            article = await self.format_article_hit(hit, include_content)
            articles.append(article)
        
        # Process aggregations
        facets = {}
        if "aggregations" in es_response:
            facets = self.format_aggregations(es_response["aggregations"])
        
        return FormattedSearchResult(
            status="ok",
            total_hits=total_hits,
            page=1,  # Will be calculated from offset
            page_size=len(articles),
            articles=articles,
            facets=facets,
            performance={
                "took_ms": took_ms,
                "max_score": max_score,
                "timed_out": es_response.get("timed_out", False)
            }
        )
    
    async def format_article_hit(self, hit: dict, include_content: bool) -> FormattedArticle:
        """Format individual article from search hit"""
        
        source = hit["_source"]
        
        # Build article object
        article = {
            "id": source["id"],
            "title": source["title"],
            "url": source["url"],
            "published_date": source["published_date"],
            "author": source.get("author"),
            "source": {
                "domain": source["source"]["domain"],
                "name": source["source"]["name"],
                "country": source["source"]["country"],
                "rank": source["source"]["rank"]
            },
            "language": source["language"],
            "word_count": source["word_count"],
            "is_opinion": source["is_opinion"],
            "sentiment": source.get("sentiment"),
            "topic": source.get("topics", {}).get("theme")
        }
        
        # Include full content if requested
        if include_content:
            article["content"] = source.get("content", "")
            article["summary"] = source.get("summary", "")
        
        # Include highlights if available
        if "highlight" in hit:
            article["highlights"] = hit["highlight"]
        
        # Include similarity score for vector search
        if "_score" in hit:
            article["relevance_score"] = hit["_score"]
        
        return FormattedArticle(**article)
```

## Monitoring and Performance

### Search Analytics
```python
class SearchAnalytics:
    """Monitor and analyze search performance"""
    
    async def collect_search_metrics(self) -> SearchMetrics:
        """Collect comprehensive search performance metrics"""
        
        # Query performance metrics
        query_stats = await self.es.nodes.stats(metric="indices")
        
        # Index health metrics
        cluster_health = await self.es.cluster.health()
        
        # Search latency analysis
        slow_queries = await self.get_slow_queries()
        
        return SearchMetrics(
            avg_query_time_ms=self.calculate_avg_query_time(query_stats),
            total_queries_24h=self.get_query_count_24h(query_stats),
            cluster_status=cluster_health["status"],
            index_count=cluster_health["number_of_data_nodes"],
            document_count=cluster_health["number_of_pending_tasks"],
            slow_queries=slow_queries,
            cache_hit_rate=self.calculate_cache_hit_rate(query_stats)
        )
    
    async def optimize_slow_queries(self):
        """Identify and optimize slow-performing queries"""
        
        # Get slow query log
        slow_queries = await self.get_slow_queries(limit=100)
        
        optimizations = []
        for query in slow_queries:
            optimization = await self.analyze_query_performance(query)
            if optimization:
                optimizations.append(optimization)
        
        return optimizations
```

## Research Requirements

**Elasticsearch Optimization:**
- Study Elasticsearch performance tuning for news data
- Research index sharding strategies for time-series data
- Investigate Elasticsearch machine learning features
- Study custom scoring and relevance tuning

**Search Algorithm Enhancement:**
- Research neural search and dense vector retrieval
- Study learning-to-rank for news search
- Investigate query expansion techniques
- Research personalization in news search

**Real-Time Search:**
- Study near real-time search optimization
- Research streaming indexing approaches
- Investigate search result caching strategies
- Study distributed search architectures

## Testing Strategy

Store test data in `data/` directory:
- `data/elasticsearch_configs/` - Index templates and settings
- `data/query_examples/` - Complex query test cases
- `data/performance_benchmarks/` - Load testing scenarios
- `data/search_validation/` - Expected search results for validation

### Performance Testing Framework
```python
class SearchPerformanceTests:
    """Comprehensive search performance testing"""
    
    async def run_performance_suite(self) -> PerformanceReport:
        """Run complete performance test suite"""
        
        test_cases = [
            self.test_simple_keyword_search,
            self.test_complex_boolean_search,
            self.test_faceted_search,
            self.test_proximity_search,
            self.test_aggregation_performance,
            self.test_bulk_indexing_performance
        ]
        
        results = []
        for test_case in test_cases:
            result = await test_case()
            results.append(result)
        
        return PerformanceReport(
            test_results=results,
            overall_performance=self.calculate_overall_score(results),
            recommendations=self.generate_optimization_recommendations(results)
        )
```

This Elasticsearch integration provides enterprise-grade search capabilities with the flexibility to handle complex news search requirements at scale.